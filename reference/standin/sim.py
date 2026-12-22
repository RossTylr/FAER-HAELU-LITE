"""STAND-IN executor for ONE patient (the real engine.py could not be retrieved). Generic: no pool or step names.
Plays a compiled Route: timers, requests granted when every pool on the bill is available, clocks with triggers."""
import heapq

def play(route, free_from=None, fault=None):
    free_from = free_from or {}
    held, log, heap, dead, seq = {}, [], [], set(), [0]
    clock = {c[0]: {"banked": 0, "since": None, "fired": set(), "gen": 0} for c in route.clocks}

    def push(minute, name, tag=None):
        seq[0] += 1
        heapq.heappush(heap, (minute, seq[0], name, tag))

    def apply(now, name):
        a = route.actions[name]
        if any(p in held for p in a.unless):
            log.append((now, name + " (skipped)", dict(held)))
            return
        for i, (m, s, n2, tag) in enumerate(heap):
            if n2 in a.drop and tag is None:
                dead.add(s)
        for pool, mode, units in a.edits:
            if mode == "free":
                if fault != "never_free" or pool != sorted(held)[0]:
                    held.pop(pool, None)
            else:
                held[pool] = ("working" if fault == "wrong_mode" and mode == "blocked" else mode, units)
        log.append((now, name, dict(held)))
        for c in route.clocks:
            st = clock[c[0]]
            if name in c[2] and st["since"] is not None:
                st["banked"] += now - st["since"]; st["since"] = None; st["gen"] += 1
            if name in c[1] and st["since"] is None:
                st["since"] = now
                for at, nxt in c[5]:
                    if nxt not in st["fired"]:
                        push(now + at - st["banked"], nxt, (c[0], st["gen"]))
        for delay, nxt in a.later:
            push(now + delay + (1 if fault == "late_timer" else 0), nxt)
        if a.ask:
            ready = max([now] + [free_from.get(pool, 0) for pool, _ in route.bills.get(a.ask, ())])
            push(ready, a.ask)

    push(0, next(iter(route.actions)))
    while heap:
        now, s, name, tag = heapq.heappop(heap)
        if s in dead:
            continue
        if tag is not None:
            st = clock[tag[0]]
            if st["gen"] != tag[1] or name in st["fired"]:
                continue
            st["fired"].add(name)
        apply(now, name)
    leaving = dict(route.onward)
    for c in route.clocks:
        left = care = clock[c[0]]["banked"]
        for k in c[3]:
            used = min(max(leaving[k], 0), left)
            leaving[k] -= used; left -= used
        for k in c[4]:
            if leaving[k] is not None:
                leaving[k] -= care
        leaving["care_minutes"] = care
    return log, held, leaving

def intervals(log):
    """Per pool: merged (pool, mode, units, from, to); zero-length spans dropped. Derived from the record only."""
    spans, cur, last = [], {}, {}
    for now, _, snap in log:
        for pool in sorted(set(cur) | set(snap)):
            was, new = cur.get(pool), snap.get(pool)
            if was and was[:2] != new:
                if now > was[2]:
                    k = last.get(pool)
                    if k is not None and spans[k][1:3] == was[:2] and spans[k][4] == was[2]:
                        spans[k] = spans[k][:4] + (now,)
                    else:
                        last[pool] = len(spans)
                        spans.append((pool,) + was + (now,))
                del cur[pool]
            if new and pool not in cur:
                cur[pool] = new + (now,)
    return sorted(spans, key=lambda s: (s[3], s[0])), cur
