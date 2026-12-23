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


def holds(pool: str, mode: str = "working", n: int = 1) -> tuple[str, list]:
    """What one resource must be doing once the event is taken: its mode and how many (none, once let go)."""
    return pool, [mode, n if mode != "free" else 0]


def fleet(a: str, e: dict, w: Plan) -> tuple[list, list]:
    """The fleet's own events: it stands off as a whole, and comes back once its time is up."""
    require(a in ("closed", "available") and e["who"] == "@fleet", "Unexpected owner")
    ends = [holds("vehicle", "off" if a == "closed" else "free", dict(w.capacities)["vehicle"])]
    return ends, [(w.ready, "available")] if a == "closed" else []


def starting(e: dict, j: Person, w: Plan) -> tuple[list, list]:
    """The service begins: it is at work, and where the patient goes next is kept for them."""
    ends = [holds("team"), holds("table"), holds("bay", "reserved"), holds("vent", "reserved") if j.vent else None]
    return ends, [(j.surgery, "finished")]


def done(e: dict, j: Person, w: Plan) -> tuple[list, list]:
    """The service is over: what it used waits until the patient is taken on."""
    return [holds("team", "blocked"), holds("table", "blocked"), holds("vent") if j.vent else None], []


def moving_in(e: dict, j: Person, w: Plan) -> tuple[list, list]:
    """The patient moves on into what was kept for them, with the points their care needs; the service turns round."""
    n, d, _ = classify(j, w)
    ends = [holds("table", "turnaround"), holds("team", "free"), holds("bay"), holds("nurse", n=n),
            holds("doctor", n=d) if d else None]
    return ends, [(w.table_reset, "table_ready"), (w.settle, "fit")]


def may_move(e: dict, j: Person, w: Plan) -> tuple[list, list]:
    """The patient may now move on: where they are waits until they go."""
    return [holds("bay", "blocked")], []


def preparing(e: dict, j: Person, w: Plan) -> tuple[list, list]:
    """The patient is prepared to go on: their transport is kept for them, with the points to prepare them."""
    n, _, pk = classify(j, w)
    ends = [holds("vehicle", "reserved"), holds("bay"), holds("nurse", n=n if j.vent else max(n, w.pack_points))]
    return ends + [holds("doctor", n=pk) if pk else None], [(j.pack, "handover")]


def handing_on(e: dict, j: Person, w: Plan) -> tuple[list, list]:
    """The patient is prepared: the points fall back to what their care needs until they go."""
    n, d, _ = classify(j, w)
    return [holds("nurse", n=n), holds("doctor", n=d) if d else None], [(j.handover, "exit")]


def leaving(e: dict, j: Person, w: Plan) -> tuple[list, list]:
    """The patient goes in their transport: what was used here turns round or is let go; the record is checked."""
    ends = [holds("vehicle"), holds("bay", "turnaround"), holds("nurse", "free")]
    if j.vent:
        ends += [holds("vent", "free"), holds("doctor", "free")]
    onward(e["onward"], j, w)
    return ends, [(w.bay_reset, "bay_ready"), (w.trip, "returned")]


def onward(r: dict, j: Person, w: Plan) -> None:
    """The leaving record: how the patient travels and the care still to come, the care given here taken off."""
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


# the event that lets each resource go once its time is up, and the resource it lets go
FREED = {"table_ready": "table", "returned": "vehicle", "bay_ready": "bay"}


def freed(e: dict, j: Person, w: Plan) -> tuple[list, list]:
    """Each resource that turned round or went away is let go once its time is up."""
    return [holds(FREED[e["event"]], "free")], []


# the law of each event of a patient, by the event's name in the record; on arrival nothing is used
LAWS = {"operate": starting, "finished": done, "admit": moving_in, "fit": may_move, "package": preparing,
        "handover": handing_on, "exit": leaving, **dict.fromkeys(FREED, freed)}


def check_action(e: dict, j: Person | None, w: Plan) -> list[tuple[int, str]]:
    """Assert exact changes and list future obligations incurred by the record."""
    a = e["event"]
    if j is None:
        ends, due = fleet(a, e, w)
    else:
        require(a in LAWS or a == "entry", "Unknown event")
        ends, due = LAWS[a](e, j, w) if a in LAWS else ([], [])
    expected = dict(end for end in ends if end is not None)
    actual = {pool: [mode, qty] for pool, mode, qty in e["changes"]}
    require(len(actual) == len(e["changes"]) and actual == expected, f"Resource contract at {a}")
    return due
