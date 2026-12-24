"""No test touches the repository's own designs/: each has a folder of its own in its place."""

import pytest

from planner import store


@pytest.fixture(autouse=True)
def designs(tmp_path, monkeypatch):
    folder = tmp_path / "designs"
    monkeypatch.setattr(store, "DESIGNS", folder)
    return folder
