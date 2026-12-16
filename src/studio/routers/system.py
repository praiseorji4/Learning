"""System info, settings, study-time heartbeat."""
from __future__ import annotations

import importlib.util
import os
import platform
import sys
from datetime import date, timedelta

from fastapi import APIRouter, Request
from pydantic import BaseModel

from studio import __version__
from studio.config import REPO_ROOT, RUN_SUFFIX, load_settings, save_settings
from studio.services import manim
from studio.services.tutor import claude_version, find_claude

router = APIRouter(prefix="/api")


def _svc(request: Request):
    return request.app.state.svc


@router.get("/system/info")
def info():
    s = load_settings()
    claude = find_claude(s.get("claude_path", ""))
    assets = REPO_ROOT / "references" / "urdf" / "assets"
    torch_info = None
    if importlib.util.find_spec("torch"):
        try:
            import torch

            torch_info = {"version": torch.__version__, "cuda": torch.cuda.is_available()}
        except Exception as e:  # noqa: BLE001
            torch_info = {"error": str(e)}
    return {
        "studio": __version__,
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "repo_root": str(REPO_ROOT),
        "lerobot": importlib.util.find_spec("lerobot") is not None,
        "torch": torch_info,
        "claude": {"path": claude, "version": claude_version(claude) if claude else None},
        "meshes": assets.exists() and any(assets.glob("*.stl")),
        "library_indexed": (REPO_ROOT / ".studio" / "cache" / "library").exists(),
        "manim": manim.status(),
        "test_mode": bool(os.environ.get("STUDIO_FAKE_CLAUDE")),
    }


@router.get("/guide")
def guide():
    p = REPO_ROOT / "GUIDE.md"
    return {"text": p.read_text(encoding="utf-8") if p.exists() else "# Guide\n\nGUIDE.md is missing from the repo root."}


CLIENT_LOG = REPO_ROOT / ".studio" / f"client-errors{RUN_SUFFIX}.log"


class ClientError(BaseModel):
    message: str
    stack: str = ""
    component_stack: str = ""
    url: str = ""
    kind: str = "render"  # render | error | unhandledrejection
    build: str = ""


@router.post("/client-errors")
def client_error(err: ClientError):
    """Browser-side crashes are appended here (JSON lines) so they can be diagnosed after the fact."""
    import json
    from datetime import datetime, timezone

    CLIENT_LOG.parent.mkdir(parents=True, exist_ok=True)
    if CLIENT_LOG.exists() and CLIENT_LOG.stat().st_size > 2_000_000:  # keep the log small
        CLIENT_LOG.replace(CLIENT_LOG.with_suffix(".log.1"))
    rec = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), **err.model_dump()}
    rec["stack"], rec["component_stack"] = rec["stack"][:6000], rec["component_stack"][:4000]
    with CLIENT_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    return {"ok": True}


@router.get("/client-errors")
def client_errors(limit: int = 20):
    import json

    if not CLIENT_LOG.exists():
        return {"errors": []}
    lines = CLIENT_LOG.read_text(encoding="utf-8").splitlines()[-limit:]
    return {"errors": [json.loads(l) for l in reversed(lines) if l.strip()]}


UI_FLAGS = {"guide_seen"}


@router.get("/flags/{key}")
def get_flag(key: str, request: Request):
    if key not in UI_FLAGS:
        return {"value": None}
    return {"value": request.app.state.svc.db.kv_get(f"flag.{key}")}


@router.put("/flags/{key}")
def set_flag(key: str, body: dict, request: Request):
    if key in UI_FLAGS:
        request.app.state.svc.db.kv_set(f"flag.{key}", body.get("value"))
    return {"ok": key in UI_FLAGS}


@router.get("/settings")
def get_settings():
    return load_settings()


@router.put("/settings")
def put_settings(update: dict):
    return save_settings(update)


class Heartbeat(BaseModel):
    seconds: int


@router.post("/activity/heartbeat")
def heartbeat(hb: Heartbeat, request: Request):
    if not load_settings().get("study_tracking", True):
        return {"ok": False}
    secs = max(0, min(hb.seconds, 120))
    db = _svc(request).db
    db.run("INSERT INTO study_time(day, seconds) VALUES(?, ?) ON CONFLICT(day) DO UPDATE SET seconds = seconds + excluded.seconds",
           (date.today().isoformat(), secs))
    return {"ok": True}


@router.get("/activity/summary")
def activity_summary(request: Request, days: int = 28):
    db = _svc(request).db
    start = date.today() - timedelta(days=days - 1)
    rows = {r["day"]: r["seconds"] for r in db.all("SELECT day, seconds FROM study_time WHERE day >= ?", (start.isoformat(),))}
    series = [{"day": (start + timedelta(days=i)).isoformat(), "seconds": rows.get((start + timedelta(days=i)).isoformat(), 0)}
              for i in range(days)]
    streak = 0
    for d in reversed(series):
        if d["seconds"] >= 15 * 60:
            streak += 1
        elif d["day"] != date.today().isoformat():
            break
    week_start = date.today() - timedelta(days=date.today().weekday())
    this_week = sum(d["seconds"] for d in series if d["day"] >= week_start.isoformat())
    return {"series": series, "streak_days": streak, "this_week_seconds": this_week,
            "today_seconds": rows.get(date.today().isoformat(), 0)}
