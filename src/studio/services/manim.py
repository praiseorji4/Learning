"""ManimGL (3Blue1Brown's manim) for Study Studio: install it, report on it, and build the commands
that open a scene's live window or render it to a video.

This module never imports manimlib: ManimGL reads sys.argv the moment it is imported, which would
break the server. Everything here works on files, `ast` and subprocess commands.
"""
from __future__ import annotations

import ast
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

from manip.manim_run import media_dir_for
from studio.config import REPO_ROOT, STUDIO_DIR, load_settings

MANIM_REPO = "https://github.com/3b1b/manim"
VIDEOS_REPO = "https://github.com/3b1b/videos"
# master on 2026-09-09 ("Add VideoMobject and Sprite"): the README asks for a source install,
# its PyPI release being out of date. Never pull: the toolkit and lessons are checked against this.
PINNED_REF = "fafa083a4fb274bba9cabde0b6e2f50ba6da0622"
FALLBACK_REF = "v1.7.2"  # older, moderngl-based; may need its own venv (settings.manim_python)
MANIM_DIR = REPO_ROOT / "third_party" / "manim"
VIDEOS_DIR = REPO_ROOT / "third_party" / "videos"
SMOKE_JSON = STUDIO_DIR / "manim-smoke.json"
SMOKE_DIR = STUDIO_DIR / "manim-smoke"

QUALITY = {"low": "-l", "medium": "-m", "high": "--hd"}
SCENE_NAME = re.compile(r"^[A-Za-z_]\w*$")
PROGRESS = re.compile(r"(\d{1,3})%\|")
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


# --- which python runs scenes -------------------------------------------------------------------------

def run_python() -> str:
    """The Python that runs ManimGL: settings.manim_python if set, else the one running Studio (.venv)."""
    return load_settings().get("manim_python") or sys.executable


# --- reading scene files -----------------------------------------------------------------------------

def _tree(p: Path) -> ast.Module | None:
    try:
        return ast.parse(p.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return None


def is_manim_file(p: Path) -> bool:
    """True when the file imports manimlib or the toolkit (manip.anim)."""
    tree = _tree(p)
    if tree is None:
        return False
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            if node.module.split(".")[0] == "manimlib" or node.module.startswith("manip.anim"):
                return True
        elif isinstance(node, ast.Import):
            if any(a.name.split(".")[0] == "manimlib" or a.name.startswith("manip.anim") for a in node.names):
                return True
    return False


def _base_name(b: ast.expr) -> str:
    if isinstance(b, ast.Name):
        return b.id
    if isinstance(b, ast.Attribute):
        return b.attr
    return ""


def scene_names(p: Path) -> list[str]:
    """Scene classes defined in the file, in the order written (ManimGL lists them alphabetically).

    A top-level SCENES_IN_ORDER = [A, B] list wins, as it does in ManimGL. Otherwise a class counts
    when one of its bases ends in "Scene" (Scene, InteractiveScene, LessonScene, ...) or is a scene
    defined earlier in the same file.
    """
    tree = _tree(p)
    if tree is None:
        return []
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "SCENES_IN_ORDER"
                                                for t in node.targets):
            if isinstance(node.value, (ast.List, ast.Tuple)):
                return [e.id for e in node.value.elts if isinstance(e, ast.Name)]
    found: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            bases = [_base_name(b) for b in node.bases]
            if any(b.endswith("Scene") or b in found for b in bases):
                found.append(node.name)
    return found


def check_scene(p: Path, scene: str | None) -> str:
    """The scene to run: `scene` if the file defines it, the only scene if there is one. Raises ValueError."""
    names = scene_names(p)
    if not names:
        raise ValueError(f"{p.name} defines no scene (a class based on Scene, InteractiveScene or LessonScene)")
    if not scene:
        if len(names) == 1:
            return names[0]
        raise ValueError(f"{p.name} has {len(names)} scenes; pick one: {', '.join(names)}")
    if not SCENE_NAME.match(scene) or scene not in names:
        raise ValueError(f"no scene {scene!r} in {p.name}; it has: {', '.join(names)}")
    return scene


# --- commands ----------------------------------------------------------------------------------------

def _rel(p: Path) -> str:
    return p.resolve().relative_to(REPO_ROOT).as_posix()


def live_command(p: Path, scene: str) -> list[str]:
    """Open the scene's live window (drag to orbit, Ctrl+Q to close)."""
    return [run_python(), "-m", "manip.manim_run", _rel(p), scene]


def render_command(p: Path, scene: str, quality: str = "low", still: bool = False) -> list[str]:
    """Write the scene to <file dir>/media/<stem>/<Scene>.mp4 (or .png for a still of its last frame)."""
    if quality not in QUALITY:
        raise ValueError(f"quality must be one of {', '.join(QUALITY)}")
    cmd = [*live_command(p, scene), "-w", QUALITY[quality]]
    # A still skips straight to the end (-s); a video counts its frames first (--prerun) so the
    # progress bar can say how far along it is
    cmd += ["-s"] if still else ["--prerun"]
    return cmd


def outputs(p: Path, scene: str) -> dict:
    """The scene's rendered video and still, if they exist: repo-relative path, mtime, size."""
    out = {}
    for kind, ext in (("video", ".mp4"), ("still", ".png")):
        f = media_dir_for(p.resolve()) / f"{scene}{ext}"
        out[kind] = ({"path": _rel(f), "mtime": int(f.stat().st_mtime), "size": f.stat().st_size}
                     if f.exists() else None)
    return out


def clear_partial(p: Path, scene: str) -> None:
    """Remove a half-written video left by an interrupted render (ManimGL writes <Scene>_temp.mp4)."""
    tmp = media_dir_for(p.resolve()) / f"{scene}_temp.mp4"
    tmp.unlink(missing_ok=True)


def parse_progress(text: str) -> int | None:
    """The last percentage in ManimGL's progress bar text, e.g. '... 52%|#####2 | 86/165' -> 52."""
    found = PROGRESS.findall(text)
    return int(found[-1]) if found else None


def clean_output(text: str) -> str:
    """Terminal output made readable: colour codes removed, progress-bar redraws (\\r) collapsed."""
    text = ANSI.sub("", text)
    lines = []
    for line in text.split("\n"):
        # A progress bar redraws itself with \r: keep only what it last showed
        lines.append(line.rsplit("\r", 1)[-1] if "\r" in line.rstrip("\r") else line.rstrip("\r"))
    return "\n".join(lines)


# --- status (Settings -> Diagnostics) -----------------------------------------------------------------

def _clone_head(path: Path) -> str | None:
    head = path / ".git" / "HEAD"
    if not head.exists():
        return None
    text = head.read_text(encoding="utf-8").strip()
    if text.startswith("ref: "):
        ref = path / ".git" / text[5:]
        return ref.read_text(encoding="utf-8").strip() if ref.exists() else text[5:]
    return text


def status() -> dict:
    """What Settings -> Diagnostics shows. Never imports manimlib."""
    installed = importlib.util.find_spec("manimlib") is not None
    try:
        version = metadata.version("manimgl") if installed else None
    except metadata.PackageNotFoundError:
        version = None
    head = _clone_head(MANIM_DIR)
    smoke = None
    if SMOKE_JSON.exists():
        try:
            smoke = json.loads(SMOKE_JSON.read_text(encoding="utf-8"))
        except ValueError:
            smoke = None
    return {
        "installed": installed,
        "version": version,
        "clone": head,
        "pinned": PINNED_REF,
        "on_pin": head == PINNED_REF,
        "videos_clone": VIDEOS_DIR.exists(),
        "tools": {t: shutil.which(t) for t in ("ffmpeg", "latex", "dvisvgm")},
        "smoke": smoke,
    }


# --- setup (python -m studio setup manim) -------------------------------------------------------------

def _run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    print("  $ " + " ".join(cmd))
    return subprocess.run(cmd, **kw)


def _has_pip(py: str) -> bool:
    return subprocess.run([py, "-m", "pip", "--version"], capture_output=True).returncode == 0


def pip_install_command(py: str) -> list[str]:
    """`python -m pip install`, or `uv pip install --python …` for a uv-made venv (which has no pip)."""
    if _has_pip(py):
        return [py, "-m", "pip", "install"]
    uv = shutil.which("uv")
    return [uv, "pip", "install", "--python", py] if uv else [py, "-m", "pip", "install"]


def install_hints(platform: str = sys.platform) -> dict[str, str]:
    """What to install when a tool is missing, in this OS's words."""
    if platform == "win32":
        return {"git": "install Git for Windows", "ffmpeg": "install FFmpeg and put its bin folder on PATH",
                "latex": "install MiKTeX (it brings latex and dvisvgm)", "dvisvgm": "install MiKTeX",
                "fonts": "tlmgr install cm-super"}
    apt = "sudo apt install texlive-latex-extra texlive-fonts-extra cm-super dvisvgm"
    return {"git": "sudo apt install git", "ffmpeg": "sudo apt install ffmpeg",
            "latex": apt, "dvisvgm": apt, "fonts": "sudo apt install cm-super"}


def _check_latex_fonts() -> None:
    """ManimGL measures every Tex against a text-mode "0" set in T1-encoded Computer Modern. Without
    the cm-super fonts dvisvgm can't draw it, every Tex comes out empty and ManimGL stops with
    "SVG has no content to measure". MiKTeX can install them; TeX Live users get the command."""
    kpsewhich = shutil.which("kpsewhich")
    if not kpsewhich:
        return
    found = subprocess.run([kpsewhich, "sfrm1000.pfb"], capture_output=True, text=True).stdout.strip()
    if found:
        print("  ok   LaTeX vector fonts (cm-super)")
        return
    if shutil.which("miktex"):
        print("  ...  installing the cm-super fonts into MiKTeX (one-off, ~60 MB)")
        _run(["miktex", "packages", "install", "cm-super"])
    else:
        print(f"  FAIL LaTeX's cm-super fonts are missing. Install them: {install_hints()['fonts']}")


def _check_miktex_autoinstall() -> None:
    """MiKTeX asks in a pop-up before installing a missing LaTeX package, which would freeze a render
    started from Studio. Make it install them without asking."""
    initexmf = shutil.which("initexmf")
    if not initexmf:
        return
    value = subprocess.run([initexmf, "--show-config-value=[MPM]AutoInstall"],
                           capture_output=True, text=True).stdout.strip()
    if value == "1":
        print("  ok   MiKTeX installs missing packages without asking")
    else:
        print("  ...  telling MiKTeX to install missing packages without asking")
        _run([initexmf, "--set-config-value=[MPM]AutoInstall=1"])


def setup(ref: str = PINNED_REF, with_videos: bool = False) -> int:
    print("ManimGL (3Blue1Brown's manim)")
    missing = [t for t in ("git", "ffmpeg", "latex", "dvisvgm") if not shutil.which(t)]
    hints = install_hints()
    for t in missing:
        print(f"  FAIL {t} not found: {hints[t]}")
    if "git" in missing:
        return 1

    # 1. the source, pinned
    if not (MANIM_DIR / ".git").exists():
        MANIM_DIR.parent.mkdir(parents=True, exist_ok=True)
        if _run(["git", "clone", "--filter=blob:none", MANIM_REPO, str(MANIM_DIR)]).returncode:
            return 1
    dirty = subprocess.run(["git", "-C", str(MANIM_DIR), "status", "--porcelain"],
                           capture_output=True, text=True).stdout.strip()
    if dirty:
        print(f"  FAIL {MANIM_DIR} has local changes; not switching versions. Undo them or move the folder.")
        return 1
    if _run(["git", "-C", str(MANIM_DIR), "fetch", "--quiet", "origin"]).returncode:
        print("  (fetch failed; using what is already cloned)")
    if _run(["git", "-C", str(MANIM_DIR), "checkout", "--quiet", "--detach", ref]).returncode:
        return 1
    print(f"  ok   third_party/manim at {ref}")

    # 2. installed into this Python, editable (so the source you read is the code that runs).
    # requirements.txt too: at fafa083 it lists `av`, which setup.cfg forgot.
    py = run_python()
    if _run([*pip_install_command(py), "--quiet", "-e", str(MANIM_DIR),
             "-r", str(MANIM_DIR / "requirements.txt")]).returncode:
        return 1
    print("  ok   manimgl installed")

    # 3. LaTeX: fonts, and no pop-ups
    _check_latex_fonts()
    _check_miktex_autoinstall()

    # 4. 3b1b's video code, for study only (CC BY-NC-SA 4.0: never commit or share it)
    if with_videos and not VIDEOS_DIR.exists():
        _run(["git", "clone", "--depth", "1", VIDEOS_REPO, str(VIDEOS_DIR)])
        print("  note third_party/videos is CC BY-NC-SA 4.0: read it, learn from it, don't publish it.")

    # 5. a test render: shapes, LaTeX, 3D, FFmpeg
    print("  ...  test render (the first one takes a while: LaTeX fonts are being built)")
    SMOKE_DIR.mkdir(parents=True, exist_ok=True)
    cmd = [py, "-m", "manip.manim_run", "src/manip/anim/smoke.py", "SmokeTest", "-w", "-l",
           "--video_dir", str(SMOKE_DIR)]
    proc = subprocess.run(cmd, cwd=REPO_ROOT, stdin=subprocess.DEVNULL, capture_output=True,
                          text=True, encoding="utf-8", errors="replace")
    video = SMOKE_DIR / "SmokeTest.mp4"
    ok = proc.returncode == 0 and video.exists()
    tail = clean_output(proc.stdout + proc.stderr)[-3000:]
    SMOKE_JSON.write_text(json.dumps({
        "ok": ok, "when": datetime.now(timezone.utc).isoformat(timespec="seconds"), "ref": ref,
        "video": _rel(video) if ok else None, "error_tail": None if ok else tail,
    }, indent=2), encoding="utf-8")
    if ok:
        print(f"  ok   test render: {_rel(video)}")
        print("Done. Try:  .\\manimgl src\\manip\\anim\\gallery.py FrameAndMatrix")
        return 0
    print("  FAIL test render. The end of its output:\n" + tail)
    print("If it mentions an adapter or the GPU, try:  set WGPU_BACKEND_TYPE=Vulkan  (or D3D12)\n"
          "or the older version:  studio setup manim --ref " + FALLBACK_REF)
    return 1
