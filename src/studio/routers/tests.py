"""Exercise test runner."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from studio.services import weeks

router = APIRouter(prefix="/api/tests")


def _runner(request: Request):
    return request.app.state.svc.tests


class RunBody(BaseModel):
    week: int
    target: str | None = None


@router.post("/run")
def run(body: RunBody, request: Request):
    if body.target and (".." in body.target or body.target.startswith(("/", "\\"))):
        raise HTTPException(400, "target must be a repo-relative test path or node id")
    return _runner(request).start(body.week, body.target)


@router.post("/stop/{run_id}")
def stop(run_id: str, request: Request):
    return {"stopped": _runner(request).stop(run_id)}


@router.get("/runs/{run_id}")
def get_run(run_id: str, request: Request):
    r = _runner(request).get(run_id)
    if not r:
        raise HTTPException(404, "no such run")
    return r


@router.get("/history")
def history(week: int, request: Request):
    return {"runs": _runner(request).history(week)}


@router.get("/latest")
def latest(week: int, request: Request):
    db = request.app.state.svc.db
    res = weeks.last_results_by_test(db, week)
    return {"results": sorted(res.values(), key=lambda t: t["nodeid"]), "last_run": weeks.last_test_run(db, week)}


class WatchBody(BaseModel):
    week: int
    on: bool


@router.post("/watch")
def watch(body: WatchBody, request: Request):
    return {"watching": _runner(request).set_watch(body.week, body.on), "weeks": _runner(request).watching()}


@router.get("/watch")
def watching(request: Request):
    return {"weeks": _runner(request).watching()}
