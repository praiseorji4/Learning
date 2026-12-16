"""Toolkit tests import ManimGL, which reads sys.argv the moment it is imported (and would choke on
pytest's own arguments). Give it a plain command line first, and skip if ManimGL isn't installed."""
import shutil
import sys

import pytest


@pytest.fixture(scope="session")
def manimlib():
    saved = sys.argv
    sys.argv = ["manimgl"]
    try:
        return pytest.importorskip("manimlib")
    finally:
        sys.argv = saved


@pytest.fixture(scope="session")
def needs_latex():
    if shutil.which("latex") is None or shutil.which("dvisvgm") is None:
        pytest.skip("LaTeX (latex + dvisvgm) not installed")
