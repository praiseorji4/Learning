"""studio.services.hub: the Command Center database client (Supabase REST, secret key from ~/Command_Center/.env)."""
import json
import os
from urllib.parse import parse_qs, urlparse

import pytest

from studio.services import hub

KEY = "sb_secret_TESTKEYTESTKEYTESTKEYTESTKEY"
OWNER = "11111111-2222-3333-4444-555555555555"


class FakeRest:
    """Enough of PostgREST's /rest/v1/docs for the client: owner-scoped rows, upsert, delete, paging."""

    def __init__(self):
        self.rows = {}  # (owner, path) -> data
        self.calls = []

    def __call__(self, method, url, headers, body):
        self.calls.append((method, url, headers, body))
        u = urlparse(url)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        assert headers["apikey"] == KEY and headers["Authorization"] == f"Bearer {KEY}"
        assert u.path == "/rest/v1/docs"
        if method == "GET":
            owner = q["owner"].removeprefix("eq.")
            rows = sorted((p, d) for (o, p), d in self.rows.items() if o == owner)
            if "path" in q:
                rows = [r for r in rows if r[0] == q["path"].removeprefix("eq.")]
            if "coll" in q:
                rows = [r for r in rows if r[0].split("/")[0] == q["coll"].removeprefix("eq.")]
            lo, hi = (int(x) for x in headers.get("Range", "0-999").split("-"))
            return 200, json.dumps([{"path": p, "data": d} for p, d in rows[lo:hi + 1]])
        if method == "POST":
            assert q["on_conflict"] == "owner,path"
            for r in json.loads(body):
                self.rows[(r["owner"], r["path"])] = r["data"]
            return 201, ""
        if method == "DELETE":
            self.rows.pop((q["owner"].removeprefix("eq."), q["path"].removeprefix("eq.")), None)
            return 204, ""
        return 405, "no"


@pytest.fixture()
def rest():
    return FakeRest()


@pytest.fixture()
def h(rest):
    return hub.Hub("https://x.supabase.co", KEY, OWNER, request=rest)


def test_put_get_list_delete_round_trip(h, rest):
    h.put_many({"lessons/cs223a-2": {"n": 2}, "lessons/cs223a-3": {"n": 3}, "items/u": {"id": "u"}})
    assert h.get("lessons/cs223a-2") == {"n": 2}
    assert h.get("lessons/missing") is None
    assert h.list("lessons") == {"lessons/cs223a-2": {"n": 2}, "lessons/cs223a-3": {"n": 3}}
    h.delete("lessons/cs223a-3")
    assert list(h.list("lessons")) == ["lessons/cs223a-2"]
    assert all(o == OWNER for (o, _) in rest.rows)


def test_every_read_is_scoped_to_the_owner(h, rest):
    rest.rows[("someone-else", "lessons/x")] = {"n": 9}
    assert h.list("lessons") == {}
    gets = [c for c in rest.calls if c[0] == "GET"]
    assert gets and all(f"owner=eq.{OWNER}" in c[1] for c in gets)


def test_list_pages_past_1000_rows(h, rest):
    for i in range(1500):
        rest.rows[(OWNER, f"lessons/t-{i:04d}")] = {"i": i}
    assert len(h.list("lessons")) == 1500


def test_bad_paths_are_refused(h):
    with pytest.raises(ValueError):
        h.put_many({"Lessons/Bad": {}})


def test_errors_never_show_the_key():
    def failing(method, url, headers, body):
        return 401, json.dumps({"message": f"bad key {KEY}"})
    with pytest.raises(hub.HubError) as e:
        hub.Hub("https://x.supabase.co", KEY, OWNER, request=failing).get("items/a")
    assert KEY not in str(e.value) and "401" in str(e.value)


def test_load_env_reads_the_command_center_file(tmp_path):
    f = tmp_path / ".env"
    f.write_text(f"# hub\nHUB_SUPABASE_URL=https://x.supabase.co/\nHUB_SUPABASE_SECRET_KEY={KEY}\nHUB_OWNER_ID={OWNER}\n")
    os.chmod(f, 0o600)
    assert hub.load_env(f) == ("https://x.supabase.co", KEY, OWNER)


def test_load_env_refuses_a_file_others_can_read(tmp_path):
    f = tmp_path / ".env"
    f.write_text("HUB_SUPABASE_URL=u\n")
    os.chmod(f, 0o644)
    with pytest.raises(hub.HubError, match="chmod 600"):
        hub.load_env(f)


def test_env_path_defaults_to_command_center_and_can_be_overridden(monkeypatch, tmp_path):
    monkeypatch.delenv("STUDIO_HUB_ENV", raising=False)
    assert str(hub.env_path()).endswith("Command_Center/.env")
    monkeypatch.setenv("STUDIO_HUB_ENV", str(tmp_path / "x.env"))
    assert hub.env_path() == tmp_path / "x.env"
