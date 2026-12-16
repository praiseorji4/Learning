import pytest
from fastapi.testclient import TestClient

from studio.app import create_app

TOKEN = "test-token"


@pytest.fixture()
def app(tmp_path):
    return create_app(token=TOKEN, port=8765, db_path=tmp_path / "studio.db")


@pytest.fixture()
def client(app):
    with TestClient(app, base_url="http://127.0.0.1:8765") as c:
        c.headers.update({"X-Studio-Token": TOKEN})
        yield c
