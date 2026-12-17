"""Library: books from references/library.yaml, PDF outline/page-label index, page-text cache, transcripts."""
from __future__ import annotations

import copy
import glob
import html
import json
import re
import threading
from pathlib import Path

import yaml

from studio.config import CACHE_DIR, REPO_ROOT

LIB_YAML = REPO_ROOT / "references" / "library.yaml"
LIB_CACHE = CACHE_DIR / "library"
_lock = threading.Lock()


_parsed: dict = {}  # path -> (mtime_ns, size, parsed yaml)


def _load_yaml() -> dict:
    """library.yaml, parsed once per change of the file. Each caller gets its own copy."""
    if not LIB_YAML.exists():
        return {"books": []}
    st = LIB_YAML.stat()
    key = (st.st_mtime_ns, st.st_size)
    hit = _parsed.get(str(LIB_YAML))
    if not hit or hit[0] != key:
        hit = (key, yaml.safe_load(LIB_YAML.read_text(encoding="utf-8")))
        _parsed[str(LIB_YAML)] = hit
    return copy.deepcopy(hit[1])


def resolve_file(pattern: str) -> Path | None:
    hits = sorted(glob.glob(str(REPO_ROOT / pattern)))
    return Path(hits[0]).resolve() if hits else None


def books() -> list[dict]:
    out = []
    for b in _load_yaml().get("books", []):
        f = resolve_file(b["file"])
        meta = _index(b["id"], f) if f else None
        out.append({
            **{k: v for k, v in b.items() if k not in ("file",)},
            "available": f is not None,
            "path": f.relative_to(REPO_ROOT).as_posix() if f else None,
            "pages": meta["pages"] if meta else None,
            "chapters": {k: v for k, v in (b.get("chapters") or {}).items()},
            "sections": b.get("sections") or {},
        })
    return out


def book(book_id: str) -> dict | None:
    return next((b for b in books() if b["id"] == book_id), None)


def resolve_ref(book_id: str, ref: str | None, page: int | None = None) -> int | None:
    """Section ('3.4'), chapter ('3', 'C') or explicit page -> 1-based PDF page."""
    if page:
        return int(page)
    b = next((x for x in _load_yaml().get("books", []) if x["id"] == book_id), None)
    if not b or not ref:
        return 1 if b else None
    ref = str(ref)
    if ref in (b.get("sections") or {}):
        return int(b["sections"][ref])
    if ref in (b.get("chapters") or {}):
        return int(b["chapters"][ref]["page"])
    head = ref.split(".")[0]
    if head in (b.get("chapters") or {}):
        return int(b["chapters"][head]["page"])
    return 1


def _index(book_id: str, f: Path) -> dict:
    """pages, page labels and outline, cached by file size+mtime."""
    st = f.stat()
    key = f"{st.st_size}-{int(st.st_mtime)}"
    cp = LIB_CACHE / f"{book_id}.json"
    if cp.exists():
        try:
            d = json.loads(cp.read_text(encoding="utf-8"))
            if d.get("key") == key:
                return d
        except ValueError:
            pass
    with _lock:
        from pypdf import PdfReader

        r = PdfReader(str(f))
        n = len(r.pages)
        try:
            labels = list(r.page_labels)
        except Exception:
            labels = [str(i + 1) for i in range(n)]

        def walk(items, depth=0):
            res = []
            for it in items:
                if isinstance(it, list):
                    if res:
                        res[-1]["children"] = walk(it, depth + 1)
                    continue
                try:
                    p = r.get_destination_page_number(it) + 1
                except Exception:
                    p = None
                res.append({"title": str(it.title), "page": p, "children": []})
            return res

        try:
            outline = walk(r.outline)
        except Exception:
            outline = []
        d = {"key": key, "pages": n, "labels": labels, "outline": outline}
        LIB_CACHE.mkdir(parents=True, exist_ok=True)
        cp.write_text(json.dumps(d), encoding="utf-8")
        return d


def outline(book_id: str) -> dict:
    b = next((x for x in _load_yaml().get("books", []) if x["id"] == book_id), None)
    if not b:
        raise KeyError(book_id)
    f = resolve_file(b["file"])
    if not f:
        raise FileNotFoundError(b["file"])
    d = _index(book_id, f)
    return {"pages": d["pages"], "labels": d["labels"], "outline": d["outline"]}


def page_text(book_id: str, page: int) -> str:
    """Plain text of a 1-based PDF page, cached under .studio/cache/library/<book>/pNNNN.txt."""
    b = next((x for x in _load_yaml().get("books", []) if x["id"] == book_id), None)
    if not b:
        raise KeyError(book_id)
    cp = page_text_path(book_id, page)
    if cp.exists():
        return cp.read_text(encoding="utf-8")
    f = resolve_file(b["file"])
    if not f:
        raise FileNotFoundError(b["file"])
    from pypdf import PdfReader

    with _lock:
        r = PdfReader(str(f))
        if not 1 <= page <= len(r.pages):
            raise IndexError(page)
        text = r.pages[page - 1].extract_text() or ""
    cp.parent.mkdir(parents=True, exist_ok=True)
    cp.write_text(text, encoding="utf-8")
    return text


def page_text_path(book_id: str, page: int) -> Path:
    return LIB_CACHE / book_id / f"p{page:04d}.txt"


def build_index() -> list[dict]:
    """Index every available book (outline + labels). Returns per-book status."""
    out = []
    for b in _load_yaml().get("books", []):
        f = resolve_file(b["file"])
        if not f:
            out.append({"id": b["id"], "ok": False, "error": "file not found"})
            continue
        try:
            d = _index(b["id"], f)
            out.append({"id": b["id"], "ok": True, "pages": d["pages"], "outline_items": len(d["outline"])})
        except Exception as e:  # noqa: BLE001
            out.append({"id": b["id"], "ok": False, "error": str(e)})
    return out


# --- lectures --------------------------------------------------------------------------------------
def lectures_meta() -> dict:
    return _load_yaml().get("lectures", {})


def lecture_transcript(n: int) -> dict:
    meta = lectures_meta()
    p = REPO_ROOT / meta["transcript_dir"] / meta["transcript_pattern"].format(n=n)
    if not p.exists():
        raise FileNotFoundError(p.name)
    data = p.read_bytes()
    try:
        raw = data.decode("utf-8")
    except UnicodeDecodeError:
        raw = data.decode("cp1252", errors="replace")
    body = re.search(r"(?is)<body[^>]*>(.*)</body>", raw)
    body = body.group(1) if body else raw
    body = re.sub(r"(?is)<(script|style|head)[^>]*>.*?</\1>", "", body)
    body = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>", "\n", body)
    text = html.unescape(re.sub(r"<[^>]+>", "", body))
    lines = [re.sub(r"[ \t\xa0]+", " ", l).strip() for l in text.splitlines()]
    paras, cur = [], []
    for l in lines:
        if l:
            cur.append(l)
        elif cur:
            paras.append(" ".join(cur))
            cur = []
    if cur:
        paras.append(" ".join(cur))
    # drop the site chrome before the transcript proper
    start = next((i for i, p in enumerate(paras) if re.search(r"(?i)instructor \(oussama khatib\)|^\s*instructor", p)), 0)
    vid = lecture_video(n)
    return {"n": n, "title": f"Lecture {n}", "paragraphs": paras[start:] or paras, "video_page": meta.get("video_page"),
            "video": vid}


def lecture_video(n: int) -> dict | None:
    """Stanford's official YouTube upload for CS223A lecture n: {"id", "duration_s", "url"}."""
    v = (lectures_meta().get("videos") or {}).get(n)
    if not v:
        return None
    return {"id": str(v[0]), "duration_s": int(v[1]), "url": f"https://www.youtube.com/watch?v={v[0]}"}
