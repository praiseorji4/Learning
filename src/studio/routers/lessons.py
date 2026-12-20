"""Tutor-led lessons in tracks (CS223A, Learn ManimGL): lists and progress, one tutor conversation per
lesson, and running lesson scripts locally: a matplotlib window, a ManimGL live window, or a ManimGL
render to video.

The /api/lessons/... routes without a track are the CS223A track (the dashboard and older links use them).
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from studio.config import REPO_ROOT, RUN_SUFFIX, STUDIO_DIR
from studio.db import now_iso
from studio.services import library, manim, study, videos
from studio.services import tracks as tracks_svc
from studio.services.tracks import Track

router = APIRouter(prefix="/api")
STATUSES = ("not started", "in progress", "done")


def _track(tid: str) -> Track:
    try:
        return tracks_svc.get_track(tid)
    except KeyError:
        raise HTTPException(404, f"no lesson track {tid!r}")


def load_lessons(track: Track | None = None) -> list[dict]:
    """The lessons of a track (default: CS223A)."""
    return tracks_svc.load_lessons(track or tracks_svc.get_track(tracks_svc.DEFAULT))


def _lesson(track: Track, n: int) -> dict:
    les = next((x for x in load_lessons(track) if x["n"] == n), None)
    if not les:
        raise HTTPException(404, f"no lesson {n} in {track.title}")
    return les


def _readings(les: dict) -> list[dict]:
    out = []
    for r in les.get("readings", []):
        if "book" in r:
            out.append({**r, "page": library.resolve_ref(r["book"], r.get("ref"))})
        else:
            out.append(r)
    return out


def _states(db, track: Track) -> dict[int, dict]:
    return {r["n"]: r for r in db.all("SELECT * FROM lesson_progress WHERE track=?", (track.id,))}


def _track_info(track: Track) -> dict:
    return {"id": track.id, "title": track.title, "short": track.short, "subtitle": track.subtitle,
            "dir": track.dir, "week": track.week, "steps": list(track.steps)}


# --- lists ---------------------------------------------------------------------------------------------
@router.get("/tracks")
def list_tracks(request: Request):
    db = request.app.state.svc.db
    out = []
    for t in tracks_svc.TRACKS.values():
        lessons = load_lessons(t)
        state = _states(db, t)
        done = sum(1 for les in lessons if (state.get(les["n"]) or {}).get("status") == "done")
        nxt = next((les["n"] for les in lessons if (state.get(les["n"]) or {}).get("status") != "done"), None)
        out.append({**_track_info(t), "count": len(lessons), "done": done, "next": nxt})
    return {"tracks": out}


@router.get("/tracks/{tid}/lessons")
def track_lessons(tid: str, request: Request):
    track = _track(tid)
    db = request.app.state.svc.db
    state = _states(db, track)
    out = []
    for les in load_lessons(track):
        st = state.get(les["n"], {})
        f = track.path / les["file"] if les.get("file") else None  # a guided lesson has no script
        u = study.unit(db, track, les)
        out.append({**les, "readings": _readings(les), "status": st.get("status") or "not started",
                    "unit": {"done": u["done"], "total": u["total"]},
                    "conv_id": st.get("conv_id"), "updated": st.get("updated"),
                    "file_exists": bool(f and f.exists()), "path": f"{track.dir}/{les['file']}" if f else None})
    nxt = next((x["n"] for x in out if x["status"] != "done"), None)
    return {"track": _track_info(track), "lessons": out, "next": nxt,
            "helpers_exists": (track.path / "helpers.py").exists()}


@router.get("/lessons")
def list_lessons(request: Request):
    return track_lessons(tracks_svc.DEFAULT, request)


# --- progress and conversations ------------------------------------------------------------------------
def _set_state(db, track: Track, n: int, status: str | None = None, conv_id: str | None = None, bridge=None) -> None:
    cur = db.one("SELECT * FROM lesson_progress WHERE track=? AND n=?", (track.id, n)) or {}
    at = now_iso()
    db.run("INSERT INTO lesson_progress(track, n, status, conv_id, updated) VALUES(?,?,?,?,?) "
           "ON CONFLICT(track, n) DO UPDATE SET status=excluded.status, conv_id=excluded.conv_id, "
           "updated=excluded.updated",
           (track.id, n, status or cur.get("status") or "not started", conv_id or cur.get("conv_id"), at))
    if bridge is not None and status and status != cur.get("status"):
        bridge.lesson_changed(track.id, n, status, at)


def _start(track: Track, n: int, request: Request):
    """Open (or resume) this lesson's conversation; a new one gets the opening message automatically."""
    svc = request.app.state.svc
    les = _lesson(track, n)
    st = svc.db.one("SELECT * FROM lesson_progress WHERE track=? AND n=?", (track.id, n))
    if st and st.get("conv_id"):
        try:
            conv = svc.tutor.conversation(st["conv_id"])
            return {"conversation": conv, "started": False}
        except KeyError:
            pass
    conv = svc.tutor.create_conversation(track.week, f"Lesson {n} — {les['title']}", kind="lesson", lesson=n,
                                         track=track.id)
    _set_state(svc.db, track, n, "in progress" if (st or {}).get("status") != "done" else "done", conv["id"], svc.bridge)
    opening = (f"Begin Lesson {n}: {les['title']}. Start with Step 0 (the diagnostic): "
               + ("fold the 2 warm-up questions from the previous lesson in progress.md into it, and " if n > 1 else "")
               + "ask about what I covered for this lesson (the context file lists it), at most 3 questions in all. "
               "Then wait for my answers before deciding which steps I need.")
    try:
        svc.tutor.ask(conv["id"], opening, study.context_md(svc.db, track, les), lesson_title=les["title"])
    except FileNotFoundError as e:
        raise HTTPException(424, str(e))
    return {"conversation": svc.tutor.conversation(conv["id"]), "started": True}


def _restart(track: Track, n: int, request: Request):
    """Start this lesson over in a fresh conversation (the old one is kept in the database)."""
    _lesson(track, n)
    request.app.state.svc.db.run("UPDATE lesson_progress SET conv_id=NULL WHERE track=? AND n=?", (track.id, n))
    return _start(track, n, request)


class StatusBody(BaseModel):
    status: str


def _status(track: Track, n: int, body: StatusBody, request: Request):
    les = _lesson(track, n)
    if body.status not in STATUSES:
        raise HTTPException(400, f"status must be one of {STATUSES}")
    db = request.app.state.svc.db
    _set_state(db, track, n, body.status, bridge=request.app.state.svc.bridge)
    if body.status == "done" and les.get("do"):  # a guided lesson: no tutor writes its progress.md entry
        study.write_progress_entry(db, track, les)
    return {"ok": True}


@router.post("/tracks/{tid}/lessons/{n}/start")
def track_start(tid: str, n: int, request: Request):
    return _start(_track(tid), n, request)


@router.post("/tracks/{tid}/lessons/{n}/restart")
def track_restart(tid: str, n: int, request: Request):
    return _restart(_track(tid), n, request)


@router.put("/tracks/{tid}/lessons/{n}/status")
def track_status(tid: str, n: int, body: StatusBody, request: Request):
    return _status(_track(tid), n, body, request)


@router.post("/lessons/{n}/start")
def start(n: int, request: Request):
    return _start(_track(tracks_svc.DEFAULT), n, request)


@router.post("/lessons/{n}/restart")
def restart(n: int, request: Request):
    return _restart(_track(tracks_svc.DEFAULT), n, request)


@router.put("/lessons/{n}/status")
def set_status(n: int, body: StatusBody, request: Request):
    return _status(_track(tracks_svc.DEFAULT), n, body, request)


# --- running lesson scripts ----------------------------------------------------------------------------
# One record per (kind, file): kind "run" opens a window, "render" writes a video or still.
_runs: dict[str, dict] = {}
_runs_lock = threading.Lock()
RUN_LOG_DIR = STUDIO_DIR / f"runs{RUN_SUFFIX}"


def _resolve_script(rel: str) -> tuple[Path, Track | None]:
    """A lesson script (with its track), or a section-video scene file in videos/<book>/ (track None)."""
    p = (REPO_ROOT / rel).resolve()
    if videos.is_video_file(p):
        if not p.exists():
            raise HTTPException(404, f"{rel} doesn't exist")
        return p, None
    track = tracks_svc.track_for_script(p)
    if track is None or p.suffix != ".py" or not p.name.startswith(("lesson_", "helpers")):
        raise HTTPException(403, "only lesson_*.py (or helpers.py) in a lesson folder, or a section video in "
                                 "videos/, can be run from the app")
    if not p.exists():
        raise HTTPException(404, f"{rel} doesn't exist yet — the tutor writes it during the lesson")
    return p, track


def _key(kind: str, p: Path) -> str:
    return f"{kind}:{p.relative_to(REPO_ROOT).as_posix()}"


def _log_path(track: Track | None, p: Path) -> Path:
    """Where a script's last output is kept, so the tutor can Read it."""
    return RUN_LOG_DIR / (track.id if track else "videos") / f"{p.stem}.log"


def _is_progress(line: str) -> bool:
    """A progress-bar redraw (tqdm), not a line worth keeping in the output."""
    return "it/s]" in line or "s/it]" in line or "%|" in line or bool(re.search(r"\d+it \[", line))


def _launch(key: str, kind: str, cmd: list[str], log: Path, extra: dict) -> dict:
    """Start `cmd` from the repo root, collecting its output; one at a time per key."""
    with _runs_lock:
        cur = _runs.get(key)
        if cur and cur["proc"].poll() is None:
            return {"status": "running", "note": "already running — close its window or press Stop first"}
        env = {**os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"}
        proc = subprocess.Popen(cmd, cwd=REPO_ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", env=env)
        rec = {"proc": proc, "output": [], "started": time.time(), "kind": kind, "progress": None,
               "log": log, **extra}
        _runs[key] = rec

    def pump():
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("w", encoding="utf-8") as f:
            f.write(f"$ {' '.join(cmd)}\n")
            # Text-mode pipes turn the progress bar's \r redraws into lines of their own
            for line in proc.stdout:  # type: ignore[union-attr]
                line = manim.ANSI.sub("", line)
                if _is_progress(line):
                    pct = manim.parse_progress(line)
                    if pct is not None:
                        rec["progress"] = pct
                    continue
                rec["output"].append(line)
                del rec["output"][:-400]
                f.write(line)
                f.flush()
            proc.wait()
            f.write(f"\n[exit code {proc.returncode}]\n")

    threading.Thread(target=pump, daemon=True).start()
    return {"status": "running"}


def _run_info(rec: dict) -> dict:
    rc = rec["proc"].poll()
    out = {"file": rec["file"], "kind": rec["kind"],
           "status": "running" if rc is None else ("ok" if rc == 0 else "error"),
           "returncode": rc, "output": "".join(rec["output"])[-8000:],
           "elapsed_s": round(time.time() - rec["started"], 1), "progress": rec.get("progress"),
           "log": rec["log"].relative_to(REPO_ROOT).as_posix()}
    if rec.get("scene"):
        out["scene"] = rec["scene"]
    return out


class RunBody(BaseModel):
    file: str
    scene: str | None = None


def _pick_scene(p: Path, scene: str | None) -> str:
    try:
        return manim.check_scene(p, scene)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/lessons/run")
def run(body: RunBody):
    """Run the lesson script as its own process: a matplotlib window, or a ManimGL scene's live window."""
    p, track = _resolve_script(body.file)
    extra = {"file": p.name}
    if manim.is_manim_file(p):
        scene = _pick_scene(p, body.scene)
        cmd = manim.live_command(p, scene)
        extra["scene"] = scene
    else:
        cmd = [sys.executable, str(p)]
    res = _launch(_key("run", p), "run", cmd, _log_path(track, p), extra)
    return {"file": p.name, **res}


def _existing_run(kind: str, file: str) -> dict | None:
    """The record of the last run of `file` (repo-relative), if any; never raises for odd paths."""
    p = (REPO_ROOT / file).resolve()
    if not p.is_relative_to(REPO_ROOT):
        return None
    with _runs_lock:
        return _runs.get(_key(kind, p))


@router.get("/lessons/run")
def run_status(file: str):
    rec = _existing_run("run", file)
    return _run_info(rec) if rec else {"file": Path(file).name, "kind": "run", "status": "idle", "output": ""}


@router.post("/lessons/run/stop")
def run_stop(body: RunBody):
    rec = _existing_run("run", body.file)
    if rec and rec["proc"].poll() is None:
        rec["proc"].terminate()
    return {"ok": True}


# --- ManimGL scenes: list, render ----------------------------------------------------------------------
@router.get("/lessons/scenes")
def scenes(file: str):
    """The ManimGL scenes a lesson file defines, with their rendered video and still (if any)."""
    p, _ = _resolve_script(file)
    if not manim.is_manim_file(p):
        return {"file": file, "manim": False, "scenes": []}
    return {"file": file, "manim": True,
            "scenes": [{"name": s, **manim.outputs(p, s)} for s in manim.scene_names(p)]}


class RenderBody(BaseModel):
    file: str
    scene: str | None = None
    quality: str = "low"
    still: bool = False


@router.post("/lessons/render")
def render(body: RenderBody):
    """Render a ManimGL scene to <lesson folder>/media/<file>/<Scene>.mp4 (or .png). One render at a time."""
    p, track = _resolve_script(body.file)
    if not manim.is_manim_file(p):
        raise HTTPException(400, "only ManimGL scenes can be rendered; press Run for this file")
    scene = _pick_scene(p, body.scene)
    try:
        cmd = manim.render_command(p, scene, body.quality, body.still)
    except ValueError as e:
        raise HTTPException(400, str(e))
    with _runs_lock:
        busy = [r for k, r in _runs.items() if k.startswith("render:") and r["proc"].poll() is None]
    if busy:
        raise HTTPException(409, f"already rendering {busy[0]['scene']} — wait for it or press Stop")
    manim.clear_partial(p, scene)
    res = _launch(_key("render", p), "render", cmd, _log_path(track, p),
                  {"file": p.name, "scene": scene, "still": body.still, "quality": body.quality})
    return {"file": p.name, "scene": scene, **res}


@router.get("/lessons/render")
def render_status(file: str, scene: str | None = None):
    p, _ = _resolve_script(file)
    with _runs_lock:
        rec = _runs.get(_key("render", p))
    info = _run_info(rec) if rec else {"file": p.name, "kind": "render", "status": "idle", "output": ""}
    name = scene or (rec or {}).get("scene")
    if name and manim.SCENE_NAME.match(name):
        info["outputs"] = manim.outputs(p, name)
        # a status about another scene of the same file is not this scene's
        if rec and rec.get("scene") != name and info["status"] == "running":
            info["other_scene"] = rec.get("scene")
    return info


@router.post("/lessons/render/stop")
def render_stop(body: RunBody):
    p, _ = _resolve_script(body.file)
    with _runs_lock:
        rec = _runs.get(_key("render", p))
    if rec and rec["proc"].poll() is None:
        rec["proc"].terminate()
    return {"ok": True}
