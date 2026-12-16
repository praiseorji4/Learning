"""Confine every client-supplied path to the repo root."""
from __future__ import annotations

from pathlib import Path

from fastapi import HTTPException

from studio.config import REPO_ROOT

DENY_PARTS = {".git", ".venv", "node_modules", "__pycache__"}
DENY_FILES = {"studio.db", "settings.json"}


def resolve(rel: str, *, must_exist: bool = True, under: str | None = None) -> Path:
    """Repo-relative path -> absolute Path, or 403/404. `under` restricts to a sub-tree (e.g. "references")."""
    if not rel or "\x00" in rel:
        raise HTTPException(400, "empty path")
    p = (REPO_ROOT / rel.replace("\\", "/").lstrip("/")).resolve()
    base = (REPO_ROOT / under).resolve() if under else REPO_ROOT
    try:
        rel_parts = p.relative_to(base).parts
    except ValueError:
        raise HTTPException(403, "path outside allowed root")
    if set(rel_parts) & DENY_PARTS or p.name in DENY_FILES:
        raise HTTPException(403, "path not allowed")
    if must_exist and not p.exists():
        raise HTTPException(404, f"not found: {rel}")
    return p


def rel(p: Path) -> str:
    return p.resolve().relative_to(REPO_ROOT).as_posix()
