"""FastAPI application: security middleware, WebSocket event stream, static UI, routers."""
from __future__ import annotations

import asyncio
import hashlib
import secrets
from contextlib import asynccontextmanager
from dataclasses import dataclass
from urllib.parse import parse_qs

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

from studio.bus import EventBus
from studio.config import DB_PATH, UI_DIST, load_settings
from studio.db import DB
from studio.services.evals import EvalSessions
from studio.services.fk import FkWorker
from studio.services.robot import RobotService
from studio.services.tests_runner import TestRunner
from studio.services.tutor import Tutor
from studio.services.bridge import Bridge

PUBLIC_PREFIXES = ("/api/public/",)  # open-source robot model files only


@dataclass
class Services:
    db: DB
    bus: EventBus
    tests: TestRunner
    robot: RobotService
    tutor: Tutor
    fk: FkWorker
    evals: EvalSessions
    bridge: Bridge


class SecurityMiddleware:
    """Require the per-launch token on /api (header X-Studio-Token or ?t=) and a local Origin."""

    def __init__(self, app, token: str, allowed_origins: set[str]):
        self.app, self.token, self.allowed = app, token, allowed_origins

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket") or not scope["path"].startswith("/api"):
            return await self.app(scope, receive, send)
        headers = {k.decode().lower(): v.decode() for k, v in scope.get("headers", [])}
        origin = headers.get("origin")
        if origin and origin not in self.allowed:
            return await self._deny(scope, receive, send, "origin not allowed")
        if scope["path"].startswith(PUBLIC_PREFIXES):
            return await self.app(scope, receive, send)
        qs = parse_qs(scope.get("query_string", b"").decode())
        tok = headers.get("x-studio-token") or (qs.get("t") or [None])[0]
        if not tok or not secrets.compare_digest(tok, self.token):
            return await self._deny(scope, receive, send, "missing or wrong studio token")
        return await self.app(scope, receive, send)

    async def _deny(self, scope, receive, send, msg):
        if scope["type"] == "websocket":
            await send({"type": "websocket.close", "code": 4403})
            return
        resp = JSONResponse({"detail": msg}, status_code=403)
        await resp(scope, receive, send)


def create_app(token: str | None = None, port: int = 8765, dev: bool = False, db_path=DB_PATH,
               hub_factory=None, hub_interval: float = 30.0) -> FastAPI:
    """hub_factory connects to the Command Center hub (see services/bridge.py). Without one, progress stays local."""
    token = token or secrets.token_urlsafe(24)
    bus = EventBus()
    db = DB(db_path)
    svc = Services(db=db, bus=bus, tests=TestRunner(db, bus), robot=RobotService(bus, load_settings),
                   tutor=Tutor(db, bus), fk=FkWorker(), evals=EvalSessions(db),
                   bridge=Bridge(db, hub_factory, interval=hub_interval))

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        bus.bind_loop(asyncio.get_running_loop())
        svc.bridge.start()
        yield
        svc.bridge.stop()
        svc.robot.disconnect()
        svc.fk.close()
        for w in list(svc.tests.watching()):
            svc.tests.set_watch(w, False)

    app = FastAPI(title="Robotics Study Studio", lifespan=lifespan, docs_url="/api/docs" if dev else None,
                  redoc_url=None, openapi_url="/api/openapi.json" if dev else None)
    app.state.svc = svc
    app.state.token = token
    origins = {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}
    if dev:
        origins |= {"http://127.0.0.1:5173", "http://localhost:5173"}
    app.add_middleware(SecurityMiddleware, token=token, allowed_origins=origins)

    from studio.routers import eval as eval_r
    from studio.routers import files, lessons, library, robot, study, system, tests, tutor, weeks

    for r in (system.router, weeks.router, files.router, library.router, tests.router, robot.router,
              eval_r.router, tutor.router, lessons.router, study.router):
        app.include_router(r)

    @app.websocket("/api/ws")
    async def ws(websocket: WebSocket):
        await websocket.accept()
        q = bus.subscribe()
        try:
            await websocket.send_json({"topic": "hello", "data": {"robot": svc.robot.state(), "build": build_id()}})
            while True:
                msg = await q.get()
                await websocket.send_text(msg)
        except (WebSocketDisconnect, RuntimeError):
            pass
        finally:
            bus.unsubscribe(q)

    index = UI_DIST / "index.html"

    def build_id() -> str:
        """Changes whenever the UI is rebuilt (index.html names the hashed main bundle)."""
        try:
            return hashlib.sha1(index.read_bytes()).hexdigest()[:12]
        except OSError:
            return "none"

    app.state.build_id = build_id

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa(full_path: str, request: Request):
        if full_path.startswith("api/"):
            return JSONResponse({"detail": "not found"}, status_code=404)
        f = (UI_DIST / full_path).resolve()
        if full_path and f.is_file() and UI_DIST.resolve() in f.parents:
            return FileResponse(f)
        if full_path.startswith("assets/"):
            # a stale tab asking for code from an older build: a clean 404 lets the UI reload itself
            return JSONResponse({"detail": "not found"}, status_code=404)
        if not index.exists():
            return HTMLResponse(NOT_BUILT, status_code=200)
        html = index.read_text(encoding="utf-8").replace(
            "<head>", f'<head><script>window.__STUDIO_TOKEN__="{token}";window.__STUDIO_BUILD__="{build_id()}";</script>', 1)
        return HTMLResponse(html, headers={"Cache-Control": "no-store"})

    return app


NOT_BUILT = """<!doctype html><meta charset=utf-8><title>Robotics Study Studio</title>
<body style="font:16px system-ui;max-width:640px;margin:15vh auto;padding:0 16px;line-height:1.5">
<h1>The UI isn't built yet</h1>
<p>Run this once from the repo root, then reload:</p>
<pre style="background:#f3f3f3;padding:12px;border-radius:8px">cd studio-ui
npm install
npm run build</pre>
<p>The API server is running; this page just has nothing to show yet.</p></body>"""
