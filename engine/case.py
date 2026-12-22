"""Run one hand case to its last event and write the record. kit.toml's [engine] run calls this.

A hand case is the engine's input plus the owner's expected rows. Only the parts the engine takes are passed on,
and a setting the case does not state is taken from data/assumptions.toml. Before it is played, the route is checked
against the engine's own laws with no two figures equal, so that it cannot wait on one figure in place of another
unseen where the case gives both the same value. Before it is saved, the record is read back and checked by the
engine's own laws, exactly as a saved run is.
"""

from __future__ import annotations
import argparse
from dataclasses import replace
from pathlib import Path
import tomllib
from .contract import Person, Plan, digest, encode, require, resolve
from .engine import execute, prepare
from .flow import Step, read_route, route
from .laws import check_action
from .readback import inspect

ASSUMPTIONS = Path(__file__).resolve().parent.parent / "data" / "assumptions.toml"
FAR = 10**9


def fill(into: object, given: object) -> None:
    """Add each setting in given that into lacks. A list of tables takes the setting into every table."""
    if isinstance(into, list):
        for row in into:
            fill(row, given)
    elif isinstance(into, dict) and isinstance(given, dict):
        for key, value in given.items():
            if key in into:
                fill(into[key], value)
            else:
                into[key] = value


def world(path: Path) -> dict:
    case = tomllib.loads(path.read_text(encoding="utf-8"))
    raw = {k: case[k] for k in ("name", "facility", "casualty") if k in case}
    fill(raw, tomllib.loads(ASSUMPTIONS.read_text(encoding="utf-8")))
    return raw


def apart(plan: Plan, j: Person) -> tuple[Plan, Person]:
    """The plan and one patient again, with no two whole-number figures equal unless both are nought. Each figure
    is multiplied by one factor and raised by an amount of its own smaller than the factor, so every order between
    two figures holds and every figure that is nought stays nought."""
    figures = [
        {k: v for k, v in vars(x).items() if isinstance(v, int) and not isinstance(v, bool)}
        for x in (plan, j)
    ]
    factor = 1 + sum(map(len, figures))
    rise = iter(range(1, factor))
    moved = [{k: v and v * factor + next(rise) for k, v in f.items()} for f in figures]
    return replace(plan, **moved[0]), replace(j, **moved[1])


def agree(plan: Plan, sequence: tuple[Step, ...]) -> None:
    """For every patient, each action of the route starts the timers the laws expect once no two figures are equal.
    The laws check what each action takes and gives back, and the leaving record, at the same time."""
    for j in plan.people:
        w, p = apart(plan, j)
        compiled = route(w, p, sequence)
        for what, action in sorted(compiled.actions.items()):
            event = dict(event=what, changes=[list(e) for e in action.edits], onward=compiled.onward)
            due = check_action(event, p, w)
            require(sorted(due) == sorted(action.later), f"The route's timers at {what} are not the laws'")


def play(raw: dict) -> dict:
    """Run far enough to find the last event, then exactly to it, so the record ends where the run does."""
    resolved = resolve(raw)
    agree(resolved, read_route())
    plan = prepare(resolved)
    events = execute(plan, FAR).events
    until = events[-1]["t"] if events else 0
    part = execute(plan, until)
    record = dict(schema="haelu-lite/1", input=raw, until=until, events=part.events, state=part.state)
    inspect(record, digest(record))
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
