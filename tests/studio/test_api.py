import time

import pytest
from fastapi.testclient import TestClient

from studio.config import REPO_ROOT


# --- security -----------------------------------------------------------------------------------------
def test_api_requires_token(app):
    with TestClient(app, base_url="http://127.0.0.1:8765") as c:
        assert c.get("/api/weeks").status_code == 403
        assert c.get("/api/weeks", headers={"X-Studio-Token": "nope"}).status_code == 403
        assert c.get("/api/weeks", params={"t": "test-token"}).status_code == 200


def test_foreign_origin_rejected(client):
    r = client.get("/api/weeks", headers={"Origin": "https://evil.example"})
    assert r.status_code == 403
    assert client.get("/api/weeks", headers={"Origin": "http://127.0.0.1:8765"}).status_code == 200


def test_public_robot_model_needs_no_token(app):
    with TestClient(app, base_url="http://127.0.0.1:8765") as c:
        r = c.get("/api/public/urdf/so101_new_calib.urdf")
        assert r.status_code == 200 and "<robot" in r.text
        assert c.get("/api/public/urdf/../../README.md").status_code in (403, 404)


def test_path_confinement(client):
    assert client.get("/api/files/text", params={"path": "../outside.txt"}).status_code == 403
    assert client.get("/api/files/text", params={"path": ".git/config"}).status_code == 403
    assert client.get("/api/files/text", params={"path": ".venv/pyvenv.cfg"}).status_code == 403
    r = client.get("/api/files/text", params={"path": "week01/README.md"})
    assert r.status_code == 200 and "Week 1" in r.json()["text"]


def test_notes_writes_confined_to_notes_dirs(client):
    r = client.put("/api/notes/file", json={"path": "week01/code/fk.py", "text": "x"})
    assert r.status_code == 403
    r = client.put("/api/notes/file", json={"path": "README.md", "text": "x"})
    assert r.status_code == 403


# --- weeks / dashboard ------------------------------------------------------------------------------
def test_weeks_and_dashboard(client):
    w = client.get("/api/weeks").json()
    assert len(w["weeks"]) == 12 and w["weeks"][0]["title"].startswith("Spatial")
    d = client.get("/api/dashboard").json()
    assert d["next"]["week"] >= 1 and "signbridge" in d


def test_week_detail_resolves_book_pages(client):
    m = client.get("/api/weeks/1").json()["manifest"]
    craig34 = next(x for x in m["materials"] if x.get("book") == "craig" and x.get("ref") == "3.4")
    assert craig34["page"] == 81
    assert any(e["id"] == "E4b" for e in m["exercises"])


def test_exercise_toggle(client):
    assert client.put("/api/weeks/1/exercises/E1", json={"done": True}).json()["ok"]
    ex = client.get("/api/weeks/1").json()["manifest"]["exercises"]
    assert next(e for e in ex if e["id"] == "E1")["done"] is True


def test_complete_blocked_without_artifact(client):
    before = (REPO_ROOT / "PROGRESS.md").read_text(encoding="utf-8")
    r = client.post("/api/weeks/1/complete", json={"apply": False})
    assert r.status_code == 409 and "missing artifact" in r.json()["detail"]
    r = client.post("/api/weeks/1/complete", json={"apply": False, "force": True})
    assert r.status_code == 200 and "| done |" in r.json()["after"]
    assert (REPO_ROOT / "PROGRESS.md").read_text(encoding="utf-8") == before  # preview never writes


# --- library ---------------------------------------------------------------------------------------
def test_library_and_lecture(client):
    lib = client.get("/api/library").json()
    ids = {b["id"] for b in lib["books"]}
    assert {"craig", "mr", "cs223a-h2"} <= ids
    lec = client.get("/api/lectures/4").json()
    assert len(lec["paragraphs"]) > 10


def test_outline_when_pdf_present(client):
    b = next(b for b in client.get("/api/library").json()["books"] if b["id"] == "craig")
    if not b["available"]:
        pytest.skip("Craig PDF not on this machine")
    o = client.get("/api/library/craig/outline").json()
    assert o["pages"] > 400 and any("Manipulator Kinematics" in i["title"] for i in o["outline"])


# --- tests runner ------------------------------------------------------------------------------------
def test_run_week1_tests_and_classify(client, app):
    run = client.post("/api/tests/run", json={"week": 1, "target": "week01/code/test_w01_transforms.py"}).json()
    for _ in range(120):
        r = client.get(f"/api/tests/runs/{run['run_id']}").json()
        if r["finished"]:
            break
        time.sleep(0.25)
    assert r["finished"] and r["total"] > 0
    kinds = {t["kind"] for t in r["results"]}
    assert kinds <= {"todo", "pass", "fail", "error"}
    if r["passed"] == 0:  # untouched skeleton: every failure is a TODO
        assert kinds == {"todo"}
        assert any("rotx" in t["hint"] for t in r["results"])


# --- evaluation ------------------------------------------------------------------------------------
def test_eval_session_lifecycle(client, tmp_path):
    csv_rel = "week02/results/_studio_test_trials.csv"
    p = REPO_ROOT / csv_rel
    try:
        s = client.post("/api/eval/sessions", json={"week": 2, "policy": "testpol", "task": "reach", "env": "sim",
                                                     "n": 3, "csv_path": csv_rel}).json()
        sid = s["id"]
        for ok in (True, False, True):
            s = client.post(f"/api/eval/sessions/{sid}/trial", json={"success": ok}).json()
        assert s["done"] == 3 and s["k"] == 2
        r = client.post(f"/api/eval/sessions/{sid}/trial", json={"success": True})
        assert r.status_code == 409  # n was fixed in advance
        s = client.post(f"/api/eval/sessions/{sid}/undo").json()
        assert s["done"] == 2
        r = client.post("/api/eval/sessions", json={"week": 2, "policy": "testpol", "task": "reach", "env": "sim",
                                                    "n": 5, "csv_path": csv_rel})
        assert r.status_code == 400 and "top up" in r.json()["detail"]
        summ = client.get("/api/eval/summary", params={"paths": [csv_rel]}).json()
        assert summ["rows"][0]["k"] == 1 and summ["rows"][0]["n"] == 2
    finally:
        p.unlink(missing_ok=True)


def test_preflight_endpoint(client):
    r = client.post("/api/eval/preflight", json={"path": "configs"}).json()
    assert r["errors"] == 0
