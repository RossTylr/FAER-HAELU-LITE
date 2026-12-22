"""The only workflow in this release. A timed action releases or replaces named commitments.

The steps, the request each step joins when it is done, the timers each step starts, what each step takes and
gives back, and what each patient draws, looked up from its figures at the door, are data (data/route.toml). The
bills and the leaving record are still written here.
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
    hold: tuple[tuple[str, str, int | str], ...]  # (pool, class, units or the draw that gives them), as written


@dataclass(frozen=True)
class Level:
    """One row of the lookup from a patient's figures at the door to what it draws, as data/route.toml gives it."""

    requires: dict[str, bool]  # each figure of the patient, and whether it must be other than nought or false
    gives: dict[str, dict[str, object]]  # each draw by name: the units it gives of each pool, as written


@dataclass(frozen=True)
class Chart:
    """The route as data/route.toml gives it: its steps, and the levels that say what each patient draws."""

    steps: tuple[Step, ...]
    levels: tuple[Level, ...]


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


def read_hold(row: list) -> tuple[str, str, int | str]:
    """One holding: the pool, the class it is held in from this step on, and its units, as a number or by draws."""
    require(isinstance(row, list) and len(row) == 3, "Holding needs [pool, class, units]")
    units = label(row[2], "units") if isinstance(row[2], str) else number(row[2], "units", 0)
    return label(row[0], "pool"), label(row[1], "class"), units


def read_step(row: dict) -> Step:
    """One step: its name, the request it joins, the timers it starts and what it takes and gives back."""
    schema(row, "name", "step", "ask hold timer")
    timers, holds = row.get("timer", []), row.get("hold", [])
    require(isinstance(timers, list), "Expected a list of timers")
    require(isinstance(holds, list), "Expected a list of holdings")
    ask = label(row["ask"], "ask") if "ask" in row else ""
    timed = tuple(read_timer(t) for t in timers)
    return Step(label(row["name"], "step"), ask, timed, tuple(read_hold(h) for h in holds))


def read_units(value: object) -> object:
    """One pool's units, as written: a whole number, a figure [whose, which] or [whose, which, index], or a
    non-empty list of these, of which the largest is drawn."""
    if isinstance(value, list) and value and isinstance(value[0], str):
        require(len(value) in (2, 3), "Figure needs [whose, which] or [whose, which, index]")
        label(value[0], "whose")
        label(value[1], "which")
        if len(value) == 3:
            number(value[2], "index", 0)
    elif isinstance(value, list) and value:
        for each in value:
            read_units(each)
    else:
        number(value, "units", 0)
    return value


def read_level(row: dict) -> Level:
    """One level: the figures a patient must have, and what a patient that has them draws."""
    schema(row, "when draw", "level")
    test, gives = row["when"], row["draw"]
    require(isinstance(test, dict) and all(isinstance(v, bool) for v in test.values()), "Expected when = {k = bool}")
    require(isinstance(gives, dict) and all(isinstance(v, dict) for v in gives.values()), "Expected draw.k = {}")
    amounts = {label(k, "draws"): {label(p, "pool"): read_units(x) for p, x in v.items()} for k, v in gives.items()}
    return Level({label(k, "figure"): v for k, v in test.items()}, amounts)


def read_route(path: Path = ROUTE) -> Chart:
    """Read the route. Requests and timers may start only the steps listed; holdings may take their units only
    from draws that all the levels give."""
    raw = read(path)
    schema(raw, "step level", "route")
    require(isinstance(raw["step"], list) and len(raw["step"]) > 0, "Expected a list of steps")
    require(isinstance(raw["level"], list) and len(raw["level"]) > 0, "Expected a list of levels")
    steps = tuple(read_step(row) for row in raw["step"])
    levels = tuple(read_level(row) for row in raw["level"])
    names = {s.name for s in steps}
    starts = {s.ask for s in steps if s.ask} | {then for s in steps for _, _, then in s.timers}
    wanted = {n for s in steps for _, _, n in s.hold if isinstance(n, str)}
    given = levels[0].gives.keys()
    require(len(names) == len(steps), "Duplicate step")
    require(starts <= names, f"No such step: {sorted(starts - names)}")
    require(all(row.gives.keys() == given for row in levels), "All levels must give the same draws")
    require(wanted <= given, f"Holdings name draws no level gives: {sorted(wanted - given)}")
    return Chart(steps, levels)


def figure(world: Plan, j: Person, whose: str, which: str, *index: int) -> int:
    """One whole-number figure of the patient or the facility, or one item of a list of such figures."""
    known = {"casualty": vars(j), "facility": vars(world)}
    require(which in known.get(whose, {}), f"No such figure: {whose} {which}")
    value = known[whose][which]
    for k in index:
        require(isinstance(value, tuple) and k < len(value), f"No such item: {whose} {which} {k}")
        value = value[k]
    return number(value, which, 0)


def units(world: Plan, j: Person, value: object) -> int:
    """One pool's units, worked out for this patient."""
    if isinstance(value, list) and isinstance(value[0], str):
        return figure(world, j, *value)
    if isinstance(value, list):
        return max(units(world, j, each) for each in value)
    return value


def drawn(world: Plan, j: Person, levels: tuple[Level, ...]) -> dict[str, dict[str, int]]:
    """What this patient draws: what the one level whose figures it has gives, in units of each pool."""
    own = vars(j)
    asked = {k for row in levels for k in row.requires}
    unknown = sorted(k for k in asked if k not in own or (own[k] is not None and not isinstance(own[k], int)))
    require(not unknown, f"No such figure of the patient: {unknown}")
    found = [row for row in levels if all(bool(own[k]) == v for k, v in row.requires.items())]
    require(len(found) == 1, f"Casualty {j.id} has the figures of {len(found)} levels; it needs exactly one")
    return {k: {p: units(world, j, x) for p, x in v.items()} for k, v in found[0].gives.items()}


def route(world: Plan, j: Person, chart: Chart) -> Route:
    """Compile the resolved needs once. The chart's steps say which timer or request starts each and what each
    takes and gives back, in the units the patient's draws give where a holding names one. Holdings of nought
    units are left out, and a pool the patient takes at no step is not given back."""
    draws = drawn(world, j, chart.levels)
    billed = bills(world, draws)
    require({s.ask for s in chart.steps if s.ask} <= billed.keys(), "Request with no bill")
    holds = {
        s.name: tuple((p, c, draws[n].get(p, 0) if isinstance(n, str) else n) for p, c, n in s.hold)
        for s in chart.steps
    }
    taken = {p for edits in holds.values() for p, c, n in edits if c != "free" and n}
    actions = {
        s.name: Action(
            tuple((p, c, n) for p, c, n in holds[s.name] if n or (c == "free" and p in taken)),
            tuple((figure(world, j, whose, which), then) for whose, which, then in s.timers),
            s.ask,
        )
        for s in chart.steps
    }
    return Route(actions, billed, onward(world, j))


def bills(world: Plan, draws: dict[str, dict[str, int]]) -> dict[str, tuple[tuple[str, int], ...]]:
    """What each request asks for, by the step it starts, from what the patient draws."""
    require({"cover", "packing"} <= draws.keys(), "The bills need draws the levels do not give")
    care, packed = draws["cover"], draws["packing"]
    n, doctor = care.get("nurse", 0), care.get("doctor", 0)
    packaging_nurse, packing_doctor = packed.get("nurse", 0), packed.get("doctor", 0)

    def bill(**amounts: int) -> tuple[tuple[str, int], ...]:
        return tuple(sorted((k, v) for k, v in amounts.items() if v))

    return {
        "operate": bill(table=1, team=1, bay=1, vent=care.get("vent", 0)),
        "admit": bill(nurse=n, doctor=doctor)
        if world.admission == "coverage"
        else bill(nurse=packaging_nurse, doctor=packing_doctor),
        "package": bill(vehicle=1, nurse=packaging_nurse - n, doctor=packing_doctor - doctor),
    }


def onward(world: Plan, j: Person) -> dict:
    """What the casualty leaves with still owed."""
    return {
        "critical": j.critical - world.settle if j.critical else 0,
        "ward": j.ward if j.critical else j.ward - world.settle,
        "repeat_after_care": j.repeat - world.settle if j.repeat is not None else None,
        "class": "critical_care" if j.critical else "stretcher",
    }
