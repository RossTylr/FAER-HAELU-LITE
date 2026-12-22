"""Check a recorded transition against a separate bill of required end states.

No imports of the dispatch, action, allocation or calendar implementation.
"""

from __future__ import annotations
from .contract import Person, Plan, require, schema, number


def classify(j: Person, w: Plan) -> tuple[int, int, int]:
    return (
        w.nursing[2 if j.vent else int(bool(j.critical))],
        w.medical[0] if j.vent else 0,
        w.medical[1] if j.vent else 0,
    )


def request(step: str, j: Person, w: Plan) -> tuple[str, dict]:
    n, doc, pk = classify(j, w)
    if step == "entry":
        code = "operate"
        bill = dict(table=1, team=1, bay=1, vent=int(j.vent))
    elif step == "finished":
        code = "admit"
        bill = dict(nurse=n, doctor=doc)
        if w.admission == "packaging_margin":
            bill.update(nurse=n if j.vent else max(n, w.pack_points), doctor=pk)
    else:
        code = "package"
        bill = dict(vehicle=1, nurse=0 if j.vent else max(0, w.pack_points - n), doctor=pk - doc)
    bill = {k: v for k, v in sorted(bill.items()) if v}
    return code + "/" + ",".join(f"{k}={n}" for k, n in bill.items()), bill


def check_action(e: dict, j: Person | None, w: Plan) -> list[tuple[int, str]]:
    """Assert exact changes and list future obligations incurred by the record."""
    a = e["event"]
    due = []
    expected = {}

    def add(pool: str, mode: str = "working", n: int = 1) -> None:
        expected[pool] = [mode, n if mode != "free" else 0]

    if j is None:
        require(a in ("closed", "available") and e["who"] == "@fleet", "Unexpected owner")
        add("vehicle", "off" if a == "closed" else "free", dict(w.capacities)["vehicle"])
        if a == "closed":
            due.append((w.ready, "available"))
    else:
        n, d, pk = classify(j, w)
        if a == "operate":
            add("team")
            add("table")
            add("bay", "reserved")
            if j.vent:
                add("vent", "reserved")
            due.append((j.surgery, "finished"))
        elif a == "finished":
            add("team", "blocked")
            add("table", "blocked")
            if j.vent:
                add("vent")
        elif a == "admit":
            add("table", "turnaround")
            add("team", "free")
            add("bay")
            add("nurse", n=n)
            if d:
                add("doctor", n=d)
            due.extend([(w.table_reset, "table_ready"), (w.settle, "fit")])
        elif a == "fit":
            add("bay", "blocked")
        elif a == "package":
            add("vehicle", "reserved")
            add("bay")
            add("nurse", n=n if j.vent else max(n, w.pack_points))
            if pk:
                add("doctor", n=pk)
            due.append((j.pack, "handover"))
        elif a == "handover":
            add("nurse", n=n)
            if d:
                add("doctor", n=d)
            due.append((j.handover, "exit"))
        elif a == "exit":
            add("vehicle")
            add("bay", "turnaround")
            add("nurse", "free")
            if j.vent:
                add("vent", "free")
                add("doctor", "free")
            due.extend([(w.bay_reset, "bay_ready"), (w.trip, "returned")])
            r = e["onward"]
            schema(r, "critical ward class repeat_after_care", "onward")
            for field in ("critical", "ward"):
                number(r[field], field, 0)
            if r["repeat_after_care"] is not None:
                number(r["repeat_after_care"], "repeat")
            require(
                r["class"] == ("critical_care" if j.critical else "stretcher")
                and r["critical"] + w.settle * bool(j.critical) == j.critical
                and r["ward"] + w.settle * (not j.critical) == j.ward
                and r["repeat_after_care"] == (None if j.repeat is None else j.repeat - w.settle),
                "Onward needs differ",
            )
        elif a in ("table_ready", "returned", "bay_ready"):
            add({"table_ready": "table", "returned": "vehicle", "bay_ready": "bay"}[a], "free")
        else:
            require(a == "entry", "Unknown event")
    actual = {pool: [mode, qty] for pool, mode, qty in e["changes"]}
    require(len(actual) == len(e["changes"]) and actual == expected, f"Resource contract at {a}")
    return due
