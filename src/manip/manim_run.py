"""Run ManimGL (`manimgl`) the same way from the terminal and from Study Studio.

    .\\manimgl week01/lessons/lesson_02_elementary_rotations.py TurnAboutZ          live window
    .\\manimgl week01/lessons/lesson_02_elementary_rotations.py TurnAboutZ -w -l    video (480p)

What this adds on top of plain `manimgl`:
  * the scene file's own folder goes on sys.path, so a lesson can `from helpers import ...`
    (ManimGL loads the file by path and doesn't do this itself);
  * it always runs from the repo root, so the repo's custom_config.yml is used;
  * when writing a file (-w/-o/-a) without --video_dir, the output goes next to the scene file:
    <scene folder>/media/<file stem>/<Scene>.mp4  (and <Scene>.png for a still: -s -w).

Only the standard library is imported at module level. Studio imports this file, and ManimGL reads
sys.argv the moment it is imported, so manimlib is imported inside main() only.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(os.environ.get("STUDIO_REPO_ROOT", Path(__file__).resolve().parents[2])).resolve()
WRITE_FLAGS = {"-w", "--write_file", "-o", "--open", "-a", "--write_all", "--finder"}


def media_dir_for(script: Path) -> Path:
    """Where renders of `script` go: a media/<stem> folder next to it."""
    return script.parent / "media" / script.stem


def _first_script(argv: list[str]) -> int | None:
    """Index of the first argument that is a .py file (the scene file), or None."""
    for i, a in enumerate(argv):
        if a.endswith(".py") and not a.startswith("-"):
            return i
    return None


def build_argv(argv: list[str], cwd: Path) -> tuple[list[str], Path | None]:
    """Return (argv for manimgl, absolute scene file or None).

    The scene file is made relative to the repo root with the OS separator, because ManimGL builds the
    module name from the path ("week01\\lessons\\x.py" -> "week01.lessons.x"). Files outside the repo
    stay absolute.
    """
    out = list(argv)
    i = _first_script(out)
    if i is None:
        return out, None
    script = Path(out[i])
    if not script.is_absolute():
        script = (cwd / script)
    script = script.resolve()
    try:
        out[i] = str(script.relative_to(REPO_ROOT)).replace("/", os.sep)
    except ValueError:
        out[i] = str(script)
    if WRITE_FLAGS & set(out) and "--video_dir" not in out:
        out += ["--video_dir", str(media_dir_for(script))]
    return out, script


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    new_argv, script = build_argv(argv, Path.cwd())
    if script is not None:
        if not script.exists():
            print(f"No such scene file: {script}", file=sys.stderr)
            return 2
        # the lesson's folder first, so `from helpers import ...` finds the lesson's helpers.py
        sys.path.insert(0, str(script.parent))
    os.chdir(REPO_ROOT)
    # On Windows, draw with Direct3D 12. wgpu picks Vulkan by default, and the Intel UHD 620's Vulkan
    # driver draws 3D surfaces and flat shapes wrongly when both are on screen (whichever is drawn
    # second loses its shading or parts of its outline). Set WGPU_BACKEND_TYPE yourself to override.
    if sys.platform == "win32":
        os.environ.setdefault("WGPU_BACKEND_TYPE", "D3D12")
    # ManimGL's LaTeX step writes into media/manim/latex_cache but only creates the last folder
    (REPO_ROOT / "media" / "manim").mkdir(parents=True, exist_ok=True)
    sys.argv = ["manimgl", *new_argv]
    try:
        from manimlib.__main__ import main as manimgl_main  # parses sys.argv on import
    except ModuleNotFoundError as e:
        if e.name and e.name.startswith("manimlib"):
            print("ManimGL isn't installed in this Python. Run:  studio setup manim", file=sys.stderr)
            return 3
        raise
    # wgpu (imported with manimlib) warns "Forcing backend" on every run because of the setting
    # above: quiet it. Only now: wgpu insists on creating its own logger first.
    import logging
    logging.getLogger("wgpu").setLevel(logging.ERROR)
    result = manimgl_main()
    return int(result or 0)


if __name__ == "__main__":
    sys.exit(main())
