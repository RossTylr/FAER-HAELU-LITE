"""Generic route compiler. Reads plain data; knows no pool, no step and no stage by name."""
from shapes import Action, Route

def value(x, plan, person, q):
    """A number, None, a quantity name, or a small list expression."""
    if isinstance(x, str):
        return q[x]
    if not isinstance(x, list):
        return x
    op, a = x[0], x[1:]
    go = lambda y: value(y, plan, person, q)
    if op == "lit":
        return a[0]
    if op in ("plan", "person"):
        got = getattr(plan if op == "plan" else person, a[0])
        return got[go(a[1])] if len(a) > 1 else got
    if op == "if":
        return go(a[1] if go(a[0]) else a[2])
    if op == "some":
        return go(a[0]) is not None
    return {"sub": lambda l, r: l - r, "max": max}[op](go(a[0]), go(a[1]))

def route_from_data(plan, person, data):
    row = next(r for r in data["levels"] if all(getattr(person, k) for k in r["when"]))
    q = {}
    for name, x in list(row["draws"].items()) + list(data["derived"].items()):
        q[name] = value(x, plan, person, q)
    v = lambda x: value(x, plan, person, q)
    actions = {}
    for s in data["steps"]:
        edits = tuple((e[0], e[1], v(e[2])) for e in s.get("edits", ()) if len(e) < 4 or v(e[3]))
        later = tuple((v(d), nxt) for d, nxt in s.get("later", ()))
        actions[s["name"]] = Action(edits, later, s.get("ask", ""))
    bills = {}
    for b in data["bills"]:
        amounts = b["amounts"]
        if "by" in b:
            amounts = amounts.get(v(b["by"]), amounts["*"])
        bills[b["name"]] = tuple(sorted((k, v(x)) for k, x in amounts.items() if v(x)))
    return Route(actions, bills, {k: v(x) for k, x in data["onward"].items()})
