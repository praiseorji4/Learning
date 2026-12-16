"""Every week.yaml must give the app plain text where it shows text.

A step like "Work down its checklist first: pre-quiz, ..." is read by YAML as a one-key mapping
(because of ": "), and the Exercises tab then crashes trying to render an object.
"""
import pytest

from studio.services.weeks import load_manifest

WEEKS = range(1, 13)


def _texts(m: dict):
    yield "title", m.get("title")
    for o in m.get("objectives") or []:
        yield "objective", o
    art = m.get("artifact") or {}
    if "description" in art:
        yield "artifact", art["description"]
    for mat in m.get("materials") or []:
        for k in ("title", "note"):
            if k in mat:
                yield f"material {k}", mat[k]
    for ex in m.get("exercises") or []:
        for k in ("id", "title", "summary"):
            if k in ex:
                yield f"exercise {k}", ex[k]
        for s in ex.get("steps") or []:
            yield f"step of {ex.get('id')}", s


@pytest.mark.parametrize("n", WEEKS)
def test_week_manifest_text_fields_are_strings(n):
    bad = [(where, v) for where, v in _texts(load_manifest(n)) if not isinstance(v, str)]
    assert bad == [], f"week {n}: quote these in week{n:02d}/week.yaml: {bad}"
