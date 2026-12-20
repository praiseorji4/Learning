"""Study flow: the study log (read / watched, takeaways, confusions), each lesson's unit (pre-quiz ->
section videos -> Craig -> lecture minutes -> lesson), and the section videos (list, render)."""
from __future__ import annotations

import subprocess
import sys

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from studio.routers.lessons import RUN_LOG_DIR, _launch, _lesson, _run_info, _runs, _runs_lock, _track
from studio.services import library, study, videos
from studio.services.guided import read_questions

router = APIRouter(prefix="/api")


def _db(request: Request):
    return request.app.state.svc.db


# --- the study log ---------------------------------------------------------------------------------------
@router.get("/study")
def list_entries(request: Request, kind: str | None = None):
    return {"entries": study.entries(_db(request), kind)}


class MarkBody(BaseModel):
    kind: str
    ref: str
    status: str = "done"
    takeaway: str | None = None
    confusion: str | None = None


@router.put("/study")
def mark(body: MarkBody, request: Request):
    books = {b["id"] for b in library.books()}
    if body.kind not in books | {"lecture", "video", "link"}:
        raise HTTPException(400, f"unknown kind {body.kind!r}: a book id, 'lecture', 'video' or 'link'")
    if not body.ref or len(body.ref) > 40:
        raise HTTPException(400, "ref must be a section, lecture or video id")
    try:
        return study.mark(_db(request), body.kind, body.ref, body.status, body.takeaway, body.confusion)
    except ValueError as e:
        raise HTTPException(400, str(e))


# --- a lesson's unit ----------------------------------------------------------------------------------------
@router.get("/tracks/{tid}/lessons/{n}/unit")
def unit(tid: str, n: int, request: Request):
    track = _track(tid)
    return study.unit(_db(request), track, _lesson(track, n))


class QuizBody(BaseModel):
    answers: list[str]


@router.post("/tracks/{tid}/lessons/{n}/prequiz")
def prequiz(tid: str, n: int, body: QuizBody, request: Request):
    track = _track(tid)
    les = _lesson(track, n)
    if not les.get("prequiz"):
        raise HTTPException(404, f"lesson {n} has no pre-quiz")
    answers = (body.answers + [""] * len(les["prequiz"]))[:len(les["prequiz"])]
    out = study.mark(_db(request), "prequiz", f"{track.id}:{n}", "done", quiz=answers)
    request.app.state.svc.bridge.prequiz_changed(track.id, n, out["quiz"] or answers, out["updated"])
    return out


class LogBody(BaseModel):
    checks: list[str] = []
    reads: list[str] | None = None
    takeaway: str = ""
    confusion: str = ""


@router.get("/tracks/{tid}/lessons/{n}/log")
def lesson_log(tid: str, n: int, request: Request):
    track = _track(tid)
    return study.lesson_log(_db(request), track, _lesson(track, n))


@router.post("/tracks/{tid}/lessons/{n}/log")
def save_lesson_log(tid: str, n: int, body: LogBody, request: Request):
    """A guided lesson's check answers and notes. They go to the hub beside the guesses."""
    track = _track(tid)
    les = _lesson(track, n)
    db = _db(request)
    out = study.save_lesson_log(db, track, les, body.checks, body.takeaway, body.confusion, body.reads)
    checks = [{"q": q, "a": a} for q, a in zip(les.get("check") or [], out["quiz"] or [])]
    log = study.lesson_log(db, track, les)
    reads = [{"q": q, "a": a} for q, a in zip(read_questions(les), log["reads"])] if body.reads is not None else None
    request.app.state.svc.bridge.log_changed(track.id, n, checks, out["takeaway"], out["confusion"], out["updated"],
                                             reads=reads)
    return log


@router.get("/tracks/{tid}/lessons/{n}/progress-entry")
def progress_entry(tid: str, n: int):
    track = _track(tid)
    _lesson(track, n)
    return {"exists": study.has_progress_entry(track, n), "path": f"{track.dir}/progress.md"}


@router.get("/lectures/{n}/segments")
def lecture_segments(n: int, request: Request):
    """The parts of lecture n that lessons point to (minutes are estimates), with whether each was watched."""
    from studio.services import tracks as tracks_svc

    db, out = _db(request), []
    for track in tracks_svc.TRACKS.values():
        for les in tracks_svc.load_lessons(track):
            for r in les.get("readings") or []:
                if r.get("lecture") == n:
                    ref = study.lecture_ref(r)
                    e = study.entry(db, "lecture", ref)
                    out.append({"ref": ref, "label": r["label"], **study.segment(r), "optional": bool(r.get("optional")),
                                "track": track.id, "lesson": les["n"], "lesson_title": les["title"],
                                "status": e["status"], "takeaway": e["takeaway"], "confusion": e["confusion"]})
    whole = study.entry(db, "lecture", str(n))
    return {"segments": sorted(out, key=lambda s: s["start_s"]), "whole": whole}


# --- section videos -------------------------------------------------------------------------------------------
@router.get("/videos")
def list_videos(book: str | None = None):
    return {"videos": videos.load(book)}


class RenderBody(BaseModel):
    id: str
    quality: str = "medium"
    force: bool = False


def _video(vid: str) -> dict:
    v = videos.by_id(vid)
    if not v:
        raise HTTPException(404, f"no video {vid!r}")
    return v


@router.post("/videos/render")
def render(body: RenderBody):
    """Render a section video's scenes and join them, in the background (one video render at a time)."""
    v = _video(body.id)
    if body.quality not in ("low", "medium", "high"):
        raise HTTPException(400, "quality must be low, medium or high")
    with _runs_lock:
        busy = [r for k, r in _runs.items() if k.startswith(("render:", "video:")) and r["proc"].poll() is None]
    if busy:
        raise HTTPException(409, f"already rendering {busy[0].get('scene') or busy[0]['file']}: wait for it")
    res = _launch(f"video:{v['id']}", "render", videos.render_command(v["id"], body.quality, body.force),
                  RUN_LOG_DIR / "videos" / f"{v['id']}.log", {"file": v["file"], "scene": v["id"]})
    return {"id": v["id"], **res}


class StopBody(BaseModel):
    id: str


@router.post("/videos/render/stop")
def render_stop(body: StopBody):
    """Stop a section-video render, including the ManimGL process it started."""
    with _runs_lock:
        rec = _runs.get(f"video:{body.id}")
    if rec and rec["proc"].poll() is None:
        if sys.platform == "win32":  # terminate() would leave the child manim process running
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(rec["proc"].pid)], capture_output=True)
        else:
            rec["proc"].terminate()
    return {"ok": True}


@router.get("/videos/render")
def render_status(id: str):
    v = _video(id)
    with _runs_lock:
        rec = _runs.get(f"video:{v['id']}")
    info = _run_info(rec) if rec else {"file": v["file"], "kind": "render", "status": "idle", "output": ""}
    return {**info, "video": videos.by_id(v["id"])}
