"""Checker that stays independent when the route is data. It reads the RAW data rows and the RECORD only; it never
calls the compiler and never replays edits forward. Shared with the compiler: the data rows, and the small expression
reader `value` (stated, not hidden). No pool or step names here either."""
from interp import value

def laws(data, plan, person, log, held_end):
    """Returns a list of violations (empty = pass)."""
    row = next(r for r in data["levels"] if all(getattr(person, k) for k in r["when"]))
    q = {}
    for name, x in list(row["draws"].items()) + list(data["derived"].items()):
        q[name] = value(x, plan, person, q)
    rows = {s["name"]: s for s in data["steps"]}
    bills = {}
    for b in data["bills"]:
        amounts = b["amounts"]
        if "by" in b:
            amounts = amounts.get(value(b["by"], plan, person, q), amounts["*"])
        bills[b["name"]] = {k: value(x, plan, person, q) for k, x in amounts.items()}
    bad = []
    if held_end:                                             # L1 conservation: every holding opened is closed
        bad.append(("L1 still held at end", sorted(held_end)))
    names = [n for _, n, _ in log]
    pools = {e[0] for s in data["steps"] for e in s.get("edits", ())}
    before = {}
    for i, (now, name, snap) in enumerate(log):
        if name not in rows:
            if snap != before:
                bad.append(("L2 a skipped step changed holdings", now, name))
            continue
        for pool in sorted(pools | set(snap)):               # L2 state lookup, BACKWARD: the last row that names the pool
            want = None
            for back in range(i, -1, -1):
                hit = [e for e in rows.get(names[back], {}).get("edits", ())
                       if e[0] == pool and (len(e) < 4 or q[e[3]])]
                if hit:
                    e = hit[-1]
                    want = None if e[1] == "free" else (e[1], value(e[2], plan, person, q))
                    break
            if snap.get(pool) != want:
                bad.append(("L2 holding differs from data row", now, name, pool, snap.get(pool), want))
            rise = (snap[pool][1] if pool in snap else 0) - (before[pool][1] if pool in before else 0)
            opened = pool in snap and pool not in before
            if (rise > 0 or opened) and rise > bills.get(name, {}).get(pool, 0):   # L3 nothing taken unasked
                bad.append(("L3 took more than its bill", now, name, pool, rise))
        before = snap
    return bad
