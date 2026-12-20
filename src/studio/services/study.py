"""Study flow: what the learner has covered (study_log) and each lesson's unit, in order:

    pre-quiz -> section videos -> Craig (main text) -> lecture segments -> the studio lesson

A lesson in lessons.yaml may carry:
    prequiz:  ["question", ...]                       2-3 questions to try before studying (not graded)
    videos:   [video id, ...]                         from videos/<book>/videos.yaml
    readings: {book, ref, label, optional?}           a book section
              {lecture, from_min?, to_min?, label}    a lecture, or just the minutes that matter
              {url, id?, label, optional?}            a web page (https only): the MuJoCo docs, an arXiv paper

The transcripts have no timestamps, so lecture minutes are estimates (shown with "≈"): they were picked by
locating the topic in the transcript and scaling its word position to the video's length.

The study log is keyed by (kind, ref): kind is a book id ("craig", "mr"), "lecture" (ref "3" or
"3:44-59"), "video" (ref = video id), "link" (ref = the reading's id, or a short hash of its url) or
"prequiz" (ref "<track>:<n>").
"""
from __future__ import annotations

import hashlib
import json
import re

from studio.db import DB, now_iso
from studio.services import library, videos
from studio.services.tracks import Track

STATUSES = ("done", "todo")
PAGE_TEXT_CAP = 6000  # Craig text included in the lesson context, like a book selection in context.py


# --- the log ---------------------------------------------------------------------------------------------

def mark(db: DB, kind: str, ref: str, status: str = "done", takeaway: str | None = None,
         confusion: str | None = None, quiz: list | None = None) -> dict:
    """Record (or update) one item. Fields left as None keep what was there."""
    if status not in STATUSES:
        raise ValueError(f"status must be one of {STATUSES}")
    cur = db.one("SELECT * FROM study_log WHERE kind=? AND ref=?", (kind, ref)) or {}
    row = {
        "kind": kind, "ref": ref, "status": status,
        "takeaway": cur.get("takeaway") if takeaway is None else takeaway.strip()[:2000],
        "confusion": cur.get("confusion") if confusion is None else confusion.strip()[:2000],
        "quiz": cur.get("quiz") if quiz is None else json.dumps([str(a)[:2000] for a in quiz]),
        "updated": now_iso(),
    }
    db.run("INSERT INTO study_log(kind, ref, status, takeaway, confusion, quiz, updated) VALUES(?,?,?,?,?,?,?) "
           "ON CONFLICT(kind, ref) DO UPDATE SET status=excluded.status, takeaway=excluded.takeaway, "
           "confusion=excluded.confusion, quiz=excluded.quiz, updated=excluded.updated",
           tuple(row.values()))
    return entry(db, kind, ref)


def entry(db: DB, kind: str, ref: str) -> dict:
    r = db.one("SELECT * FROM study_log WHERE kind=? AND ref=?", (kind, ref))
    if not r:
        return {"kind": kind, "ref": ref, "status": "todo", "takeaway": "", "confusion": "", "quiz": None,
                "updated": None}
    return {**r, "takeaway": r["takeaway"] or "", "confusion": r["confusion"] or "",
            "quiz": json.loads(r["quiz"]) if r["quiz"] else None}


def entries(db: DB, kind: str | None = None) -> list[dict]:
    rows = db.all("SELECT * FROM study_log" + (" WHERE kind=?" if kind else "") + " ORDER BY updated",
                  (kind,) if kind else ())
    return [entry(db, r["kind"], r["ref"]) for r in rows]


# --- lecture segments --------------------------------------------------------------------------------------

def link_ref(r: dict) -> str:
    """The study-log ref of a web reading: its id, or a short hash of its url (refs are at most 40 characters)."""
    return str(r.get("id") or "")[:40] or hashlib.sha1(r["url"].encode()).hexdigest()[:12]


def lecture_ref(r: dict) -> str:
    """The study-log ref of a lecture reading: "3" for the whole lecture, "3:44-59" for some minutes."""
    if r.get("from_min") is None:
        return str(r["lecture"])
    return f"{r['lecture']}:{r['from_min']:g}-{r.get('to_min', '')}".rstrip("-")


def segment(r: dict) -> dict:
    """A lecture reading with its video and start/end seconds (estimates when minutes are given)."""
    n = int(r["lecture"])
    vid = library.lecture_video(n)
    dur = vid["duration_s"] if vid else None
    start = int(float(r["from_min"]) * 60) if r.get("from_min") is not None else 0
    end = int(float(r["to_min"]) * 60) if r.get("to_min") is not None else dur
    if dur is not None:
        start, end = min(start, dur), min(end or dur, dur)
    return {"lecture": n, "start_s": start, "end_s": end, "approx": r.get("from_min") is not None,
            "video": vid}


def _clock(s: int) -> str:
    return f"{s // 60}:{s % 60:02d}"


# --- a lesson's unit ----------------------------------------------------------------------------------------

def unit(db: DB, track: Track, les: dict) -> dict:
    """The steps before (and including) the lesson, in study order, each with whether it's done."""
    steps: list[dict] = []
    if les.get("prequiz"):
        ref = f"{track.id}:{les['n']}"
        e = entry(db, "prequiz", ref)
        steps.append({"kind": "prequiz", "ref": ref, "label": "Pre-quiz: try these before you study",
                      "questions": list(les["prequiz"]), "answers": e["quiz"] or [],
                      "status": "done" if e["quiz"] else "todo", "updated": e["updated"]})
    all_videos = {v["id"]: v for v in videos.load()}
    for vid in les.get("videos") or []:
        v = all_videos.get(vid)
        if not v:
            continue
        e = entry(db, "video", vid)
        steps.append({"kind": "video", "ref": vid, "label": f"Video: {v['title']}", "video": v,
                      "status": e["status"], "takeaway": e["takeaway"], "confusion": e["confusion"]})
    readings = les.get("readings") or []
    # main text first (Craig), then the lecture minutes, then anything optional
    order = sorted(range(len(readings)), key=lambda i: (bool(readings[i].get("optional")),
                                                         "lecture" in readings[i], i))
    for i in order:
        r = readings[i]
        if "book" in r:
            ref = str(r.get("ref") or "")
            e = entry(db, r["book"], ref)
            steps.append({"kind": "book", "book": r["book"], "ref": ref, "label": r["label"],
                          "page": library.resolve_ref(r["book"], r.get("ref")),
                          "optional": bool(r.get("optional")), "status": e["status"],
                          "takeaway": e["takeaway"], "confusion": e["confusion"]})
        elif "lecture" in r:
            ref = lecture_ref(r)
            e = entry(db, "lecture", ref)
            steps.append({"kind": "lecture", "ref": ref, "label": r["label"], **segment(r),
                          "optional": bool(r.get("optional")), "status": e["status"],
                          "takeaway": e["takeaway"], "confusion": e["confusion"]})
        elif re.match(r"^https://[^\s\"'<>]+$", str(r.get("url") or "")):
            ref = link_ref(r)
            e = entry(db, "link", ref)
            steps.append({"kind": "link", "ref": ref, "url": r["url"], "label": r.get("label") or r["url"],
                          "optional": bool(r.get("optional")), "status": e["status"],
                          "takeaway": e["takeaway"], "confusion": e["confusion"]})
    st = db.one("SELECT status FROM lesson_progress WHERE track=? AND n=?", (track.id, les["n"])) or {}
    steps.append({"kind": "lesson", "ref": f"{track.id}:{les['n']}", "label": f"Lesson {les['n']} with the tutor",
                  "status": "done" if st.get("status") == "done" else "todo"})
    before = [s for s in steps if s["kind"] != "lesson" and not s.get("optional")]
    return {"steps": steps, "done": sum(s["status"] == "done" for s in before), "total": len(before)}


def _step_line(s: dict) -> str:
    if s["kind"] == "video":
        what = f"Video \"{s['video']['title']}\" (`{s['video']['file']}`)"
    elif s["kind"] == "book":
        what = f"{s['label']} (PDF p. {s['page']})" + (" [optional]" if s.get("optional") else "")
    elif s["kind"] == "lecture":
        mins = f" ≈{_clock(s['start_s'])}–{_clock(s['end_s'] or 0)}" if s["approx"] else " (whole lecture)"
        what = f"{s['label']}:{mins}" + (" [optional]" if s.get("optional") else "")
    elif s["kind"] == "link":
        what = f"{s['label']} ({s['url']})" + (" [optional]" if s.get("optional") else "")
    else:
        return ""
    line = f"- {what}: **{'covered' if s['status'] == 'done' else 'not covered yet'}**"
    if s.get("takeaway"):
        line += f"\n  - their takeaway: \"{s['takeaway']}\""
    if s.get("confusion"):
        line += f"\n  - **confused by:** \"{s['confusion']}\""
    return line


def context_md(db: DB, track: Track, les: dict) -> str:
    """The lesson context file: the lesson, what the learner covered for it, their open confusions, and the
    main text's first pages (so the diagnostic can use the book's own notation)."""
    u = unit(db, track, les)
    out = ["# Lesson context", "", f"{track.title}, lesson {les['n']}: {les['title']}", "", les.get("learn", ""), "",
           "## What the learner covered before this lesson (from the app's study log)", ""]
    quiz = next((s for s in u["steps"] if s["kind"] == "prequiz"), None)
    if quiz:
        if quiz["answers"]:
            out.append("Pre-quiz, answered before studying (not graded; wrong answers are expected and useful):")
            for i, q in enumerate(quiz["questions"]):
                a = quiz["answers"][i] if i < len(quiz["answers"]) else ""
                out.append(f"{i + 1}. {q}\n   - their answer: \"{a or '(left blank)'}\"")
        else:
            out.append("Pre-quiz: not taken. Questions were: " + " | ".join(quiz["questions"]))
        out.append("")
    lines = [_step_line(s) for s in u["steps"]]
    out += [ln for ln in lines if ln] or ["(nothing listed for this lesson)"]
    covered = sum(1 for s in u["steps"] if s["kind"] in ("book", "lecture", "video") and s["status"] == "done")
    out += ["", f"Covered {covered} of {sum(1 for s in u['steps'] if s['kind'] in ('book', 'lecture', 'video'))} "
                "study items. Use this for Step 0 (the diagnostic)."]
    here = {(s.get("book") or s["kind"], s["ref"]) for s in u["steps"]}
    others = [e for e in entries(db) if e["confusion"] and (e["kind"], e["ref"]) not in here]
    if others:
        out += ["", "## Open confusions from earlier study (revisit if they connect)", ""]
        out += [f"- {e['kind']} {e['ref']}: \"{e['confusion']}\"" for e in others[-6:]]
    main = next((s for s in u["steps"] if s["kind"] == "book" and not s.get("optional")), None)
    if main and main["page"]:
        text = ""
        for p in (main["page"], main["page"] + 1):
            try:
                text += f"\n--- PDF page {p} ---\n" + library.page_text(main["book"], p)
            except (KeyError, FileNotFoundError, IndexError):
                break
        if text.strip():
            out += ["", f"## {main['label']}: the start of the section, for its notation (PDF p. {main['page']})",
                    "", re.sub(r"\n{3,}", "\n\n", text)[:PAGE_TEXT_CAP]]
    return "\n".join(out) + "\n"


# --- progress.md ---------------------------------------------------------------------------------------------

def has_progress_entry(track: Track, n: int) -> bool:
    """True when the track's progress.md has an entry heading for lesson n (## Lesson N — ...)."""
    p = track.path / "progress.md"
    if not p.exists():
        return False
    text = re.sub(r"(?s)<!--.*?-->", "", p.read_text(encoding="utf-8"))  # the format example is in a comment
    return re.search(rf"(?mi)^#{{2,3}}\s*Lesson\s+{n}\b", text) is not None


# --- guided lessons: the page is the lesson -------------------------------------------------------------------

def lesson_log(db: DB, track: Track, les: dict) -> dict:
    """A guided lesson's own record: the guesses, the check answers and the notes, as the page shows them."""
    ref = f"{track.id}:{les['n']}"
    pre, log, reads = entry(db, "prequiz", ref), entry(db, "checks", ref), entry(db, "reads", ref)
    times = [t for t in (pre["updated"], log["updated"], reads["updated"]) if t]
    return {"prequiz": pre["quiz"] or [], "checks": log["quiz"] or [], "reads": reads["quiz"] or [],
            "takeaway": log["takeaway"], "confusion": log["confusion"], "updated": max(times) if times else None}


def _fit(xs: list[str], n: int) -> list[str]:
    return (list(xs) + [""] * n)[:n]


def save_lesson_log(db: DB, track: Track, les: dict, checks: list[str], takeaway: str, confusion: str,
                    reads: list[str] | None = None) -> dict:
    from studio.services.guided import read_questions
    ref = f"{track.id}:{les['n']}"
    if reads is not None and read_questions(les):
        mark(db, "reads", ref, "done", quiz=_fit(reads, len(read_questions(les))))
    return mark(db, "checks", ref, "done", takeaway, confusion, quiz=_fit(checks, len(les.get("check") or [])))


def write_progress_entry(db: DB, track: Track, les: dict) -> bool:
    """Mark done on a guided lesson writes the progress.md entry the tutor would have written. Once only."""
    from datetime import date

    from studio.services.sync import _lesson_entry
    if has_progress_entry(track, les["n"]):
        return False
    log = lesson_log(db, track, les)
    from studio.services.guided import read_questions
    checks = [{"q": q, "a": a} for q, a in zip(les.get("check") or [], log["checks"])]
    reads = [{"q": q, "a": a} for q, a in zip(read_questions(les), log["reads"])]
    p = track.path / "progress.md"
    text = p.read_text(encoding="utf-8") if p.exists() else f"# {track.title} — progress log\n"
    p.write_text(text.rstrip("\n") + "\n\n" + _lesson_entry(
        {"n": les["n"], "date": date.today().isoformat(), "prequiz": log["prequiz"], "checks": checks,
         "reads": reads, "takeaway": log["takeaway"], "confusion": log["confusion"]}, les["title"], "in Studio"), encoding="utf-8")
    return True
