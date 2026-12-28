"""The route a plan carries, read and worked out for each patient. A timed action releases or replaces named
commitments. How each part of a route is written is in the head of data/route.toml."""

from __future__ import annotations

from dataclasses import dataclass, replace
from .contract import (Plan, Person, facility_rows, figure, label, number, pool_rows, read_when, require, schema,
                       stated, suits)

Edit = tuple[str, str, int]


@dataclass(frozen=True)
class Action:
    edits: tuple[Edit, ...] = ()
    later: tuple[tuple[int, str], ...] = ()
    ask: str = ""
    leaving: dict | None = None  # what the patient leaves with still owed, at the step it leaves at, written whole


@dataclass(frozen=True)
class Step:
    """One step, as the route gives it."""

    name: str
    ask: str
    timers: tuple[tuple[str, str, str, dict], ...]  # (whose figure, which figure, the step it starts, whom it is for)
    hold: tuple[tuple[str, str, int | str], ...]  # (pool, class, units or the draw that gives them), as written
    start: tuple[str, ...]  # (whose figure, which figure) after which each patient starts here, or () if not here
    leave: bool  # whether each patient leaves at this step, its record carrying the leaving record


@dataclass(frozen=True)
class Late:
    """A pool that opens late, as the route gives it."""

    pool: str
    holder: str  # who holds every unit of the pool until it opens
    step: str  # the step written for the holder at minute 0, when it takes the pool
    timer: tuple[str, str, str]  # (whose figure, which figure, the step written when it gives the pool back)


@dataclass(frozen=True)
class Level:
    """One row of the lookup from a patient's figures at the door to what it draws, as the route gives it."""

    requires: dict[str, bool]  # each figure of the patient, and whether it must be other than nought or false
    gives: dict[str, dict[str, object]]  # each draw by name: the units it gives of each pool, as written


@dataclass(frozen=True)
class Leave:
    """One row of the lookup from a patient's figures at the door to what it leaves with still owed."""

    requires: dict[str, bool]  # as for a level
    owed: dict[str, object]  # each field of the leaving record: a word, or units as a draw writes them
    less: dict[str, object]  # by field: the units taken off those, as a draw writes them


@dataclass(frozen=True)
class Bill:
    """What one request asks for, and under which settings, as the route gives it."""

    request: str
    setting: dict[str, str]  # each setting of the facility the bill is for, and the value it must have
    units: dict[str, int | str]  # by pool: the units asked for, or the draw that gives them, as written
    less: dict[str, int | str]  # by pool: the units taken off those, or the draw that gives them, as written


@dataclass(frozen=True)
class Chart:
    """The route, read: its steps, the levels that say what each patient draws, the bills that say what each request
    asks for, the leaves that say what each patient leaves with still owed, and the pools that open late."""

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


def read_timer(row: dict) -> tuple[str, str, str, dict]:
    """One timer: whose figure, which figure, the step it starts, and the figures a patient must have for it to run."""
    schema(row, "after then", "timer", "when")
    whose, which = read_figure(row["after"], "Timer needs after = [whose, which]")
    return whose, which, label(row["then"], "then"), read_when(row.get("when", {}))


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
    ask = label(row["ask"], "ask", "/,=") if "ask" in row else ""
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


def read_route(raw: dict) -> Chart:
    """Read the route a plan carries. A timer or a request starts each step but the first, and none leads back to a step
    already taken; each patient starts at exactly one step and leaves at exactly one; units come from draws that all the
    levels give, of pools data/pools.toml lists; every bill is for a request one of the steps asks; every leave gives
    the same fields; a pool opens late in one row at most, and no two such rows have the same holder."""
    schema(raw, "step level bill leave", "route", "late")
    for part in ("step", "level", "bill", "leave"):
        require(isinstance(raw[part], list) and len(raw[part]) > 0, f"Expected a list of {part}s")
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
    starts = {s.name: {s.ask, *(then for _, _, then, _ in s.timers)} - {""} for s in steps}  # by step: those it starts
    begun, stray = {s.name for s in steps if s.start}.union(*starts.values()), {b.request for b in billed} - asked
    written = [(p, n) for s in steps for p, _, n in s.hold]
    written += [pair for b in billed for part in (b.units, b.less) for pair in part.items()]
    wanted = {n for _, n in written if isinstance(n, str)}
    given, fields = levels[0].gives.keys(), leaves[0].owed.keys()
    pools = {p for p, _ in written} | {p for row in levels for draw in row.gives.values() for p in draw}
    unlisted = {*pools, *(row.pool for row in late)} - {row["name"] for row in pool_rows()[0]}
    require(len(names) == len(steps), "Duplicate step")
    require(begun <= names, f"No such step: {sorted(begun - names)}")
    require(not stray, f"Bills for requests no step asks: {sorted(stray)}")
    require(all(row.gives.keys() == given for row in levels), "All levels must give the same draws")
    require(wanted <= given, f"Holdings or bills name draws no level gives: {sorted(wanted - given)}")
    require(all(row.owed.keys() == fields for row in leaves), "All leaves must give the same fields")
    require(not unlisted, f"Pools data/pools.toml does not list: {sorted(unlisted)}")
    require(names <= begun, f"No timer and no request starts these steps: {sorted(names - begun)}")
    for _ in steps:  # each time, take away the steps that start none of those left: what stays never comes to an end
        starts = {name: then for name, then in starts.items() if then & starts.keys()}
    require(not starts, f"The route never ends from these steps on: {sorted(starts)}")
    return Chart(steps, levels, billed, leaves, late)


def units(world: Plan, j: Person, value: object) -> int:
    """One pool's units, worked out for this patient."""
    if isinstance(value, list) and isinstance(value[0], str):
        return figure(world, j, *value)
    if isinstance(value, list):
        return max(units(world, j, each) for each in value)
    return value


def lookup(j: Person, options: tuple[Level, ...] | tuple[Leave, ...], what: str) -> Level | Leave:
    """The one row whose figures this patient has."""
    found = [row for row in options if suits(j, row.requires)]
    require(len(found) == 1, f"Casualty {j.id} has the figures of {len(found)} {what}; it needs exactly one")
    return found[0]


def amount(world: Plan, j: Person, level: Level, pool: str, value: int | str) -> int:
    """Units of a pool as a holding or a bill writes them, worked out for this patient, whose level gives its draws.
    Unless they are written as nought the facility must have the pool, which is looked at before any figure is."""
    written = level.gives[value].get(pool, 0) if isinstance(value, str) else value
    require(written == 0 or pool in dict(world.capacities), f"{j.id} asks for {pool}, which the facility does not have")
    return units(world, j, written)


def way(j: Person, chart: Chart) -> Chart:
    """The chart as this patient goes by it: only the timers that are for it, and only the steps that these and its
    requests lead to from its first. The step it leaves at must be one of them."""
    steps = [replace(s, timers=tuple(t for t in s.timers if suits(j, t[3]))) for s in chart.steps]
    names = {s.name for s in steps if s.start}
    for _ in steps:  # each time, add the steps that those found so far start
        names |= {step for s in steps if s.name in names for step in (s.ask, *(then for _, _, then, _ in s.timers))}
    found = tuple(s for s in steps if s.name in names)
    require(any(s.leave for s in found), f"{j.id} never comes to the step it leaves at")
    return replace(chart, steps=found)


def route(world: Plan, j: Person, chart: Chart) -> Route:
    """Compile the resolved needs once, for the steps the patient comes to. The chart's steps say which timer or
    request starts each and what each takes and gives back, in the units the patient's draws give where a holding
    names one, its bills say what each request asks for, and its leaves what the patient goes on with still owed,
    carried by the step it leaves at. Holdings of nought units are left out, and a pool the patient takes at none of
    its steps is not given back. The patient starts at the step that has a start, when that figure runs out, counted
    from minute 0."""
    chart = way(j, chart)
    level = lookup(j, chart.levels, "levels")
    billed = bills(world, j, level, chart)
    owed = leaving(world, j, chart.leaves)
    holds = {s.name: tuple((p, c, amount(world, j, level, p, n)) for p, c, n in s.hold) for s in chart.steps}
    taken = {p for edits in holds.values() for p, c, n in edits if c != "free" and n}
    actions = {
        s.name: Action(
            tuple((p, c, n) for p, c, n in holds[s.name] if n or (c == "free" and p in taken)),
            tuple((figure(world, j, whose, which), then) for whose, which, then, _ in s.timers),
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


def unvisited(world: Plan, chart: Chart) -> list[str]:
    """The kinds of place the facility holds that its route takes nobody to, whoever comes: at no level of care does a
    step take any of a pool they give, as its units are written."""
    taken = {p for s in chart.steps for p, c, n in s.hold for row in chart.levels
             if c != "free" and (row.gives[n].get(p, 0) if isinstance(n, str) else n) != 0}
    rows, kinds = pool_rows()[0], {form["kind"] for form in facility_rows()["module"]}  # the platform is no such kind
    held = {row["module"] for row in rows if row["name"] in dict(world.capacities)}
    return sorted(kinds & held - {row["module"] for row in rows if row["name"] in taken})


def settled(world: Plan, setting: dict[str, str]) -> bool:
    """Whether the plan has each setting given at the value given. Only settings whose values are words choose."""
    own = vars(world)
    unknown = sorted(k for k in setting if not isinstance(own.get(k), str))
    require(not unknown, f"Bills are chosen only by settings whose values are words: {unknown}")
    return all(own[k] == v for k, v in setting.items())


def bills(world: Plan, j: Person, level: Level, chart: Chart) -> dict[str, tuple[tuple[str, int], ...]]:
    """What each request asks for: the one bill for it that the plan's settings choose, in the units the
    patient's draws give, less those it takes off. Pools that come to nought units are left out. Each pool that
    a bill names is the role it asks for."""
    found = {}
    for request in dict.fromkeys(s.ask for s in chart.steps if s.ask):
        chosen = [b for b in chart.bills if b.request == request and settled(world, b.setting)]
        require(len(chosen) == 1, f"{len(chosen)} bills for {request} under these settings; it needs exactly one")
        bill = chosen[0]
        worked = {p: amount(world, j, level, p, x) - amount(world, j, level, p, bill.less.get(p, 0))
                  for p, x in bill.units.items()}
        found[request] = tuple(sorted((p, n) for p, n in worked.items() if n > 0))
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
    return number(units(world, j, value) - units(world, j, less), f"{j.id} care still owed", 0)
