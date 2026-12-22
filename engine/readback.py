"""Read a journal, verify its claims and integrate only the written intervals."""

from __future__ import annotations
from collections import defaultdict
from heapq import heapify, heappop, heappush
from itertools import groupby
from pathlib import Path
from .contract import Plan, require, resolve, digest, number, loads, schema, encode
from .laws import request, check_action


def observe(plan: Plan, events: list[dict], until: int) -> tuple[dict, dict]:
    number(until, "cutoff", 0)
    require(type(events) is list and all(type(e) is dict for e in events), "Expected event list")
    jobs = {j.id: j for j in plan.people}
    due = [(j.entry, "entry", j.id) for j in plan.people]
    if plan.ready:
        due.append((0, "closed", "@fleet"))
    heapify(due)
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
                "seq t event changes join take who" + (" onward" if what == "exit" else ""),
                "action",
            )
            pid = e["who"]
            j = jobs.get(pid)
            if what in ("operate", "admit", "package"):
                require(not due or due[0][0] > t, "Dispatch before due items")
                eligible = feasible()
                require(bool(eligible), "Unfunded grant")
                (_, since_at, winner, phase), line = min(eligible)
                require(
                    (winner, phase, line) == (pid, what, e["take"]), "Queue order or grant owner"
                )
                heappop(queues[line])
                waits.append([pid, line, since_at, t, False])
            else:
                require(
                    e["take"] == "" and bool(due) and heappop(due) == (t, what, pid),
                    "Missing or mistimed event",
                )
            for delay, obligation in check_action(e, j, plan):
                heappush(due, (t + delay, obligation, pid))
            if j is not None:
                if what == "entry":
                    people[pid] = {"times": {}}
                people[pid]["times"][what] = t
                if what == "exit":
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
            if what in ("entry", "finished", "fit"):
                line, bill = request(what, j, plan)
                require(line == e["join"], "Wrong queue")
                bills[line] = bill
                rank = 0 if plan.queue == "age" else j.priority
                heappush(queues[line], (rank, t, pid, line.split("/")[0]))
            else:
                require(e["join"] == "", "Unexpected queue")
        require(not due or due[0][0] > t, "Unsettled due item")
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
    require(not due or due[0][0] > until, "Truncated history")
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
        entry = people[pid]
        entry.setdefault("wait", {})[line.split("/")[0]] = b - a
        if current:
            entry["open"] = line
    exited = sum("exit" in p["times"] for p in people.values())
    active = sum("exit" not in p["times"] for p in people.values())
    require(
        len(people) == active + exited == sum(j.entry <= until for j in jobs.values()),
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
