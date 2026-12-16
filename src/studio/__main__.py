"""Robotics Study Studio launcher.

  python -m studio            serve on http://127.0.0.1:8765 and open the browser
  python -m studio serve --no-browser --port 8765
  python -m studio serve --dev   (token "dev", also accepts the Vite dev server on :5173)
  python -m studio setup      download SO-101 meshes (pinned SHA) and index the library
  python -m studio setup manim [--ref SHA] [--with-videos]
                              install 3Blue1Brown's ManimGL from a pinned clone in third_party/manim
  python -m studio index      (re)index the library PDFs
  python -m studio sync push [--dry-run] | check | pull
                              share the programme with the Command Center hub (see services/sync.py)
  python -m studio render-videos [--id ID ...] [--section 2.3] [--quality low|medium|high] [--force]
                              render the section videos in videos/ and join each into one file
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import urllib.request
import webbrowser
from pathlib import Path

from studio.config import DEFAULT_PORT, REPO_ROOT

SO_ARM_SHA = "a758567c3978dfeefe282ede0500085a48fe8f78"
ASSETS_API = f"https://api.github.com/repos/TheRobotStudio/SO-ARM100/contents/Simulation/SO101/assets?ref={SO_ARM_SHA}"
RAW = f"https://raw.githubusercontent.com/TheRobotStudio/SO-ARM100/{SO_ARM_SHA}/Simulation/SO101/assets/"


def _referenced_meshes() -> set[str]:
    import re

    urdf = (REPO_ROOT / "references" / "urdf" / "so101_new_calib.urdf").read_text(encoding="utf-8")
    return {Path(m).name for m in re.findall(r'filename="([^"]+\.stl)"', urdf)}


def setup() -> int:
    dest = REPO_ROOT / "references" / "urdf" / "assets"
    dest.mkdir(parents=True, exist_ok=True)
    need = _referenced_meshes()
    print(f"SO-101 meshes: {len(need)} referenced by the URDF -> {dest}")
    for name in sorted(need):
        out = dest / name
        if out.exists() and out.stat().st_size > 0:
            print(f"  ok   {name}")
            continue
        try:
            urllib.request.urlretrieve(RAW + urllib.request.quote(name), out)
            print(f"  got  {name} ({out.stat().st_size // 1024} KB)")
        except Exception as e:  # noqa: BLE001
            print(f"  FAIL {name}: {e}")
    print("Indexing library ...")
    return index()


def index() -> int:
    from studio.services.library import build_index

    for r in build_index():
        print(("  ok   " if r["ok"] else "  FAIL ") + json.dumps(r))
    return 0


def serve(port: int, open_browser: bool, dev: bool) -> int:
    import uvicorn

    from studio.app import create_app
    from studio.services.bridge import serve_hub_factory

    hub = serve_hub_factory()
    app = create_app(token="dev" if dev else None, port=port, dev=dev, hub_factory=hub)
    url = f"http://127.0.0.1:{port}/"
    print("Progress syncs with the Command Center hub." if hub else "Progress stays on this laptop (no hub connection).")
    if open_browser:
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    print(f"Robotics Study Studio -> {url}  (Ctrl+C to stop)")
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m studio", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("serve")
    s.add_argument("--port", type=int, default=DEFAULT_PORT)
    s.add_argument("--no-browser", action="store_true")
    s.add_argument("--dev", action="store_true")
    st = sub.add_parser("setup")
    st.add_argument("what", nargs="?", choices=["meshes", "manim"], default="meshes",
                    help="meshes (default): SO-101 meshes + library index; manim: ManimGL")
    st.add_argument("--ref", default=None, help="manim: the commit or tag to install (default: the pinned one)")
    st.add_argument("--with-videos", action="store_true",
                    help="manim: also clone 3b1b/videos for study (CC BY-NC-SA, never commit it)")
    sub.add_parser("index")
    sy = sub.add_parser("sync", help="share the programme with the Command Center hub")
    sy.add_argument("action", choices=["push", "check", "pull"])
    sy.add_argument("--dry-run", action="store_true")
    rv = sub.add_parser("render-videos")
    rv.add_argument("--id", action="append", help="a video id from videos/<book>/videos.yaml (repeatable)")
    rv.add_argument("--section", help="only the videos of this section, e.g. 2.3")
    rv.add_argument("--quality", choices=["low", "medium", "high"], default="medium")
    rv.add_argument("--force", action="store_true", help="render every scene again, even if up to date")
    args = ap.parse_args(argv)
    if args.cmd == "setup":
        if args.what == "manim":
            from studio.services import manim

            return manim.setup(args.ref or manim.PINNED_REF, args.with_videos)
        code = setup()
        print("Tip: for 3Blue1Brown's ManimGL (lesson animations) run:  studio setup manim")
        return code
    if args.cmd == "sync":
        from studio.services import sync

        return sync.cli(args.action, dry_run=args.dry_run)
    if args.cmd == "index":
        return index()
    if args.cmd == "render-videos":
        from studio.services import videos

        return videos.cli(args.id, args.section, args.quality, args.force)
    if args.cmd == "serve":
        return serve(args.port, not args.no_browser, args.dev)
    return serve(DEFAULT_PORT, True, False)


if __name__ == "__main__":
    sys.exit(main())
