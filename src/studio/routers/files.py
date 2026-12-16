"""Repo files (read-only), results gallery, and notes (read/write inside weekNN/notes and signbridge/**/notes)."""
from __future__ import annotations

import csv
import io
import os
import re
import time
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

from studio.config import REPO_ROOT, RUN_SUFFIX, week_dir
from studio.paths import rel, resolve

router = APIRouter(prefix="/api")

TEXT_EXT = {".md", ".txt", ".py", ".yaml", ".yml", ".json", ".toml", ".csv", ".urdf", ".xml", ".sh", ".cfg"}
IMG_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}
VIDEO_EXT = {".mp4", ".webm", ".mov"}
TEMPLATES = {
    "blank": "# {title}\n\n",
    "mistakes": "# Mistakes log — Week {week}\n\n| date | what went wrong | why | fix |\n|---|---|---|---|\n|  |  |  |  |\n",
    "derivation": "# {title}\n\n## Goal\n\n## Given\n\n## Derivation\n\n$$\n\n$$\n\n## Check (numbers)\n\n## What I'd tell myself next time\n",
    "paper": "# {title}\n\n- **Link:** \n- **One-sentence claim:** \n\n## Method in 5 bullets\n\n## What's new vs prior work\n\n## Numbers that matter\n\n## What I'd test on the SO-101\n",
}


def _notes_root(p: Path) -> bool:
    r = p.resolve().relative_to(REPO_ROOT).parts
    return (len(r) >= 2 and re.fullmatch(r"week\d\d", r[0]) and r[1] == "notes") or \
           (len(r) >= 3 and r[0] == "signbridge" and "notes" in r)


@router.get("/files/raw")
def raw(path: str, request: Request):
    p = resolve(path)
    if p.is_dir():
        raise HTTPException(400, "is a directory")
    # no-cache: the browser checks back each time, so a re-rendered video or re-saved plot shows its new
    # version; an unchanged file costs only a 304 (FileResponse doesn't answer If-None-Match itself).
    # Range requests work, so videos can seek.
    headers = {"Cache-Control": "no-cache"}
    resp = FileResponse(p, headers=headers, stat_result=os.stat(p))
    etag = resp.headers.get("etag")
    if etag and request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers={**headers, "ETag": etag})
    return resp


@router.get("/files/text")
def text(path: str):
    p = resolve(path)
    if p.suffix.lower() not in TEXT_EXT:
        raise HTTPException(415, "not a text file")
    if p.stat().st_size > 2_000_000:
        raise HTTPException(413, "file too large")
    return {"path": rel(p), "text": p.read_text(encoding="utf-8", errors="replace"), "mtime": p.stat().st_mtime}


@router.get("/files/csv")
def csv_table(path: str, limit: int = 2000):
    p = resolve(path)
    if p.suffix.lower() != ".csv":
        raise HTTPException(415, "not a csv")
    with p.open(newline="", encoding="utf-8", errors="replace") as f:
        rows = list(csv.reader(f))
    return {"path": rel(p), "header": rows[0] if rows else [], "rows": rows[1:limit + 1], "total": max(0, len(rows) - 1)}


@router.get("/files/list")
def list_dir(path: str):
    p = resolve(path)
    if not p.is_dir():
        raise HTTPException(400, "not a directory")
    out = []
    for c in sorted(p.iterdir(), key=lambda x: (x.is_file(), x.name.lower())):
        if c.name.startswith(".") or c.name in ("__pycache__",):
            continue
        st = c.stat()
        out.append({"name": c.name, "path": rel(c), "dir": c.is_dir(), "size": st.st_size, "mtime": st.st_mtime,
                    "ext": c.suffix.lower()})
    return {"path": rel(p), "entries": out}


@router.get("/weeks/{n}/results")
def week_results(n: int):
    d = week_dir(n) / "results"
    if not d.exists():
        return {"files": []}
    files = []
    for f in sorted(d.rglob("*")):
        if f.is_file() and f.name != ".gitkeep":
            kind = "image" if f.suffix.lower() in IMG_EXT else "video" if f.suffix.lower() in VIDEO_EXT else \
                   "csv" if f.suffix.lower() == ".csv" else \
                   "markdown" if f.suffix.lower() == ".md" else "text" if f.suffix.lower() in TEXT_EXT else "other"
            files.append({"path": rel(f), "name": f.relative_to(d).as_posix(), "kind": kind,
                          "size": f.stat().st_size, "mtime": f.stat().st_mtime})
    return {"files": files}


# --- notes ---------------------------------------------------------------------------------------------
@router.get("/notes")
def list_notes(week: int):
    d = week_dir(week) / "notes"
    d.mkdir(parents=True, exist_ok=True)
    notes = [{"path": rel(f), "name": f.name, "mtime": f.stat().st_mtime, "size": f.stat().st_size}
             for f in sorted(d.glob("*.md"))]
    images = [{"path": rel(f), "name": f.name} for f in sorted(d.rglob("*")) if f.suffix.lower() in IMG_EXT]
    return {"notes": notes, "images": images, "templates": sorted(TEMPLATES)}


@router.get("/notes/file")
def get_note(path: str):
    p = resolve(path)
    if not _notes_root(p) or p.suffix != ".md":
        raise HTTPException(403, "notes are .md files under weekNN/notes/")
    return {"path": rel(p), "text": p.read_text(encoding="utf-8"), "mtime": p.stat().st_mtime}


class NoteSave(BaseModel):
    path: str
    text: str
    base_mtime: float | None = None
    force: bool = False


@router.put("/notes/file")
def save_note(body: NoteSave):
    p = resolve(body.path, must_exist=False)
    if not _notes_root(p) or p.suffix != ".md":
        raise HTTPException(403, "notes are .md files under weekNN/notes/")
    if p.exists() and body.base_mtime and not body.force and p.stat().st_mtime > body.base_mtime + 1e-3:
        raise HTTPException(409, {"message": "changed on disk since you opened it",
                                  "disk_text": p.read_text(encoding="utf-8"), "disk_mtime": p.stat().st_mtime})
    p.parent.mkdir(parents=True, exist_ok=True)
    backup_note(p, body.text)
    p.write_text(body.text, encoding="utf-8", newline="\n")
    return {"path": rel(p), "mtime": p.stat().st_mtime}


BACKUP_DIR = REPO_ROOT / ".studio" / f"backups{RUN_SUFFIX}" / "notes"
BACKUPS_KEPT = 30


def backup_note(p: Path, new_text: str) -> None:
    """Keep the previous version of a note before overwriting it (last 30 per note, in .studio/backups/)."""
    if not p.exists():
        return
    old = p.read_text(encoding="utf-8")
    if old == new_text or not old.strip():
        return
    d = BACKUP_DIR / rel(p).replace("/", "__")
    d.mkdir(parents=True, exist_ok=True)
    last = sorted(d.glob("*.md"))
    if last and last[-1].read_text(encoding="utf-8") == old:
        return
    stamp = f"{time.strftime('%Y%m%d-%H%M%S')}-{time.time_ns() // 1000 % 1_000_000:06d}"  # µs: saves can be <1 s apart
    (d / f"{stamp}.md").write_text(old, encoding="utf-8", newline="\n")
    for stale in sorted(d.glob("*.md"))[:-BACKUPS_KEPT]:
        stale.unlink(missing_ok=True)


@router.get("/notes/backups")
def note_backups(path: str):
    p = resolve(path, must_exist=False)
    d = BACKUP_DIR / rel(p).replace("/", "__")
    files = sorted(d.glob("*.md"), reverse=True) if d.exists() else []
    return {"backups": [{"name": f.stem, "size": f.stat().st_size, "text": f.read_text(encoding="utf-8")} for f in files]}


class NoteNew(BaseModel):
    week: int
    name: str
    template: str = "blank"


@router.post("/notes/new")
def new_note(body: NoteNew):
    name = re.sub(r"[^\w\-. ]", "", body.name).strip().replace(" ", "_") or "note"
    if not name.endswith(".md"):
        name += ".md"
    p = week_dir(body.week) / "notes" / name
    if p.exists():
        raise HTTPException(409, f"{name} already exists")
    tpl = TEMPLATES.get(body.template, TEMPLATES["blank"])
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(tpl.format(title=name[:-3].replace("_", " "), week=body.week), encoding="utf-8", newline="\n")
    return {"path": rel(p), "mtime": p.stat().st_mtime}


class NoteAppend(BaseModel):
    path: str
    text: str


@router.post("/notes/append")
def append_note(body: NoteAppend):
    """Append a block (quote with citation, saved tutor answer) to a note, creating it if needed."""
    p = resolve(body.path, must_exist=False)
    if not _notes_root(p) or p.suffix != ".md":
        raise HTTPException(403, "notes are .md files under weekNN/notes/")
    p.parent.mkdir(parents=True, exist_ok=True)
    existing = p.read_text(encoding="utf-8") if p.exists() else f"# {p.stem.replace('_', ' ').replace('-', ' ')}\n"
    sep = "" if existing.endswith("\n\n") else ("\n" if existing.endswith("\n") else "\n\n")
    p.write_text(existing + sep + body.text.rstrip() + "\n", encoding="utf-8", newline="\n")
    return {"path": rel(p), "mtime": p.stat().st_mtime}


class LogBody(BaseModel):
    week: int


@router.post("/notes/log")
def daily_log(body: LogBody):
    """Ensure weekNN/notes/log.md exists and has a heading for today; returns its path."""
    from datetime import date

    p = week_dir(body.week) / "notes" / "log.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    text = p.read_text(encoding="utf-8") if p.exists() else (
        f"# Week {body.week} — daily log\n\nThree lines a day: what I did · what confused me · what's next.\n")
    heading = f"## {date.today().isoformat()}"
    if heading not in text:
        text = text.rstrip("\n") + f"\n\n{heading}\n\n- Did: \n- Confused by: \n- Next: \n"
        p.write_text(text, encoding="utf-8", newline="\n")
    return {"path": rel(p), "mtime": p.stat().st_mtime}


@router.post("/notes/image")
async def upload_image(week: int = Form(...), file: UploadFile = File(...)):
    """Save a photo into weekNN/notes/img/, downscaled to <= 2000 px on the long side."""
    data = await file.read()
    if len(data) > 25_000_000:
        raise HTTPException(413, "image larger than 25 MB")
    d = week_dir(week) / "notes" / "img"
    d.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    try:
        from PIL import Image

        img = Image.open(io.BytesIO(data))
        img = img.convert("RGB")
        img.thumbnail((2000, 2000))
        out = d / f"{stamp}.jpg"
        img.save(out, "JPEG", quality=88)
    except Exception:  # noqa: BLE001  (Pillow missing or unknown format: keep the original bytes)
        ext = Path(file.filename or "").suffix.lower()
        if ext not in IMG_EXT:
            raise HTTPException(415, "unsupported image type")
        out = d / f"{stamp}{ext}"
        out.write_bytes(data)
    return {"path": rel(out), "markdown_path": f"img/{out.name}"}
