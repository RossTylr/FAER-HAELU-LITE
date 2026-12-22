"""STAND-IN engine, for proving the kit end to end. It is NOT the product and NOT the 982-line engine.

It plays ONE casualty alone through the surgical route, compiled from data (tables.json) by the generic
interpreter, and writes a journal in the shape scripts/journal.py reads. Use it only until kit.toml points at
the real engine.

usage: run_case.py CASE.toml --save OUT.json [--only A] [--setting NAME]
"""
import heapq
import json
import os
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness  # noqa: E402
from interp import route_from_data  # noqa: E402

TABLES = json.load(open(os.path.join(HERE, "tables.json")))


def arg(flag, default=None):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default


def play(route, who, start, free_from):
    held, events, heap, seq = {}, [], [], [0]

    def push(minute, name):
        seq[0] += 1
        heapq.heappush(heap, (minute, seq[0], name))

    push(start, next(iter(route.actions)))
    while heap:
        now, _, name = heapq.heappop(heap)
        a = route.actions[name]
        for pool, mode, units in a.edits:
            if mode == "free":
                held.pop(pool, None)
            else:
                held[pool] = (mode, units)
        events.append({"seq": len(events) + 1, "t": now, "event": name, "who": who,
                       "changes": [list(e) for e in a.edits], "join": a.ask or ""})
        for delay, nxt in a.later:
            push(now + delay, nxt)
        if a.ask:
            wait = max([now] + [free_from.get(pool, 0) for pool, _ in route.bills.get(a.ask, ())])
            push(wait, a.ask)
    return events


def main():
    case = tomllib.load(open(sys.argv[1], "rb"))
    only, setting = arg("--only"), arg("--setting")
    free_from = {}
    for s in case.get("platform_setting", ()):
        if s.get("id") == setting:
            free_from["vehicle"] = s.get("available_from_min", 0)
    plan = harness.Plan(nursing=(15, 30, 60), medical=(15, 30), pack_points=30)
    events = []
    for c in case.get("casualty", ()):
        if only and c["id"] != only:
            continue
        person = harness.Person(vent=bool(c.get("ventilated_after_surgery")), critical=c.get("critical_care_need_min", 0),
                                ward=c.get("ward_need_min", 0), surgery=c.get("surgery_min", 0),
                                pack=c.get("packaging_min", 0), handover=c.get("handover_min", 0), repeat=None)
        events += play(route_from_data(plan, person, TABLES), c["id"], c.get("arrives_min", 0), free_from)
        if not only:
            break   # one casualty alone: the stand-in has no shared resources
    events.sort(key=lambda e: (e["t"], e["seq"]))
    for i, e in enumerate(events, 1):
        e["seq"] = i
    json.dump({"engine": "STAND-IN (one casualty alone)", "events": events}, open(arg("--save"), "w"), indent=1)


if __name__ == "__main__":
    main()
