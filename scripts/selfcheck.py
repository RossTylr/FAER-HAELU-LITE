#!/usr/bin/env python3
"""The self-checks on the engine. One line per check, exit 1 on any FAIL. The evaluator runs this as E8.

    python3 scripts/selfcheck.py --engine                     the checks on the engine by itself
    python3 scripts/selfcheck.py cases/01_110.toml            the checks on one case
    python3 scripts/selfcheck.py cases/01_110.toml --tables   and those on the data tables, by way of the case

The engine plays a case and writes its record (engine/case.py). These are checks on the engine, not the play itself
(the owner's ruling R5): they hold it to rules that the cases alone cannot tell broken from kept.
With --engine, once in each run of the evaluator, by way of case 01 whichever cases are played:
  refusals          each change scripts/refusals.toml puts into that case's world is refused, in the words that row gives
  broken records    a record of that case, spoilt in one way at a time, is refused by the reader in the words of the rule
                    it breaks (WHOLE, ROUTE and SPOILT, below). Between them they break every rule that engine/readback.py
                    states but the four on its own sums, which no record can break
On each case:
  opened            the record is opened at each minute it writes something, as a planner may open it: each report must
                    count in and out whoever the record does by then, with their leaving records, and the summary printed
                    from it must give each casualty every step written
  saved             the run is cut a minute after each minute it writes something: the state the engine saves there is
                    the one the record gives, and played on from it the run writes what the unbroken one does
  commands          the case is cut at minute 180 by the engine's own commands. The record that run --save keeps is taken
                    up by resume, and the state that run --checkpoint keeps by restore: both give the unbroken run. After
                    the name of each file they keep they print its pin, without which no command takes it
  rows reversed     the case played again by a copy of the engine whose data tables have every list of tables in
                    them, at any depth, in reverse order gives the same events and the same saved state: the order of a
                    table's rows changes no run, as the tables say
  scarce            each casualty alone, in its facility with none of one pool (the field data/pools.toml says counts
                    the pool written as nought), is refused exactly when a request on its route asks for some of that
                    pool. Of a pool a facility must give at least one of, only who asks for some shows anything
A run that writes at more than a hundred minutes is opened, and cut, at a hundred of them, from the first to the last.
With --tables, which the evaluator gives for the first case played by each route in data/, because they hold the tables
and the reader and not the case (one that writes its route out is played by none of them):
  restore           the state saved at minute 180 is played on by a copy of the engine, and refused by that copy once
                    its route reads one timer from another figure, though its scheduler still plays the case from the
                    start: a saved state names the rules it was played by
  arrivals          a record whose casualties enter at minutes other than their stated arrivals is refused by the
                    reader, even when the route table it reads agrees with the scheduler that wrote it: a copy of the
                    engine whose route starts each casualty after another of its figures writes the record with its
                    scheduler alone, and the copy's own reader opens it. The engine's own reader opens such a record
                    written by the engine as it is.
It reads the engine through the names it imports below. A turn that renames one of them fails E8 until the owner
edits this file. The loop may never edit this file. Its require is its own: with the engine's, an engine that refuses
nothing would pass most of the checks here.
"""
import copy
import datetime
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from collections.abc import Iterator
from contextlib import redirect_stderr, suppress
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine.__main__ import arguments, played, summary  # noqa: E402
from engine.case import play, world  # noqa: E402
from engine.contract import Plan, digest, encode, read, resolve  # noqa: E402
from engine.engine import execute, prepare  # noqa: E402
from engine.flow import Chart, read_route, route  # noqa: E402
from engine.readback import inspect, observe  # noqa: E402

CASE = Path(ROOT, "cases", "01_110.toml")   # the case the engine is checked by, by itself
POOLS = Path(ROOT, "data", "pools.toml")
REFUSALS = Path(ROOT, "scripts", "refusals.toml")
LIMIT = 60   # seconds for each play in a copy: half what the evaluator gives this whole file, so that one is named here
CUT, FAR = 180, 10**9   # the minute the restore check saves the case at; a minute past the end of any run
MOST = 100   # the minutes at which a run is opened, and cut
# The rules by which the reader refuses a record in which something is not written when it is due.
OVERDUE = "Missing or mistimed event", "Unsettled due item", "Dispatch before due items"
# The case's record as python3 -m engine run writes it, but with its input as given, by the scheduler alone: the reader does
# not open it.
WRITE = """import sys
from pathlib import Path
from engine.contract import digest, encode, read, resolve
from engine.engine import execute, prepare
plan = prepare(resolve(raw := read(Path(sys.argv[1]))))
until = (execute(plan, %d).events or [dict(t=0)])[-1]["t"]
part = execute(plan, until)
record = dict(schema="haelu-lite/1", input=raw, until=until, events=part.events, state=part.state)
Path(sys.argv[2]).write_bytes(encode(record))
print(digest(record))
""" % FAR


def require(ok: object, why: str) -> None:
    if not ok:
        raise ValueError(why)


def reason(exc: BaseException) -> str:
    """What stopped a check, on one line: a refusal as it is worded, anything else with its kind."""
    return " ".join((str(exc) if isinstance(exc, ValueError) else "%s: %s" % (type(exc).__name__, exc)).split())


def none_of(raw: dict, row: dict) -> dict:
    """The world again, its facility giving none of the pool one row of data/pools.toml names: the field of the
    module (or of the platform) that the row says counts the pool is written as nought."""
    changed = copy.deepcopy(raw)
    f = changed["facility"]
    part = f["platform"][0] if row["module"] == "platform" else {m["kind"]: m for m in f["module"]}[row["module"]]
    *path, last = row["field"]
    for k in path:
        part = part[k]
    part[last] = 0
    return changed


def scarce(plan: Plan, raw: dict, chart: Chart) -> None:
    """Each casualty alone, in its facility with none of one pool, is refused exactly when its route bills it for some of
    that pool. A facility with fewer of a pool than its least in data/pools.toml is refused whoever comes, so a
    casualty who is not billed for such a pool shows nothing by it: with a ward, one who never needs a bay."""
    rows, given = read(POOLS)["pool"], {r["id"]: r for r in raw["casualty"]}
    for j in plan.people:
        compiled = route(plan, j, chart)
        billed = {k for a in compiled.actions.values() if a.ask for k, units in compiled.bills[a.ask] if units}
        alone = {**raw, "casualty": [given[j.id]]}
        kinds = {m["kind"] for m in raw["facility"]["module"]} | {"platform"}
        for row in rows:
            if row["module"] not in kinds:     # the facility has no module of that kind: it has no such pool to lack
                continue
            pool, played = row["name"], False
            with suppress(ValueError):
                played = bool(resolve(none_of(alone, row)))
            if row["least"] and pool not in billed and not played:
                continue
            require(played != (pool in billed), f"With no {pool}, {j.id} is {'played' if played else 'refused'}")


def put(into: object, given: object) -> None:
    """Replace each setting into has that given names. A table given for a list of tables is put into every table of
    the list that has the setting; a setting into lacks is not added."""
    if isinstance(into, list):
        for row in into:
            put(row, given)
    elif isinstance(into, dict) and isinstance(given, dict):
        for key, value in given.items():
            if key in into and isinstance(value, dict):
                put(into[key], value)
            elif key in into:
                into[key] = value


def refused(raw: dict) -> None:
    """With what each row of scripts/refusals.toml puts in place, the world is refused in the words that row gives."""
    for row in read(REFUSALS)["refusal"]:
        put(changed := copy.deepcopy(raw), row["put"])
        ask = prepare if row.get("ready") else Plan.key
        said, says = refusal(lambda: ask(resolve(changed))), row["says"]
        require(says and said.endswith(says), f"{row['put']} put in place: {said or 'it is played'!r}, not {says!r}")


def refusal(act) -> str:
    """The words the engine refuses to do something in; "" if it does it. A crash is no refusal, and is let through."""
    try:
        act()
    except ValueError as e:
        return str(e)
    return ""


def at(events: list[dict], which) -> int:
    """Where the first event is that will do. If none will, StopIteration: the record cannot be spoilt so (broken says it)."""
    return next(n for n, e in enumerate(events) if which(e))


def given(events: list[dict], n: int, fields: dict) -> list[dict]:
    """The events, the one at n with these fields."""
    return [*events[:n], events[n] | fields, *events[n + 1:]]


def way(which, how):
    """A way to spoil a record's events: the first that will do is given the fields that how makes of it."""
    def spoil(events: list[dict]) -> list[dict]:
        n = at(events, which)
        return given(events, n, how(events[n]))
    return spoil


def moved(events: list[dict], n: int, to: int) -> list[dict]:
    """The events with the one at n moved to a place before it (or written again, at a place after it), and numbered again."""
    order = [*range(to), n, *(k for k in range(to, len(events)) if k != n)]
    return [events[k] | {"seq": seq} for seq, k in enumerate(order, 1)]


def foremost(events: list[dict], which) -> list[dict]:
    """The first event that will do is written first of its minute."""
    n = at(events, which)
    return moved(events, n, at(events, lambda e: e["t"] == events[n]["t"]))


def twice_granted(events: list[dict]) -> list[dict]:
    """The first grant is written again as the last action of its minute, when nothing more can be granted."""
    n = at(events, granted)
    return moved(events, n, 1 + max(k for k, e in enumerate(events) if e["t"] == events[n]["t"] and e["event"] != "barrier"))


def anothers(field: str, which):
    """The first grant is written with this field of another event that will do: whom it is for, or the step it starts."""
    def spoil(events: list[dict]) -> list[dict]:
        n = at(events, granted)
        return given(events, n, {field: next(e[field] for e in events if which(e) and e[field] != events[n][field])})
    return spoil


def shifted(by: int):
    """The first event that stands clear of the minutes before and after its own is written so many minutes later."""
    def spoil(events: list[dict]) -> list[dict]:
        t = [e["t"] for e in events]
        n = next(n for n in range(1, len(t) - 1) if t[n - 1] < t[n] - 1 and t[n] + 1 < t[n + 1])
        return given(events, n, {"t": t[n] + by})
    return spoil


def barred(which):
    """The record ends with a barrier in the place of the first event that will do."""
    def spoil(events: list[dict]) -> list[dict]:
        n = at(events, which)
        return [*events[:n], dict(seq=n + 1, t=events[n]["t"], event="barrier", line="@", missing=[])]
    return spoil


def a_fraction(events: list[dict]) -> list[dict]:
    """An event gives the minute it shares with the event before it as a fraction, which is equal and no whole number."""
    n = next(n for n in range(1, len(events)) if events[n]["t"] == events[n - 1]["t"])
    return given(events, n, {"t": float(events[n]["t"])})


def untold(events: list[dict]) -> list[dict]:
    """The first barrier is left out."""
    n = at(events, lambda e: e["event"] == "barrier")
    return [e | {"seq": seq} for seq, e in enumerate([*events[:n], *events[n + 1:]], 1)]


def kept(events: list[dict]) -> list[dict]:
    """What the last event to give anything back gives back is not given back."""
    n = len(events) - 1 - at(events[::-1], lambda e: "free" in [c[1] for c in e.get("changes", ())])
    return given(events, n, {"changes": [c for c in events[n]["changes"] if c[1] != "free"]})


def backwards(e: dict) -> dict:
    """A request's line with what it costs in the opposite order."""
    request, _, cost = e["join"].partition("/")
    return {"join": request + "/" + ",".join(cost.split(",")[::-1])}


def rewritten(*change: object):
    """An event's only change: that of its first resource, to this."""
    return lambda e: {"changes": [[e["changes"][0][0], *change]]}


def a_part(e: dict) -> dict:
    """The units of each of an event's changes, or of each cause a barrier gives, as a fraction, which is equal and no
    whole number."""
    if "missing" in e:
        return {"missing": [[pool, float(n), *rest] for pool, n, *rest in e["missing"]]}
    return {"changes": [[key, mode, float(n)] for key, mode, n in e["changes"]]}


def granted(e: dict) -> bool:
    return bool(e.get("take"))


def due(e: dict) -> bool:
    return e.get("take") == ""


def changes(e: dict) -> bool:
    return bool(e.get("changes"))


def leaves_twice(record: dict) -> dict:
    """By a route on which casualties leave at the first step the record writes that a timer starts, and each timer to it is
    written twice, the first to come to it leaves twice."""
    events, new = record["events"], copy.deepcopy(record["input"])
    steps = new["facility"]["route"]["step"]
    n = at(events, lambda e: e["event"] in {t["then"] for step in steps for t in step.get("timer", ())})
    for step in steps:
        step["leave"] = step["name"] == events[n]["event"]
        step["timer"] = [t for t in step.get("timer", ()) for _ in range(1 + (t["then"] == events[n]["event"]))]
    left = events[n] | {"onward": {}}
    return {"input": new, "events": [*events[:n], left, left | {"seq": n + 2}]}


def timed(route: dict) -> dict:
    """The first timer a route writes."""
    return next(s for s in route["step"] if s.get("timer"))["timer"][0]


def asking(route: dict) -> dict:
    """The first step of a route that asks for something."""
    return next(s for s in route["step"] if "ask" in s)


# Each rule that engine/readback.py states, in the words it refuses a record in, with a way to break it: those on the record as a
# whole, those on the route it is read by, which its input carries, and those on its events. A rule of several conditions has a
# way for each without which the reader would read what it now refuses. Its four other rules are on its own sums: a holding left
# open, one holding written as two, the balance of units and that of casualties.
WHOLE = (
    ("record: missing [], unsupported ['@']", lambda record: {"@": 0}),
    ("Record version", lambda record: {"schema": "another"}),
    ("cutoff needs an integer >= 0", lambda record: {"until": -1}),
    ("cutoff needs an integer >= 0", lambda record: {"until": float(record["until"])}),
    ("Invalid journal clock", lambda record: {"until": record["events"][-1]["t"] - 1}),
    ("Truncated history", lambda record: {"until": 0, "events": []}),
    ("Checkpoint disagrees with written events", lambda record: {"state": record["state"] | {"seq": 0}}),
    (" leaves twice", leaves_twice),
)
ONE_OF_EACH = "The route needs one step with a start and one with leave = true"
ROUTE = (
    ("Expected a list of steps", lambda route: route.update(step={})),
    ("Expected a list of steps", lambda route: route["step"].append(0)),
    ("Expected a list of timers", lambda route: route["step"][0].update(timer={"@": 0})),
    ("Expected a list of late pools", lambda route: route.update(late={"@": 0})),
    (ONE_OF_EACH, lambda route: route["step"].append({"name": "@", "start": start(route)})),
    (ONE_OF_EACH, lambda route: route["step"].append({"name": "@", "leave": True})),
    ("A step is written twice", lambda route: route["step"].append({"name": timed(route)["then"]})),
    ("No such step: ['@']", lambda route: timed(route).update(then="@")),
    ("No such step: ['@']", lambda route: asking(route).update(ask="@")),
    ("after needs [whose, which]", lambda route: timed(route).update(after="@@")),
    ("after needs [whose, which]", lambda route: timed(route)["after"].append("@")),
    ("Expected when = {k = bool}", lambda route: timed(route).update(when={"@": 0})),
    ("Invalid whose", lambda route: timed(route).update(after=["", "@"])),
    ("Invalid which", lambda route: timed(route).update(after=["@", ""])),
    ("Invalid then", lambda route: timed(route).update(then="")),
    ("Invalid ask", lambda route: asking(route).update(ask="@/")),
    ("Invalid step", lambda route: route["step"].append({"name": ""})),
    ("Invalid step", lambda route: route["late"][0].update(step="")),
    ("Invalid holder", lambda route: route["late"][0].update(holder="")),
)
SPOILT = (
    ("Expected event list", lambda events: {}),
    ("Expected event list", lambda events: [*events, 0]),
    ("Invalid journal clock", way(due, lambda e: {"t": -1})),
    ("Invalid journal clock", way(due, lambda e: {"t": float(e["t"])})),
    ("event minute needs an integer >= 0", a_fraction),
    ("Event sequence", way(due, lambda e: {"seq": 0})),
    ("Event sequence", way(due, lambda e: {"seq": float(e["seq"])})),
    ("action: missing [], unsupported ['@']", way(due, lambda e: {"@": 0})),
    ("action: missing [], unsupported ['onward']", way(due, lambda e: {"onward": {}})),
    ("barrier: missing [], unsupported ['@']", way(lambda e: e["event"] == "barrier", lambda e: {"@": 0})),
    ("Missing or mistimed event", way(due, lambda e: {"who": "@"})),
    ("Missing or mistimed event", way(due, lambda e: {"event": "@"})),
    ("Missing or mistimed event", way(due, lambda e: {"take": "@"})),
    ("Missing or mistimed event", shifted(1)),
    ("Missing or mistimed event", shifted(-1)),
    ("Unsettled due item", barred(due)),
    ("Unsettled due item", barred(lambda e: due(e) and e["t"])),
    ("Truncated history", lambda events: [e for e in events if e["t"] < events[-1]["t"]]),
    ("Dispatch before due items", lambda events: foremost(events, granted)),
    ("Dispatch before due items", lambda events: [events[at(events, granted)] | {"seq": 1, "t": 0}]),
    ("Late action", lambda events: foremost(events, lambda e: e["event"] == "barrier")),
    ("Unfunded grant", twice_granted),
    ("Queue order or grant owner", anothers("who", lambda e: "who" in e)),
    ("Queue order or grant owner", anothers("event", granted)),
    ("Queue order or grant owner", way(granted, lambda e: {"take": "@" + e["take"]})),
    ("Feasible request left waiting", lambda events: events[:at(events, granted)]),
    ("Unexpected queue", way(lambda e: e.get("join") == "", lambda e: {"join": "@"})),
    ("Invalid line", way(lambda e: e.get("join"), lambda e: {"join": " "})),
    ("Wrong queue", way(lambda e: e.get("join"), lambda e: {"join": "@" + e["join"]})),
    ("Wrong queue", way(lambda e: e.get("join"), lambda e: {"join": e["join"].replace("/", "/@=1,")})),
    ("Wrong queue", way(lambda e: e.get("join"), lambda e: {"join": re.sub(r"\d+$", "0", e["join"])})),
    ("A line not written as its cost is", way(lambda e: "," in e.get("join", ""), backwards)),
    ("Missing cause or wrong blocking holder", untold),
    ("Missing cause or wrong blocking holder", way(lambda e: e.get("missing"), lambda e: {"missing": []})),
    ("Missing cause or wrong blocking holder", way(lambda e: e.get("missing"), a_part)),
    ("Resource named twice in one event", way(changes, lambda e: {"changes": [*e["changes"], e["changes"][0]]})),
    ("Unknown resource or state", way(changes, lambda e: {"changes": [["@", "working", 1]]})),
    ("Unknown resource or state", way(changes, rewritten("resting", 1))),
    (" needs an integer >= 0", way(changes, a_part)),
    (" needs an integer >= 0", way(changes, rewritten("working", -1))),
    ("Units of nought held, or units of what is free", way(changes, rewritten("working", 0))),
    ("Units of nought held, or units of what is free", way(changes, rewritten("free", 1))),
    ("Resource overdraw", way(changes, rewritten("working", FAR))),
    ("Wrong owner on release", way(changes, rewritten("free", 0))),
    ("A holding is never released", kept),
)


def to_break() -> dict:
    """The world the record that is to be broken is played from: that of CASE, its route written out in it, its platform shut
    at first, and its casualties a little later, so that nobody comes in the minute the pools that open late are written."""
    raw = world(CASE)
    raw["facility"]["route"] = read(Path(ROOT, "data", "route.toml"))
    raw["facility"]["platform"][0]["ready_min"] = 60
    for casualty in raw["casualty"]:
        casualty["arrives_min"] += 10
    return raw


def broken(record: dict) -> None:
    """The reader refuses the record under another digest, and spoilt in each way in ROUTE, in WHOLE and in SPOILT: each in the
    words of the rule that it breaks. ROUTE is first, since it says so if the route lacks what a way in the others rests on."""
    def refuses(words: str, spoil, pin: str = "") -> None:
        try:
            changed = record | spoil()
        except (StopIteration, LookupError):
            raise ValueError(f"nothing in the record of {CASE.name} can be spoilt to break {words!r}: mend this check") from None
        said = refusal(lambda: inspect(changed, pin or digest(changed)))
        require(said and said.endswith(words), f"a record that breaks {words!r} is {f'refused as {said!r}' if said else 'read'}")

    def rerouted(change) -> dict:
        change((new := copy.deepcopy(record["input"]))["facility"]["route"])
        return {"input": new}

    refuses("Wrong record digest", dict, "@")
    for words, change in ROUTE:
        refuses(words, lambda: rerouted(change))
    for words, spoil in WHOLE:
        refuses(words, lambda: spoil(record))
    for words, spoil in SPOILT:
        refuses(words, lambda: {"events": spoil(record["events"])})


def minutes(events: list[dict]) -> list[int]:
    """Each minute at which a record writes something; or of more than MOST, that many, evenly from the first to the last."""
    every = sorted({e["t"] for e in events})
    return every if len(every) <= MOST else [every[n * (len(every) - 1) // (MOST - 1)] for n in range(MOST)]


def opened(plan: Plan, events: list[dict], until: int) -> None:
    """The record opened at one minute, as a planner may open it, says what the record has written by then: each
    casualty written is counted in, each written with a leaving record is counted out and carries that record, and the
    summary lists the casualties in the order first written, each with every step written for it, as last written."""
    ids, written = {j.id for j in plan.people}, {}
    for e in events:
        if e.get("who") in ids:
            written.setdefault(e["who"], {}).pop(e["event"], None)
            written[e["who"]][e["event"]] = e["t"]
    left = {e["who"]: e["onward"] for e in events if "onward" in e and e["who"] in ids}
    report, _ = observe(plan, events, until)
    counted = report["entered"], report["exited"], report["inside"]
    require(counted == (len(written), len(left), len(written) - len(left)), f"Report at {until} miscounts the record")
    kept = {who: p["onward"] for who, p in report["people"].items() if "onward" in p}
    require(kept == left, f"Report at {until} differs from the record's leaving records")
    lines = iter(summary(report).splitlines())
    for who, steps in written.items():
        told = f"{who}  " + "  ".join(f"{step} {t}" for step, t in steps.items()) + "  waiting "
        require(any(line.startswith(told) for line in lines), f"Summary at {until} differs from the record for {who}")


def every_minute(plan: Plan, events: list[dict]) -> None:
    """The record opened at each minute it writes something."""
    for t in minutes(events):
        opened(plan, [e for e in events if e["t"] <= t], t)


def saved(plan: Plan, events: list[dict]) -> None:
    """The run cut a minute after each minute it writes something. The state the engine saves there is the one its record
    gives; and from that state, as a file holds it, the engine writes what the unbroken run writes after that minute."""
    ready = prepare(plan)
    for t in (minute + 1 for minute in minutes(events)):
        state, by_then = json.loads(encode(execute(ready, t).state)), [e for e in events if e["t"] <= t]
        require(digest(state) == digest(observe(plan, by_then, t)[1]), f"the state saved at {t} is not what the record says")
        rest = execute(ready, FAR, state=state, pin=digest(state)).events
        require(by_then + rest == events, f"played on from {t} the run is not the unbroken one")


def told(*args: str) -> str:
    """What python3 -m engine prints for these arguments, asked in this process. After the name of each file it keeps it must
    print its pin, on the same line."""
    with redirect_stderr(io.StringIO()) as err:
        said = played(arguments().parse_args(args))
    for path in (args[n + 1] for n, word in enumerate(args) if word in ("--save", "--checkpoint")):
        pin = digest(json.load(open(path)))
        require(any(line.startswith(path) and line.endswith(pin) for line in err.getvalue().splitlines()),
                "it does not print the name of each file it keeps and, after it, its pin")
    return said


def commands(raw: dict, events: list[dict]) -> None:
    """The case cut at minute CUT by the engine's own commands: the record it saves is resumed to the unbroken run's events,
    and the state it saves is restored to those that are left of them, which it prints and keeps."""
    with tempfile.TemporaryDirectory() as tmp:
        plan, (part, state, whole, rest) = plan_file(tmp, raw), (os.path.join(tmp, x) for x in ("part", "state", "whole", "rest"))
        told("run", plan, "--until", str(CUT), "--save", part, "--checkpoint", state)
        told("resume", part, "--pin", digest(json.load(open(part))), "--until", str(FAR), "--save", whole)
        require(json.load(open(whole))["events"] == events, f"resumed from minute {CUT} the run is not the unbroken one")
        said = told("restore", state, "--pin", digest(json.load(open(state))), "--plan", plan, "--until", str(FAR), "--save", rest)
        for left in (json.loads(said), json.load(open(rest))):
            require(left["events"] == [e for e in events if e["t"] > CUT], f"restored from minute {CUT} it is not the unbroken one")


def toml(value: object) -> str:
    """One value as TOML writes it inline."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return text(value)
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, (datetime.date, datetime.time)):
        return value.isoformat()
    if isinstance(value, list):
        return "[" + ", ".join(map(toml, value)) + "]"
    if isinstance(value, dict):
        return "{ " + ", ".join("%s = %s" % (key(k), toml(v)) for k, v in value.items()) + " }"
    raise TypeError("No TOML for %r" % (value,))


def text(s: str) -> str:
    """A string as TOML writes it: in double quotes, with what TOML does not allow there escaped."""
    return json.dumps(s, ensure_ascii=False).replace("\x7f", "\\u007f")


def key(k: str) -> str:
    return k if re.fullmatch(r"[A-Za-z0-9_-]+", k) else text(k)


def flipped(v: object) -> object:
    """v again, with every list of tables in it, at any depth, in reverse order. Other lists keep their order."""
    if isinstance(v, dict):
        return {k: flipped(x) for k, x in v.items()}
    if isinstance(v, list):
        items = [flipped(x) for x in v]
        return items[::-1] if items and all(isinstance(x, dict) for x in items) else items
    return v


def written(data: dict) -> str:
    """A data table written as TOML: its settings, then each row of each list of tables as a [[name]] table."""
    rows = {k: v for k, v in data.items() if isinstance(v, list) and v and all(isinstance(r, dict) for r in v)}
    out = ["%s = %s" % (key(k), toml(v)) for k, v in data.items() if k not in rows]
    for k, v in rows.items():
        for row in v:
            out += ["[[%s]]" % key(k)] + ["%s = %s" % (key(f), toml(x)) for f, x in row.items()]
    return "\n".join(out) + "\n"


def reversed_rows(data: dict) -> str:
    """A data table written again as TOML, with every list of tables in it, at any depth, in reverse order."""
    return written(flipped(data))


def copied(tmp: str) -> str:
    """A copy of the engine and its data tables under tmp, which plays as the engine does until a table is changed."""
    root = os.path.join(tmp, "copy")
    shutil.copytree(os.path.join(ROOT, "engine"), os.path.join(root, "engine"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(os.path.join(ROOT, "data"), os.path.join(root, "data"))
    return root


def call(cwd: str, *args: str) -> subprocess.CompletedProcess:
    """python3 with args, from cwd: the kit's root, or a copy of its engine and data."""
    try:
        return subprocess.run([sys.executable, "-B", *args], cwd=cwd, capture_output=True, text=True, timeout=LIMIT)
    except subprocess.TimeoutExpired:
        raise ValueError("still running after %d seconds: python3 %s" % (LIMIT, " ".join(args[:3]))) from None


def refuses(done: subprocess.CompletedProcess, *rules: str) -> bool:
    """Whether one of the engine's commands refused what it was given, in the words of one of these rules. The exit status
    does not tell: most crashes end as a refusal does."""
    return done.returncode != 0 and last(done).endswith(tuple("error: " + words for words in rules))


def last(done: subprocess.CompletedProcess) -> str:
    """The last line a command wrote as an error, or its exit status."""
    return (done.stderr.strip().splitlines() or ["exit status %d" % done.returncode])[-1][-200:]


def rows_reversed(path: Path, record: dict) -> None:
    """The case played again, by a copy of the engine whose data tables have every list of tables in them, at any
    depth, in reverse order: the events are the same, and so is the state saved, which names the plan and its rules."""
    with tempfile.TemporaryDirectory() as tmp:
        root = copied(tmp)
        for p in Path(root, "data").rglob("*.toml"):
            p.write_text(reversed_rows(tomllib.loads(p.read_text(encoding="utf-8"))), encoding="utf-8")
        out = os.path.join(tmp, "record.json")
        done = call(root, "-m", "engine.case", str(path.resolve()), "--save", out)
        require(done.returncode == 0, "refused with every table's rows reversed: " + last(done))
        again = json.load(open(out))
        for part in ("events", "state"):
            require(again[part] == json.loads(encode(record[part])), f"the {part} differs with every table's rows reversed")


def plan_file(tmp: str, raw: dict) -> str:
    """The case's world written as a plan file, as python3 -m engine reads one."""
    path = os.path.join(tmp, "world.toml")
    Path(path).write_text("".join("%s = %s\n" % (key(k), toml(v)) for k, v in raw.items()), encoding="utf-8")
    return path


def figures(route: dict, whose: str) -> list[str]:
    """Each figure of a holder (whose: casualty or facility) the route reads, by name, in the order first written."""
    found = []

    def visit(v: object) -> None:
        if isinstance(v, list) and len(v) in (2, 3) and v[0] == whose and isinstance(v[1], str):
            found.append(v[1])
        for x in v.values() if isinstance(v, dict) else v if isinstance(v, list) else ():
            visit(x)
    visit(route)
    return list(dict.fromkeys(found))


def table(raw: dict) -> Path:
    """The route table in data/ the case is played by, from the kit's root: the one its facility names, or else
    data/route.toml. A case that writes its route out is played by none."""
    name = raw["facility"].get("route")
    return Path("data", "routes", name + ".toml") if isinstance(name, str) else Path("data", "route.toml")


def others(find, path: Path) -> Iterator[tuple[dict, str, str]]:
    """The route table at path again, once for each other figure of the same holder that the route reads, with the
    figure [whose, which] that find picks out of the route read from that figure instead; and which it was and is."""
    route = read(Path(ROOT, path))
    whose, which = find(route)
    for other in figures(route, whose):
        if other != which:
            changed = copy.deepcopy(route)
            find(changed)[1] = other
            yield changed, which, other


def first_timer(route: dict) -> list:
    return timed(route)["after"]


def start(route: dict) -> list:
    return next(s for s in route["step"] if "start" in s)["start"]


def restore(raw: dict) -> None:
    """The state saved at minute CUT is played on by a copy of the engine, and refused by that copy once its route reads its
    first timer from another figure, though the copy's scheduler still plays the case from the start."""
    with tempfile.TemporaryDirectory() as tmp:
        plan, state, root = plan_file(tmp, raw), os.path.join(tmp, "state.json"), copied(tmp)
        told("run", plan, "--until", str(CUT), "--checkpoint", state)
        again = ("-m", "engine", "restore", state, "--pin", digest(json.load(open(state))), "--plan", plan, "--until", str(FAR))
        done = call(root, *again)
        require(done.returncode == 0, f"a copy of the engine refuses the state saved at minute {CUT}: {last(done)}")
        for route, was, now in others(first_timer, table(raw)):
            Path(root, table(raw)).write_text(written(route), encoding="utf-8")
            if call(root, "-c", WRITE, plan, os.path.join(tmp, "copy.json")).returncode == 0:
                break
        else:
            raise ValueError("no other figure the route reads can run its first timer and still play the case")
        require(refuses(call(root, *again), "Different plan or data tables"),
                f"the state saved at minute {CUT} is not refused, as one of other tables, by a copy of the engine whose route "
                f"runs its first timer for {now}, not {was}")


def arrivals(raw: dict) -> None:
    """A record whose casualties enter at minutes other than their stated arrivals is refused by the reader, though
    the route table it reads agrees with the scheduler that wrote it."""
    stated = {c["id"]: c["arrives_min"] for c in raw["casualty"]}
    with tempfile.TemporaryDirectory() as tmp:
        plan, out, root = plan_file(tmp, raw), os.path.join(tmp, "record.json"), copied(tmp)
        made = call(ROOT, "-c", WRITE, plan, out)
        require(made.returncode == 0, f"the engine's scheduler alone does not write the record: {last(made)}")
        read_back = call(ROOT, "-m", "engine", "open", out, "--pin", made.stdout.strip())
        require(read_back.returncode == 0, f"the reader refuses the record the engine writes: {last(read_back)}")
        for route, was, now in others(start, table(raw)):
            Path(root, table(raw)).write_text(written(route), encoding="utf-8")
            Path(out).unlink(missing_ok=True)
            made = call(root, "-c", WRITE, plan, out)
            entered = {}
            for e in json.load(open(out))["events"] if made.returncode == 0 else ():
                entered.setdefault(e.get("who"), e["t"])
            moved_in = sorted(f"{who} at {entered[who]}, not {t}" for who, t in stated.items()
                              if entered.get(who, t) != t)
            if moved_in:
                break
        else:
            raise ValueError("no other figure the route reads can start each casualty, play the case and move an "
                             "arrival")
        opened_copy = call(root, "-m", "engine", "open", out, "--pin", made.stdout.strip())
        require(refuses(opened_copy, *OVERDUE),
                f"a record whose casualties enter after their {now} figure, not their {was} ({'; '.join(moved_in)}), is not "
                "refused as mistimed by a reader whose route table says so")


def by_itself() -> list[tuple[str, object]]:
    """The checks on the engine that are not on any case that is played."""
    return [
        ("refusals", lambda: refused(world(CASE))),
        ("broken records", lambda: broken(play(to_break()))),
    ]


def checks(path: Path, tables: bool) -> list[tuple[str, object]]:
    raw = world(path)
    plan, record = resolve(raw), play(raw)
    found = [
        ("opened", lambda: every_minute(plan, record["events"])),
        ("saved", lambda: saved(plan, record["events"])),
        ("commands", lambda: commands(raw, record["events"])),
        ("rows reversed", lambda: rows_reversed(path, record)),
        ("scarce", lambda: scarce(plan, raw, read_route(plan.route))),
    ]
    return found + [
        ("restore", lambda: restore(raw)),
        ("arrivals", lambda: arrivals(raw)),
    ] * tables


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[2:] not in ([], ["--tables"]):
        print(__doc__)
        return 2
    try:
        found = by_itself() if sys.argv[1] == "--engine" else checks(Path(sys.argv[1]), "--tables" in sys.argv)
    except Exception as exc:
        print("FAIL    the case: %s" % reason(exc))
        return 1
    failed = 0
    for name, check in found:
        try:
            check()
            print("PASS    %s" % name)
        except (Exception, SystemExit) as exc:
            failed += 1
            print("FAIL    %s: %s" % (name, reason(exc)))
    print("every check made")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
