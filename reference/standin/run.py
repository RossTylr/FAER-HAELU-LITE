"""Reproduces every claim in F_real_engine.md. Writes run.txt. python3 -I run.py"""
import sys, os, copy, json, dataclasses, difflib, inspect, re, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import harness, tables, tables_changed, interp, interp_changed, extract, route_changed, sim, check
from harness import Plan, Person
out = []
def say(*a):
    out.append(" ".join(str(x) for x in a)); print(out[-1])
def code_lines(text):
    return sum(1 for l in text.splitlines() if l.strip() and not l.strip().startswith(("#", '"""')))
def src(path):
    return open(os.path.join(HERE, path)).read()

# ---------------------------------------------------------------- 1 harness
g, ref = harness.grid(), harness.reference()
say("== 1 HARNESS"); say("grid cases:", len(g), "| distinct reference outputs:", len(set(ref)))
say("REFERENCE sha256 (pin this):", hashlib.sha256(repr(ref).encode()).hexdigest()[:16])
say("cases with a NEGATIVE amount in a bill:", sum(any(v < 0 for b in r[1] for _, v in b[1]) for r in ref))
say("cases with NEGATIVE remaining critical care in onward:", sum(dict(r[2])["critical"] < 0 for r in ref))
say("ventilated cases whose onward class is 'stretcher':",
    sum(j.vent and dict(r[2])["class"] == "stretcher" for (p, j), r in zip(g, ref)))

# ---------------------------------------------------------------- 2 extraction
say("\n== 2 EXTRACTION (each step: one more facet from data, rest from the old route)")
T = {"sequence": tables.SEQUENCE, "places": tables.PLACES, "support": tables.SUPPORT, "levels": tables.LEVELS,
     "derived": tables.DERIVED, "tables": tables.TABLES}
facet = re.split(r"\n# --- ", src("tables.py"))
data_by_step = [code_lines(f.split("\n", 1)[1]) for f in facet[1:6]]
generic = {1: "value", 2: "value", 3: "value", 4: "value+route_from_data", 5: "value+route_from_data"}
cum = 0
for k, (name, fn) in enumerate(extract.STEPS):
    n, badcase = harness.compare(lambda p, j: fn(p, j, T), ref, g)
    cum += data_by_step[k]
    say("step", name, "| step code lines:", code_lines(inspect.getsource(fn)), "| data lines this step:",
        data_by_step[k], "| data cumulative:", cum, "|", "IDENTICAL on %d" % n if badcase is None else "DIFFERS at %d" % n)
json.dump(tables.TABLES, open(os.path.join(HERE, "tables.json"), "w"), indent=1)
say("TABLES is plain data: json round-trip equal:", json.loads(json.dumps(tables.TABLES)) == tables.TABLES)
words = "table team bay vent nurse doctor vehicle operate admit package handover exit fit".split()
for f in ("interp.py", "interp_changed.py", "check.py", "sim.py", "shapes.py"):
    hits = [w for w in words if re.search(w, src(f), re.I)]
    say("name grep (case-insensitive, substring) in", f, "->", hits or "none")

# ---------------------------------------------------------------- 3 rule changes
say("\n== 3 RULE CHANGES, BOTH WAYS")
def fn_text(text):
    return text[text.index("def route("):].splitlines()
def touched(old, new):
    add = [l[1:] for l in difflib.ndiff(old, new) if l.startswith("+ ")]
    rem = [l[1:] for l in difflib.ndiff(old, new) if l.startswith("- ")]
    isb = lambda l: bool(re.search(r"at_exit|at_return|v_exit|v_back|brings", l))
    return {"b": (sum(map(isb, add)), sum(map(isb, rem))), "a": (sum(not isb(l) for l in add), sum(not isb(l) for l in rem))}
orig = fn_text(open(os.path.join(HERE, "flow_py_transcribed.py")).read())
t_hard = touched(orig, fn_text(src("route_changed.py")))
t_data = touched(src("tables.py").splitlines(), src("tables_changed.py").splitlines())
t_int = touched(src("interp.py").splitlines(), src("interp_changed.py").splitlines())
for ch, label in (("a", "(a) care clocks keep running, due repeat asks again"), ("b", "(b) brings_ventilator")):
    say(label)
    say("   (i) hard-coded route(): lines added/rewritten %d, removed/replaced %d" % t_hard[ch])
    say("   (ii) TABLES: lines added/rewritten %d, removed/replaced %d | generic compiler: added %d, replaced %d"
        % (t_data[ch] + t_int[ch]))
rd = lambda p, j: interp_changed.route_from_data(p, j, tables_changed.TABLES)
say("changes OFF, hard-coded vs REFERENCE:", harness.compare(route_changed.route, ref, g)[0], "identical of", len(g))
say("changes OFF, data vs REFERENCE:", harness.compare(rd, ref, g)[0], "identical of", len(g))
for a, b in ((True, True), (False, False), (True, False)):
    gg = [(dataclasses.replace(p, care_runs=a, brings_ventilator=b), j) for p, j in g]
    r2 = [harness.canon(route_changed.route(p, j)) for p, j in gg]
    n, badcase = harness.compare(rd, r2, gg)
    say("changes ON care_runs=%s brings_ventilator=%s: data vs hard-coded identical on %d of %d; differ from REFERENCE: %d"
        % (a, b, n, len(gg), sum(x != y for x, y in zip(r2, ref))))
say("names in the changed generic compiler:", [w for w in words if re.search(w, src("interp_changed.py"), re.I)] or "none")

say("\n-- hand case 02_held, casualty A, on the STAND-IN one-patient executor (not the real engine)")
A = Person(vent=True, critical=5760, ward=8640, surgery=150, pack=45, handover=15, repeat=1440)
base = Plan(nursing=(15, 30, 60), medical=(15, 30), pack_points=30)
for label, plan, free in (("today (both OFF), vehicle free", base, {}),
                          ("today (both OFF), vehicle from 7000", base, {"vehicle": 7000}),
                          ("on_time, platform brings ventilator", dataclasses.replace(base, care_runs=True), {}),
                          ("on_time, node ventilator", dataclasses.replace(base, care_runs=True, brings_ventilator=False), {}),
                          ("held to 7000", dataclasses.replace(base, care_runs=True), {"vehicle": 7000})):
    lh, hh, oh = sim.play(route_changed.route(plan, A), free)
    ld, hd, od = sim.play(rd(plan, A), free)
    say(label, "| hard-coded and data records equal:", (lh, hh, oh) == (ld, hd, od))
    say("   steps:", " ".join("%s@%d" % (n, t) for t, n, _ in ld))
    spans, still = sim.intervals(ld)
    say("   ventilator:", [(m, f, t) for p_, m, u, f, t in spans if p_ == "vent"], "| held at end:", sorted(hd))
    say("   leaves with:", od)

early = Person(vent=True, critical=5760, ward=8640, repeat=10)
le = sim.play(rd(dataclasses.replace(base, care_runs=True), early), {})[0]
say("repeat due (10) before the table reset (30) ends:", " ".join("%s@%d" % (n, t) for t, n, _ in le[:8]),
    "| table:", [(m, f, t) for p_, m, u, f, t in sim.intervals(le)[0] if p_ == "table"])

# ---------------------------------------------------------------- 4 checker
say("\n== 4 CHECKER (raw tables + record; backward lookup, conservation, bill bound) and the hand anchor")
HAND_A = [("table", "working", 1, 0, 150), ("team", "working", 1, 0, 150), ("bay", "reserved", 1, 0, 150),
          ("vent", "reserved", 1, 0, 150), ("table", "turnaround", 1, 150, 180), ("bay", "working", 1, 150, 450),
          ("vent", "working", 1, 150, 450), ("nurse", "working", 60, 150, 450), ("doctor", "working", 15, 150, 390),
          ("doctor", "working", 30, 390, 435), ("doctor", "working", 15, 435, 450), ("vehicle", "reserved", 1, 390, 450),
          ("bay", "turnaround", 1, 450, 480)]          # 01_110.toml casualty A, pool names mapped by hand
sample = [c for c in g[::37] if c[0].medical != (15, 0)]
odd = [c for c in g[::37] if c[0].medical == (15, 0)]
def run_checks(data, compile_fault=None, sim_fault=None, flags=None):
    viol = 0
    for p, j in sample:
        for free in ({}, {"vehicle": 7000}):
            p2 = dataclasses.replace(p, **(flags or {}))
            r = interp_changed.route_from_data(p2, j, data)
            if compile_fault:
                r = compile_fault(r)
            log, held, _ = sim.play(r, free, sim_fault)
            viol += bool(check.laws(tables_changed.TABLES if compile_fault or sim_fault else data, p2, j, log, held))
    r = interp_changed.route_from_data(base, A, data)
    if compile_fault:
        r = compile_fault(r)
    spans, _ = sim.intervals(sim.play(r, {}, sim_fault)[0])
    return viol, [h for h in HAND_A if h not in spans]
vo = [check.laws(tables_changed.TABLES, p, j, *sim.play(rd(p, j))[:2]) for p, j in odd]
say("plans with packing points BELOW cover points (medical=(15,0)): %d of %d sampled runs break a law; first:" % (sum(map(bool, vo)), len(odd)),
    next(b for b in vo if b)[0])
v, miss = run_checks(tables_changed.TABLES)
say("all other plans:")
say("clean, changes OFF: runs with a law violation %d of %d | hand rows of 01_110 A not reproduced: %d of %d"
    % (v, 2 * len(sample), len(miss), len(HAND_A)))
v, miss = run_checks(tables_changed.TABLES, flags={"care_runs": True, "brings_ventilator": False})
say("clean, both changes ON: runs with a law violation %d of %d" % (v, 2 * len(sample)))
def drop_last(r):
    return dataclasses.replace(r, actions={k: dataclasses.replace(a, edits=a.edits[:-1]) for k, a in r.actions.items()})
def bump_units(r):
    return dataclasses.replace(r, actions={k: dataclasses.replace(a, edits=tuple((p, m, u + (m == "working" and u > 1)) for p, m, u in a.edits)) for k, a in r.actions.items()})
def mut(path, new):
    d = copy.deepcopy(tables_changed.TABLES)
    step = next(s for s in d["steps"] if s["name"] == path[0])
    if path[1] == "edit":
        if new is None: del step["edits"][path[2]]
        else: step["edits"][path[2]] = new
    else:
        step["later"][path[2]][0] = new
    return d
d_bill = copy.deepcopy(tables_changed.TABLES); del d_bill["bills"][2]["amounts"]["vehicle"]
faults = [("ENGINE executor never frees one pool", dict(sim_fault="never_free")),
          ("ENGINE executor records blocked as working", dict(sim_fault="wrong_mode")),
          ("ENGINE executor fires timers one minute late", dict(sim_fault="late_timer")),
          ("ENGINE compiler drops the last edit of each action", dict(compile_fault=drop_last)),
          ("ENGINE compiler adds a unit to staff holdings", dict(compile_fault=bump_units)),
          ("TABLE handover keeps the packaging nurse figure", dict(data=mut(("handover", "edit", 0), ["nurse", "working", "n_pack"]))),
          ("TABLE exit row forgets to free the nurse", dict(data=mut(("exit", "edit", 2), None))),
          ("TABLE admit marks the bay reserved, not working", dict(data=mut(("admit", "edit", 2), ["bay", "reserved", 1]))),
          ("TABLE fit timer reads the trip time, not settle", dict(data=mut(("admit", "later", 1), ["plan", "trip"]))),
          ("TABLE package bill omits the vehicle", dict(data=d_bill))]
for label, kw in faults:
    v, miss = run_checks(kw.pop("data", tables_changed.TABLES), **kw)
    say("%-52s table-derived laws: %-6s | hand anchor: %s" % (label, "CAUGHT" if v else "missed", "CAUGHT" if miss else "missed"))

# ---------------------------------------------------------------- 5 second department as data
say("\n== 5 A SECOND DEPARTMENT IN SERIES, DATA ONLY (compiler, executor and checker files untouched)")
before = hashlib.sha256((src("interp_changed.py") + src("sim.py") + src("check.py")).encode()).hexdigest()[:12]
R = copy.deepcopy(tables_changed.TABLES)
R["steps"][0] = {"name": "entry", "ask": "resus"}
R["steps"][1:1] = [{"name": "resus", "edits": [["resus_bay", "working", 1], ["emo", "working", 60]], "later": [[20, "resus_done"]]},
                   {"name": "resus_done", "edits": [["resus_bay", "blocked", 1], ["emo", "free", 0]], "ask": "operate"}]
next(s for s in R["steps"] if s["name"] == "operate")["edits"].append(["resus_bay", "free", 0])
R["bills"].append({"name": "resus", "amounts": {"resus_bay": 1, "emo": 60}})
viol = 0
for p, j in sample:
    log, held, _ = sim.play(interp_changed.route_from_data(p, j, R), {"table": 90})
    viol += bool(check.laws(R, p, j, log, held))
log, held, _ = sim.play(interp_changed.route_from_data(base, A, R), {"table": 90})
say("rows added: 2 steps, 1 bill, 1 edit, 1 changed request = 5 data lines; code lines changed: 0; source hash", before,
    "==", hashlib.sha256((src("interp_changed.py") + src("sim.py") + src("check.py")).encode()).hexdigest()[:12])
say("runs with a law violation: %d of %d" % (viol, len(sample)))
say("casualty A, table busy until 90:", " ".join("%s@%d" % (n, t) for t, n, _ in log[:5]),
    "| resus bay:", [(m, f, t) for p_, m, u, f, t in sim.intervals(log)[0] if p_ == "resus_bay"])

# ---------------------------------------------------------------- 6 size
say("\n== 6 SIZE (non-blank, non-comment lines)")
say("original flow.py: 85 lines reported; transcription of route() body:", code_lines("\n".join(orig)))
say("interp.py (value + route_from_data + imports):", code_lines(src("interp.py")),
    "| after the rule changes:", code_lines(src("interp_changed.py")))
say("tables.py data:", code_lines(src("tables.py")), "| after the rule changes:", code_lines(src("tables_changed.py")))
say("route_changed.py route():", code_lines("\n".join(fn_text(src("route_changed.py")))))
say("check.py:", code_lines(src("check.py")), "| sim.py stand-in executor:", code_lines(src("sim.py")), "| shapes.py:", code_lines(src("shapes.py")))
open(os.path.join(HERE, "run.txt"), "w").write("\n".join(out) + "\n")
