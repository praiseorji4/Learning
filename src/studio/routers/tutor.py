"""Tutor conversations (Claude Code, read-only)."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from studio.services import context as ctx

router = APIRouter(prefix="/api/tutor")


def _tutor(request: Request):
    return request.app.state.svc.tutor


@router.get("/status")
def status(request: Request):
    return _tutor(request).status()


@router.get("/conversations")
def conversations(request: Request, week: int | None = None):
    return {"conversations": _tutor(request).conversations(week)}


class NewConv(BaseModel):
    week: int | None = None
    title: str = "New conversation"


@router.post("/conversations")
def new_conv(body: NewConv, request: Request):
    return _tutor(request).create_conversation(body.week, body.title)


@router.get("/conversations/{cid}")
def get_conv(cid: str, request: Request):
    try:
        return _tutor(request).conversation(cid)
    except KeyError:
        raise HTTPException(404, "no such conversation")


@router.delete("/conversations/{cid}")
def del_conv(cid: str, request: Request):
    _tutor(request).delete(cid)
    return {"ok": True}


class Rename(BaseModel):
    title: str


@router.put("/conversations/{cid}")
def rename(cid: str, body: Rename, request: Request):
    _tutor(request).rename(cid, body.title)
    return {"ok": True}


class Ask(BaseModel):
    question: str
    context: dict = {}
    images: list[str] = []


@router.post("/conversations/{cid}/ask")
def ask(cid: str, body: Ask, request: Request):
    if not body.question.strip():
        raise HTTPException(400, "empty question")
    svc = request.app.state.svc
    context_md = ctx.build(svc.db, svc.robot, body.context)
    try:
        return _tutor(request).ask(cid, body.question, context_md, body.images)
    except KeyError:
        raise HTTPException(404, "no such conversation")
    except FileNotFoundError as e:
        raise HTTPException(424, str(e))
    except RuntimeError as e:
        raise HTTPException(409, str(e))


@router.post("/conversations/{cid}/stop")
def stop(cid: str, request: Request):
    return {"stopped": _tutor(request).stop(cid)}


@router.post("/context-preview")
def preview(body: dict, request: Request):
    svc = request.app.state.svc
    return {"markdown": ctx.build(svc.db, svc.robot, body)}
