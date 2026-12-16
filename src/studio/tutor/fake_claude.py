"""Stand-in for `claude -p ... --output-format stream-json` used by tests (STUDIO_FAKE_CLAUDE=1).

Emits the same event shapes as the real CLI: init, a Read tool call, streamed text with math and a
book citation, and a final result. No network, no subscription usage.
STUDIO_FAKE_REPLY=<file> replays a recorded tutor answer instead, streamed in small chunks like the real CLI.
"""
from __future__ import annotations

import json
import os
import sys
import time
import uuid


def emit(e: dict) -> None:
    sys.stdout.write(json.dumps(e) + "\n")
    sys.stdout.flush()


def main() -> None:
    prompt = sys.argv[1] if len(sys.argv) > 1 else ""
    mode = sys.argv[2] if len(sys.argv) > 2 else "chat"
    lesson_dir = sys.argv[3] if len(sys.argv) > 3 else "week01/lessons"
    sid = str(uuid.uuid4())
    emit({"type": "system", "subtype": "init", "session_id": sid, "model": "fake-tutor", "tools": ["Glob", "Grep", "Read"]})
    if mode == "lesson":
        emit({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": f"{lesson_dir}/progress.md"}}]}})
        text = ("## Step 1 · Picture\n\n"
                "> [!PICTURE] Two sets of arrows\n"
                "> Imagine two coordinate frames drawn as three arrows each, sharing an origin. "
                "Frame **B** is frame **A** turned about the vertical axis.\n\n"
                "```frames\n"
                '{"title": "B is A turned 90° about z", "view": "top", '
                '"frames": [{"name": "A"}, {"name": "B", "rotate": [["z", 90]], "mystery": true}], "showMatrix": "B"}\n'
                "```\n\n"
                "## Step 2 · Predict\n\n"
                "> [!PREDICT]\n"
                "> If B is A turned 90° anticlockwise about z (seen from above), where does B's x-arrow point in A? "
                "Type your answer — I'll wait.")
        if not prompt.startswith("Begin Lesson"):
            # a reply to the learner's answer: show a scene whose file never exists (the real lesson files
            # do, once the tutor has written them), so the app always shows its placeholder here
            text += ("\n\n> [!RUN] Now watch it\n"
                     "> Render the scene and compare it with your prediction.\n\n"
                     "```manim\n"
                     '{"file": "lesson_00_e2e_never_written.py", "scene": "TurnAboutZ", '
                     '"caption": "B turns about A\'s z axis"}\n'
                     "```")
    else:
        emit({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": "week01/code/fk.py"}}]}})
    text = text if mode == "lesson" else (
        "**Hint 1.** In Craig's modified DH, each link transform is "
        "$^{i-1}T_i = R_x(\\alpha_{i-1})\\,D_x(a_{i-1})\\,R_z(\\theta_i)\\,D_z(d_i)$. "
        "Start from the shoulder-lift axis: which axes are parallel? "
        "See [Craig §3.4, p. 81](studio://read/craig?page=81).\n\n"
        f"_(fake tutor — you asked: {prompt.splitlines()[0][:80] if prompt else '…'})_"
    )
    step = 24
    replay = os.environ.get("STUDIO_FAKE_REPLY")  # replay a recorded tutor answer, streamed in small chunks
    if replay and os.path.exists(replay):
        text, step = open(replay, encoding="utf-8").read(), 6
        emit({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Write", "input": {"file_path": "week01/lessons/_replay.txt"}}]}})
    emit({"type": "stream_event", "event": {"type": "content_block_start", "index": 0, "content_block": {"type": "text"}}})
    for i in range(0, len(text), step):
        emit({"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": text[i:i + step]}}})
        time.sleep(0.01 if step == 24 else 0.003)
    emit({"type": "result", "subtype": "success", "is_error": False, "session_id": sid, "total_cost_usd": 0.0,
          "duration_ms": 300, "num_turns": 2, "result": text, "usage": {}})


if __name__ == "__main__":
    main()
