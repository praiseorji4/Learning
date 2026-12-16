"""Worker process: evaluates YOUR week01 fk.py for the 3D overlay, isolated from the server.

Protocol: one JSON request per stdin line {"q": [[5 floats], ...]}, one JSON response per stdout line.
Modules are reloaded whenever fk.py / transforms.py change on disk, so saving in VS Code updates the
overlay without restarting anything.

Run: python -m studio.services.fk_worker <path-to-week01/code>
"""
from __future__ import annotations

import importlib
import json
import sys
import traceback
from pathlib import Path


def main() -> None:
    code_dir = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(code_dir))
    watched = [code_dir / "fk.py", code_dir / "transforms.py"]
    stamp: tuple | None = None
    fk_mod = None
    load_error: str | None = None

    import numpy as np

    def reload_if_needed():
        nonlocal stamp, fk_mod, load_error
        s = tuple(p.stat().st_mtime_ns if p.exists() else 0 for p in watched)
        if s == stamp:
            return
        stamp = s
        for name in ("fk", "transforms"):
            sys.modules.pop(name, None)
        try:
            importlib.invalidate_caches()
            fk_mod = importlib.import_module("fk")
            load_error = None
        except Exception:  # noqa: BLE001
            fk_mod = None
            load_error = traceback.format_exc(limit=3)

    def as_list(T):
        return np.asarray(T, dtype=float).tolist()

    for line in sys.stdin:
        try:
            req = json.loads(line)
            reload_if_needed()
            if fk_mod is None:
                resp = {"ok": False, "kind": "error", "error": load_error or "fk.py not found"}
            else:
                results = []
                for q in req.get("q", []):
                    q = np.asarray(q, dtype=float)
                    try:
                        frames = [as_list(T) for T in fk_mod.fk_frames(q)]
                        tool = as_list(fk_mod.fk(q))
                        results.append({"ok": True, "frames": frames, "tool": tool})
                    except NotImplementedError as e:
                        results.append({"ok": False, "kind": "todo", "error": str(e)})
                    except Exception as e:  # noqa: BLE001
                        results.append({"ok": False, "kind": "error", "error": f"{type(e).__name__}: {e}",
                                        "trace": traceback.format_exc(limit=4)})
                table = getattr(fk_mod, "DH_TABLE", None)
                resp = {"ok": True, "results": results,
                        "dh_table": [list(map(float, r)) for r in table] if table else []}
        except Exception as e:  # noqa: BLE001
            resp = {"ok": False, "kind": "error", "error": f"worker: {e}"}
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
