"""Independent arithmetic for the ward hand case. No engine code. Rules: R10/R38 (place after surgery reserved before
surgery starts), R16, R22 (no hold-back), R25 (ward beds + surge are one pool; never step up), R37, R39, R14 (ventilated
stay in the bay), R18 (staff never limit). Priority then time of asking within those who can go."""
import heapq, sys
def run(beds, surge, cas, bays=1, tables=1, vehicles=2, T=30, B=30, W=30, STEP=240, FIT=240, TRIP=180):
    free = {"table": tables, "team": 1, "bay": bays, "ward": beds + surge, "vehicle": vehicles}
    ev, seq, log, waiting, inward, surge_min, last = [], 0, [], [], 0, 0, 0
    def at(t, what, c):
        nonlocal seq; seq += 1; heapq.heappush(ev, (t, seq, what, c))
    for c in cas: at(c["t"], "arrive", c)
    def need(c, stage):
        if stage == "operate": return ["table", "team", "bay" if c["critical"] else "ward"]
        if stage == "step": return ["ward"]
        if stage == "package": return ["vehicle"]
    def serve(t):
        nonlocal inward
        moved = True
        while moved:
            moved = False
            for w in sorted(waiting, key=lambda w: (w[0]["pr"], w[2])):
                c, stage, asked = w
                if all(free[k] >= 1 for k in need(c, stage)):
                    for k in need(c, stage): free[k] -= 1
                    waiting.remove(w); moved = True
                    log.append((t, c["id"], stage, t - asked))
                    if stage == "operate": at(t + c["surg"], "finished", c)
                    elif stage == "step":
                        inward += 1; at(t + B, "free:bay", c); at(t + FIT, "fit", c)
                    else: at(t + c["pack"] + c["hand"], "exit", c)
                    break
    while ev:
        t, _, what, c = heapq.heappop(ev)
        surge_min += max(0, inward - beds) * (t - last); last = t
        if what == "arrive": waiting.append((c, "operate", t))
        elif what == "finished":
            free["team"] += 1; at(t + T, "free:table", c); log.append((t, c["id"], "admit", 0))
            if not c["critical"]: inward += 1; at(t + FIT, "fit", c)
            elif c.get("vent"): at(t + FIT, "fit", c)
            else: at(t + STEP, "stable", c)
        elif what == "stable": waiting.append((c, "step", t)); log.append((t, c["id"], "stable", 0))
        elif what == "fit": waiting.append((c, "package", t))
        elif what == "exit":
            log.append((t, c["id"], "exit", 0)); at(t + TRIP, "free:vehicle", c)
            if c["critical"] and c.get("vent"): at(t + B, "free:bay", c)
            else: inward -= 1; at(t + W, "free:ward", c)
        elif what.startswith("free:"): free[what[5:]] += 1
        serve(t)
    return log, last, surge_min
cas = [dict(id="B", t=0, pr=1, surg=60, critical=True, pack=30, hand=15),
       dict(id="W", t=30, pr=2, surg=60, critical=False, pack=30, hand=15),
       dict(id="C", t=60, pr=2, surg=60, critical=True, pack=30, hand=15)]
for beds, surge in ((1, 0), (1, 1)):
    log, end, sm = run(beds, surge, cas)
    print(f"--- ward {beds} bed, {surge} surge: ends {end}, surge in use {sm} min")
    for r in log: print("  %5d %s %-8s%s" % (r[0], r[1], r[2], ("  waited %d" % r[3]) if r[3] else ""))
