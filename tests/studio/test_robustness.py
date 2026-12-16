"""Crash reporting, note backups, stale-tab detection."""
from studio.config import REPO_ROOT
from studio.routers import files as files_router
from studio.routers import system as system_router


def test_client_errors_are_logged(client, tmp_path, monkeypatch):
    monkeypatch.setattr(system_router, "CLIENT_LOG", tmp_path / "client-errors.log")
    r = client.post("/api/client-errors", json={"message": "patchPage is not a function", "stack": "at LessonView",
                                               "component_stack": "\n    at LessonView\n    at App", "url": "/lessons/1",
                                               "kind": "render", "build": "abc"})
    assert r.json()["ok"]
    errs = client.get("/api/client-errors").json()["errors"]
    assert errs[0]["message"] == "patchPage is not a function" and errs[0]["url"] == "/lessons/1" and errs[0]["ts"]


def test_note_save_keeps_backups_of_previous_versions(client, tmp_path, monkeypatch):
    monkeypatch.setattr(files_router, "BACKUP_DIR", tmp_path / "backups")
    rel = "week12/notes/_backup_test.md"
    p = REPO_ROOT / rel
    try:
        p.write_text("version one\n", encoding="utf-8")
        mt = client.get("/api/notes/file", params={"path": rel}).json()["mtime"]
        mt = client.put("/api/notes/file", json={"path": rel, "text": "version two\n", "base_mtime": mt}).json()["mtime"]
        client.put("/api/notes/file", json={"path": rel, "text": "", "base_mtime": mt})  # an (explicit) wipe
        b = client.get("/api/notes/backups", params={"path": rel}).json()["backups"]
        assert [x["text"] for x in b] == ["version two\n", "version one\n"]  # newest first, both recoverable
    finally:
        p.unlink(missing_ok=True)


def test_index_and_hello_carry_the_build_id(client):
    from studio.config import UI_DIST

    if not (UI_DIST / "index.html").exists():
        return
    html = client.get("/").text
    assert "window.__STUDIO_BUILD__=" in html
    build = html.split('window.__STUDIO_BUILD__="')[1].split('"')[0]
    with client.websocket_connect("/api/ws?t=test-token") as ws:
        hello = ws.receive_json()
    assert hello["topic"] == "hello" and hello["data"]["build"] == build


def test_stale_token_is_reported_clearly(app):
    from fastapi.testclient import TestClient

    with TestClient(app, base_url="http://127.0.0.1:8765") as c:
        r = c.get("/api/weeks", headers={"X-Studio-Token": "token-from-before-a-restart"})
    assert r.status_code == 403 and "studio token" in r.json()["detail"]  # the UI keys its reload banner on this
