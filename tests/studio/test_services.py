import json
import re
import sys
import textwrap
import time

import numpy as np
import pytest

from studio.bus import EventBus
from studio.db import DB
from studio.services import fk as fk_svc
from studio.services import tutor as tutor_svc
from studio.services.robot import RobotService, deg_to_urdf, limits_deg, load_joint_map, urdf_to_deg
from studio.services.tests_runner import classify


# --- classification -------------------------------------------------------------------------------
def test_classify_messages():
    c = classify("failed", "NotImplementedError: TODO(week01): rotx", "", "week01/code/test_w01_transforms.py")
    assert c["kind"] == "todo" and "rotx" in c["hint"] and "transforms.py" in c["hint"]
    c = classify("failed", "AssertionError: q=[0. 0.]: position error 3.214 mm", "", "x.py")
    assert c["kind"] == "fail" and "3.214 mm" in c["hint"]
    c = classify("error", "collection failure", 'File "fk.py", line 12\nSyntaxError: invalid syntax', "x.py")
    assert c["kind"] == "error" and "line 12" in c["hint"]


# --- FK sandbox ------------------------------------------------------------------------------------
SOLUTION = textwrap.dedent('''
    import numpy as np
    from manip import so101
    DH_TABLE = [(0, 0, 0, 0)] * 5
    def fk_frames(q):
        F = so101.robot().fk_frames(np.asarray(q), "base_link", "gripper_frame_link")
        return [np.eye(4)] + [F[n + "@axis"] for n in so101.ARM_JOINTS]
    def fk(q):
        return so101.fk(q)
''')


def _worker_with(tmp_path, monkeypatch, code: str, timeout=4.0):
    (tmp_path / "fk.py").write_text(code)
    (tmp_path / "transforms.py").write_text("")
    monkeypatch.setattr(fk_svc, "USER_CODE", tmp_path)
    return fk_svc.FkWorker(timeout=timeout)


def test_fk_worker_matches_reference(tmp_path, monkeypatch):
    w = _worker_with(tmp_path, monkeypatch, SOLUTION)
    try:
        r = fk_svc.compare([0.1, 0.2, -0.3, 0.4, 0.5], w)
        assert r["user"]["ok"] and r["err_mm"] < 1e-6 and len(r["user"]["frames"]) == 6
    finally:
        w.close()


def test_fk_worker_reports_todo_and_reloads(tmp_path, monkeypatch):
    w = _worker_with(tmp_path, monkeypatch, "def fk_frames(q):\n    raise NotImplementedError('TODO(week01): fk_frames')\n"
                                            "def fk(q):\n    raise NotImplementedError('TODO(week01): fk')\n")
    try:
        r = fk_svc.compare([0] * 5, w)
        assert r["user"]["ok"] is False and r["user"]["kind"] == "todo"
        time.sleep(0.05)
        (tmp_path / "fk.py").write_text(SOLUTION)  # saving the file hot-reloads it
        r = fk_svc.compare([0] * 5, w)
        assert r["user"]["ok"]
    finally:
        w.close()


def test_fk_worker_survives_infinite_loop(tmp_path, monkeypatch):
    w = _worker_with(tmp_path, monkeypatch, "def fk_frames(q):\n    while True: pass\ndef fk(q):\n    pass\n", timeout=1.5)
    try:
        r = fk_svc.compare([0] * 5, w)
        assert r["user"]["ok"] is False and "longer than" in r["user"]["error"]
    finally:
        w.close()


# --- robot -----------------------------------------------------------------------------------------
def _settings():
    return {"motion_max_speed_deg_s": 90.0, "motion_limit_margin_deg": 3.0}


def test_joint_map_roundtrip():
    jm = load_joint_map()
    q = [0.1, -0.2, 0.3, -0.4, 0.5]
    assert np.allclose(deg_to_urdf(urdf_to_deg(q, jm), jm), q)


def test_sim_robot_safety():
    bus = EventBus()
    r = RobotService(bus, _settings)
    try:
        st = r.connect("sim")
        assert st["connected"] and not st["torque"] and not st["motion_enabled"]
        with pytest.raises(PermissionError):
            r.goto({"shoulder_pan": 10})
        with pytest.raises(ValueError):
            r.enable_motion(True, confirm="yes")
        r.enable_motion(True, confirm="MOVE")
        st = r.goto({"shoulder_pan": 500.0, "elbow_flex": -20.0})  # far beyond the limit
        lim = limits_deg(load_joint_map(), 3.0)
        assert st["goal_deg"]["shoulder_pan"] == pytest.approx(lim["shoulder_pan"][1])
        time.sleep(0.6)
        moved = r.state()["q_deg"]["shoulder_pan"]
        assert 5 < moved < lim["shoulder_pan"][1]  # rate-limited, not a jump
        st = r.stop()
        assert not st["torque"] and not st["motion_enabled"] and not st["moving"]
    finally:
        r.disconnect()


def test_sim_hand_pose_only_with_torque_off():
    r = RobotService(EventBus(), _settings)
    try:
        r.connect("sim")
        r.hand_pose({"wrist_flex": 25.0})
        time.sleep(0.15)
        assert r.state()["q_deg"]["wrist_flex"] == pytest.approx(25.0, abs=0.5)
        cap = r.capture(n=3)
        assert cap["wrist_flex"] == pytest.approx(25.0, abs=0.5)
    finally:
        r.disconnect()


# --- tutor -------------------------------------------------------------------------------------------
def test_tutor_command_is_read_only():
    cmd = tutor_svc.build_command("claude", "hi", "sys", None, {"tutor_effort": "medium"})
    joined = " ".join(cmd)
    assert "--restricted" in cmd and cmd[cmd.index("--tools") + 1] == "Read,Grep,Glob"
    assert cmd[cmd.index("--permission-mode") + 1] == "dontAsk"
    assert "--bare" not in cmd  # bare mode would bypass your subscription login
    for bad in ("Edit", "Write", "Bash", "acceptEdits", "bypassPermissions"):
        assert bad not in joined


FAKE_STREAM = [
    {"type": "system", "subtype": "init", "session_id": "sess-1", "model": "claude-opus-5-5", "tools": ["Read"]},
    {"type": "stream_event", "event": {"type": "content_block_start", "index": 0, "content_block": {"type": "text"}}},
    {"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Hello "}}},
    {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": "week01/code/fk.py"}}]}},
    {"type": "stream_event", "event": {"type": "content_block_start", "index": 1, "content_block": {"type": "text"}}},
    {"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "$\\theta$ world"}}},
    {"type": "result", "subtype": "success", "is_error": False, "session_id": "sess-1", "total_cost_usd": 0.01,
     "duration_ms": 1200, "num_turns": 2, "result": "...", "usage": {}},
]


def test_tutor_relay_with_fake_cli(tmp_path, monkeypatch):
    fake = tmp_path / "fake_claude.py"
    fake.write_text("import json\n" + "".join(f"print(json.dumps({json.dumps(e)!r}) if False else {json.dumps(json.dumps(e))})\n"
                                               for e in FAKE_STREAM))
    monkeypatch.setattr(tutor_svc, "find_claude", lambda *_: "fake")
    monkeypatch.setattr(tutor_svc, "build_command", lambda *a, **k: [sys.executable, str(fake)])
    db, bus = DB(tmp_path / "t.db"), EventBus()
    t = tutor_svc.Tutor(db, bus)
    c = t.create_conversation(1)
    t.ask(c["id"], "What is a DH frame?", "# ctx\n")
    for _ in range(100):
        conv = t.conversation(c["id"])
        if not conv["running"] and len(conv["messages"]) == 2:
            break
        time.sleep(0.05)
    msgs = conv["messages"]
    assert msgs[0]["role"] == "user" and msgs[1]["role"] == "assistant"
    assert msgs[1]["content"] == "Hello \n\n$\\theta$ world"
    assert msgs[1]["meta"]["tool_calls"] == ["Read week01/code/fk.py"]
    assert conv["claude_session_id"] == "sess-1"
    assert conv["title"].startswith("What is a DH frame")
    assert json.loads(json.dumps(msgs[1]["meta"]))["cost_usd"] == 0.01


def test_tutor_recovers_when_claude_session_expired(tmp_path, monkeypatch):
    """Claude Code deletes old sessions; `--resume <gone id>` must fall back to a fresh session + saved transcript."""
    expired = {"type": "result", "subtype": "error_during_execution", "is_error": True, "num_turns": 0,
               "session_id": "old-sess", "errors": ["No conversation found with session ID: old-sess"],
               "startup_failure_reason": "resume_target_not_found"}
    gone, ok = tmp_path / "gone.py", tmp_path / "ok.py"
    gone.write_text(f"import json, sys\nprint(json.dumps({expired!r}))\nsys.exit(1)\n")
    ok.write_text("import json\n" + "".join(f"print({json.dumps(json.dumps(e))})\n" for e in FAKE_STREAM))
    prompts: list[tuple[str, str | None]] = []

    def fake_build(claude, prompt, sysp, session_id, settings, **k):
        prompts.append((prompt, session_id))
        return [sys.executable, str(gone if session_id else ok)]

    monkeypatch.setattr(tutor_svc, "find_claude", lambda *_: "fake")
    monkeypatch.setattr(tutor_svc, "build_command", fake_build)
    db, bus = DB(tmp_path / "t.db"), EventBus()
    t = tutor_svc.Tutor(db, bus)
    c = t.create_conversation(1)
    db.run("INSERT INTO tutor_messages(conv_id, role, content, meta, created) VALUES(?,?,?,?,?)",
           (c["id"], "user", "Earlier question", "{}", "2026-11-04T00:00:00+00:00"))
    db.run("UPDATE tutor_conversations SET claude_session_id='old-sess' WHERE id=?", (c["id"],))
    t.ask(c["id"], "Next question", "# ctx\n")
    for _ in range(200):
        conv = t.conversation(c["id"])
        if not conv["running"] and len(conv["messages"]) == 3:
            break
        time.sleep(0.05)
    reply = conv["messages"][-1]
    assert reply["role"] == "assistant" and reply["content"] == "Hello \n\n$\\theta$ world"
    assert "error" not in reply["meta"] and reply["meta"]["resumed_from_transcript"]
    assert conv["claude_session_id"] == "sess-1"
    assert [s for _, s in prompts] == ["old-sess", None]
    transcript = re.search(r"`([^`]*-transcript\.md)`", prompts[1][0]).group(1)
    assert "Earlier question" in (tutor_svc.REPO_ROOT / transcript).read_text(encoding="utf-8")
    (tutor_svc.REPO_ROOT / transcript).unlink()
