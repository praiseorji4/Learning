"""Section videos: 3Blue1Brown-style ManimGL explainers for textbook sections (videos/<book>/).

Each video is one scene file holding a few short scenes, in the order SCENES_IN_ORDER gives. They
are rendered one by one to <folder>/media/<stem>/<Scene>.mp4 (the usual place, see
manip.manim_run.media_dir_for) and then joined into <folder>/media/<stem>/<stem>_full.mp4, the
file the app plays.

videos/<book>/videos.yaml lists them:

    book: craig
    videos:
      - id: right-hand-rule
        section: "2.2"
        title: The right-hand rule
        file: s2_2_right_hand_rule.py

Like services.manim, this module never imports manimlib.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import yaml

from manip.manim_run import media_dir_for
from studio.config import REPO_ROOT
from studio.services import manim

VIDEO_ROOT = REPO_ROOT / "videos"


def _rel(p: Path) -> str:
    return p.resolve().relative_to(REPO_ROOT).as_posix()


def _out(f: Path) -> dict | None:
    return {"path": _rel(f), "mtime": int(f.stat().st_mtime), "size": f.stat().st_size} if f.exists() else None


def is_video_file(p: Path) -> bool:
    """True for a .py file directly inside a videos/<book>/ folder (the only scene files outside lessons
    the app may run or render)."""
    try:
        rel = p.resolve().relative_to(VIDEO_ROOT.resolve())
    except ValueError:
        return False
    return len(rel.parts) == 2 and p.suffix == ".py" and not p.name.startswith("_")


def full_path(p: Path) -> Path:
    """Where the joined video of scene file p goes."""
    return media_dir_for(p.resolve()) / f"{p.stem}_full.mp4"


def _source_mtime(p: Path) -> float:
    """The newest change that affects the file's videos: the file itself, or a plain-Python module next to
    it (its maths), e.g. craig_math.py."""
    times = [p.stat().st_mtime]
    times += [q.stat().st_mtime for q in p.parent.glob("*_math.py")]
    return max(times)


def _entry(book: str, folder: Path, v: dict) -> dict:
    p = folder / v["file"]
    scenes = manim.scene_names(p) if p.exists() else []
    outs = {s: manim.outputs(p, s) for s in scenes}
    full = full_path(p)
    src = _source_mtime(p) if p.exists() else 0
    rendered = full.exists()
    return {
        "id": v["id"], "book": book, "section": str(v.get("section", "")), "title": v.get("title", v["id"]),
        "summary": v.get("summary", ""), "file": _rel(p), "exists": p.exists(), "scenes": scenes,
        "scene_outputs": {s: o["video"] for s, o in outs.items()},
        "full": _out(full),
        "stale": bool(rendered and full.stat().st_mtime < src),
    }


def load(book: str | None = None) -> list[dict]:
    """Every listed video (of one book, or all), in the order videos.yaml gives."""
    out = []
    if not VIDEO_ROOT.exists():
        return out
    for folder in sorted(d for d in VIDEO_ROOT.iterdir() if d.is_dir()):
        idx = folder / "videos.yaml"
        if not idx.exists():
            continue
        d = yaml.safe_load(idx.read_text(encoding="utf-8")) or {}
        b = d.get("book", folder.name)
        if book and b != book:
            continue
        out += [_entry(b, folder, v) for v in d.get("videos", [])]
    return out


def by_id(vid: str) -> dict | None:
    return next((v for v in load() if v["id"] == vid), None)


# --- rendering ------------------------------------------------------------------------------------------

def concat(p: Path, scenes: list[str]) -> Path:
    """Join the scenes' videos, in order, into one file (no re-encoding: they share one format)."""
    media = media_dir_for(p.resolve())
    parts = [media / f"{s}.mp4" for s in scenes]
    missing = [q.name for q in parts if not q.exists()]
    if missing:
        raise FileNotFoundError(f"not rendered yet: {', '.join(missing)}")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise FileNotFoundError("ffmpeg not found (ManimGL needs it too): put its bin folder on PATH")
    listing = media / f"{p.stem}_parts.txt"
    listing.write_text("".join(f"file '{q.name}'\n" for q in parts), encoding="utf-8")
    out = full_path(p)
    tmp = out.with_name(out.stem + "_tmp.mp4")
    cmd = [ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", listing.name, "-c", "copy", tmp.name]
    res = subprocess.run(cmd, cwd=media, capture_output=True, text=True)
    listing.unlink(missing_ok=True)
    if res.returncode:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"ffmpeg could not join the scenes: {res.stderr.strip()[-500:]}")
    tmp.replace(out)
    return out


# --- voice (narrated videos, see manip.anim.voice) -------------------------------------------------------

def voice_plan(durations: list[float], sidecars: list[list[dict] | None]) -> list[tuple[int, str]]:
    """Each voice clip with its start on the joined video, in milliseconds: the scene's own time plus the
    lengths of the scenes before it."""
    out, start = [], 0.0
    for dur, events in zip(durations, sidecars):
        out += [(round((start + e["t"]) * 1000), e["wav"]) for e in events or []]
        start += dur
    return out


def mux_command(ffmpeg: str, video: Path, plan: list[tuple[int, str]], out: Path) -> list[str]:
    """ffmpeg: the picture as it is, plus one audio track where each clip starts at its time."""
    cmd = [ffmpeg, "-y", "-loglevel", "error", "-i", str(video)]
    for _, wav in plan:
        cmd += ["-i", wav]
    delays = "".join(f"[{i + 1}:a]adelay={ms}|{ms}[a{i}];" for i, (ms, _) in enumerate(plan))
    mix = "".join(f"[a{i}]" for i in range(len(plan))) + f"amix=inputs={len(plan)}:normalize=0:dropout_transition=0[aout]"
    return cmd + ["-filter_complex", delays + mix, "-map", "0:v", "-map", "[aout]",
                  "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", str(out)]


def _seconds(ffprobe: str, f: Path) -> float:
    res = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                         capture_output=True, text=True)
    return float(res.stdout.strip())


def add_voice(p: Path, scenes: list[str]) -> bool:
    """Lay the scenes' voice clips (media/<stem>/<Scene>.voice.json) under the joined video. False if none."""
    import json
    media = media_dir_for(p.resolve())
    sidecars = []
    for s in scenes:
        f = media / f"{s}.voice.json"
        sidecars.append(json.loads(f.read_text(encoding="utf-8")) if f.exists() else None)
    if not any(sidecars):
        return False
    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not (ffmpeg and ffprobe):
        raise FileNotFoundError("ffmpeg and ffprobe are needed to add the voice")
    plan = voice_plan([_seconds(ffprobe, media / f"{s}.mp4") for s in scenes], sidecars)
    full = full_path(p)
    tmp = full.with_name(full.stem + "_voice.mp4")
    res = subprocess.run(mux_command(ffmpeg, full, plan, tmp), capture_output=True, text=True)
    if res.returncode:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"ffmpeg could not add the voice: {res.stderr.strip()[-500:]}")
    tmp.replace(full)
    return True


def render(v: dict, quality: str = "low", force: bool = False, log=print) -> bool:
    """Render a video's scenes that are missing or older than their source, then join them. True if it worked."""
    p = REPO_ROOT / v["file"]
    if not p.exists():
        log(f"  FAIL {v['id']}: {v['file']} doesn't exist")
        return False
    src = _source_mtime(p)
    # Scenes at another resolution can't be joined without re-encoding: a change of quality redoes them all
    marker = media_dir_for(p.resolve()) / f"{p.stem}_quality.txt"
    if not marker.exists() or marker.read_text(encoding="utf-8").strip() != quality:
        force = True
    for s in v["scenes"]:
        mp4 = media_dir_for(p.resolve()) / f"{s}.mp4"
        if not force and mp4.exists() and mp4.stat().st_mtime >= src:
            log(f"  ok   {s} (up to date)")
            continue
        manim.clear_partial(p, s)
        log(f"  ...  {s}")
        res = subprocess.run(manim.render_command(p, s, quality), cwd=REPO_ROOT, stdin=subprocess.DEVNULL,
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        if res.returncode or not mp4.exists():
            log(f"  FAIL {s}:\n" + manim.clean_output(res.stdout + res.stderr)[-2500:])
            return False
    marker.write_text(quality, encoding="utf-8")  # only once every scene is at this quality
    try:
        out = concat(p, v["scenes"])
        if add_voice(p, v["scenes"]):
            log(f"  ok   voice added to {v['id']}")
    except (OSError, RuntimeError) as e:
        log(f"  FAIL joining {v['id']}: {e}")
        return False
    log(f"  ok   {v['id']} -> {_rel(out)}")
    return True


def render_command(vid: str, quality: str = "low", force: bool = False) -> list[str]:
    """The command the app runs to render one video in the background (python -m studio render-videos)."""
    cmd = [sys.executable, "-m", "studio", "render-videos", "--id", vid, "--quality", quality]
    return cmd + (["--force"] if force else [])


def cli(ids: list[str] | None, section: str | None, quality: str, force: bool) -> int:
    """python -m studio render-videos: render (and join) the section videos, one at a time."""
    vids = load()
    if ids:
        vids = [v for v in vids if v["id"] in ids]
    if section:
        vids = [v for v in vids if v["section"] == section]
    if not vids:
        print("No videos match.")
        return 1
    failed = 0
    for v in vids:
        print(f"{v['id']}  ({v['book']} section {v['section']}, {len(v['scenes'])} scenes)", flush=True)
        failed += not render(v, quality, force, log=lambda s: print(s, flush=True))
    print(f"Done: {len(vids) - failed} of {len(vids)} videos rendered.")
    return 1 if failed else 0
