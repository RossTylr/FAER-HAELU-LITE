"""The engine, called in this process. The one module of the app that imports it, so a reshaped engine breaks one file.

Nothing is added to the engine and nothing is written to disk. The engine's own input goes in and the record it writes
comes out. If the engine will not play an input, its own words come out in Refused. The tables it checks a facility by
are read through it too, so the forms are made from what the engine reads.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import tomllib

from engine import case, contract

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "cases"
# The engine's source as this process loaded it. A kept record is kept under this and the plan's key, and the page
# prints it beside every result.
ENGINE = sha256(b"".join(p.read_bytes() for p in sorted((ROOT / "engine").glob("*.py")))).hexdigest()


class Refused(Exception):
    """The engine will not play this input. str() is what the engine said, word for word."""


def asked(call: Callable, *given: object) -> object:
    """Call the engine. What it raises for an input it will not play (engine/case.py's own list) becomes Refused."""
    try:
        return call(*given)
    except (ValueError, TypeError, KeyError, IndexError, OSError) as exc:
        raise Refused(str(exc)) from exc


def cases() -> list[str]:
    """The name of every case in cases/, in order."""
    return sorted(p.stem for p in CASES.glob("*.toml"))


def load(name: str) -> dict:
    """The engine's input for one case, the settings it does not state filled in as the engine's case runner does."""
    return asked(case.world, CASES / f"{name}.toml")


def assumed(name: str) -> dict[tuple, object]:
    """Each setting the case does not state, by its path in the engine's input, and the value data/assumptions.toml
    gives it."""
    return dict(added(tomllib.loads((CASES / f"{name}.toml").read_text(encoding="utf-8")), load(name)))


def added(before: object, after: object, path: tuple = ()) -> Iterator[tuple[tuple, object]]:
    """Each value that after has and before does not, and the path to it."""
    if isinstance(before, dict) and isinstance(after, dict):
        for key, value in after.items():
            if key in before:
                yield from added(before[key], value, (*path, key))
            else:
                yield (*path, key), value
    elif isinstance(before, list) and isinstance(after, list):
        for n, (one, other) in enumerate(zip(before, after)):
            yield from added(one, other, (*path, n))


def world(laydown: str, facility: dict, casualties: str, casualty: list[dict]) -> dict:
    """The engine's input for a facility and a list of casualties. A hand case's own two make the case itself."""
    return dict(name=laydown if laydown == casualties else f"{laydown} against {casualties}", facility=facility,
                casualty=casualty)


def key(raw: dict) -> str:
    """The plan's own key. It covers the facility, the casualties and every data table the engine plays them by."""
    return asked(contract.resolve, raw).key()


def refusal(raw: dict) -> str:
    """What the engine says of an input it does not play; "" for one it resolves to a plan."""
    try:
        key(raw)
    except Refused as said:
        return str(said)
    return ""


def capacities(raw: dict) -> dict[str, int]:
    """The units of each resource the facility has, as the engine counts them, in the order data/pools.toml lists."""
    units = dict(asked(contract.resolve, raw).capacities)
    return {row["name"]: units[row["name"]] for row in pools()}


def pools() -> list[dict]:
    """The rows of data/pools.toml: which field of the facility counts each resource, and at what scale; and with each
    whether it is measured, its row there saying limits = false: then no request waits for it, and more of it is drawn
    than the facility has if it comes to that (ruling R18)."""
    return [row | {"measured": not row.get("limits", True)} for row in contract.pool_rows()[0]]


def measured() -> frozenset[str]:
    """The resources that are measured, and never limit."""
    return frozenset(row["name"] for row in pools() if row["measured"])


def forms() -> dict:
    """data/facility.toml: the kinds of place and the platform with the fields each carries, the figures made of staff
    points, and the levels of care."""
    return contract.facility_rows()


def play(raw: dict) -> dict:
    """Run an input to its last event and return the record. The engine reads the record back before giving it."""
    return asked(case.play, deepcopy(raw))
