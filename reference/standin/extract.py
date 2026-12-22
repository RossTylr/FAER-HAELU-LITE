"""Extraction in five steps. Each step takes ONE more facet from data and leaves the rest to the old route()
(strangler form): so each is a change the real engine could ship on its own, checked identical on the grid."""
from harness import flow
from shapes import Action, Route
from interp import value, route_from_data

def _quantities(plan, j, T):
    row = next(r for r in T["levels"] if all(getattr(j, k) for k in r["when"]))
    q = {}
    for name, x in list(row["draws"].items()) + list(T["derived"].items()):
        q[name] = value(x, plan, j, q)
    return q

def step1(plan, j, T):
    """Sequence and timers from data. Edits, bills, onward: old route."""
    old = flow.route(plan, j)
    acts = {s["name"]: Action(old.actions[s["name"]].edits,
                              tuple((value(d, plan, j, {}), nxt) for d, nxt in s.get("later", ())),
                              s.get("ask", "")) for s in T["sequence"]}
    return Route(acts, old.bills, old.onward)

def step2(plan, j, T):
    """+ place holdings from data. Staff and ventilator edits: old route, filtered by pool."""
    r = step1(plan, j, T)
    place_pools = {e[0] for rows in T["places"].values() for e in rows}
    acts = {}
    for name, a in r.actions.items():
        places = tuple(tuple(e) for e in T["places"].get(name, ()))
        rest = tuple(e for e in a.edits if e[0] not in place_pools)
        acts[name] = Action(places + rest, a.later, a.ask)
    return Route(acts, r.bills, r.onward)

def step3(plan, j, T):
    """+ staff and equipment draws from the level lookup. Bills, onward: old route."""
    r = step2(plan, j, T)
    q = _quantities(plan, j, T)
    acts = {}
    for name, a in r.actions.items():
        rows = T["places"].get(name, []) + T["support"].get(name, [])
        edits = tuple((e[0], e[1], value(e[2], plan, j, q)) for e in rows if len(e) < 4 or q[e[3]])
        acts[name] = Action(edits, a.later, a.ask)
    return Route(acts, r.bills, r.onward)

def step4(plan, j, T):
    """+ bills from data. Onward: old route."""
    r = step3(plan, j, T)
    new = route_from_data(plan, j, T["tables"])
    return Route(r.actions, new.bills, r.onward)

def step5(plan, j, T):
    """Everything from data: the old route() is no longer called."""
    return route_from_data(plan, j, T["tables"])

STEPS = [("1 sequence and timers", step1), ("2 place holdings", step2), ("3 staff draws by lookup", step3),
         ("4 bills", step4), ("5 onward record", step5)]
