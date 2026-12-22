"""The only workflow in this release. A timed action releases or replaces named commitments.

The steps, the request each step joins when it is done, the timers each step starts and the place
holdings (which place each step takes or gives back, and in which class) are data (data/route.toml).
The other holdings, the bills and the leaving record are still written here.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from .contract import Plan, Person, label, number, read, require, schema

Edit = tuple[str, str, int]
ROUTE = Path(__file__).resolve().parent.parent / "data" / "route.toml"


@dataclass(frozen=True)
class Action:
    edits: tuple[Edit, ...] = ()
    later: tuple[tuple[int, str], ...] = ()
    ask: str = ""


@dataclass(frozen=True)
class Step:
    """One step, as data/route.toml gives it."""

    name: str
    ask: str
    timers: tuple[tuple[str, str, str], ...]  # (whose figure, which figure, the step it starts)
    hold: tuple[Edit, ...]  # the place holdings it changes, as written: (pool, class, units)


@dataclass(frozen=True)
class Route:
    actions: dict[str, Action]
    bills: dict[str, tuple[tuple[str, int], ...]]
    onward: dict


def read_timer(row: dict) -> tuple[str, str, str]:
    """One timer: whose figure, which figure, and the step it starts."""
    schema(row, "after then", "timer")
    source = row["after"]
    require(isinstance(source, list) and len(source) == 2, "Timer needs after = [whose, which]")
    return label(source[0], "whose"), label(source[1], "which"), label(row["then"], "then")


def read_hold(row: list) -> Edit:
    """One place holding: the pool, the class it is held in from this step on, and the units."""
    require(isinstance(row, list) and len(row) == 3, "Holding needs [pool, class, units]")
    return label(row[0], "pool"), label(row[1], "class"), number(row[2], "units", 0)


def read_route(path: Path = ROUTE) -> tuple[Step, ...]:
    """Read the route's steps. Requests and timers may start only the steps listed."""
    raw = read(path)
    schema(raw, "step", "route")
    require(isinstance(raw["step"], list) and len(raw["step"]) > 0, "Expected a list of steps")
    found = []
    for row in raw["step"]:
        schema(row, "name", "step", "ask hold timer")
        timers, holds = row.get("timer", []), row.get("hold", [])
        require(isinstance(timers, list), "Expected a list of timers")
        require(isinstance(holds, list), "Expected a list of holdings")
        ask = label(row["ask"], "ask") if "ask" in row else ""
        timed = tuple(read_timer(t) for t in timers)
        found.append(Step(label(row["name"], "step"), ask, timed, tuple(read_hold(h) for h in holds)))
    names = {s.name for s in found}
    starts = {s.ask for s in found if s.ask} | {then for s in found for _, _, then in s.timers}
    require(len(names) == len(found), "Duplicate step")
    require(starts <= names, f"No such step: {sorted(starts - names)}")
    return tuple(found)


def delay(world: Plan, j: Person, whose: str, which: str) -> int:
    """Minutes until a timer runs out: a whole-number figure of the casualty or the facility."""
    known = {"casualty": vars(j), "facility": vars(world)}
    require(which in known.get(whose, {}), f"No such figure: {whose} {which}")
    return number(known[whose][which], which, 0)


def route(world: Plan, j: Person, sequence: tuple[Step, ...]) -> Route:
    """Compile the resolved needs once. The route's steps say which timer or request starts each, and which
    place holdings each changes; the holdings still written here follow those, in one change."""
    holds, billed = holdings(world, j), bills(world, j)
    require(holds.keys() <= {s.name for s in sequence}, "Holdings for a step not in the route")
    require({s.ask for s in sequence if s.ask} <= billed.keys(), "Request with no bill")
    actions = {
        s.name: Action(
            s.hold + holds.get(s.name, ()),
            tuple((delay(world, j, whose, which), then) for whose, which, then in s.timers),
            s.ask,
        )
        for s in sequence
    }
    return Route(actions, billed, onward(world, j))


def draws(world: Plan, j: Person) -> tuple[int, int, int, int]:
    """Nurse points, doctor points for cover and for packaging, and nurse points for packaging."""
    n = world.nursing[2 if j.vent else 1 if j.critical else 0]
    doctor, packing = world.medical if j.vent else (0, 0)
    return n, doctor, packing, n if j.vent else max(n, world.pack_points)


def holdings(world: Plan, j: Person) -> dict[str, tuple[Edit, ...]]:
    """What each step takes and gives back besides its place holdings, which the route's steps give.
    Extra units at a handoff are increments."""
    n, doctor, packing, packaging_nurse = draws(world, j)
    vent = (("vent", "reserved", 1),) if j.vent else ()
    active = (("vent", "working", 1),) if j.vent else ()
    release = (("vent", "free", 0),) if j.vent else ()

    def staff(nurse: int, doc: int) -> tuple[Edit, ...]:
        return (("nurse", "working", nurse),) + ((("doctor", "working", doc),) if doc else ())

    return {
        "operate": vent,
        "finished": active,
        "admit": staff(n, doctor),
        "package": staff(packaging_nurse, packing),
        "handover": staff(n, doctor),
        "exit": (("nurse", "free", 0),) + release + ((("doctor", "free", 0),) if j.vent else ()),
    }


def bills(world: Plan, j: Person) -> dict[str, tuple[tuple[str, int], ...]]:
    """What each request asks for, by the step it starts."""
    n, doctor, packing, packaging_nurse = draws(world, j)

    def bill(**amounts: int) -> tuple[tuple[str, int], ...]:
        return tuple(sorted((k, v) for k, v in amounts.items() if v))

    return {
        "operate": bill(table=1, team=1, bay=1, vent=int(j.vent)),
        "admit": bill(nurse=n, doctor=doctor)
        if world.admission == "coverage"
        else bill(nurse=packaging_nurse, doctor=packing),
        "package": bill(vehicle=1, nurse=packaging_nurse - n, doctor=packing - doctor),
    }


def onward(world: Plan, j: Person) -> dict:
    """What the casualty leaves with still owed."""
    return {
        "critical": j.critical - world.settle if j.critical else 0,
        "ward": j.ward if j.critical else j.ward - world.settle,
        "repeat_after_care": j.repeat - world.settle if j.repeat is not None else None,
        "class": "critical_care" if j.critical else "stretcher",
    }
