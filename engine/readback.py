"""Read a journal, verify its claims and integrate only the written intervals.

The reader names no step. The route (data/route.toml) says which step each casualty starts at, which step it leaves at,
which steps join a request once done and which a granted request starts, which timers each step starts, and which steps
are written at minute 0, before anything else, for whoever holds a pool that opens late. Each casualty starts at the
case's own arrival minute.
"""
# The rules held here are those every record must keep, whatever its route says (the owner's ruling R21). Nothing is
# held twice and no pool that limits is overdrawn (change). A holding is given back only by whoever has it (change), and
# not kept by anybody who has no step still to come (summed). Each line is served in its order (grant). Whatever falls
# due is written on its minute (read_action, read_minute, summed). No request that could be met is left waiting, and
# each barrier gives its true cause (read_minute). A pool that is measured never limits (ruling R18): it may be drawn
# beyond what there is (change), no request waits for it and no barrier names it (join), and what it was short is
# counted (stood, sums). What a step asks for, what it takes and what a casualty leaves with are read as the record
# writes them: the pins and the hand cases hold those.

from __future__ import annotations
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from heapq import heapify, heappop, heappush
from itertools import groupby, pairwise
from pathlib import Path
from .contract import Person, Plan, label, read, require, resolve, digest, number, loads, schema, encode

ROUTE = Path(__file__).resolve().parent.parent / "data" / "route.toml"
# what a resource may be doing; what is free nobody holds
STATES = ("working", "reserved", "blocked", "turnaround", "off", "free")


@dataclass(frozen=True)
class Roles:
    """The steps the reader must tell apart, by name, as data/route.toml gives them."""

    first: str  # the step each casualty starts at, at the minute the case says it arrives
    last: str  # the step at which each casualty leaves; its record carries the leaving record
    asks: dict[str, str]  # by step after which the casualty joins a request: the request, named as the step it starts
    late: tuple[tuple[str, str, tuple[str, str, str]], ...]  # (step, holder, timer) for each pool that opens late
    timers: dict[str, list]  # by step, each timer it starts: (whose figure, which figure, the step it starts)


def tables(value: object, what: str) -> list[dict]:
    """The rows the route writes of one kind."""
    require(isinstance(value, list) and all(isinstance(row, dict) for row in value), f"Expected a list of {what}")
    return value


def timer(row: dict) -> tuple[str, str, str]:
    """One timer as the route writes it: the figure [whose, which] it runs for, and the step it starts."""
    after = row.get("after")
    require(isinstance(after, list) and len(after) == 2, "after needs [whose, which]")
    return label(after[0], "whose"), label(after[1], "which"), label(row.get("then"), "then")


def roles(path: Path = ROUTE) -> Roles:
    """The roles of the route's steps: exactly one step has a start and exactly one has leave = true. A pool that opens
    late has two steps of its own: the one it is shut at, and the one its timer starts."""
    raw = read(path)
    steps, opens = tables(raw.get("step"), "steps"), tables(raw.get("late", []), "late pools")
    first = [s for s in steps if "start" in s]
    last = [s for s in steps if s.get("leave") is True]
    require(len(first) == 1 and len(last) == 1, "The route needs one step with a start and one with leave = true")
    timers = {label(s.get("name"), "step"): [timer(x) for x in tables(s.get("timer", []), "timers")] for s in steps}
    asks = {s["name"]: label(s["ask"], "ask", "/,=") for s in steps if "ask" in s}
    starts = {*asks.values(), *(then for each in timers.values() for _, _, then in each)}
    require(starts <= timers.keys(), f"No such step: {sorted(starts - timers.keys())}")
    late = tuple((label(r.get("step"), "step"), label(r.get("holder"), "holder"), timer(r)) for r in opens)
    timers |= {step: [opened] for step, _, opened in late} | {opened[2]: [] for _, _, opened in late}
    require(len(timers) == len(steps) + 2 * len(late), "A step is written twice")
    return Roles(first[0]["name"], last[0]["name"], asks, late, timers)


def figure(plan: Plan, j: Person | None, whose: str, which: str) -> int:
    """One whole-number figure of a casualty or of the facility, as the route names it."""
    known = {"casualty": vars(j) if j else {}, "facility": vars(plan)}
    require(which in known.get(whose, {}), f"No such figure: {whose} {which}")
    return number(known[whose][which], which, 0)


@dataclass
class Holdings:
    """Summing spans: what is spare of each resource, who has what of it and since when, the spans and loads so far."""

    free: dict[str, int]  # below nought where more is held of a measured resource than there is
    measured: tuple[str, ...]  # the resources no request waits for: only of these may more be held than there is
    owners: dict[str, dict[str, list]]
    starts: dict[tuple[str, str], int]
    spans: defaultdict[tuple[str, str], list]
    loads: defaultdict[str, Counter]  # by resource: its unit-minutes "spare" and "short", and its "peak" drawn at once


def close(holdings: Holdings, key: str, who: str, stop: int) -> None:
    """The span of what who has of key, written up to stop; joined to the last one where it carries straight on."""
    old, start = holdings.owners[key].get(who), holdings.starts.get((key, who))
    if old is None or stop <= start:
        return
    spans = holdings.spans[key, who]
    if spans and spans[-1][1] == start and spans[-1][2:] == old:
        spans[-1][1] = stop
    else:
        spans.append([start, stop, *old])


def change(holdings: Holdings, pid: str, t: int, changes: list) -> None:
    """Each change an event writes: what pid had is written up to t and given back, and what it now has is taken."""
    require(len({key for key, _, _ in changes}) == len(changes), "Resource named twice in one event")
    for key, mode, n in changes:
        require(key in holdings.owners and mode in STATES, "Unknown resource or state")
        require((number(n, key, 0) == 0) == (mode == "free"), "Units of nought held, or units of what is free")
        old = holdings.owners[key].get(pid)
        if old == [mode, n]:
            continue
        close(holdings, key, pid, t)
        if old:
            holdings.free[key] += old[1]
        if mode == "free":
            require(bool(old), "Wrong owner on release")
            del holdings.owners[key][pid]
        else:
            holdings.free[key] -= n
            require(holdings.free[key] >= 0 or key in holdings.measured, "Resource overdraw")
            holdings.owners[key][pid] = [mode, n]
            holdings.starts[key, pid] = t


def stood(holdings: Holdings, start: int, end: int) -> None:
    """From start to end everything stood as it is: what was spare of each resource, what was held beyond what there is,
    and the most drawn at once. What is off is held, and so is not spare, but nobody draws it."""
    for key, left in holdings.free.items():
        load = holdings.loads[key]
        load["spare"] += max(left, 0) * (end - start)
        load["short"] += max(-left, 0) * (end - start)
        load["peak"] = max(load["peak"], sum(n for mode, n in holdings.owners[key].values() if mode != "off"))


def sums(holdings: Holdings, caps: dict[str, int], until: int) -> tuple[dict, dict, list]:
    """Every holding written up to the cutoff; each resource's minutes by mode, which less those short must come to what
    there is; and of each measured resource those present, the most drawn at once and the shortfall."""
    for pool in holdings.owners:
        for owner in holdings.owners[pool]:
            close(holdings, pool, owner, until)
    for pool, by in holdings.owners.items():
        for who, held in by.items():
            counted = [span[1:] for span in holdings.spans[pool, who][-1:]] == [[until, *held]]
            require(counted or holdings.starts[pool, who] == until, "A holding still open is not counted to the end")
    totals = {k: dict.fromkeys(STATES, 0) | {"free": holdings.loads[k]["spare"]} for k in caps}
    intervals = []
    for (pool, who), spans in sorted(holdings.spans.items()):
        require(all(a[1] < b[0] or a[2:] != b[2:] for a, b in pairwise(spans)), "One holding written as two")
        for start, end, mode, n in spans:
            totals[pool][mode] += (end - start) * n
            intervals.append([pool, who, start, end, mode, n])
    for k, row in totals.items():
        require(sum(row.values()) == caps[k] * until + holdings.loads[k]["short"], "Capacity balance")
    loads = {k: holdings.loads[k] for k in holdings.measured}
    measured = {k: dict(present=caps[k], peak_drawn=v["peak"], shortfall=v["short"]) for k, v in loads.items()}
    return totals, measured, intervals


@dataclass
class Queues:
    """Keeping queues: who waits in each line and for what, what holds each line up and since, and every wait."""

    lines: defaultdict[str, list]
    bills: dict[str, dict]  # what each line waits for: what it costs, less what is measured
    causes: dict[str, list]
    since: dict[str, int]
    pressure: list[list]
    waits: list[list]


def feasible(queues: Queues, holdings: Holdings) -> list:
    """The head of each line, with the line, where all that the line waits for is spare."""
    spare = holdings.free
    return [(w[0], k) for k, w in queues.lines.items() if w and all(spare[r] >= n for r, n in queues.bills[k].items())]


def join(queues: Queues, e: dict, j: Person, plan: Plan, t: int, ask: str) -> None:
    """The patient joins the line the event asks for, ranked as the plan orders lines, and by the minute of asking.
    The line is the request the route gives the step, then what it costs: each resource by name, in order, and units."""
    line = label(e["join"], "line")
    name, _, cost = line.partition("/")
    asked = sorted(item.partition("=") for item in cost.split(",") if item)
    bill = {k: int(n) for k, _, n in asked if n.isdecimal() and len(n) < 16}  # a longer number int() may not read
    require(name == ask and bill.keys() <= dict(plan.capacities).keys() and all(bill.values()), "Wrong queue")
    require(line == f"{name}/{','.join(f'{k}={n}' for k, n in bill.items())}", "A line not written as its cost is")
    queues.bills[line] = {k: n for k, n in bill.items() if k not in plan.measured}
    rank = 0 if plan.queue == "age" else j.priority
    heappush(queues.lines[line], (rank, t, e["who"], name))


def grant(queues: Queues, holdings: Holdings, e: dict, t: int) -> None:
    """The grant goes to the first in rank order of the heads that can now be met: off its line, and its wait kept."""
    eligible = feasible(queues, holdings)
    require(bool(eligible), "Unfunded grant")
    (_, since_at, winner, phase), line = min(eligible)
    require((winner, phase, line) == (e["who"], e["event"], e["take"]), "Queue order or grant owner")
    heappop(queues.lines[line])
    queues.waits.append([e["who"], line, since_at, t, False])


def held_up(queues: Queues, holdings: Holdings, t: int) -> list:
    """What holds each waiting line up at minute t, by resource and who has it: each line whose causes change."""
    changes = []
    for key in sorted(queues.lines):
        why = []
        if queues.lines[key]:
            for pool, n in queues.bills[key].items():
                if n > holdings.free[pool]:
                    held = [[p, *v] for p, v in sorted(holdings.owners[pool].items())]
                    why.append([pool, n, holdings.free[pool], held])
        if why != queues.causes.get(key, []):
            changes.append([key, why])
            if key in queues.causes:
                queues.pressure.append([key, queues.since[key], t, queues.causes.pop(key)])
            if why:
                queues.causes[key] = why
                queues.since[key] = t
    return changes


def still_waiting(queues: Queues, until: int) -> list:
    """At the cutoff: each cause still standing is kept up to it, and each patient still waiting is a wait up to it."""
    for key, v in sorted(queues.causes.items()):
        queues.pressure.append([key, queues.since[key], until, v])
    pending = []
    for key, w in sorted(queues.lines.items()):
        for _, start, who, what in sorted(w):
            queues.waits.append([who, key, start, until, True])
            pending.append([start, what, who])
    return pending


@dataclass
class Reading:
    """Reading events: what they are read against, what falls due or opens next, holdings, queues, minutes so far."""

    plan: Plan
    route: Roles
    jobs: dict[str, Person]
    due: list[tuple[int, str, str]]
    opening: list[tuple[int, str, str]]
    holdings: Holdings
    queues: Queues
    seq: int
    people: dict[str, dict]


def observe(plan: Plan, events: list[dict], until: int) -> tuple[dict, dict]:
    """Read a record's events up to the cutoff against its plan, and sum only what they write: report and checkpoint."""
    number(until, "cutoff", 0)
    require(type(events) is list and all(type(e) is dict for e in events), "Expected event list")
    route = roles()
    jobs = {j.id: j for j in plan.people}
    due = [(j.entry, route.first, pid) for pid, j in jobs.items()]  # the case's own arrival minute, not a route figure
    heapify(due)
    opening = sorted((0, step, who) for step, who, (whose, which, _) in route.late if figure(plan, None, whose, which))
    holdings = Holdings(dict(plan.capacities), plan.measured, {k: {} for k, _ in plan.capacities}, starts={},
                        spans=defaultdict(list), loads=defaultdict(Counter))
    queues = Queues(defaultdict(list), bills={}, causes={}, since={}, pressure=[], waits=[])
    r = Reading(plan, route, jobs, due, opening, holdings, queues, seq=0, people={})
    last = -1
    for t, group in groupby(events, key=lambda e: e["t"]):
        require(type(t) is int and last < t <= until, "Invalid journal clock")
        stood(holdings, max(last, 0), t)
        last = t
        read_minute(r, t, group)
    stood(holdings, max(last, 0), until)
    return summed(r, until)


def read_minute(r: Reading, t: int, group: Iterable[dict]) -> None:
    """Every event of minute t in order. By its end nothing is due or able to begin; the barriers give each cause."""
    barriers = []
    for e in group:
        number(e["t"], "event minute", 0)
        r.seq += 1
        require(type(e["seq"]) is int and e["seq"] == r.seq, "Event sequence")
        if e["event"] == "barrier":
            schema(e, "seq t event line missing", "barrier")
            barriers.append([e["line"], e["missing"]])
            continue
        require(not barriers, "Late action")
        read_action(r, e, t)
    require(not r.opening and (not r.due or r.due[0][0] > t), "Unsettled due item")
    require(not feasible(r.queues, r.holdings), "Feasible request left waiting")
    changes = held_up(r.queues, r.holdings, t)
    require(changes == barriers and (not barriers or encode(changes) == encode(barriers)),
            "Missing cause or wrong blocking holder")


def read_action(r: Reading, e: dict, t: int) -> None:
    """One action, as it falls due or as the next grant; what falls due from it is what the route's timers say."""
    what, route = e["event"], r.route
    schema(e, "seq t event changes join take who" + (" onward" if what == route.last else ""), "action")
    pid, j = e["who"], r.jobs.get(e["who"])
    if what in route.asks.values():
        require(not r.opening and (not r.due or r.due[0][0] > t), "Dispatch before due items")
        grant(r.queues, r.holdings, e, t)
    else:
        expect = r.opening.pop(0) if r.opening else heappop(r.due) if r.due else None
        require(e["take"] == "" and expect == (t, what, pid), "Missing or mistimed event")
    for whose, which, then in route.timers[what]:
        heappush(r.due, (t + figure(r.plan, j, whose, which), then, pid))
    if j is not None:
        if what == route.first:
            r.people[pid] = {"times": {}}
        r.people[pid]["times"][what] = t
        if what == route.last:
            r.people[pid]["onward"] = e["onward"]
    change(r.holdings, pid, t, e["changes"])
    if what in route.asks:
        join(r.queues, e, j, r.plan, t, route.asks[what])
    else:
        require(e["join"] == "", "Unexpected queue")


def summed(r: Reading, until: int) -> tuple[dict, dict]:
    """At the cutoff: what still waits, each resource's minutes, each patient's waits; the report and the checkpoint."""
    require(not r.opening and (not r.due or r.due[0][0] > until), "Truncated history")
    pending = still_waiting(r.queues, until)
    totals, measured, intervals = sums(r.holdings, dict(r.plan.capacities), until)
    for pid, line, a, b, current in r.queues.waits:
        person = r.people[pid]
        person.setdefault("wait", {})[line.split("/")[0]] = b - a
        if current:
            person["open"] = line
    exited = sum(r.route.last in p["times"] for p in r.people.values())
    active = sum(r.route.last not in p["times"] for p in r.people.values())
    require(len(r.people) == active + exited == sum(j.entry <= until for j in r.jobs.values()), "Person balance")
    status = "pending" if r.due else "locked" if pending else "drained"
    coming = {who for _, _, who in (*pending, *r.due)}  # whoever has a step still to come
    require(all(by.keys() <= coming for by in r.holdings.owners.values()), "A holding is never released")
    state = dict(schema=1, world=r.plan.key(), time=until, seq=r.seq, held=r.holdings.owners, waiting=sorted(pending),
                 blocked=r.queues.causes, due=[list(d) for d in sorted(r.due)], status=status)
    report = dict(until=until, status=status, entered=len(r.people), exited=exited, inside=active, totals=totals,
                  measured=measured, people=r.people, intervals=intervals, waits=r.queues.waits,
                  pressure=r.queues.pressure, wait_total=sum(end - start for _, _, start, end, _ in r.queues.waits))
    return report, state


def inspect(record: dict, pin: str) -> dict:
    require(digest(record) == pin, "Wrong record digest")
    schema(record, "schema input until events state", "record")
    require(record["schema"] == "haelu-lite/1", "Record version")
    report, state = observe(resolve(record["input"]), record["events"], record["until"])
    require(digest(state) == digest(record["state"]), "Checkpoint disagrees with written events")
    return report


def open_record(path: Path, pin: str) -> dict:
    return inspect(loads(path.read_bytes()), pin)
