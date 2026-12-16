"""The Command Center database (hub.kaelithrg.com's Supabase project), from the laptop.

One generic table, public.docs: (owner, path, data). Paths look like "items/studio-u01" or "lessonlog/cs223a-2".
Studio uses it to share study progress with the hub, and `studio sync` pushes the programme's content.

The secret key lives only in ~/Command_Center/.env (mode 600). It is used here, server-side, and never sent
to the browser. Every query names the owner, so the key can only touch the hub owner's rows.
"""
from __future__ import annotations

import json
import os
import re
import stat
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable
from urllib.parse import urlencode

PATH_RE = re.compile(r"^[a-z_]+/[^/]{1,200}$")  # the docs table's own check
PAGE = 1000
CHUNK = 500

Request = Callable[[str, str, dict, "bytes | None"], "tuple[int, str]"]


class HubError(RuntimeError):
    pass


def env_path() -> Path:
    return Path(os.environ.get("STUDIO_HUB_ENV") or Path.home() / "Command_Center" / ".env")


def load_env(path: Path | None = None) -> tuple[str, str, str]:
    """(url, secret key, owner id) from the Command Center .env. Refuses a file other users can read."""
    p = Path(path or env_path())
    if not p.exists():
        raise HubError(f"{p} not found: the hub connection needs the Command Center .env")
    if p.stat().st_mode & (stat.S_IRWXG | stat.S_IRWXO):
        raise HubError(f"{p} can be read by other users. Run: chmod 600 {p}")
    env = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    return (env.get("HUB_SUPABASE_URL", "").rstrip("/"), env.get("HUB_SUPABASE_SECRET_KEY", ""),
            env.get("HUB_OWNER_ID", ""))


def _urllib_request(method: str, url: str, headers: dict, body: bytes | None) -> tuple[int, str]:
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


class Hub:
    def __init__(self, url: str, key: str, owner: str, request: Request | None = None):
        if not (url and key and owner):
            raise HubError("set HUB_SUPABASE_URL, HUB_SUPABASE_SECRET_KEY and HUB_OWNER_ID in the Command Center .env")
        self.url, self._key, self.owner = url, key, owner
        self._request = request or _urllib_request

    @classmethod
    def from_env(cls, path: Path | None = None, request: Request | None = None) -> "Hub":
        return cls(*load_env(path), request=request)

    def _hide(self, s: str) -> str:
        return s.replace(self._key, "[secret key]")

    def _call(self, method: str, query: dict, body=None, extra: dict | None = None):
        headers = {"apikey": self._key, "Authorization": f"Bearer {self._key}", "Content-Type": "application/json",
                   **(extra or {})}
        url = f"{self.url}/rest/v1/docs?{urlencode(query)}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        try:
            status, text = self._request(method, url, headers, data)
        except OSError as e:
            raise HubError(self._hide(f"could not reach the hub: {e}")) from None
        if status >= 400:
            try:
                msg = json.loads(text).get("message", text)
            except (ValueError, AttributeError):
                msg = text
            raise HubError(self._hide(f"HTTP {status} on {method} docs: {msg}"))
        return json.loads(text) if text else None

    def _mine(self, **q) -> dict:
        return {"owner": f"eq.{self.owner}", **q}

    def get(self, path: str) -> dict | None:
        rows = self._call("GET", self._mine(select="path,data", path=f"eq.{path}"))
        return rows[0]["data"] if rows else None

    def list(self, coll: str) -> dict[str, dict]:
        out: dict[str, dict] = {}
        start = 0
        while True:
            page = self._call("GET", self._mine(select="path,data", coll=f"eq.{coll}", order="path"),
                              extra={"Range": f"{start}-{start + PAGE - 1}", "Range-Unit": "items"})
            out.update({r["path"]: r["data"] for r in page})
            if len(page) < PAGE:
                return out
            start += PAGE

    def put_many(self, docs: dict[str, dict]) -> None:
        bad = [p for p in docs if not PATH_RE.match(p)]
        if bad:
            raise ValueError(f"bad path: {bad[0]}")
        items = list(docs.items())
        for i in range(0, len(items), CHUNK):
            self._call("POST", {"on_conflict": "owner,path"},
                       [{"owner": self.owner, "path": p, "data": d} for p, d in items[i:i + CHUNK]],
                       extra={"Prefer": "resolution=merge-duplicates,return=minimal"})

    def put(self, path: str, data: dict) -> None:
        self.put_many({path: data})

    def delete(self, path: str) -> None:
        self._call("DELETE", self._mine(path=f"eq.{path}"))
