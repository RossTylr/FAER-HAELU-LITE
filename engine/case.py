"""Run one hand case to its last event and write the record. kit.toml's [engine] run calls this.

A hand case is the engine's input plus the owner's expected rows. Only the parts the engine takes are passed on, and a
setting the case does not state is taken from data/assumptions.toml. Before it is played, the route is checked against
the engine's own laws with no two figures equal, both ways round where the case gives two the same value, so that it
cannot wait on, take units by, be billed by, or count what is still owed by one figure in place of another unseen; each
casualty alone, in its facility with none of one pool, must be refused exactly when the laws bill it for some of that
pool; and each change data/refusals.toml makes to it must be refused as written. Before it is saved, the record is read
back and checked by the engine's own laws, exactly as a saved run is, and opened at each minute it writes something, as
a planner may open it: each report, and the summary printed from it, must say what the record has written by then.
"""

from __future__ import annotations
import argparse
from contextlib import suppress
from dataclasses import replace
from pathlib import Path
import tomllib
from .contract import Person, Plan, digest, encode, label, loads, read, require, resolve
from .engine import execute, prepare
from .flow import Chart, read_route, route
from .laws import check_action, request
from .readback import inspect, observe
from .__main__ import summary

ASSUMPTIONS = Path(__file__).resolve().parent.parent / "data" / "assumptions.toml"
REFUSALS = ASSUMPTIONS.with_name("refusals.toml")
FAR = 10**9


def fill(into: object, given: object, over: bool = False) -> None:
    """Add each setting given that into lacks, or with over replace each it has. Lists take it into every table."""
    if isinstance(into, list):
        for row in into:
            fill(row, given, over)
    elif isinstance(into, dict) and isinstance(given, dict):
        for key, value in given.items():
            if key in into and isinstance(value, dict):
                fill(into[key], value, over)
            elif (key in into) == over:
                into[key] = value


def world(path: Path) -> dict:
    case = tomllib.loads(path.read_text(encoding="utf-8"))
    raw = {k: case[k] for k in ("name", "facility", "casualty") if k in case}
    fill(raw, tomllib.loads(ASSUMPTIONS.read_text(encoding="utf-8")))
    return raw


def whole(v: object) -> bool:
    """Whether v is one whole-number figure, or a non-empty list of them, each item counting as its own figure."""
    items = v if isinstance(v, tuple) and len(v) > 0 else (v,)
    return all(isinstance(e, int) and not isinstance(e, bool) for e in items)


def apart(plan: Plan, j: Person, reverse: bool) -> tuple[Plan, Person]:
    """The plan and one patient again, with no two whole-number figures equal unless both are nought, each item of
    a list of whole numbers counting as a figure. Each figure is multiplied by one factor and raised by an amount of
    its own smaller than the factor, so every order between two figures holds and every figure that is nought stays
    nought. Figures that were equal are set apart in the order they are listed, or in the reverse order."""
    figures = [{k: v for k, v in vars(x).items() if whole(v)} for x in (plan, j)]
    factor = 1 + sum(len(v) if isinstance(v, tuple) else 1 for f in figures for v in f.values())
    rise = iter(range(factor - 1, 0, -1) if reverse else range(1, factor))

    def move(v: int) -> int:
        return v and v * factor + next(rise)

    moved = [{k: tuple(map(move, v)) if isinstance(v, tuple) else move(v) for k, v in f.items()} for f in figures]
    return replace(plan, **moved[0]), replace(j, **moved[1])


def agree(plan: Plan, chart: Chart) -> None:
    """For every patient, each action of the route starts the timers the laws expect, and the request it joins
    asks for what the laws bill, once no two figures are equal, whichever way figures that were equal are set
    apart. The laws check what each action takes and gives back, and the leaving record, at the same time."""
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


def scarce(plan: Plan, raw: dict, chart: Chart) -> None:
    """Each casualty alone, with none of one pool, is refused exactly when the laws bill it for some of that pool."""
    for j, r in zip(plan.people, sorted(raw["casualty"], key=lambda c: c["id"])):
        billed = {k for what, a in route(plan, j, chart).actions.items() if a.ask for k in request(what, j, plan)[1]}
        for pool, _ in plan.capacities:
            played = False
            with suppress(ValueError):
                played = bool(resolve({**raw, "casualty": [r]}, pool))
            require(played != (pool in billed), f"With no {pool}, {j.id} is {'played' if played else 'refused'}")


def refused(raw: dict) -> None:
    """With what each row of data/refusals.toml puts in place, the world is refused in the words that row gives."""
    for row in read(REFUSALS)["refusal"]:
        fill(changed := loads(encode(raw)), row["put"], True)
        try:
            said = f"nothing: {resolve(changed).title} is played"
        except ValueError as e:
            said = str(e)
        require(said.endswith(label(row["says"], "says")), f"{row['put']} put in place: {said!r}, not {row['says']!r}")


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


def play(raw: dict) -> dict:
    """Run far enough to find the last event, then exactly to it, so the record ends where the run does."""
    resolved, chart = resolve(raw), read_route()
    refused(raw)
    agree(resolved, chart)
    scarce(resolved, raw, chart)
    plan = prepare(resolved)
    events = execute(plan, FAR).events
    until = events[-1]["t"] if events else 0
    part = execute(plan, until)
    record = dict(schema="haelu-lite/1", input=raw, until=until, events=part.events, state=part.state)
    inspect(record, digest(record))
    for t in sorted({e["t"] for e in part.events}):
        opened(resolved, [e for e in part.events if e["t"] <= t], t)
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("--save", type=Path, required=True)
    parser.add_argument("--setting", default="")
    a = parser.parse_args()
    try:
        require(not a.setting, f"Unsupported platform setting {a.setting}")
        a.save.write_bytes(encode(play(world(a.case))) + b"\n")
    except (ValueError, TypeError, KeyError, UnicodeError, OSError, IndexError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
