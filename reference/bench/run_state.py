#!/usr/bin/env python3
"""Runner: reproduces every number of the state-first bench into state_run.txt. python3 -I run_state.py"""
import os
import statistics
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from state import Sim
import state_data as D

OUT = open(os.path.join(HERE, "state_run.txt"), "w")
N, WIN, DRAIN = 40, 7200, 7200 + 90 * 1440
KINDS_SEEN, REC = set(), {}


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    OUT.write(s + "\n")


def go(f, lifts, until=WIN, drain=DRAIN):
    s = Sim(f, D.IVS, lifts).run(until)
    sh, un = s.shares(), dict(s.un)
    s.run(drain)
    for r in s.rec:
        KINDS_SEEN.add(r[2])
        REC[r[2]] = REC.get(r[2], 0) + 1
    return s, sh, un, bool(s.inside) and s.next_due() is None


def log(s, pid=None, skip=()):
    for t, i, k, text in s.rec:
        if (pid is None or i in pid) and k not in skip:
            P("   %5d  %-2s %-8s %s" % (t, i, k, text))


def mins(s, until, only=None):
    P("   %-10s %7s %8s %9s %7s %6s %6s %7s %7s  blocked by" % (
        "resource", "work", "blocked", "reserved", "turn", "away", "off", "free", "unmet"))
    for r, v in s.shares().items():
        if only and r not in only:
            continue
        c = s.cap(r) * until
        P("   %-10s %7.0f %8.0f %9.0f %7.0f %6.0f %6.0f %7.0f %7.0f  %s" % (
            r, v.get("work", 0) * c, v["blocked"] * c, v.get("reserved", 0) * c, v.get("turnaround", 0) * c,
            v.get("away", 0) * c, v.get("off", 0) * c, v["free"] * c, s.un.get(r, 0),
            " ".join("%s:%.0f" % (k, x * c) for k, x in sorted(v["by"].items()))))


def ms(xs):
    return "%6.1f (sd %5.1f)" % (statistics.mean(xs), statistics.pstdev(xs))


def late(base):
    return D.fac(base, plat_crit={"from": 7000}, plat_str={"from": 7000})


# =============================================================================================== 0
P("0. CHECK: casualty A alone, platforms available, against the DRAFT rows in 01_110.toml (minutes x units)")
s = Sim(D.fac(D.ONE_ONE_ZERO), D.IVS, D.hand("A")).run(2000)
log(s)
mins(s, 2000)
P("   expected from the toml: table 150 work + 30 turnaround; bed 150 reserved, 300 work, 30 turnaround;")
P("   ventilator 150 reserved + 300 work; nurse 60x300 = 18000; doctor 15x240 + 30x45 + 15x15 = 5175; platform 60 reserved")

# =============================================================================================== 1
P("\n1. THE DELAY CASE: 1/1/0, casualty A, no platform until minute 7,000")
for frozen, name in ((1, "(i) FROZEN clocks (the real engine today)"), (0, "(ii) RUNNING care clocks")):
    P("  " + name)
    s = Sim(D.fac(late(D.ONE_ONE_ZERO), opt={"frozen": frozen}), D.IVS, D.hand("A")).run(7300)
    log(s)
    mins(s, 7300, ("table", "team", "cc_bed", "vent", "cc_nurse", "cc_doc"))
P("  A with B and C (same delay)")
for frozen, name in ((1, "(i) frozen"), (0, "(ii) running")):
    s = Sim(D.fac(late(D.ONE_ONE_ZERO), opt={"frozen": frozen}), D.IVS, D.hand("ABC")).run(9000)
    P("  %s: at-door patient-minutes %d" % (name, s.door))
    for pid in "ABC":
        ev = [(t, x) for t, i, k, x in s.rec if i == pid and (k in ("loaded", "leave") or x.startswith(
            ("enters table", "rtt holding")))]
        P("     %s  " % pid + "; ".join("%d %s" % (t, x.split(" holding")[0].split(";")[0]) for t, x in ev))
    mins(s, 9000, ("table", "cc_bed", "vent", "cc_nurse"))

# =============================================================================================== 2
P("\n2. VENTILATOR ON TRANSFER: 1/1/0, two ventilated casualties (0 and 30), one ventilator, round trip 180")


def two():
    a, b = D.hand("A")[0][1][0], D.hand("A")[0][1][0]
    b["id"] = "A2"
    return [(0, [a]), (30, [b])]


for name, plat in (("A: platform meets the standing need", {}),
                   ("B: node ventilator leaves with the patient", {"vent": 1}),
                   ("B + escort nurse from the node", {"vent": 1, "cc_nurse": 60}),
                   ("B + escort doctor from the node (whole doctor)", {"vent": 1, "cc_doc": 60}),
                   ("B + escort doctor, node given TWO doctors", {"vent": 1, "cc_doc": 60})):
    s = Sim(D.fac(D.ONE_ONE_ZERO, rows=D.standing(plat3=plat), cc_doc=2 if "TWO" in name else 1), D.IVS,
            two()).run(2000)
    op = [t for t, i, k, x in s.rec if i == "A2" and x.startswith("enters table")]
    st = [t for t, i, k, x in s.rec if i == "A2" and k == "start" and x.startswith("surgery")]
    ld = [t for t, i, k, x in s.rec if i == "A2" and k == "loaded"]
    P("  %s: second casualty on the table %s, surgery starts %s, loaded %s, all gone %s" % (
        name, op, st, ld, max(p["out"] for p in s.left) if len(s.left) == 2 else "NOT"))
    mins(s, 2000, ("vent", "cc_nurse", "cc_doc", "cc_bed", "table"))
    w = [x for t, i, k, x in s.rec if i == "A2" and k == "wait"]
    P("     second casualty's waits: " + " | ".join(w))


# =============================================================================================== 3
def batch(base, mk, opt, rows=None, pre=False, **counts):
    out = {"lock": 0, "ring": None, "treated": 0, "total": 0, "sh": [], "un": [], "cnt": {}, "full": [], "seeds": []}
    for seed in range(N):
        lifts = mk(seed)
        out["total"] += sum(len(x[1]) for x in lifts)
        f = D.fac(base, opt=opt, rows=rows, **counts)
        s, sh, un, lk = go(D.preset(f) if pre else f, lifts)
        out["lock"] += lk
        if lk:
            out["seeds"].append(seed)
        if lk and out["ring"] is None:
            out["ring"] = (seed, s.t, s.ring(), [(p["id"], p["kind"], dict(p["short"])) for p in s.inside])
        out["treated"] += len(s.left)
        out["sh"].append(sh)
        out["un"].append(un)
        out["full"].append(max([r for r in sh if f["res"][r].get("place") and r != "team"],
                               key=lambda r: (sh[r]["full"], r)))
        for k, v in s.count.items():
            out["cnt"][k] = out["cnt"].get(k, 0) + v
    return out


def col(o, r, k="blocked"):
    return [100 * x[r].get(k, 0) for x in o["sh"]]


def unmet(o):
    tot = {}
    for u in o["un"]:
        for r, v in u.items():
            tot[r] = tot.get(r, 0) + v
    return " ".join("%s:%.0f" % (r, v / N) for r, v in sorted(tot.items())) or "none"


def showring(o):
    if o["ring"]:
        seed, t, ring, ins = o["ring"]
        P("     first lock: seed %d, stuck at minute %d, %d patients inside" % (seed, t, len(ins)))
        for e in ring or ():
            P("        patient %s: %s wants %s, kept by patient %s" % e)
        if not ring:
            P("        no ring found; inside: %s" % ins[:6])


P("\n3. HARD AGAINST SOFT: %d streams of 5 days, drawn escalations on; lock = patients inside and nothing dated left" % N)
VAR = [("HARD", {"hard": D.RULES["HARD"]}), ("HARD, staff reserved ahead", {"hard": D.RULES["HARD"], "ahead_bill": 1}),
       ("SOFT", {"hard": ()}), ("SPLIT", {"hard": D.RULES["SPLIT"]}),
       ("SPLIT, staff reserved ahead", {"hard": D.RULES["SPLIT"], "ahead_bill": 1}),
       ("HARD, no exchange", {"hard": D.RULES["HARD"], "exchange": 0}),
       ("SOFT, no exchange", {"hard": (), "exchange": 0}),
       ("SPLIT, no exchange", {"hard": D.RULES["SPLIT"], "exchange": 0}),
       ("SPLIT, staff ahead, no exchange", {"hard": D.RULES["SPLIT"], "ahead_bill": 1, "exchange": 0}),
       ("SOFT, clock runs while short", {"hard": (), "short_clock": 1}),
       ("SPLIT, clock runs while short", {"hard": D.RULES["SPLIT"], "short_clock": 1}),
       ("HARD, clock runs while short", {"hard": D.RULES["HARD"], "short_clock": 1}),
       ("SPLIT, staff ahead, clock runs short", {"hard": D.RULES["SPLIT"], "ahead_bill": 1, "short_clock": 1})]
LEAN = dict(resus_nurse=1, cc_nurse=1, vent=1)
VB = D.standing(plat3={"vent": 1})
KEEP = {}
for fname, base, mk, places, rows, cnts in (
        ("Role 2 reference, 5 a day", D.REFERENCE, lambda s: D.stream(s), ("table", "bay", "cc_bed"), None, {}),
        ("Role 2 LEAN (1 bay nurse, 1 critical care nurse, 1 ventilator), 5 a day", D.REFERENCE,
         lambda s: D.stream(s), ("table", "bay", "cc_bed"), None, LEAN),
        ("1/1/0, 3 a day", D.ONE_ONE_ZERO, lambda s: D.stream110(s), ("table", "cc_bed"), None, {}),
        ("1/1/0, 3 a day, Variant B (the ventilator leaves with the patient)", D.ONE_ONE_ZERO,
         lambda s: D.stream110(s), ("table", "cc_bed"), VB, {})):
    P("  " + fname)
    P("   %-32s %5s %9s  %s   unmet need, unit-minutes per stream in the 5 days" % (
        "rule", "locks", "treated", "  ".join("%s blocked%%" % x for x in places)))
    for name, opt in VAR:
        o = batch(base, mk, opt, rows, **cnts)
        P("   %-32s %5d %4d/%4d  %s   %s   [exchanges %d]" % (
            name, o["lock"], o["treated"], o["total"], "  ".join(ms(col(o, x)) for x in places), unmet(o),
            o["cnt"].get("exchange", 0)))
        showring(o)

# =============================================================================================== 4
P("\n4. THE AIRWAY UNDER HARD: reference with ONE ventilator and two doctors (so the ventilator is what binds)")


def airway_pair():
    x = D.pt("X", 1, [{"kind": "bay", "on": [{"at": 0, "iv": "resus", "dur": 30}, {"at": 0, "iv": "airway"}]},
                      {"kind": "cc", "care": 1000, "on": [D.EXTUBATE(600), D.STEPDOWN(1000)]},
                      {"kind": "ward", "care": 500}, D.evac()], dep=2)
    y = D.pt("Y", 1, [{"kind": "bay", "on": [{"at": 0, "iv": "resus", "dur": 30}, {"at": 0, "iv": "airway"}]},
                      {"kind": "cc", "care": 1000, "on": [D.EXTUBATE(600), D.STEPDOWN(1000)]},
                      {"kind": "ward", "care": 500}, D.evac()], dep=2)
    return [(0, [x]), (100, [y])]


for name, rule in (("HARD (split)", D.RULES["SPLIT"]), ("SOFT", ())):
    s = Sim(D.fac(D.REFERENCE, opt={"hard": rule}, vent=1, cc_doc=2), D.IVS, airway_pair()).run(4000)
    P("  %s: patient Y" % name)
    log(s, ("Y",), ("replace",))
    mins(s, 4000, ("bay", "vent", "cc_bed", "cc_doc", "resus_nurse", "cc_nurse"))
P("  streams, reference with one ventilator and two doctors")
for name, rule in (("HARD (split)", D.RULES["SPLIT"]), ("SOFT", ())):
    o = batch(D.REFERENCE, lambda s: D.stream(s), {"hard": rule}, vent=1, cc_doc=2)
    c = o["cnt"]
    P("   %-13s locks %2d treated %4d/%4d  airways due %d started %d, waited %.0f min each on average;"
      " bay blocked %s; unmet %s" % (name, o["lock"], o["treated"], o["total"], c.get("due airway", 0),
                                     c.get("started airway", 0),
                                     c.get("waited min airway", 0) / float(c.get("started airway", 1)),
                                     ms(col(o, "bay")), unmet(o)))
    showring(o)

# =============================================================================================== 5
P("\n5. CARE CLOCK SENSITIVITY: frozen against running, same %d streams, SPLIT rule (paired difference, sd; se = sd/6.3)" % N)


def classes(s):
    c = [x for t, i, k, x in s.rec if k == "move" and x.startswith("enters platform")]
    return sum("plat_crit" in x for x in c), sum("plat_str" in x for x in c)


def clockrun(base, mk, counts):
    res = {}
    for frozen in (1, 0):
        rows = []
        for seed in range(N):
            s, sh, un, lk = go(D.fac(base, opt={"frozen": frozen}, **counts), mk(seed))
            cr, st = classes(s)
            rows.append((100 * sh["cc_bed"]["blocked"], 100 * sh["vent"].get("work", 0),
                         100 * sh["table"].get("work", 0), s.count.get("started rtt", 0), cr, st, lk,
                         len(s.left)))
        res[frozen] = rows
    names = ("bed blocked %", "ventilator working %", "table working %", "returns to theatre started",
             "left as critical care", "left as stretcher", "locked", "treated")
    for j, nm in enumerate(names):
        a, b = [r[j] for r in res[1]], [r[j] for r in res[0]]
        d = [y - x for x, y in zip(a, b)]
        P("     %-28s frozen %7.2f  running %7.2f  difference %7.2f (sd %6.2f, se %5.2f)" % (
            nm, statistics.mean(a), statistics.mean(b), statistics.mean(d), statistics.pstdev(d),
            statistics.pstdev(d) / N ** 0.5))


for pname, counts, trip in (("platforms plentiful (2 critical care, 4 stretcher places, round trip 180)", {}, 180),
                            ("platforms scarce (1 and 1, round trip 720)", {"plat_crit": 1, "plat_str": 1}, 720),
                            ("platforms very scarce (1 and 1, round trip 2880)", {"plat_crit": 1, "plat_str": 1},
                             2880)):
    P("  1/1/0, " + pname)
    clockrun(D.ONE_ONE_ZERO, lambda s: D.stream110(s, trip=trip), counts)
    P("  Role 2 reference with 'send on when fit' from critical care, " + pname)
    clockrun(D.REFERENCE, lambda s: D.stream(s, sendfit=True, trip=trip), counts)
P("  Role 2 reference keeping patients for the full stay, platforms scarce (control: nothing left to progress)")
clockrun(D.REFERENCE, lambda s: D.stream(s, trip=720), {"plat_crit": 1, "plat_str": 1})

# =============================================================================================== 6
P("\n6. FULLY RESOURCED BAYS AS A PRESET (pools set from places x peak standing need + intervention peaks)")
for fname, base, mk, places, cnts in (
        ("Role 2 reference", D.REFERENCE, lambda s: D.stream(s), ("bay", "table", "cc_bed", "ward_bed"), {}),
        ("Role 2 LEAN", D.REFERENCE, lambda s: D.stream(s), ("bay", "table", "cc_bed", "ward_bed"), LEAN),
        ("1/1/0", D.ONE_ONE_ZERO, lambda s: D.stream110(s), ("table", "cc_bed"), {})):
    pf = D.preset(D.fac(base, **cnts))
    P("  %s: preset pools %s" % (fname, {r: d["n"] for r, d in pf["res"].items() if not d.get("place")}))
    for rule in ("SPLIT", "HARD"):
        real = batch(base, mk, {"hard": D.RULES[rule]}, **cnts)
        pre = batch(base, mk, {"hard": D.RULES[rule]}, pre=True, **cnts)
        for nm, o in (("real staffing", real), ("preset", pre)):
            P("   %-5s %-13s locks %2d treated %4d/%4d  %s  unmet %s" % (
                rule, nm, o["lock"], o["treated"], o["total"],
                "  ".join("%s %s" % (x, ms(col(o, x))) for x in places), unmet(o)))
        diff = [(i, a, b) for i, (a, b) in enumerate(zip(real["full"], pre["full"])) if a != b]
        P("   %-5s place most often asked for and not free: differs in %d of %d streams %s" % (
            rule, len(diff), N, diff[:4]))
        for x in places:
            d = [b - a for a, b in zip(col(real, x), col(pre, x))]
            P("         %-9s blocked share, preset minus real: %6.2f (sd %5.2f, se %4.2f)" % (
                x, statistics.mean(d), statistics.pstdev(d), statistics.pstdev(d) / N ** 0.5))

# =============================================================================================== 7
P("\n7. KERNEL")
P("  distinct record kinds written by the engine in all runs above: %d %s" % (len(KINDS_SEEN), sorted(KINDS_SEEN)))
src = open(os.path.join(HERE, "state.py")).read()
P("  state.py lines: %d" % len(src.splitlines()))
BAN = ("vent", "nurse", "doc", "dep", "surg", "airway", "theatre", "ward", "bay", "icu", "itu", "resus", "extub",
       "platform", "plat_", "table", "team", "bed", "since_op", "fit", "packag", "rtt")
import re
hits = [(b, [ln.strip()[:70] for ln in src.splitlines() if re.search(r"(?<![a-z])%s" % b, ln.lower())]) for b in BAN]
P("  grep of state.py for clinical or facility names at the start of a word %s:" % (BAN,))
for b, lines in hits:
    if lines:
        P("     %s x%d: %s" % (b, len(lines), " || ".join(lines)))
P("     names found: %d" % sum(bool(x) for _, x in hits))
P("  'replace' records (a standing item ended and another started with carry): %d; 'unmet' records: %d" % (
    REC.get("replace", 0), REC.get("unmet", 0)))
OUT.close()
