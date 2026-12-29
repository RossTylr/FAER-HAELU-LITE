#!/usr/bin/env python3
"""The self-checks on the engine for one case. One line per check, exit 1 on any FAIL. The evaluator runs this as E8.

    python3 scripts/selfcheck.py cases/01_110.toml

The engine plays a case and writes its record (engine/case.py). These are checks on the engine, not the play itself
(the owner's ruling R5): they hold it to its own laws where the cases alone cannot tell a wrong rule from a right one.
  timers and bills  the route is checked against the engine's laws with no two figures equal, both ways round where
                    the case gives two the same value, so that it cannot wait on, take units by, be billed by, or count
                    what is still owed by one figure in place of another unseen
  scarce            each casualty alone, in its facility with none of one pool (the field data/pools.toml says counts
                    the pool written as nought), is refused exactly when the laws bill it for some of that pool; or
                    whoever it is, where data/pools.toml says that a facility must give at least one
  refusals          each change scripts/refusals.toml puts into the case's world is refused, in the words that row gives
  opened            the record is opened at each minute it writes something, as a planner may open it: each report,
                    and the summary printed from it, must say what the record has written by then
  rows reversed     the case played again by a copy of the engine whose data tables have every list of tables in
                    them, at any depth, in reverse order gives the same events: the order of a table's rows changes no
                    run, as the tables say
  restore           the case saved at minute 180 is played on by the engine that saved it, and refused by a copy of
                    the engine whose route, the one the case names or else data/route.toml, reads one timer from
                    another figure (a copy whose scheduler still plays the
                    case from the start): a saved state names the rules it was played by
  arrivals          a record whose casualties enter at minutes other than their stated arrivals is refused by the
                    reader, even when the route table it reads agrees with the scheduler that wrote it: a copy of the
                    engine whose route starts each casualty after another of its figures writes the record with its
                    scheduler alone, and the copy's own reader opens it. The engine's own reader opens such a record
                    written by the engine as it is.
It reads the engine through the names it imports below. A turn that renames one of them fails E8 until the owner
edits this file. The loop may never edit this file.
"""
import copy
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from collections.abc import Iterator, Mapping
from contextlib import suppress
from dataclasses import replace
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine.__main__ import summary  # noqa: E402
from engine.case import play, world  # noqa: E402
from engine.contract import Person, Plan, label, read, require, resolve  # noqa: E402
from engine.engine import prepare  # noqa: E402
from engine.flow import Chart, read_route, route  # noqa: E402
try:  # ruling R21: once the laws hold general rules only, engine/laws.py is gone and the two checks below change
    from engine.laws import check_action, request  # noqa: E402
except ImportError:
    check_action = request = None
from engine.readback import observe  # noqa: E402

ERRORS = (ValueError, TypeError, KeyError, IndexError, UnicodeError, OSError)
POOLS = Path(ROOT, "data", "pools.toml")
REFUSALS = Path(ROOT, "scripts", "refusals.toml")
LIMIT = 5   # seconds for each play in a copy, half the evaluator's limit, so that a play that never ends is named here
CUT, FAR = 180, 10**9   # the minute the restore check saves the case at; a minute past the end of any run
# The case's record as python3 -m engine run writes it, by the scheduler alone: the reader does not open it.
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


def reason(exc: BaseException) -> str:
    """What stopped a check, on one line: a refusal as it is worded, anything else with its kind."""
    return " ".join((str(exc) if isinstance(exc, ERRORS) else "%s: %s" % (type(exc).__name__, exc)).split())


def count(v: object) -> int:
    """How many whole-number figures v holds: one if it is one, and each one held in a list or a map of values."""
    if isinstance(v, int) and not isinstance(v, bool):
        return 1
    if isinstance(v, (tuple, list)):
        return sum(map(count, v))
    return sum(map(count, v.values())) if isinstance(v, Mapping) else 0


def moved(v: object, move) -> object:
    """v again, with move applied to each whole-number figure it holds, in the order held."""
    if isinstance(v, int) and not isinstance(v, bool):
        return move(v)
    if isinstance(v, (tuple, list)):
        items = [moved(e, move) for e in v]
        return type(v)(*items) if hasattr(v, "_fields") else type(v)(items)
    return type(v)({k: moved(e, move) for k, e in v.items()}) if isinstance(v, Mapping) else v


def apart(plan: Plan, j: Person, reverse: bool) -> tuple[Plan, Person]:
    """The plan and one patient again, with no two whole-number figures equal unless both are nought, each figure
    held in a list or a map counting as its own. Each figure is multiplied by one factor and raised by an amount of
    its own smaller than the factor, so every order between two figures holds and every figure that is nought stays
    nought. Figures that were equal are set apart in the order they are held, or in the reverse order. The patients
    in plan.people are left as they are."""
    held = [{k: v for k, v in vars(x).items() if count(v)} for x in (plan, j)]
    factor = 1 + sum(count(v) for f in held for v in f.values())
    rise = iter(range(factor - 1, 0, -1) if reverse else range(1, factor))

    def move(v: int) -> int:
        return v and v * factor + next(rise)

    new = [{k: moved(v, move) for k, v in f.items()} for f in held]
    return replace(plan, **new[0]), replace(j, **new[1])


def agree(plan: Plan, chart: Chart) -> None:
    """For every patient, each action of the route starts the timers the laws expect, and the request it joins
    asks for what the laws bill, once no two figures are equal, whichever way figures that were equal are set
    apart. The laws check what each action takes and gives back, and the leaving record, at the same time."""
    if check_action is None:   # R21: the route's timers and bills are held by the pins and the hand cases
        return
    for j in plan.people:
        for reverse in (False, True):
            w, p = apart(plan, j, reverse)
            compiled = route(w, p, chart)
            for what, action in sorted(compiled.actions.items()):
                event = dict(event=what, changes=[list(e) for e in action.edits], onward=action.leaving)
                due = check_action(event, p, w)
                require(sorted(due) == sorted(action.later), f"The route's timers at {what} are not the laws'")
                joined = action.ask
                if joined:
                    line, bill = request(what, p, w)
                    ours, theirs = (joined, compiled.bills[joined]), (line.split("/")[0], tuple(bill.items()))
                    require(ours == theirs, f"The route's bill at {what} is not the laws'")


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
    """Each casualty alone, in its facility with none of one pool, is refused exactly when the laws bill it for some
    of that pool. A facility with fewer of a pool than its least in data/pools.toml is refused whoever comes, so a
    casualty who is not billed for such a pool shows nothing by it: with a ward, one who never needs a bay."""
    rows, given = read(POOLS)["pool"], {r["id"]: r for r in raw["casualty"]}
    for j in plan.people:
        compiled = route(plan, j, chart)
        if request is None:    # R21: with no laws to bill it, what a request asks for is read from the route itself
            billed = {k for a in compiled.actions.values() if a.ask for k, units in compiled.bills[a.ask] if units}
        else:
            billed = {k for what, a in compiled.actions.items() if a.ask for k in request(what, j, plan)[1]}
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
        for name in row.get("out", ()):
            changed["facility"].pop(name, None)
        try:
            plan = resolve(changed)
            if row.get("ready"):
                prepare(plan)
            said = f"nothing: {plan.title} is played"
        except ValueError as e:
            said = str(e)
        says = row["says"] if isinstance(row["says"], list) else [row["says"]]    # a list: any one of them will do
        require(any(said.endswith(label(s, "says")) for s in says), f"{row['put']} put in place: {said!r}, not {says!r}")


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
    for t in sorted({e["t"] for e in events}):
        opened(plan, [e for e in events if e["t"] <= t], t)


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


def last(done: subprocess.CompletedProcess) -> str:
    """The last line a command wrote as an error, or its exit status."""
    return (done.stderr.strip().splitlines() or ["exit status %d" % done.returncode])[-1][-200:]


def rows_reversed(path: Path, events: list[dict]) -> None:
    """The case played again, by a copy of the engine whose data tables have every list of tables in them, at any
    depth, in reverse order."""
    with tempfile.TemporaryDirectory() as tmp:
        root = copied(tmp)
        for p in Path(root, "data").glob("*.toml"):
            p.write_text(reversed_rows(tomllib.loads(p.read_text(encoding="utf-8"))), encoding="utf-8")
        out = os.path.join(tmp, "record.json")
        try:
            done = subprocess.run([sys.executable, "-B", "-m", "engine.case", str(path.resolve()), "--save", out],
                                  cwd=root, capture_output=True, text=True, timeout=LIMIT)
        except subprocess.TimeoutExpired:
            raise ValueError("still running after %d seconds with every table's rows reversed" % LIMIT) from None
        why = (done.stderr.strip().splitlines() or [""])[-1][-200:]
        require(done.returncode == 0, "refused with every table's rows reversed: " + why)
        require(json.load(open(out))["events"] == events, "the events differ with every table's rows reversed")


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
    """The route table the case is played by, from the kit's root: the one its facility names, or data/route.toml."""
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
    return next(s for s in route["step"] if s.get("timer"))["timer"][0]["after"]


def start(route: dict) -> list:
    return next(s for s in route["step"] if "start" in s)["start"]


def restore(raw: dict) -> None:
    """The case saved at minute CUT is played on by the engine that saved it, and refused by a copy of the engine
    whose route reads its first timer from another figure, though the copy's scheduler still plays the case from the
    start. (The copy's reader would refuse its record: the laws state the route apart from the route table.)"""
    with tempfile.TemporaryDirectory() as tmp:
        plan, state, root = plan_file(tmp, raw), os.path.join(tmp, "state.json"), copied(tmp)
        saved = call(ROOT, "-m", "engine", "run", plan, "--until", str(CUT), "--checkpoint", state)
        require(saved.returncode == 0, f"the case is not saved at minute {CUT}: {last(saved)}")
        pin = next((line.split()[-1] for line in saved.stderr.splitlines() if line.startswith(state)), "")
        again = ("-m", "engine", "restore", state, "--pin", pin, "--plan", plan, "--until", str(FAR))
        played = call(ROOT, *again)
        require(played.returncode == 0, f"the engine that saved the state at minute {CUT} refuses it: {last(played)}")
        for route, was, now in others(first_timer, table(raw)):
            Path(root, table(raw)).write_text(written(route), encoding="utf-8")
            if call(root, "-c", WRITE, plan, os.path.join(tmp, "copy.json")).returncode == 0:
                break
        else:
            raise ValueError("no other figure the route reads can run its first timer and still play the case")
        refused = call(root, *again).returncode != 0
        require(refused, f"the state saved at minute {CUT} is played on by a copy of the engine whose route runs its "
                         f"first timer for {now}, not {was}")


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
        require(opened_copy.returncode != 0, f"a record whose casualties enter after their {now} figure, not their "
                                             f"{was} ({'; '.join(moved_in)}), is read without complaint by a reader "
                                             f"whose route table says so")


def checks(path: Path) -> list[tuple[str, object]]:
    raw = world(path)
    plan, record = resolve(raw), {}
    # once a facility names its own route (turn E3) the plan carries it as plan.route; until then there is one route
    chart = read_route(plan.route) if getattr(plan, "route", None) is not None else read_route()

    def events() -> list[dict]:
        """The case played as engine/case.py plays it, once."""
        if "events" not in record:
            record["events"] = play(raw)["events"]
        return record["events"]

    return [
        ("timers and bills", lambda: agree(plan, chart)),
        ("scarce", lambda: scarce(plan, raw, chart)),
        ("refusals", lambda: refused(raw)),
        ("opened", lambda: every_minute(plan, events())),
        ("rows reversed", lambda: rows_reversed(path, events())),
        ("restore", lambda: restore(raw)),
        ("arrivals", lambda: arrivals(raw)),
    ]


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    try:
        found = checks(Path(sys.argv[1]))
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
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
