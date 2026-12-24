"""Read a journal, verify its claims and integrate only the written intervals.

The reader names no step. The route (data/route.toml) says which step each casualty starts at, which step it leaves at,
which steps join a request once done and which a granted request starts, and which steps are written at minute 0,
before anything else, for whoever holds a pool that opens late. Each casualty starts at the case's own arrival minute.
"""

from __future__ import annotations
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from heapq import heapify, heappop, heappush
from itertools import groupby
from pathlib import Path
from .contract import Person, Plan, label, read, require, resolve, digest, number, loads, schema, encode
from .laws import request, check_action

ROUTE = Path(__file__).resolve().parent.parent / "data" / "route.toml"


@dataclass(frozen=True)
class Roles:
    """The steps the reader must tell apart, by name, as data/route.toml gives them."""

    first: str  # the step each casualty starts at, at the minute the case says it arrives
    last: str  # the step at which each casualty leaves; its record carries the leaving record
    asks: frozenset[str]  # the steps after which the casualty joins a request
    granted: frozenset[str]  # the steps a granted request starts, each named as its request is
    late: tuple[tuple[str, str, tuple[str, str]], ...]  # (step, holder, figure) for each pool that opens late


def pair(value: object, what: str) -> tuple[str, str]:
    """One figure as the route writes it: [whose, which]."""
    require(isinstance(value, list) and len(value) == 2, f"{what} needs [whose, which]")
    return label(value[0], "whose"), label(value[1], "which")


def roles(path: Path = ROUTE) -> Roles:
    """The roles of the route's steps: exactly one step has a start and exactly one has leave = true."""
    raw = read(path)
    steps, opens = raw.get("step"), raw.get("late", [])
    require(isinstance(steps, list) and all(isinstance(s, dict) for s in steps), "Expected a list of steps")
    require(isinstance(opens, list) and all(isinstance(r, dict) for r in opens), "Expected a list of late pools")
    first = [s for s in steps if "start" in s]
    last = [s for s in steps if s.get("leave") is True]
    require(len(first) == 1 and len(last) == 1, "The route needs one step with a start and one with leave = true")
    asks = {label(s.get("name"), "step"): label(s["ask"], "ask") for s in steps if "ask" in s}
    shut = tuple(
        (label(r.get("step"), "step"), label(r.get("holder"), "holder"), pair(r.get("after"), "after")) for r in opens
    )
    begin, end = label(first[0].get("name"), "step"), label(last[0].get("name"), "step")
    return Roles(begin, end, frozenset(asks), frozenset(asks.values()), shut)


def figure(plan: Plan, j: Person | None, whose: str, which: str) -> int:
    """One whole-number figure of a casualty or of the facility, as the route names it."""
    known = {"casualty": vars(j) if j else {}, "facility": vars(plan)}
    require(which in known.get(whose, {}), f"No such figure: {whose} {which}")
    return number(known[whose][which], which, 0)


@dataclass
class Holdings:
    """Summing spans: what is spare of each resource, who has what of it and from what minute, and the spans so far."""

    free: dict[str, int]
    owners: dict[str, dict[str, list]]
    starts: dict[tuple[str, str], int]
    spans: defaultdict[tuple[str, str], list]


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
    for key, mode, n in changes:
        number(n, key, 0)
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
            require(holdings.free[key] >= 0, "Resource overdraw")
            holdings.owners[key][pid] = [mode, n]
            holdings.starts[key, pid] = t


def sums(holdings: Holdings, caps: dict[str, int], until: int) -> tuple[dict, list]:
    """Every holding written up to the cutoff, and each resource's minutes by mode: what no span covers is spare."""
    for pool in holdings.owners:
        for owner in holdings.owners[pool]:
            close(holdings, pool, owner, until)
    totals = {k: dict(working=0, reserved=0, blocked=0, turnaround=0, off=0, free=v * until) for k, v in caps.items()}
    intervals = []
    for (pool, who), spans in sorted(holdings.spans.items()):
        for start, end, mode, n in spans:
            minutes = (end - start) * n
            totals[pool][mode] += minutes
            totals[pool]["free"] -= minutes
            intervals.append([pool, who, start, end, mode, n])
    for k, row in totals.items():
        require(min(row.values()) >= 0 and sum(row.values()) == caps[k] * until, "Capacity balance")
    return totals, intervals


@dataclass
class Queues:
    """Keeping queues: who waits in each line, what each line costs, what holds each line up and since, every wait."""

    lines: defaultdict[str, list]
    bills: dict[str, dict]
    causes: dict[str, list]
    since: dict[str, int]
    pressure: list[list]
    waits: list[list]
    points: tuple[str, ...]  # the resources counted in points, which ruling R17 does not cover


def ahead(queues: Queues, holdings: Holdings, line: str) -> list:
    """What holds the head of a line back though its whole cost is spare (ruling R17): each resource, points aside, that
    a head ranked above it asks for too, and who. Until R18 is built, a head lacking only points holds nobody back."""
    asked = defaultdict(list)
    for other, waiting in queues.lines.items():
        if waiting and waiting[0][0] < queues.lines[line][0][0]:
            bill = queues.bills[other]
            lacks = {r for r, n in bill.items() if n > holdings.free[r]}
            if lacks.difference(queues.points) or not lacks and ahead(queues, holdings, other):
                for r in set(bill).difference(queues.points):
                    asked[r].append([waiting[0][2], "waiting", bill[r]])
    return [[r, n, holdings.free[r], sorted(asked[r])] for r, n in queues.bills[line].items() if r in asked]


def feasible(queues: Queues, holdings: Holdings) -> list:
    """The head of each line whose whole cost is spare and that nobody ahead holds back, with its line."""
    spare = holdings.free
    return [(w[0], k) for k, w in queues.lines.items() if w and all(spare[r] >= n for r, n in queues.bills[k].items())
            and not ahead(queues, holdings, k)]


def join(queues: Queues, e: dict, j: Person, plan: Plan, t: int) -> None:
    """The patient joins the line the event asks for, ranked as the plan orders lines, and by the minute of asking."""
    line, bill = request(e["event"], j, plan)
    require(line == e["join"], "Wrong queue")
    queues.bills[line] = bill
    rank = 0 if plan.queue == "age" else j.priority
    heappush(queues.lines[line], (rank, t, e["who"], line.split("/")[0]))


def grant(queues: Queues, holdings: Holdings, e: dict, t: int) -> None:
    """The grant goes to the first feasible head in rank order: off its line, and its wait kept."""
    eligible = feasible(queues, holdings)
    require(bool(eligible), "Unfunded grant")
    (_, since_at, winner, phase), line = min(eligible)
    require((winner, phase, line) == (e["who"], e["event"], e["take"]), "Queue order or grant owner")
    heappop(queues.lines[line])
    queues.waits.append([e["who"], line, since_at, t, False])


def held_up(queues: Queues, holdings: Holdings, t: int) -> list:
    """What holds each waiting line up at minute t, by resource and who has it or is ahead: each whose causes change."""
    changes = []
    for key in sorted(queues.lines):
        why = []
        if queues.lines[key]:
            for pool, n in queues.bills[key].items():
                if n > holdings.free[pool]:
                    held = [[p, *v] for p, v in sorted(holdings.owners[pool].items())]
                    why.append([pool, n, holdings.free[pool], held])
            why = why or ahead(queues, holdings, key)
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
    opening = sorted((0, step, who) for step, who, after in route.late if figure(plan, None, *after))
    holdings = Holdings(dict(plan.capacities), {k: {} for k, _ in plan.capacities}, starts={}, spans=defaultdict(list))
    queues = Queues(defaultdict(list), bills={}, causes={}, since={}, pressure=[], waits=[], points=plan.points)
    r = Reading(plan, route, jobs, due, opening, holdings, queues, seq=0, people={})
    last = -1
    for t, group in groupby(events, key=lambda e: e["t"]):
        require(type(t) is int and last < t <= until, "Invalid journal clock")
        last = t
        read_minute(r, t, group)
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
    """One action, as it falls due or as the next grant: the laws say what it takes and what falls due from it."""
    what, route = e["event"], r.route
    schema(e, "seq t event changes join take who" + (" onward" if what == route.last else ""), "action")
    pid, j = e["who"], r.jobs.get(e["who"])
    if what in route.granted:
        require(not r.opening and (not r.due or r.due[0][0] > t), "Dispatch before due items")
        grant(r.queues, r.holdings, e, t)
    else:
        expect = r.opening.pop(0) if r.opening else heappop(r.due) if r.due else None
        require(e["take"] == "" and expect == (t, what, pid), "Missing or mistimed event")
    for delay, obligation in check_action(e, j, r.plan):
        heappush(r.due, (t + delay, obligation, pid))
    if j is not None:
        if what == route.first:
            r.people[pid] = {"times": {}}
        r.people[pid]["times"][what] = t
        if what == route.last:
            r.people[pid]["onward"] = e["onward"]
    change(r.holdings, pid, t, e["changes"])
    if what in route.asks:
        join(r.queues, e, j, r.plan, t)
    else:
        require(e["join"] == "", "Unexpected queue")


def summed(r: Reading, until: int) -> tuple[dict, dict]:
    """At the cutoff: what still waits, each resource's minutes, each patient's waits; the report and the checkpoint."""
    require(not r.opening and (not r.due or r.due[0][0] > until), "Truncated history")
    pending = still_waiting(r.queues, until)
    totals, intervals = sums(r.holdings, dict(r.plan.capacities), until)
    for pid, line, a, b, current in r.queues.waits:
        person = r.people[pid]
        person.setdefault("wait", {})[line.split("/")[0]] = b - a
        if current:
            person["open"] = line
    exited = sum(r.route.last in p["times"] for p in r.people.values())
    active = sum(r.route.last not in p["times"] for p in r.people.values())
    require(len(r.people) == active + exited == sum(j.entry <= until for j in r.jobs.values()), "Person balance")
    status = "pending" if r.due else "locked" if pending else "drained"
    state = dict(schema=1, world=r.plan.key(), time=until, seq=r.seq, held=r.holdings.owners, waiting=sorted(pending),
                 blocked=r.queues.causes, due=[list(d) for d in sorted(r.due)], status=status)
    report = dict(until=until, status=status, entered=len(r.people), exited=exited, inside=active, totals=totals,
                  people=r.people, intervals=intervals, waits=r.queues.waits, pressure=r.queues.pressure,
                  wait_total=sum(end - start for _, _, start, end, _ in r.queues.waits))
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
