"""Spike adapter: run the engine in-process on a case file or a raw input dict and return the run record.

Calls only what the engine already exposes: engine.case.world, engine.case.play, engine.contract.resolve/digest,
engine.readback.inspect. Nothing under repo_copy/engine is edited.
"""
from __future__ import annotations
import copy
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]   # the repository root, when read in place under design/spike
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from engine.case import ASSUMPTIONS, fill, play, world  # noqa: E402
from engine.contract import digest, read, resolve  # noqa: E402
from engine.readback import inspect  # noqa: E402

CASES = REPO / "cases"
REFUSALS = (ValueError, TypeError, KeyError, IndexError)  # what engine/__main__.py itself catches


class Refused(Exception):
    """The engine would not play this input. str() is the engine's own message, verbatim."""


def load(case: str | Path) -> dict:
    """The engine's input for a case file: name, facility, casualties, with data/assumptions.toml filled in."""
    path = Path(case)
    return world(path if path.exists() else CASES / path)


def with_assumptions(raw: dict) -> dict:
    """A copy of an input dict built in the app, with the settings it lacks filled in as engine.case.world does."""
    out = copy.deepcopy({k: raw[k] for k in ("name", "facility", "casualty") if k in raw})
    fill(out, read(ASSUMPTIONS))
    return out


def key(raw: dict) -> str:
    """The cache key: the plan's own key, which covers the input and every data table it is played by."""
    try:
        return resolve(raw).key()
    except REFUSALS as exc:
        raise Refused(str(exc)) from exc


def run(raw: dict) -> dict:
    """Play the input to its last event. Returns the record {schema, input, until, events, state}."""
    try:
        return play(copy.deepcopy(raw))
    except REFUSALS as exc:
        raise Refused(str(exc)) from exc


def report(record: dict) -> dict:
    """The engine's own reading of the record (totals, intervals, waits, pressure): used only to cross-check."""
    return inspect(record, digest(record))


if __name__ == "__main__":
    import time
    for name in ("01_110.toml", "s0_110_two_bays.toml"):
        t0 = time.perf_counter()
        rec = run(load(name))
        ms = 1000 * (time.perf_counter() - t0)
        print(f"{name}: status={rec['state']['status']} until={rec['until']} events={len(rec['events'])} "
              f"keys={sorted(rec)} {ms:.1f} ms")
