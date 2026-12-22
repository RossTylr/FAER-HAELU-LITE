#!/usr/bin/env python3
"""DATA ONLY for state.py. Every number is a placeholder (P) unless marked M (MYRDDIN cell) or N (narrative).
State fields: dep (dependency 0..3, 3 = ventilated). Fit to move is a care clock ("since_op") reaching 240."""
import copy
import math
import random

KINDS = {"table": {"noclock": 1}, "platform": {"away": 1, "noclock": 1}}
SETTLE = ("since_op", 240)


def row(kind, when, place, bill, level):
    return {"kind": kind, "when": when, "place": place, "bill": bill, "level": level}


def standing(plat3=None, plat2=None):
    """THE standing-need table: (state, place kind) -> place, bill held every minute, care level. First match wins.
    plat3 / plat2: what a ventilated / critical patient still draws FROM THE NODE while aboard (Variant B)."""
    return [
        row("bay", {"dep": 3}, {"bay": 1}, {"resus_nurse": 60, "vent": 1}, "L3"),
        row("bay", {}, {"bay": 1}, {"resus_nurse": 30}, "L1"),
        row("table", {"dep": 3}, {"table": 1, "team": 1}, {"vent": 1}, "L3"),      # the team is part of the place
        row("table", {}, {"table": 1, "team": 1}, {}, "L0"),
        row("cc", {"dep": 3}, {"cc_bed": 1}, {"vent": 1, "cc_nurse": 60, "cc_doc": 15}, "L3"),
        row("cc", {"dep": 2}, {"cc_bed": 1}, {"cc_nurse": 30}, "L2"),
        row("cc", {}, {"cc_bed": 1}, {"cc_nurse": 30}, "L1"),                       # the bed standing in for a ward
        row("ward", {"dep": 3}, {"ward_bed": 1}, {"ward_nurse": 60, "vent": 1}, "L3"),
        row("ward", {"dep": 2}, {"ward_bed": 1}, {"ward_nurse": 30}, "L2"),
        row("ward", {}, {"ward_bed": 1}, {"ward_nurse": 10}, "L1"),
        row("platform", {"dep": 3}, {"plat_crit": 1}, plat3 or {}, "aboard"),
        row("platform", {"dep": 2}, {"plat_crit": 1}, plat2 or {}, "aboard"),
        row("platform", {}, {"plat_str": 1}, {}, "aboard"),
    ]


# THE intervention catalogue: own bill, duration, effect on state, clocks it resets
IVS = {
    "resus": {"bill": {"em_doc": 30}, "dur": ("step",), "required": 1},
    "airway": {"bill": {"cc_doc": 60}, "dur": 20, "sets": {"dep": 3}, "required": 1},
    "surgery": {"bill": {}, "dur": ("step",), "required": 1, "reset": ["since_op"]},
    "rtt": {"bill": {"table": 1, "team": 1}, "dur": ("step",), "required": 1, "away": 1, "reset": ["since_op"]},
    "package": {"bill": {"cc_doc": ("by", "dep", [0, 0, 15, 15])}, "dur": ("by", "dep", [10, 15, 15, 45])},
    "handover": {"bill": {}, "dur": 15},
}

REFERENCE = {"res": {
    "bay": {"place": 1, "n": 2, "turn": 15}, "resus_nurse": {"n": 2, "pts": 60}, "em_doc": {"n": 1, "pts": 60},
    "table": {"place": 1, "n": 1, "turn": 30}, "team": {"place": 1, "n": 1},
    "cc_bed": {"place": 1, "n": 2, "turn": 30}, "vent": {"n": 2}, "cc_nurse": {"n": 2, "pts": 60},
    "cc_doc": {"n": 1, "pts": 60},
    "ward_bed": {"place": 1, "n": 16}, "ward_nurse": {"n": 3, "pts": 60},
    "plat_crit": {"place": 1, "n": 2}, "plat_str": {"place": 1, "n": 4}},
    "opt": {"ahead": 1, "exchange": 1, "clocks": ["since_op"], "hard": ("iv", "move")}}
ONE_ONE_ZERO = {"res": {
    "table": {"place": 1, "n": 1, "turn": 30}, "team": {"place": 1, "n": 1},
    "cc_bed": {"place": 1, "n": 1, "turn": 30}, "vent": {"n": 1}, "cc_nurse": {"n": 1, "pts": 60},
    "cc_doc": {"n": 1, "pts": 60},
    "plat_crit": {"place": 1, "n": 2}, "plat_str": {"place": 1, "n": 4}},
    "opt": {"ahead": 1, "exchange": 1, "clocks": ["since_op"], "hard": ("iv", "move")}}
RULES = {"HARD": ("iv", "move", "drawn"), "SOFT": (), "SPLIT": ("iv", "move")}


def fac(base, opt=None, rows=None, kinds=None, **counts):
    f = copy.deepcopy(base)
    f["opt"].update(opt or {})
    f["standing"], f["kinds"] = rows or standing(), copy.deepcopy(kinds or KINDS)
    for r, n in counts.items():
        f["res"][r].update(n if isinstance(n, dict) else {"n": n})
    return f


def preset(f):
    """FULLY RESOURCED BAYS: every non-place pool is set to places x peak standing need + intervention peaks."""
    f = copy.deepcopy(f)
    places = sum(d["n"] for d in f["res"].values() if d.get("place"))
    for r, d in f["res"].items():
        if d.get("place"):
            continue
        peak = {}
        for w in f["standing"]:
            n = min([f["res"][x]["n"] for x in w["place"] if x in f["res"]] or [0])
            peak[w["kind"]] = max(peak.get(w["kind"], 0), n * w["bill"].get(r, 0))
        iv = max([max(u[2]) if isinstance(u, tuple) else u for c in IVS.values()
                  for x, u in c["bill"].items() if x == r] or [0])
        d["n"] = int(math.ceil((sum(peak.values()) + iv * places) / float(d.get("pts", 1))))
    return f


def pt(pid, prio, route, **s):
    return {"id": pid, "prio": prio, "s": dict(s), "route": copy.deepcopy(route)}


def evac(trip=180):
    return {"kind": "platform", "gate": SETTLE, "pre": ["package", "handover"], "time": trip}


EXTUBATE = lambda at: {"at": at, "if": ("dep", 3), "sets": {"dep": 2}, "label": "extubated"}
STEPDOWN = lambda at: {"at": at, "sets": {"dep": 1}, "label": "steps down to ward level"}
REVENT = lambda at: {"at": at, "if": ("dep", 2), "sets": {"dep": 3}, "drawn": 1, "prio": 1,
                     "label": "ventilated again"}
RTT = lambda at, dur: {"at": at, "iv": "rtt", "dur": dur, "label": "return to theatre"}
SURGERY = lambda dur, vent: dict({"at": 0, "iv": "surgery", "dur": dur, "with": 1},
                                 **({"sets": {"dep": 3}} if vent else {}))


def hand(who="A", rtt_dur=120, extubate=1250):
    """Hand case 01_110.toml. A: 150 min (M), ventilated after, critical care 5760 (M), ward 8640 (M), return to
    theatre due 1440 (N). Extubation after 1250 min of ventilated care and a 120 min re-look are P (storyboard B)."""
    a = pt("A", 1, [{"kind": "table", "ahead": 1, "on": [SURGERY(150, True)]},
                    {"kind": "cc", "care": 5760 + 8640, "until": SETTLE,
                     "on": [EXTUBATE(extubate), RTT(1440, rtt_dur), STEPDOWN(5760)]}, evac()], dep=2)
    b = pt("B", 2, [{"kind": "table", "ahead": 1, "on": [SURGERY(60, False)]},
                    {"kind": "cc", "care": 4320, "until": SETTLE}, evac()], dep=1)
    c = pt("C", 1, [{"kind": "table", "ahead": 1, "on": [SURGERY(150, False)]},
                    {"kind": "cc", "care": 5760 + 8640, "until": SETTLE, "on": [STEPDOWN(5760)]}, evac()], dep=2)
    return [(t, [p]) for t, p in ((0, a), (30, b), (60, c)) if p["id"] in who]


# type rows: name, share, priority, resus min, airway chance, surgery (lo, hi), cc chance, cc (lo, hi),
#            return to theatre chance, ward (lo, hi), chance of a drawn escalation on the ward
TYPES = [
    ("blast polytrauma", 0.15, 1, 40, 0.7, (100, 170), 0.88, (2000, 4000), 0.3, (2000, 5000), 0.08),
    ("penetrating cavity", 0.15, 1, 30, 0.4, (90, 140), 0.65, (1500, 3500), 0.2, (2000, 4000), 0.08),
    ("limb gunshot", 0.20, 2, 20, 0.0, (45, 75), 0.0, None, 0.0, (1440, 4320), 0.05),
    ("major burns", 0.10, 1, 40, 0.5, (90, 120), 0.82, (2000, 5000), 0.1, (1440, 2880), 0.08),
    ("critical medical", 0.15, 1, 30, 0.5, None, 0.95, (1500, 3600), 0.0, (1440, 2880), 0.10),
    ("ward medical", 0.25, 2, 20, 0.0, None, 0.0, None, 0.0, (1440, 3500), 0.10),
]


def stream(seed, per_day=5, days=5, drawn=True, sendfit=False, trip=180):
    """Role 2 reference. Lifts of 1 to 3. Every chance is drawn HERE, at the door, and reaches the engine as a
    trigger timed against care received. sendfit: critical care patients are sent on when fit (holding policy)."""
    rng, lifts, t, n = random.Random("ref|%s|%s" % (seed, per_day)), [], 0.0, 0
    U = lambda lohi: rng.randint(*lohi)
    while True:
        t += rng.expovariate(per_day / 2.0 / 1440.0)
        if t >= days * 1440:
            return lifts
        pats = []
        for _ in range(rng.randint(1, 3)):
            n += 1
            name, _, prio, rmin, p_air, surg, p_cc, ccd, p_rtt, wardd, p_det = \
                rng.choices(TYPES, [x[1] for x in TYPES])[0]
            air, cc, rtt, det = [rng.random() < x for x in (p_air, p_cc, p_rtt, p_det)]
            u = [rng.random() for _ in range(6)]
            sd, cd, wd = U(surg) if surg else 0, U(ccd) if ccd else U((1500, 3000)), U(wardd)
            rd, dcc = rng.randint(60, 120), rng.randint(720, 2160)
            cc = cc or air                                # a ventilated patient always goes to critical care
            ev = evac(trip)
            route = [{"kind": "bay", "on": [{"at": 0, "iv": "resus", "dur": rmin}]
                      + ([{"at": 0, "iv": "airway"}] if air else [])}]
            if surg:
                route.append({"kind": "table", "ahead": int(cc), "on": [SURGERY(sd, cc and u[4] < 0.5)]})
            if cc:
                on = [EXTUBATE(int(cd * (0.3 + 0.4 * u[0]))), STEPDOWN(cd)]
                if rtt and surg:
                    on.append(RTT(int(cd * (0.2 + 0.6 * u[1])), rd))
                if drawn and u[5] < 0.15:
                    on += [REVENT(int(cd * (0.72 + 0.1 * u[2]))), EXTUBATE(int(cd * 0.95))]
                route.append(dict({"kind": "cc", "care": cd, "on": on}, **({"until": SETTLE} if sendfit else {})))
            if not (cc and sendfit):
                on = []
                if det and drawn:
                    on = [{"at": int(wd * (0.1 + 0.7 * u[3])), "sets": {"dep": 2}, "prio": 1, "drawn": 1,
                           "label": "escalates on the ward",
                           "then": [{"kind": "cc", "care": dcc, "on": [STEPDOWN(dcc)]},
                                    {"kind": "ward", "care": wd // 2}, ev]}]
                route.append({"kind": "ward", "care": wd, "on": on})
            pats.append(pt(n, prio, route + [ev], dep=2 if cc else 1, type=name))
        lifts.append((int(t), pats))


def stream110(seed, per_day=3, days=5, drawn=True, trip=180):
    """Surgical casualties for a 1/1/0: operated, the one bed, sent on when fit. Early extubation and a drawn
    re-ventilation can fall inside the 240 settling minutes; later events fall due only if the patient is delayed."""
    rng, lifts, t, n = random.Random("110|%s|%s" % (seed, per_day)), [], 0.0, 0
    while True:
        t += rng.expovariate(per_day / 1.5 / 1440.0)
        if t >= days * 1440:
            return lifts
        pats = []
        for _ in range(rng.randint(1, 2)):
            n += 1
            vent, early, rev, rt = [rng.random() < x for x in (0.7, 0.5, 0.3, 0.25)]
            cd, wd, sd = rng.randint(1500, 5000), rng.randint(1440, 4320), rng.randint(60, 150)
            ex = rng.randint(60, 200) if early else rng.randint(600, 1400)
            rv, ra, rd = rng.randint(min(ex, 200) + 10, 235), rng.randint(600, 1400), rng.randint(60, 120)
            on = [STEPDOWN(cd)] + ([EXTUBATE(ex)] if vent else [])
            if vent and early and rev and drawn:
                on += [REVENT(rv), EXTUBATE(rv + 600)]
            if rt:
                on.append(RTT(ra, rd))
            pats.append(pt(n, rng.choice([1, 1, 2]), [
                {"kind": "table", "ahead": 1, "on": [SURGERY(sd, vent)]},
                {"kind": "cc", "care": cd + wd, "until": SETTLE, "on": on}, evac(trip)], dep=2))
        lifts.append((int(t), pats))
