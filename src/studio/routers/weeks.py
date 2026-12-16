"""Weeks, exercises, dashboard, PROGRESS.md completion."""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from studio.config import week_dir
from studio.db import now_iso
from studio.services import library, weeks

router = APIRouter(prefix="/api")


def _db(request: Request):
    return request.app.state.svc.db


def _check(n: int) -> None:
    if not 1 <= n <= weeks.N_WEEKS:
        raise HTTPException(404, f"no week {n}")


@router.get("/weeks")
def list_weeks(request: Request):
    db = _db(request)
    return {"current": weeks.current_week(), "today": date.today().isoformat(),
            "weeks": [weeks.week_summary(db, n) for n in range(1, weeks.N_WEEKS + 1)]}


@router.get("/weeks/{n}")
def get_week(n: int, request: Request):
    _check(n)
    db = _db(request)
    m = weeks.load_manifest(n)
    readme = week_dir(n) / "README.md"
    ex_state = weeks.exercise_states(db, n)
    for e in m["exercises"]:
        e["done"] = ex_state.get(e["id"], False)
    for mat in m["materials"]:
        if mat.get("kind") in ("book", "doc", "homework"):
            b = library.book(mat["book"])
            mat["available"] = bool(b and b["available"])
            mat["page"] = library.resolve_ref(mat["book"], mat.get("ref"), mat.get("page"))
            mat["book_short"] = b["short"] if b else mat["book"]
            if b and b.get("solution"):
                mat["solution"] = b["solution"]
    return {
        "manifest": m,
        "readme": readme.read_text(encoding="utf-8") if readme.exists() else "",
        "summary": weeks.week_summary(db, n),
        "completion": weeks.completion_check(db, n),
    }


class ExerciseState(BaseModel):
    done: bool


@router.put("/weeks/{n}/exercises/{ex_id}")
def set_exercise(n: int, ex_id: str, body: ExerciseState, request: Request):
    _check(n)
    at = now_iso()
    _db(request).run(
        "INSERT INTO exercise_state(week, ex_id, done, updated) VALUES(?,?,?,?) "
        "ON CONFLICT(week, ex_id) DO UPDATE SET done=excluded.done, updated=excluded.updated",
        (n, ex_id, int(body.done), at))
    request.app.state.svc.bridge.exercise_changed(n, ex_id, body.done, at)
    return {"ok": True}


class Complete(BaseModel):
    result: str = ""
    apply: bool = False
    force: bool = False


@router.post("/weeks/{n}/complete")
def complete_week(n: int, body: Complete, request: Request):
    """Preview (apply=false) or write the PROGRESS.md row for a finished week."""
    _check(n)
    db = _db(request)
    chk = weeks.completion_check(db, n)
    if not chk["ok"] and not body.force:
        raise HTTPException(409, "; ".join(chk["reasons"]))
    updates = {"Status": "done", "Done on": date.today().isoformat()}
    if body.result.strip():
        updates["Result"] = body.result.strip()
    try:
        diff = weeks.update_progress_row(n, updates, apply=body.apply)
    except KeyError as e:
        raise HTTPException(404, str(e))
    if body.apply:
        weeks.append_progress_log(f"Week {n} marked done in Studio" + (f" — {body.result.strip()}" if body.result.strip() else ""))
    return {"applied": body.apply, **diff}


class StatusBody(BaseModel):
    status: str
    blockers: str | None = None


@router.put("/weeks/{n}/status")
def set_status(n: int, body: StatusBody):
    """in progress / blocked / todo (done goes through /complete)."""
    _check(n)
    if body.status not in ("todo", "in progress", "blocked"):
        raise HTTPException(400, "status must be todo, in progress or blocked")
    updates = {"Status": body.status}
    if body.blockers is not None:
        updates["Blockers"] = body.blockers
    return weeks.update_progress_row(n, updates, apply=True)


def today_items(db, current: int, nxt: dict) -> list[dict]:
    """At most three things to do today, in order."""
    from studio.routers.lessons import load_lessons

    items = []
    done = {r["n"] for r in db.all("SELECT n FROM lesson_progress WHERE track='cs223a' AND status='done'")}
    pending = [x for x in load_lessons() if x["n"] not in done]
    # Follow where you are (the oldest unfinished week), not the calendar: behind schedule is normal.
    on_week = nxt.get("week") or current
    if pending and on_week <= 2:
        les = pending[0]
        items.append({"kind": "lesson", "title": f"CS223A Lesson {les['n']}: {les['title']}",
                      "detail": les.get("learn", ""), "link": f"/lessons/{les['n']}", "minutes": 45})
    if nxt.get("exercise") == "L":
        # the lessons already have their own Today item; show the next real exercise instead
        ex_state = weeks.exercise_states(db, nxt["week"])
        ex = next((e for e in weeks.load_manifest(nxt["week"])["exercises"] if e["id"] != "L" and not ex_state.get(e["id"])), None)
        nxt = {**nxt, "exercise": ex["id"], "title": ex["title"], "summary": ex.get("summary", ""), "where": ex.get("where")} if ex else {}
    if nxt.get("exercise") or nxt.get("title"):
        items.append({"kind": "exercise", "title": f"Week {nxt['week']}" + (f" · {nxt['exercise']}" if nxt.get("exercise") else "")
                      + f": {nxt['title']}", "detail": nxt.get("summary", ""),
                      "link": "/robot" if nxt.get("where") == "robot" else f"/week/{nxt['week']}?tab=exercises", "minutes": 45})
    items.append({"kind": "notes", "title": "Write 3 lines in today's log",
                  "detail": "What you did, what confused you, what's next. Future-you will thank you.",
                  "link": f"/notes?week={current}&file=week{current:02d}/notes/log.md", "minutes": 5})
    return items


@router.get("/dashboard")
def dashboard(request: Request):
    db = _db(request)
    cur, nxt = weeks.current_week(), weeks.next_step(db)
    return {
        "today": date.today().isoformat(),
        "current": cur,
        "today_items": today_items(db, cur, nxt),
        "next": nxt,
        "weeks": [weeks.week_summary(db, n) for n in range(1, weeks.N_WEEKS + 1)],
        "signbridge": weeks.signbridge_rows(),
    }
