"""The only workflow in this release. A timed action releases or replaces named commitments.

The steps, the step each patient starts at and the step it leaves at, the request each step joins when it is done,
the timers each step starts, what each step takes and gives back, what each patient draws, looked up from its
figures at the door, what each request asks for, what each patient leaves with still owed, looked up the same way,
and the pools that open late and who holds each until then, are data (data/route.toml).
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
    leaving: dict | None = None  # what the patient leaves with still owed, at the step it leaves at, written whole


@dataclass(frozen=True)
class Step:
    """One step, as data/route.toml gives it."""

    name: str
    ask: str
    timers: tuple[tuple[str, str, str], ...]  # (whose figure, which figure, the step it starts)
    hold: tuple[tuple[str, str, int | str], ...]  # (pool, class, units or the draw that gives them), as written
    start: tuple[str, ...]  # (whose figure, which figure) after which each patient starts here, or () if not here
    leave: bool  # whether each patient leaves at this step, its record carrying the leaving record


@dataclass(frozen=True)
class Late:
    """A pool that opens late, as data/route.toml gives it."""

    pool: str
    holder: str  # who holds every unit of the pool until it opens
    step: str  # the step written for the holder at minute 0, when it takes the pool
    timer: tuple[str, str, str]  # (whose figure, which figure, the step written when it gives the pool back)


@dataclass(frozen=True)
class Level:
    """One row of the lookup from a patient's figures at the door to what it draws, as data/route.toml gives it."""

    requires: dict[str, bool]  # each figure of the patient, and whether it must be other than nought or false
    gives: dict[str, dict[str, object]]  # each draw by name: the units it gives of each pool, as written


@dataclass(frozen=True)
class Leave:
    """One row of the lookup from a patient's figures at the door to what it leaves with still owed, as
    data/route.toml gives it."""

    requires: dict[str, bool]  # as for a level
    owed: dict[str, object]  # each field of the leaving record: a word, or units as a draw writes them
    less: dict[str, object]  # by field: the units taken off those, as a draw writes them


@dataclass(frozen=True)
class Bill:
    """What one request asks for, and under which settings, as data/route.toml gives it."""

    request: str
    setting: dict[str, str]  # each setting of the facility the bill is for, and the value it must have
    units: dict[str, int | str]  # by pool: the units asked for, or the draw that gives them, as written
    less: dict[str, int | str]  # by pool: the units taken off those, or the draw that gives them, as written


@dataclass(frozen=True)
class Chart:
    """The route as data/route.toml gives it: its steps, the levels that say what each patient draws, the bills
    that say what each request asks for, the leaves that say what each patient leaves with still owed, and the
    pools that open late."""

    steps: tuple[Step, ...]
    levels: tuple[Level, ...]
    bills: tuple[Bill, ...]
    leaves: tuple[Leave, ...]
    late: tuple[Late, ...]


@dataclass(frozen=True)
class Route:
    actions: dict[str, Action]
    bills: dict[str, tuple[tuple[str, int], ...]]
    start: tuple[int, str]  # the minute the holder starts, and the step it starts at


def read_figure(source: object, message: str) -> tuple[str, str]:
    """One figure as written: [whose, which]."""
    require(isinstance(source, list) and len(source) == 2, message)
    return label(source[0], "whose"), label(source[1], "which")


def read_timer(row: dict) -> tuple[str, str, str]:
    """One timer: whose figure, which figure, and the step it starts."""
    schema(row, "after then", "timer")
    whose, which = read_figure(row["after"], "Timer needs after = [whose, which]")
    return whose, which, label(row["then"], "then")


def read_amount(value: object) -> int | str:
    """Units as a holding or a bill writes them: a whole number, or which of the patient's draws gives them."""
    return label(value, "units") if isinstance(value, str) else number(value, "units", 0)


def read_hold(row: list) -> tuple[str, str, int | str]:
    """One holding: the pool, the class it is held in from this step on, and its units, as a number or by draws."""
    require(isinstance(row, list) and len(row) == 3, "Holding needs [pool, class, units]")
    units = read_amount(row[2])
    return label(row[0], "pool"), label(row[1], "class"), units


def read_step(row: dict) -> Step:
    """One step: its name, the request it joins, the timers it starts, what it takes and gives back, and whether
    each patient starts here, after which figure, and whether it leaves here."""
    schema(row, "name", "step", "ask hold timer start leave")
    timers, holds, leave = row.get("timer", []), row.get("hold", []), row.get("leave", False)
    require(isinstance(timers, list), "Expected a list of timers")
    require(isinstance(holds, list), "Expected a list of holdings")
    require(isinstance(leave, bool), "Expected leave = true or false")
    ask = label(row["ask"], "ask") if "ask" in row else ""
    start = read_figure(row["start"], "Start needs [whose, which]") if "start" in row else ()
    timed = tuple(read_timer(t) for t in timers)
    return Step(label(row["name"], "step"), ask, timed, tuple(read_hold(h) for h in holds), start, leave)


def read_late(row: dict) -> Late:
    """One pool that opens late: the pool, who holds it until then, the step written when they take it at minute
    0, and the figure after which the step that gives it back is written."""
    schema(row, "pool holder step after then", "late")
    whose, which = read_figure(row["after"], "Late pool needs after = [whose, which]")
    timer = (whose, which, label(row["then"], "then"))
    late = Late(label(row["pool"], "pool"), label(row["holder"], "holder"), label(row["step"], "step"), timer)
    require(late.step != late.timer[2], f"The late pool {late.pool} needs two steps")
    return late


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


def read_when(test: object) -> dict[str, bool]:
    """The figures a patient must have for a row: each, and whether it must be other than nought or false."""
    require(isinstance(test, dict) and all(isinstance(v, bool) for v in test.values()), "Expected when = {k = bool}")
    return {label(k, "figure"): v for k, v in test.items()}


def read_level(row: dict) -> Level:
    """One level: the figures a patient must have, and what a patient that has them draws."""
    schema(row, "when draw", "level")
    test, gives = read_when(row["when"]), row["draw"]
    require(isinstance(gives, dict) and all(isinstance(v, dict) for v in gives.values()), "Expected draw.k = {}")
    amounts = {label(k, "draws"): {label(p, "pool"): read_units(x) for p, x in v.items()} for k, v in gives.items()}
    return Level(test, amounts)


def read_leave(row: dict) -> Leave:
    """One leave: the figures a patient must have, and what a patient that has them leaves with still owed, each
    field a word, or units less those taken off."""
    schema(row, "when owed", "leave", "less")
    owed, less = row["owed"], row.get("less", {})
    require(isinstance(owed, dict), "Expected owed = {field = value}")
    require(isinstance(less, dict), "Expected less = {field = units}")
    fields = {label(k, "field"): label(v, "word") if isinstance(v, str) else read_units(v) for k, v in owed.items()}
    taken = {label(k, "field"): read_units(v) for k, v in less.items()}
    stray = sorted(k for k in taken if isinstance(fields.get(k, ""), str))
    require(not stray, f"Leave takes units off fields it gives no units for: {stray}")
    return Leave(read_when(row["when"]), fields, taken)


def read_pools(value: object, field: str) -> dict[str, int | str]:
    """Units by pool, for a bill, each written as a holding writes its units."""
    require(isinstance(value, dict), f"Expected {field} = {{pool = units}}")
    return {label(p, "pool"): read_amount(x) for p, x in value.items()}


def read_bill(row: dict) -> Bill:
    """One bill: the request it is for, the settings it is for, and what it asks for."""
    schema(row, "request units", "bill", "setting less")
    setting = row.get("setting", {})
    require(isinstance(setting, dict), "Expected setting = {which = value}")
    units, less = read_pools(row["units"], "units"), read_pools(row.get("less", {}), "less")
    stray = sorted(less.keys() - units.keys())
    require(not stray, f"Bill takes units off pools it does not ask for: {stray}")
    chosen = {label(k, "setting"): label(v, "setting") for k, v in setting.items()}
    return Bill(label(row["request"], "request"), chosen, units, less)


def read_route(path: Path = ROUTE) -> Chart:
    """Read the route. Requests and timers may start only the steps listed; each patient starts at exactly one
    step and leaves at exactly one; holdings and bills may take their units only from draws that all the levels
    give; every bill must be for a request one of the steps asks; every leave must give the same fields; a pool
    opens late in one row at most, and no two such rows have the same holder."""
    raw = read(path)
    schema(raw, "step level bill leave", "route", "late")
    require(isinstance(raw["step"], list) and len(raw["step"]) > 0, "Expected a list of steps")
    require(isinstance(raw["level"], list) and len(raw["level"]) > 0, "Expected a list of levels")
    require(isinstance(raw["bill"], list) and len(raw["bill"]) > 0, "Expected a list of bills")
    require(isinstance(raw["leave"], list) and len(raw["leave"]) > 0, "Expected a list of leaves")
    require(isinstance(raw.get("late", []), list), "Expected a list of late pools")
    steps = tuple(read_step(row) for row in raw["step"])
    levels = tuple(read_level(row) for row in raw["level"])
    billed = tuple(read_bill(row) for row in raw["bill"])
    leaves = tuple(read_leave(row) for row in raw["leave"])
    late = tuple(read_late(row) for row in raw.get("late", []))
    require(sum(1 for s in steps if s.start) == 1, "Exactly one step needs start")
    require(sum(1 for s in steps if s.leave) == 1, "Exactly one step needs leave = true")
    require(len({row.holder for row in late}) == len(late), "Two late pools have the same holder")
    require(len({row.pool for row in late}) == len(late), "A pool opens late in two rows")
    names, asked = {s.name for s in steps}, {s.ask for s in steps if s.ask}
    starts = asked | {then for s in steps for _, _, then in s.timers}
    stray = {b.request for b in billed} - asked
    written = [n for s in steps for _, _, n in s.hold]
    written += [n for b in billed for n in [*b.units.values(), *b.less.values()]]
    wanted = {n for n in written if isinstance(n, str)}
    given, fields = levels[0].gives.keys(), leaves[0].owed.keys()
    require(len(names) == len(steps), "Duplicate step")
    require(starts <= names, f"No such step: {sorted(starts - names)}")
    require(not stray, f"Bills for requests no step asks: {sorted(stray)}")
    require(all(row.gives.keys() == given for row in levels), "All levels must give the same draws")
    require(wanted <= given, f"Holdings or bills name draws no level gives: {sorted(wanted - given)}")
    require(all(row.owed.keys() == fields for row in leaves), "All leaves must give the same fields")
    return Chart(steps, levels, billed, leaves, late)


def stated(world: Plan, j: Person | None, whose: str, which: str) -> object:
    """One figure of the patient or the facility, as the plan holds it. With no patient, the facility's only."""
    known = {"casualty": vars(j) if j else {}, "facility": vars(world)}
    require(which in known.get(whose, {}), f"No such figure: {whose} {which}")
    return known[whose][which]


def figure(world: Plan, j: Person | None, whose: str, which: str, *index: int) -> int:
    """One whole-number figure of the patient or the facility, or one item of a list of such figures."""
    value = stated(world, j, whose, which)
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


def lookup(j: Person, options: tuple[Level, ...] | tuple[Leave, ...], what: str) -> Level | Leave:
    """The one row whose figures this patient has: each figure the row names is other than nought or false, or
    nought or false, as the row says."""
    own = vars(j)
    asked = {k for row in options for k in row.requires}
    unknown = sorted(k for k in asked if k not in own or (own[k] is not None and not isinstance(own[k], int)))
    require(not unknown, f"No such figure of the patient: {unknown}")
    found = [row for row in options if all(bool(own[k]) == v for k, v in row.requires.items())]
    require(len(found) == 1, f"Casualty {j.id} has the figures of {len(found)} {what}; it needs exactly one")
    return found[0]


def drawn(world: Plan, j: Person, levels: tuple[Level, ...]) -> dict[str, dict[str, int]]:
    """What this patient draws: what the one level whose figures it has gives, in units of each pool."""
    level = lookup(j, levels, "levels")
    return {k: {p: units(world, j, x) for p, x in v.items()} for k, v in level.gives.items()}


def amount(draws: dict[str, dict[str, int]], pool: str, value: int | str) -> int:
    """Units of a pool as a holding or a bill writes them, worked out from what the patient draws."""
    return draws[value].get(pool, 0) if isinstance(value, str) else value


def route(world: Plan, j: Person, chart: Chart) -> Route:
    """Compile the resolved needs once. The chart's steps say which timer or request starts each and what each
    takes and gives back, in the units the patient's draws give where a holding names one, its bills say what
    each request asks for, and its leaves what the patient goes on with still owed, carried by the step it leaves
    at. Holdings of nought units are left out, and a pool the patient takes at no step is not given back. The
    patient starts at the step that has a start, when that figure runs out, counted from minute 0."""
    draws = drawn(world, j, chart.levels)
    billed = bills(world, draws, chart)
    owed = leaving(world, j, chart.leaves)
    holds = {s.name: tuple((p, c, amount(draws, p, n)) for p, c, n in s.hold) for s in chart.steps}
    taken = {p for edits in holds.values() for p, c, n in edits if c != "free" and n}
    actions = {
        s.name: Action(
            tuple((p, c, n) for p, c, n in holds[s.name] if n or (c == "free" and p in taken)),
            tuple((figure(world, j, whose, which), then) for whose, which, then in s.timers),
            s.ask,
            owed if s.leave else None,
        )
        for s in chart.steps
    }
    first = next(s for s in chart.steps if s.start)
    return Route(actions, billed, (figure(world, j, *first.start), first.name))


def opening(world: Plan, chart: Chart) -> dict[str, Route]:
    """By holder, the route of each pool that opens late, where the figure it waits on is more than nought: at
    minute 0 the holder takes every unit of the pool, held off, and when the figure runs out it gives them all back."""
    pools, found = dict(world.capacities), {}
    for row in chart.late:
        whose, which, then = row.timer
        wait = figure(world, None, whose, which)
        require(row.pool in pools, f"The late pool {row.pool} is not a pool of the plan")
        if wait:
            take = Action(((row.pool, "off", pools[row.pool]),), ((wait, then),))
            found[row.holder] = Route({row.step: take, then: Action(((row.pool, "free", 0),))}, {}, (0, row.step))
    return found


def settled(world: Plan, setting: dict[str, str]) -> bool:
    """Whether the plan has each setting given at the value given. Only settings whose values are words choose."""
    own = vars(world)
    unknown = sorted(k for k in setting if not isinstance(own.get(k), str))
    require(not unknown, f"Bills are chosen only by settings whose values are words: {unknown}")
    return all(own[k] == v for k, v in setting.items())


def bills(world: Plan, draws: dict[str, dict[str, int]], chart: Chart) -> dict[str, tuple[tuple[str, int], ...]]:
    """What each request asks for: the one bill for it that the plan's settings choose, in the units the
    patient's draws give, less those it takes off. Pools that come to nought units are left out. Each pool that
    a bill names is the role it asks for, and the plan must give a pool of that role."""
    pools = dict(world.capacities)
    found = {}
    for request in dict.fromkeys(s.ask for s in chart.steps if s.ask):
        chosen = [b for b in chart.bills if b.request == request and settled(world, b.setting)]
        require(len(chosen) > 0, "Request with no bill")
        require(len(chosen) == 1, f"More than one bill for {request}")
        bill = chosen[0]
        missing = sorted(bill.units.keys() - pools.keys())
        require(not missing, f"The bill for {request} names no such pool: {missing}")
        worked = {p: amount(draws, p, x) - amount(draws, p, bill.less.get(p, 0)) for p, x in bill.units.items()}
        found[request] = tuple(sorted((p, n) for p, n in worked.items() if n))
    return found


def leaving(world: Plan, j: Person, leaves: tuple[Leave, ...]) -> dict:
    """What the patient leaves with still owed: each field that the one leave whose figures it has gives."""
    row = lookup(j, leaves, "leaves")
    return {k: owing(world, j, v, row.less.get(k, 0)) for k, v in row.owed.items()}


def owing(world: Plan, j: Person, value: object, less: object) -> object:
    """One field of the leaving record, worked out for this patient: a word as written, or the units written less
    those taken off. A field read from a figure the patient does not have is left empty."""
    if isinstance(value, str):
        return value
    if isinstance(value, list) and isinstance(value[0], str) and stated(world, j, *value[:2]) is None:
        return None
    return units(world, j, value) - units(world, j, less)
