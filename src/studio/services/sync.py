"""`studio sync`: share the programme with the Command Center hub.

push   the programme's content goes up: each Studio week becomes a unit item (items/studio-uNN), each lesson a
       lessons/<track>-<n> doc, each paper an item tied to its unit. Units of the other tracks (Horizon sim,
       Oxford, OSS) come from ~/Command_Center/units/<track>/<id>.yaml in the same format.
check  the content is complete: every unit has an artifact, every paper says which unit it serves, why it is
       read there and what it feeds, every lesson has a pre-quiz.
pull   progress made on the hub comes back to the files Studio and the tutor read: the PROGRESS.md status
       column and each track's lessons/progress.md.

Content and progress are kept apart. Push only writes content docs (items, lessons), and on an item the hub
already has it keeps what the hub owns (status, due, stage, ...), so a re-push never undoes a tick or a plan.
"""
from __future__ import annotations

import os
import re
from datetime import date
from pathlib import Path

import yaml

from studio.services import weeks as weeks_svc

HUB_OWNED = ("status", "due", "stage", "links", "exitChecks", "brief")
LAPTOP_KINDS = {"book", "doc", "homework", "lecture"}  # PDFs, handouts and lecture videos stay on the laptop
# What the tutor asks live in these tracks, so the lessons don't write it down
ASKED_LIVE = {"cs223a": {"check"}, "manim": {"check", "prequiz"}}
STATUS_FROM_PROGRESS = {"done": "done", "in progress": "active"}  # anything else is "open"
STATUS_TO_PROGRESS = {"done": "done", "active": "in progress", "open": "todo"}


def units_dir() -> Path:
    return Path(os.environ.get("STUDIO_UNITS_DIR") or Path.home() / "Command_Center" / "units")


from studio.services import guided  # noqa: E402  (read blocks carry their code to the hub)


def _yaml(p: Path) -> dict:
    return yaml.safe_load(p.read_text(encoding="utf-8")) or {}


def done_when(readme: Path) -> list[str]:
    """The bullets under a README's "## Done when" heading, without their checkboxes."""
    if not readme.exists():
        return []
    out, inside = [], False
    for line in readme.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            if inside:
                break
            inside = line.strip().lower() == "## done when"
            continue
        if inside and line.lstrip().startswith("- "):
            out.append(re.sub(r"^\s*-\s+(\[[ xX]\]\s+)?", "", line).strip())
    return out


def _materials(mats: list) -> list[dict]:
    return [{**m, "where": m.get("where") or ("laptop" if m.get("kind") in LAPTOP_KINDS else "any")} for m in mats or []]


def _unit(uid: str, track: str, src: dict, **extra) -> dict:
    d = {
        "id": uid, "kind": "unit", "track": track, "title": src.get("title", uid),
        "objectives": src.get("objectives") or [], "materials": _materials(src.get("materials")),
        "exercises": src.get("exercises") or [], "artifact": src.get("artifact") or {},
        "doneWhen": src.get("doneWhen") or [], "papers": [], "status": src.get("status") or "open",
    }
    if src.get("due"):
        d["due"] = str(src["due"])
    return {**d, **extra}


GUIDED_FIELDS = ("do", "check_answers", "item", "reference", "read", "make", "teach")


def build_docs(repo: Path, units: Path, tracks: dict[str, str], track_units: dict[str, int] | None = None) -> dict[str, dict]:
    """Every content doc the hub should hold, keyed by path. track_units ties a whole track to one unit."""
    track_units = track_units or {}
    docs: dict[str, dict] = {}
    rows = weeks_svc.progress_rows(repo / "PROGRESS.md")
    for wy in sorted(repo.glob("week[0-9][0-9]/week.yaml")):
        w = _yaml(wy)
        n = int(w.get("week") or wy.parent.name[4:])
        status = STATUS_FROM_PROGRESS.get(rows.get(n, {}).get("Status", "").strip().lower(), "open")
        src = {**w, "status": status, "doneWhen": done_when(wy.parent / "README.md")}
        docs[f"items/studio-u{n:02d}"] = _unit(f"studio-u{n:02d}", "studio", src, unit=n, studio=f"/week/{n}")

    for track, rel in tracks.items():
        p = repo / rel / "lessons.yaml"
        if not p.exists():
            continue
        for les in guided.resolve(_yaml(p)):
            key = f"{track}-{les['n']}"
            doc = {"track": track, "n": les["n"], "title": les.get("title", ""), "learn": les.get("learn", ""),
                   "prequiz": les.get("prequiz") or [], "videos": les.get("videos") or [],
                   "readings": les.get("readings") or [], "check": les.get("check") or [],
                   "studio": f"/lessons/{track}/{les['n']}"}
            for k in GUIDED_FIELDS:  # a guided lesson's steps, model answers, hub item and deeper reading
                if les.get(k):
                    doc[k] = les[k]
            if les.get("video_info"):  # the video stays on the laptop: the hub gets its name, not its file
                v = les["video_info"]
                doc["video"] = {"id": v["id"], "title": v.get("title", ""), "summary": v.get("summary", "")}
            if les.get("unit") or track_units.get(track):
                doc["unit"] = les.get("unit") or track_units[track]
            docs[f"lessons/{key}"] = doc
            if track == "papers" and les.get("id"):
                docs[f"items/{les['id']}"] = {
                    "id": les["id"], "kind": "paper", "track": "studio", "title": les.get("title", ""),
                    "ref": les.get("ref", ""), "venue": les.get("venue", ""), "unit": les.get("unit"),
                    "why": les.get("why", ""), "feeds": les.get("feeds", ""), "lesson": key,
                    "studio": f"/lessons/{track}/{les['n']}", "status": "open",
                }

    for f in sorted(units.glob("*/*.yaml")) if units.exists() else []:
        docs[f"items/{f.stem}"] = _unit(f.stem, f.parent.name, _yaml(f))

    sched = units / "schedule.yaml"
    for uid, s in (_yaml(sched).items() if sched.exists() else []):
        if f"items/{uid}" in docs:
            docs[f"items/{uid}"].update({k: str(v) for k, v in (s or {}).items() if k in ("due", "status")})

    for d in list(docs.values()):
        if d.get("kind") == "paper" and d.get("unit") and f"items/studio-u{int(d['unit']):02d}" in docs:
            docs[f"items/studio-u{int(d['unit']):02d}"]["papers"].append(d["id"])
    return docs


def check_docs(docs: dict[str, dict]) -> list[str]:
    """What is missing, one line each. Empty means the content is complete."""
    probs = []
    studio_units = {d["unit"] for d in docs.values() if d.get("kind") == "unit" and d.get("track") == "studio"}
    for path, d in sorted(docs.items()):
        name = path.split("/", 1)[1]
        if d.get("kind") == "unit":
            a = d.get("artifact") or {}
            if not (a.get("description") or a.get("files")):
                probs.append(f"{name}: unit has no artifact (what it leaves behind)")
        elif d.get("kind") == "paper":
            if not d.get("unit"):
                probs.append(f"{name}: paper names no unit")
            elif d["unit"] not in studio_units:
                probs.append(f"{name}: paper points at unit {d['unit']}, which does not exist")
            if not (d.get("why") or "").strip():
                probs.append(f"{name}: paper has no why (the question it answers in its unit)")
            if not (d.get("feeds") or "").strip():
                probs.append(f"{name}: paper has no feeds (what later work it serves)")
        elif path.startswith("lessons/"):
            live = ASKED_LIVE.get(d.get("track"), set())
            if "prequiz" not in live and not d.get("prequiz") and not d.get("do"):  # a guided lesson teaches first
                probs.append(f"{name}: lesson has no pre-quiz")
            if "check" not in live and not d.get("check"):
                probs.append(f"{name}: lesson has no check questions")
            for i, t in enumerate(d.get("teach") or [], 1):
                if t.get("problem"):
                    probs.append(f"{name}: teach section {i}: {t['problem']}")
            for i, b in enumerate(d.get("read") or [], 1):
                if b.get("problem"):
                    probs.append(f"{name}: read block {i}: {b['problem']}")
                if len(b.get("q") or []) != len(b.get("a") or []):
                    probs.append(f"{name}: read block {i} has {len(b.get('q') or [])} questions but {len(b.get('a') or [])} answers")
    return probs


def _merge(local: dict, remote: dict) -> dict:
    """Local content, but the hub's own fields and anything only the hub has are kept."""
    keep = {k: remote[k] for k in HUB_OWNED if k in remote}
    extra = {k: v for k, v in remote.items() if k not in local}
    return {**local, **extra, **keep}


def push(hub, docs: dict[str, dict], dry_run: bool = False) -> dict:
    remote: dict[str, dict] = {}
    for coll in sorted({p.split("/")[0] for p in docs}):
        remote.update(hub.list(coll))
    out, created, updated, same = {}, [], [], 0
    for path, local in sorted(docs.items()):
        if path not in remote:
            out[path] = local
            created.append(path)
            continue
        merged = _merge(local, remote[path])
        if merged == remote[path]:
            same += 1
        else:
            out[path] = merged
            updated.append(path)
    if out and not dry_run:
        hub.put_many(out)
    return {"created": created, "updated": updated, "unchanged": same}


def _lesson_entry(log: dict, title: str, where: str = "on the hub") -> str:
    when = log.get("date") or (log.get("updated") or "")[:10] or date.today().isoformat()
    lines = [f"## Lesson {log['n']} — {title} ({when})"]
    if log.get("takeaway"):
        lines.append(f"- Takeaway: {log['takeaway']}")
    if log.get("confusion"):
        lines.append(f"- Revisit: {log['confusion']}")
    if log.get("prequiz"):
        lines.append("- Pre-quiz guesses: " + "  ".join(f"{i}) {g}" for i, g in enumerate(log["prequiz"], 1)))
    if log.get("checks"):
        lines.append("- Check questions: " + "  ".join(
            f"{i}) {c.get('q', '')} — my answer: {c.get('a', '')}" for i, c in enumerate(log["checks"], 1)))
    if log.get("reads"):
        lines.append("- Code questions: " + "  ".join(
            f"{i}) {c.get('q', '')} — my answer: {c.get('a', '')}" for i, c in enumerate(log["reads"], 1)))
    lines.append(f"- Done {where}, without the tutor.")
    return "\n".join(lines) + "\n"


def pull(hub, repo: Path, tracks: dict[str, str]) -> list[str]:
    """Write hub progress into PROGRESS.md and the lessons' progress.md. Returns what changed."""
    changes = []
    progress = repo / "PROGRESS.md"
    rows = weeks_svc.progress_rows(progress)
    for d in hub.list("items").values():
        if d.get("kind") != "unit" or d.get("track") != "studio" or d.get("unit") not in rows:
            continue
        want = STATUS_TO_PROGRESS.get(d.get("status", ""), None)
        have = rows[d["unit"]].get("Status", "").strip()
        if want and have.lower() != want:
            weeks_svc.update_progress_row(d["unit"], {"Status": want}, apply=True, path=progress)
            changes.append(f"PROGRESS.md week {d['unit']}: {have or '(blank)'} -> {want}")

    for path, log in sorted(hub.list("lessonlog").items(), key=lambda kv: (kv[1].get("track", ""), kv[1].get("n", 0))):
        rel = tracks.get(log.get("track", ""))
        if log.get("status") != "done" or rel is None or "n" not in log:
            continue
        pfile = repo / rel / "progress.md"
        text = pfile.read_text(encoding="utf-8") if pfile.exists() else f"# {log['track']} lessons — progress log\n"
        if re.search(rf"^## Lesson {int(log['n'])} ", text, re.M):
            continue
        title = log.get("title") or next((les.get("title", "") for les in (
            _yaml(repo / rel / "lessons.yaml").get("lessons", []) if (repo / rel / "lessons.yaml").exists() else [])
            if les.get("n") == log["n"]), "")
        pfile.parent.mkdir(parents=True, exist_ok=True)
        pfile.write_text(text.rstrip("\n") + "\n\n" + _lesson_entry(log, title), encoding="utf-8")
        changes.append(f"{rel}/progress.md: lesson {log['n']} logged")
    return changes


def studio_tracks() -> dict[str, str]:
    from studio.services.tracks import TRACKS
    return {t.id: t.dir for t in TRACKS.values()}


def studio_track_units() -> dict[str, int]:
    from studio.services.tracks import TRACKS
    return {t.id: t.week for t in TRACKS.values() if t.week}


def cli(action: str, dry_run: bool = False, repo: Path | None = None, units: Path | None = None,
        tracks: dict[str, str] | None = None, hub_factory=None) -> int:
    from studio.config import REPO_ROOT
    from studio.services.hub import Hub, HubError

    action_tracks_default = tracks is None
    repo, units, tracks = repo or REPO_ROOT, units or units_dir(), tracks if tracks is not None else studio_tracks()
    hub_factory = hub_factory or Hub.from_env
    try:
        if action in ("check", "push"):
            docs = build_docs(repo, units, tracks, studio_track_units() if action_tracks_default else None)
            probs = check_docs(docs)
            for p in probs:
                print(f"  {p}")
            if probs:
                print(f"{len(probs)} problem{'s' if len(probs) != 1 else ''}."
                      + (" Nothing pushed." if action == "push" else ""))
                return 1
            if action == "check":
                print(f"Content complete: {len(docs)} docs.")
                return 0
            r = push(hub_factory(), docs, dry_run=dry_run)
            verb = "would create" if dry_run else "created"
            for p in r["created"]:
                print(f"  {verb} {p}")
            for p in r["updated"]:
                print(f"  {'would update' if dry_run else 'updated'} {p}")
            print(f"{len(r['created'])} {'would be created' if dry_run else 'created'}, "
                  f"{len(r['updated'])} {'would be updated' if dry_run else 'updated'}, {r['unchanged']} unchanged.")
            return 0
        if action == "pull":
            changes = pull(hub_factory(), repo, tracks)
            for c in changes:
                print(f"  {c}")
            print(f"{len(changes)} change{'s' if len(changes) != 1 else ''} from the hub.")
            return 0
    except HubError as e:
        print(f"Hub: {e}")
        return 1
    print(f"unknown sync action {action!r}: use push, check or pull")
    return 2
