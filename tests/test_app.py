"""Smoke test: the Streamlit app starts and each tab renders without error."""
import glob
import os

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
pytestmark = pytest.mark.skipif(
    not glob.glob(os.path.join(ROOT, "data", "map", "*.map")),
    reason="no maps in data/map")


def test_app_runs_without_exceptions():
    at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=60)
    at.run()
    assert not at.exception
    assert len(at.tabs) == 3
