"""Evaluation center: trial logs, summaries, comparisons, sessions, V100 preflight."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel

from studio.services import evals

router = APIRouter(prefix="/api/eval")


def _sessions(request: Request):
    return request.app.state.svc.evals


@router.get("/logs")
def logs():
    return {"logs": evals.find_logs()}


@router.get("/summary")
def summary(paths: list[str] = Query(...), metric: str = "success"):
    try:
        return evals.summarize(paths, metric)
    except (ValueError, FileNotFoundError) as e:
        raise HTTPException(400, str(e))


@router.get("/compare")
def compare(a: str, b: str, paths: list[str] = Query(...), metric: str = "success", seed: int = 0):
    try:
        return {"rows": evals.compare(paths, a, b, metric, seed)}
    except (ValueError, FileNotFoundError) as e:
        raise HTTPException(400, str(e))


class ExportBody(BaseModel):
    paths: list[str]
    a: str
    b: str
    out: str
    metric: str = "success"


@router.post("/export")
def export(body: ExportBody):
    try:
        return {"path": evals.export_comparison(body.paths, body.a, body.b, body.out, body.metric)}
    except (ValueError, FileNotFoundError) as e:
        raise HTTPException(400, str(e))


class SessionBody(BaseModel):
    week: int
    policy: str
    task: str
    env: str = "real"
    n: int = 20
    csv_path: str | None = None
    positions_path: str | None = None


@router.post("/sessions")
def create(body: SessionBody, request: Request):
    try:
        return _sessions(request).create(body.week, body.policy, body.task, body.env, body.n,
                                         body.csv_path, body.positions_path)
    except (ValueError, FileNotFoundError) as e:
        raise HTTPException(400, str(e))


@router.get("/sessions")
def list_sessions(request: Request):
    return {"sessions": _sessions(request).list()}


@router.get("/sessions/{sid}")
def get_session(sid: str, request: Request):
    try:
        return _sessions(request).get(sid)
    except KeyError:
        raise HTTPException(404, "no such session")


class TrialBody(BaseModel):
    success: bool
    false_action: bool = False
    notes: str = ""


@router.post("/sessions/{sid}/trial")
def trial(sid: str, body: TrialBody, request: Request):
    try:
        return _sessions(request).record(sid, body.success, body.false_action, body.notes)
    except KeyError:
        raise HTTPException(404, "no such session")
    except ValueError as e:
        raise HTTPException(409, str(e))


@router.post("/sessions/{sid}/undo")
def undo(sid: str, request: Request):
    try:
        return _sessions(request).undo(sid)
    except ValueError as e:
        raise HTTPException(409, str(e))


@router.delete("/sessions/{sid}")
def delete(sid: str, request: Request):
    try:
        _sessions(request).delete_empty(sid)
        return {"ok": True}
    except ValueError as e:
        raise HTTPException(409, str(e))


class PreflightBody(BaseModel):
    path: str
    strict: bool = False


@router.post("/preflight")
def preflight(body: PreflightBody):
    try:
        return evals.preflight(body.path, body.strict)
    except FileNotFoundError as e:
        raise HTTPException(404, f"not found: {e}")


@router.get("/gpu")
def gpu():
    from manip.v100.preflight import gpu_report

    return {"lines": gpu_report()}
