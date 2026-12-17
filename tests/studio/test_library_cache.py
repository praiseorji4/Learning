"""references/library.yaml is parsed once and re-read only when it changes: one lesson list used to parse it
42 times (about 2 s), enough to time out the Lessons page under load."""
import os

from studio.services import library


def test_library_yaml_is_parsed_once_until_the_file_changes(tmp_path, monkeypatch):
    f = tmp_path / "library.yaml"
    f.write_text("books:\n  - {id: craig, title: Craig}\n")
    monkeypatch.setattr(library, "LIB_YAML", f)
    calls = []
    real = library.yaml.safe_load
    monkeypatch.setattr(library.yaml, "safe_load", lambda s: calls.append(1) or real(s))
    a = library._load_yaml()
    b = library._load_yaml()
    assert a == b and len(calls) == 1
    a["books"].append({"id": "mutated"})  # a caller changing its copy never changes the cache
    assert [x["id"] for x in library._load_yaml()["books"]] == ["craig"]
    f.write_text("books:\n  - {id: mr, title: Modern Robotics}\n")
    st = f.stat()
    os.utime(f, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000_000))
    assert [x["id"] for x in library._load_yaml()["books"]] == ["mr"] and len(calls) == 2
