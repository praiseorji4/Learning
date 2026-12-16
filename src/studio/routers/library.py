"""Library: books, PDF streaming, outlines, page text, bookmarks/highlights, reading position, transcripts."""
from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel

from studio.db import now_iso
from studio.services import library

router = APIRouter(prefix="/api")


def _db(request: Request):
    return request.app.state.svc.db


@router.get("/library")
def books(request: Request):
    db = _db(request)
    pos = {r["book"]: r for r in db.all("SELECT book, page, zoom, updated FROM reading_pos")}
    out = library.books()
    for b in out:
        b["last"] = pos.get(b["id"])
    return {"books": out, "lectures": library.lectures_meta()}


@router.post("/library/index")
def index():
    return {"results": library.build_index()}


@router.get("/library/{book_id}/file")
def pdf(book_id: str):
    b = library.book(book_id)
    if not b or not b["available"]:
        raise HTTPException(404, "book file not found")
    f = library.resolve_file(next(x for x in library._load_yaml()["books"] if x["id"] == book_id)["file"])
    return FileResponse(f, media_type="application/pdf", headers={"Cache-Control": "private, max-age=3600"})


@router.get("/library/{book_id}/outline")
def outline(book_id: str):
    try:
        return library.outline(book_id)
    except (KeyError, FileNotFoundError) as e:
        raise HTTPException(404, str(e))


@router.get("/library/{book_id}/page/{page}/text")
def page_text(book_id: str, page: int):
    try:
        return {"book": book_id, "page": page, "text": library.page_text(book_id, page)}
    except (KeyError, FileNotFoundError, IndexError) as e:
        raise HTTPException(404, str(e))


class Pos(BaseModel):
    page: int
    zoom: float | None = None


@router.put("/library/{book_id}/position")
def set_pos(book_id: str, body: Pos, request: Request):
    _db(request).run("INSERT INTO reading_pos(book, page, zoom, updated) VALUES(?,?,?,?) "
                     "ON CONFLICT(book) DO UPDATE SET page=excluded.page, zoom=excluded.zoom, updated=excluded.updated",
                     (book_id, body.page, body.zoom, now_iso()))
    return {"ok": True}


@router.get("/library/{book_id}/marks")
def marks(book_id: str, request: Request):
    db = _db(request)
    hl = db.all("SELECT * FROM highlights WHERE book=? ORDER BY page, id", (book_id,))
    for h in hl:
        h["rects"] = json.loads(h["rects"] or "[]")
    return {"bookmarks": db.all("SELECT * FROM bookmarks WHERE book=? ORDER BY page", (book_id,)), "highlights": hl}


class Bookmark(BaseModel):
    page: int
    label: str = ""


@router.post("/library/{book_id}/bookmarks")
def add_bookmark(book_id: str, body: Bookmark, request: Request):
    i = _db(request).run("INSERT INTO bookmarks(book, page, label, created) VALUES(?,?,?,?)",
                         (book_id, body.page, body.label[:200], now_iso()))
    return {"id": i}


@router.delete("/library/bookmarks/{bid}")
def del_bookmark(bid: int, request: Request):
    _db(request).run("DELETE FROM bookmarks WHERE id=?", (bid,))
    return {"ok": True}


class Highlight(BaseModel):
    page: int
    rects: list[list[float]]  # [x, y, w, h] as fractions of page width/height
    text: str = ""
    color: str = "yellow"


@router.post("/library/{book_id}/highlights")
def add_highlight(book_id: str, body: Highlight, request: Request):
    i = _db(request).run("INSERT INTO highlights(book, page, rects, text, color, created) VALUES(?,?,?,?,?,?)",
                         (book_id, body.page, json.dumps(body.rects), body.text[:4000], body.color, now_iso()))
    return {"id": i}


@router.delete("/library/highlights/{hid}")
def del_highlight(hid: int, request: Request):
    _db(request).run("DELETE FROM highlights WHERE id=?", (hid,))
    return {"ok": True}


@router.get("/lectures/{n}")
def lecture(n: int):
    try:
        return library.lecture_transcript(n)
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))
