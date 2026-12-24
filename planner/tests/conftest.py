"""No test touches the repository's own designs/ or streams/: each has folders of its own in their place."""

import pytest

from planner import store


@pytest.fixture(autouse=True)
def designs(tmp_path, monkeypatch):
    folder = tmp_path / "designs"
    monkeypatch.setattr(store, "DESIGNS", folder)
    return folder


@pytest.fixture(autouse=True)
def streams(tmp_path, monkeypatch):
    folder = tmp_path / "streams"
    monkeypatch.setattr(store, "STREAMS", folder)
    return folder
