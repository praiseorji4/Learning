"""Guided lessons (micro-ROS): the code a "Read the code" block shows is cut from the real source file.

A lessons.yaml may name `code_root` (a folder, ~ allowed). Each lesson's `read` blocks name a file under it and two
anchor lines: `start` must appear exactly once in the file, `end` is the first line at or after it that matches.
An anchor may also be the start of a line, used only when no line equals it. That lets a block end before a number
that a Break it step changes.
An `end` of "}" on a start line that opens a brace means the brace that closes it, so a function ends at its own
closing brace and not at the first nested one. Lines are compared stripped, so indentation and CRLF don't matter.
The cut is done on every load, so the page always shows the file as it is now.
"""
from __future__ import annotations

import re
from pathlib import Path


def code_root(data: dict) -> Path | None:
    root = data.get("code_root")
    return Path(root).expanduser() if root else None


def _lines(p: Path) -> list[str]:
    return p.read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")


def cut(root: Path | None, block: dict) -> dict:
    """The block with its code and line numbers, or with `problem` saying why it couldn't be cut (code None)."""
    out = {**block, "code": None}
    p = (root / block.get("file", "")) if root else None
    if p is None or not p.is_file():
        return {**out, "problem": f"no such file: {block.get('file')} under {root}"}
    lines = _lines(p)
    start = str(block.get("start", "")).strip()
    end = str(block.get("end", "")).strip()
    hits = _matches(lines, start, 0)
    if not hits:
        return {**out, "problem": f"start line not found in {block['file']}: {start!r}"}
    if len(hits) > 1:
        return {**out, "problem": f"start line appears twice in {block['file']}: {start!r}"}
    i = hits[0]
    j = _closing_brace(lines, i) if end == "}" and "{" in _code(lines[i]) else None
    if j is None:
        j = next(iter(_matches(lines, end, i)), None)
    if j is None:
        return {**out, "problem": f"end line not found after the start in {block['file']}: {end!r}"}
    return {**out, "code": "\n".join(lines[i:j + 1]), "first_line": i + 1, "last_line": j + 1}


def _matches(lines: list[str], anchor: str, frm: int) -> list[int]:
    """Lines from `frm` on that are the anchor. Only when none is, lines that start with it."""
    exact = [k for k in range(frm, len(lines)) if lines[k].strip() == anchor]
    return exact or [k for k in range(frm, len(lines)) if lines[k].strip().startswith(anchor)]


def _code(line: str) -> str:
    return line.split("//", 1)[0]


def _closing_brace(lines: list[str], i: int) -> int | None:
    """The line whose } closes the first { opened on line i (braces in // comments don't count)."""
    depth = 0
    for k in range(i, len(lines)):
        for ch in _code(lines[k]):
            depth += (ch == "{") - (ch == "}")
            if depth == 0 and ch == "}":
                return k
    return None


def resolve(data: dict) -> list[dict]:
    """The lessons of a lessons.yaml, each read block cut from its file."""
    root = code_root(data)
    lessons = data.get("lessons", []) or []
    return [{**les, "read": [cut(root, b) for b in les["read"]]} if les.get("read") else les for les in lessons]


def read_questions(les: dict) -> list[str]:
    """Every question of a lesson's read blocks, block by block: the order answers are stored in."""
    return [q for b in les.get("read") or [] for q in b.get("q") or []]


def read_answers(les: dict) -> list[str]:
    return [a for b in les.get("read") or [] for a in b.get("a") or []]


_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.S)


def code_lines(text: str) -> list[int]:
    """Line numbers (from 1) that hold code: not blank, not only a comment."""
    text = _BLOCK_COMMENT.sub(lambda m: "\n" * m.group(0).count("\n"), text.replace("\r\n", "\n"))
    return [i for i, line in enumerate(text.split("\n"), 1) if line.strip() and not line.strip().startswith("//")]
