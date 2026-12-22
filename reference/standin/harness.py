"""Harness: makes the transcribed route() runnable and builds the REFERENCE grid. Standard library, python3 -I."""
import importlib.util, itertools, os
from dataclasses import dataclass
HERE = os.path.dirname(os.path.abspath(__file__))

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

flow = load(os.path.join(HERE, "flow_py_transcribed.py"), "flow")

@dataclass(frozen=True)
class Plan:                      # minimal stand-in: only the fields route() reads
    nursing: tuple = (15, 30, 60)
    medical: tuple = (15, 30)    # (cover, packing)
    pack_points: int = 30
    table_reset: int = 30
    settle: int = 240
    bay_reset: int = 30
    trip: int = 180
    admission: str = "coverage"
    care_runs: bool = False          # rule change (a); OFF = today's engine
    brings_ventilator: bool = True   # rule change (b); True = today's engine

@dataclass(frozen=True)
class Person:
    vent: bool = False
    critical: int = 0
    ward: int = 0
    surgery: int = 150
    pack: int = 45
    handover: int = 15
    repeat: object = None

def canon(r):
    """Full output of a route as plain nested tuples. Fields added by the rule changes appear only when non-empty,
    so a route with the changes OFF canonicalises exactly like the original."""
    acts = []
    for name, a in r.actions.items():                      # dict order is part of the output
        row = [name, tuple(a.edits), tuple(a.later), a.ask]
        for extra in ("unless", "drop"):
            if getattr(a, extra, ()):
                row.append((extra, tuple(getattr(a, extra))))
        acts.append(tuple(row))
    out = [tuple(acts), tuple(r.bills.items()), tuple(r.onward.items())]
    if getattr(r, "clocks", ()):
        out.append(("clocks", tuple(r.clocks)))
    return tuple(out)

def grid():
    """4,608 combinations: vent, critical zero/non-zero, both admission policies, a spread of staff points."""
    out = []
    for vent, critical, ward, nursing, medical, pp, adm, repeat, timers in itertools.product(
            (False, True), (0, 300, 5760), (4320, 8640),
            ((15, 30, 60), (20, 20, 20), (0, 30, 60), (10, 60, 60)),
            ((15, 30), (0, 0), (10, 10), (15, 0)),          # last: packing below cover
            (0, 20, 45, 90), ("coverage", "packaging_margin"), (None, 100, 1440),
            ((30, 240, 30, 180), (20, 400, 45, 90))):        # settle 400 exceeds critical 300
        plan = Plan(nursing=nursing, medical=medical, pack_points=pp, admission=adm,
                    table_reset=timers[0], settle=timers[1], bay_reset=timers[2], trip=timers[3])
        out.append((plan, Person(vent=vent, critical=critical, ward=ward, repeat=repeat)))
    return out

def reference():
    return [canon(flow.route(p, j)) for p, j in grid()]

def compare(fn, ref=None, cases=None):
    """Returns (identical count, first differing case or None)."""
    cases = cases or grid()
    ref = ref or reference()
    for i, (p, j) in enumerate(cases):
        got = canon(fn(p, j))
        if got != ref[i]:
            return i, (p, j, ref[i], got)
    return len(cases), None

if __name__ == "__main__":
    print(len(grid()), "cases;", len(set(reference())), "distinct reference outputs")
