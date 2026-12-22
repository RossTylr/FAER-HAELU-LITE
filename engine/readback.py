"""Read a journal, verify its claims and integrate only the written intervals.

The reader names no step. The route (data/route.toml) says which step each casualty starts at and after which of its
figures, which step it leaves at, which steps join a request once done and which a granted request starts, and which
steps are written at minute 0, before anything else, for whoever holds a pool that opens late.
"""

from __future__ import annotations
from collections import defaultdict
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

    first: str  # the step each casualty starts at
    start: tuple[str, str]  # the figure (whose, which) after which each casualty starts there, from minute 0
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
    return Roles(begin, pair(first[0]["start"], "start"), end, frozenset(asks), frozenset(asks.values()), shut)


def figure(plan: Plan, j: Person | None, whose: str, which: str) -> int:
    """One whole-number figure of a casualty or of the facility, as the route names it."""
    known = {"casualty": vars(j) if j else {}, "facility": vars(plan)}
    require(which in known.get(whose, {}), f"No such figure: {whose} {which}")
    return number(known[whose][which], which, 0)


def observe(plan: Plan, events: list[dict], until: int) -> tuple[dict, dict]:
    number(until, "cutoff", 0)
    require(type(events) is list and all(type(e) is dict for e in events), "Expected event list")
    route = roles()
    jobs = {j.id: j for j in plan.people}
    begins = {j.id: figure(plan, j, *route.start) for j in plan.people}
    due = [(at, route.first, pid) for pid, at in begins.items()]
    heapify(due)
    opening = sorted((0, step, who) for step, who, after in route.late if figure(plan, None, *after))
    caps = dict(plan.capacities)
    free = dict(caps)
    owners = {k: {} for k in caps}
    starts = {}
    queues = defaultdict(list)
    bills = {}
    causes = {}
    since = {}
    pressure = []
    segments = defaultdict(list)
    people = {}
    waits = []
    last = -1
    seq = 0

    def close(key: str, who: str, stop: int) -> None:
        old = owners[key].get(who)
        if old is None:
            return
        mode, amount = old
        start = starts[key, who]
        if stop <= start:
            return
        spans = segments[key, who]
        if spans and spans[-1][1] == start and spans[-1][2:] == [mode, amount]:
            spans[-1][1] = stop
        else:
            spans.append([start, stop, mode, amount])

    def feasible() -> list:
        return [
            (q[0], k)
            for k, q in queues.items()
            if q and all(free[r] >= n for r, n in bills[k].items())
        ]

    for t, group in groupby(events, key=lambda e: e["t"]):
        require(type(t) is int and last < t <= until, "Invalid journal clock")
        last = t
        barriers = []
        for e in group:
            number(e["t"], "event minute", 0)
            seq += 1
            require(type(e["seq"]) is int and e["seq"] == seq, "Event sequence")
            what = e["event"]
            if what == "barrier":
                schema(e, "seq t event line missing", "barrier")
                barriers.append([e["line"], e["missing"]])
                continue
            require(not barriers, "Late action")
            schema(
                e,
                "seq t event changes join take who" + (" onward" if what == route.last else ""),
                "action",
            )
            pid = e["who"]
            j = jobs.get(pid)
            if what in route.granted:
                require(not opening and (not due or due[0][0] > t), "Dispatch before due items")
                eligible = feasible()
                require(bool(eligible), "Unfunded grant")
                (_, since_at, winner, phase), line = min(eligible)
                require(
                    (winner, phase, line) == (pid, what, e["take"]), "Queue order or grant owner"
                )
                heappop(queues[line])
                waits.append([pid, line, since_at, t, False])
            else:
                expect = opening.pop(0) if opening else heappop(due) if due else None
                require(e["take"] == "" and expect == (t, what, pid), "Missing or mistimed event")
            for delay, obligation in check_action(e, j, plan):
                heappush(due, (t + delay, obligation, pid))
            if j is not None:
                if what == route.first:
                    people[pid] = {"times": {}}
                people[pid]["times"][what] = t
                if what == route.last:
                    people[pid]["onward"] = e["onward"]
            for key, mode, n in e["changes"]:
                number(n, key, 0)
                old = owners[key].get(pid)
                if old == [mode, n]:
                    continue
                close(key, pid, t)
                if old:
                    free[key] += old[1]
                if mode == "free":
                    require(bool(old), "Wrong owner on release")
                    del owners[key][pid]
                else:
                    free[key] -= n
                    require(free[key] >= 0, "Resource overdraw")
                    owners[key][pid] = [mode, n]
                    starts[key, pid] = t
            if what in route.asks:
                line, bill = request(what, j, plan)
                require(line == e["join"], "Wrong queue")
                bills[line] = bill
                rank = 0 if plan.queue == "age" else j.priority
                heappush(queues[line], (rank, t, pid, line.split("/")[0]))
            else:
                require(e["join"] == "", "Unexpected queue")
        require(not opening and (not due or due[0][0] > t), "Unsettled due item")
        require(not feasible(), "Feasible request left waiting")
        changes = []
        for key in sorted(queues):
            why = []
            if queues[key]:
                for pool, n in bills[key].items():
                    if n > free[pool]:
                        held = [[p, *v] for p, v in sorted(owners[pool].items())]
                        why.append([pool, n, free[pool], held])
            if why != causes.get(key, []):
                changes.append([key, why])
                if key in causes:
                    pressure.append([key, since[key], t, causes.pop(key)])
                if why:
                    causes[key] = why
                    since[key] = t
        require(
            changes == barriers and (not barriers or encode(changes) == encode(barriers)),
            "Missing cause or wrong blocking holder",
        )
    require(not opening and (not due or due[0][0] > until), "Truncated history")
    for key, v in sorted(causes.items()):
        pressure.append([key, since[key], until, v])
    pending = []
    for key, q in sorted(queues.items()):
        for _, start, who, what in sorted(q):
            waits.append([who, key, start, until, True])
            pending.append([start, what, who])
    for pool in owners:
        for owner in owners[pool]:
            close(pool, owner, until)
    totals = {
        k: dict(working=0, reserved=0, blocked=0, turnaround=0, off=0, free=v * until)
        for k, v in caps.items()
    }
    intervals = []
    for (pool, who), spans in sorted(segments.items()):
        for start, end, mode, n in spans:
            minutes = (end - start) * n
            totals[pool][mode] += minutes
            totals[pool]["free"] -= minutes
            intervals.append([pool, who, start, end, mode, n])
    for k, row in totals.items():
        require(min(row.values()) >= 0 and sum(row.values()) == caps[k] * until, "Capacity balance")
    for pid, line, a, b, current in waits:
        person = people[pid]
        person.setdefault("wait", {})[line.split("/")[0]] = b - a
        if current:
            person["open"] = line
    exited = sum(route.last in p["times"] for p in people.values())
    active = sum(route.last not in p["times"] for p in people.values())
    require(
        len(people) == active + exited == sum(at <= until for at in begins.values()),
        "Person balance",
    )
    status = "pending" if due else "locked" if pending else "drained"
    state = dict(
        schema=1,
        world=plan.key(),
        time=until,
        seq=seq,
        held=owners,
        waiting=sorted(pending),
        blocked=causes,
        due=[list(d) for d in sorted(due)],
        status=status,
    )
    report = dict(
        until=until,
        status=status,
        entered=len(people),
        exited=exited,
        inside=active,
        totals=totals,
        people=people,
        intervals=intervals,
        waits=waits,
        pressure=pressure,
        wait_total=sum(end - start for _, _, start, end, _ in waits),
    )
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
