"""Run one hand case to its last event and write the record. kit.toml's [engine] run calls this.

A hand case is the engine's input plus the owner's expected rows. Only the parts the engine takes are passed on,
and a setting the case does not state is taken from data/assumptions.toml. Before it is saved, the record is read
back and checked by the engine's own reader, exactly as a saved run is.
"""

from __future__ import annotations
import argparse
from pathlib import Path
import tomllib
from .contract import digest, encode, require, resolve
from .engine import execute, prepare
from .readback import inspect

ASSUMPTIONS = Path(__file__).resolve().parent.parent / "data" / "assumptions.toml"
FAR = 10**9


def fill(into: object, given: object) -> None:
    """Add each setting in given that into lacks. A list of tables takes the setting into every table."""
    if isinstance(into, list):
        for row in into:
            fill(row, given)
    elif isinstance(into, dict) and isinstance(given, dict):
        for key, value in given.items():
            if key in into:
                fill(into[key], value)
            else:
                into[key] = value


def world(path: Path) -> dict:
    case = tomllib.loads(path.read_text(encoding="utf-8"))
    raw = {k: case[k] for k in ("name", "facility", "casualty") if k in case}
    fill(raw, tomllib.loads(ASSUMPTIONS.read_text(encoding="utf-8")))
    return raw


def play(raw: dict) -> dict:
    """Run far enough to find the last event, then exactly to it, so the record ends where the run does."""
    plan = prepare(resolve(raw))
    events = execute(plan, FAR).events
    until = events[-1]["t"] if events else 0
    part = execute(plan, until)
    record = dict(schema="haelu-lite/1", input=raw, until=until, events=part.events, state=part.state)
    inspect(record, digest(record))
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("--save", type=Path, required=True)
    parser.add_argument("--setting", default="")
    a = parser.parse_args()
    try:
        require(not a.setting, f"Unsupported platform setting {a.setting}")
        a.save.write_bytes(encode(play(world(a.case))) + b"\n")
    except (ValueError, TypeError, KeyError, UnicodeError, OSError, IndexError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
