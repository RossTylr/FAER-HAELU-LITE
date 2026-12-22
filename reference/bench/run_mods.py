#!/usr/bin/env python3
"""Modularity bench runner: python3 -I run_mods.py  -> mods_run.txt. Generic: it names no pool, kind or type."""
import hashlib
import importlib
import json
import os
import sys
import tomllib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chain as C
ENG = {"frozen": importlib.import_module("engine_frozen"), "v2": importlib.import_module("engine_v2")}
LOAD = {"v1": importlib.import_module("load_v1"), "v2": importlib.import_module("load_v2")}
CASES = json.load(open(os.path.join(HERE, "mods", "cases.json")))
OUT, DRAIN = [], 400000


def P(*a):
    OUT.append(" ".join(str(x) for x in a))


def sha(path):
    return hashlib.sha256(open(os.path.join(HERE, path), "rb").read()).hexdigest()


def tagged(path, tag):
    return sum(1 for x in open(os.path.join(HERE, path)) if "# " + tag in x)


def run(eng, fac, ivs, lifts, until=DRAIN):
    """Runs one node; samples the peak units in use per pool between steps (outside the engine)."""
    s, peak = ENG[eng].Sim(fac, ivs, lifts), {}
    while True:
        nt = s.next_due()
        if nt is None or nt >= until:
            break
        s.account(nt)
        s.step(nt)
        for r, u in s.used.items():
            peak[r] = max(peak.get(r, 0), u)
    s.account(until)
    return s, peak


def digest(s):
    return hashlib.sha256(repr((s.rec, sorted((r, sorted(a.items())) for r, a in s.acc.items()),
                                sorted(s.un.items()))).encode()).hexdigest()[:16]


def show(s, peak, full=False):
    lock = bool(s.inside) and s.next_due() is None
    P("     permanent lock: %s%s" % ("YES" if lock else "no",
                                     (" ring: %s" % s.ring()) if lock else ""))
    P("     left: %d of %d; still inside: %s" % (len(s.left), len(s.left) + len(s.inside),
                                                 [(p["id"], p["kind"], (p["move"] or {}).get("lack")) for p in s.inside]))
    for pid in sorted({r[1] for r in s.rec}):
        ev = [(t, x.split(" holding")[0]) for t, i, k, x in s.rec if i == pid and k == "move"]
        ld = [t for t, i, k, x in s.rec if i == pid and k in ("loaded", "leave")]
        P("     %-3s " % pid + "; ".join("%s@%d" % (x.replace("enters ", ""), t) for t, x in ev)
          + "; loaded/left %s" % ld)
    for t, i, k, x in s.rec:
        if k in ("owed", "loaded") or (k == "move" and x.split("holding ")[1].startswith("{}")):
            P("     %6d %-3s %-6s %s" % (t, i, k, x))
    P("     interventions: " + (", ".join("%s %d" % kv for kv in sorted(s.count.items())) or "none"))
    P("     pool: minutes x units working / blocked / reserved; peak units in use; requested beyond held")
    for r in sorted(s.acc):
        a = s.acc[r]
        b = sum(v for k, v in a.items() if k.startswith("blocked:"))
        if a or s.un.get(r):
            P("       %-12s %8d / %6d / %6d; peak %4d%s; short %d" % (
                r, a.get("work", 0), b, a.get("reserved", 0), peak.get(r, 0),
                "" if full else " of %d" % s.cap(r), s.un.get(r, 0)))
    return lock


def attempt(eng, ld, files, stream, full=False):
    try:
        fac, ivs, lifts = LOAD[ld].build(files, stream)
        s, peak = run(eng, fac, ivs, lifts)
    except Exception as e:                                # a failure is a result, printed
        return None, None, "DID NOT RUN: %s: %s" % (type(e).__name__, e)
    phantom = [x for t, i, k, x in s.rec if k == "move" and x.split("holding ")[1].startswith("{}")]
    return s, peak, ("ran, but %d move(s) into a place that holds nothing" % len(phantom)) if phantom else "ran"


def hand(eng, ld, files):
    """Casualty A alone: (digest of the whole record, agreement with every DRAFT row of 01_110.toml)."""
    h = CASES["hand"]
    fac, ivs, lifts = LOAD[ld].build(files, [tuple(x) for x in h["stream"]])
    s, _ = run(eng, fac, ivs, lifts, h["until"])
    want = {}
    exp = [e for e in tomllib.load(open(os.path.join(HERE, "..", "..", "cases", "01_110.toml"), "rb"))["expected"]
           if e["casualty"] == "A"][0]
    for name, units, t0, t1, cl in exp["rows"]:
        k = (h["toml"][name], h["class"][cl])
        want[k] = want.get(k, 0) + units * (t1 - t0)
    bad = {k: (v, s.acc[k[0]].get(k[1], 0)) for k, v in want.items()
           if s.acc[k[0]].get(k[1], 0) != v}
    core = hashlib.sha256(repr([r for r in s.rec]).encode()).hexdigest()[:16]
    return core, bad, len(want)


P("MODULARITY BENCH. engine_frozen.py sha256 %s (%d lines)" % (sha("engine_frozen.py"), sum(1 for _ in open(os.path.join(HERE, "engine_frozen.py")))))
P("state.py sha256 %s (must equal the frozen engine)" % sha("state.py"))
P("engine_v2.py sha256 %s; tagged edit lines E1 %d, E2 %d, E3 %d" % (
    sha("engine_v2.py"), tagged("engine_v2.py", "E1"), tagged("engine_v2.py", "E2"), tagged("engine_v2.py", "E3")))
P("load_v1.py sha256 %s; load_v2.py adds %d lines tagged LOADER1; chain.py %d lines" % (
    sha("load_v1.py"), tagged("load_v2.py", "LOADER1"), sum(1 for _ in open(os.path.join(HERE, "chain.py")))))

files, seen, LEDGER, KEEP, HAND0 = list(CASES["base"]), set(), [], {}, None
for c in CASES["cases"]:
    P("\n== %s. %s" % (c["id"], c["what"]))
    if "full_of" in c:
        row = []
        for cid in c["full_of"]:
            fs, st = KEEP[cid]
            base, _, _ = attempt("frozen", "v1", fs, st)
            s1, _, r1 = attempt("frozen", "v1", fs + ["a8_full.json"], st)
            s2, pk, r2 = attempt("v2" if cid.startswith("A7") else "frozen", "v2", fs + ["a8_full.json"], st, True)
            ign = base is not None and s1 is not None and digest(base) == digest(s1)
            P("   %s + flag, loader v1: %s; output %s" % (cid, r1, "IDENTICAL to no flag (flag ignored)" if ign else "differs or no base"))
            P("   %s + flag, loader v2: %s" % (cid, r2))
            if s2:
                lk = show(s2, pk, True)
                row.append((cid, lk))
            if cid in ("A0", "A1", "A2", "A4", "A5", "A6"):
                core, bad, n = hand("frozen", "v2", fs + ["a8_full.json"])
                P("     hand case A under the flag: record %s; rows disagreeing with the toml: %s" % (
                    "IDENTICAL" if core == HAND0 else "DIFFERS", bad or "none of %d" % n))
        LEDGER.append((c["id"], c["what"], 0, 1, "loader +%d lines (LOADER1)" % tagged("load_v2.py", "LOADER1"),
                       "locks under flag: %d of %d" % (sum(l for _, l in row), len(row))))
        continue
    if "chain" in c:
        a, b = c["chain"]
        for eng in ("frozen", "v2"):
            try:
                fac, ivs, lifts = LOAD["v1"].build(*KEEP[a])
                s1, _ = run(eng, fac, ivs, lifts)
                arr = C.chain(s1, c["transit"], CASES["onward"])
                fac2, ivs2, _ = LOAD["v1"].build(KEEP[b][0], [])
                s2, pk = run(eng, fac2, ivs2, arr)
                P("   engine %s: ran; node 2 received %d arrivals at %s" % (eng, len(arr), [(t, x[0]["id"], x[0]["s"], [st["kind"] for st in x[0]["route"]]) for t, x in arr]))
                for t, x in arr:
                    for st in x[0]["route"]:
                        if st.get("on"):
                            P("     %s carries into %s: care %s, triggers %s" % (x[0]["id"], st["kind"], st.get("care"), [(tr.get("label", tr.get("iv")), tr["at"]) for tr in st["on"]]))
                show(s2, pk)
            except Exception as e:
                P("   engine %s: DID NOT RUN: %s: %s" % (eng, type(e).__name__, e))
        LEDGER.append((c["id"], c["what"], tagged("engine_v2.py", "E3"), 0, "E3: the leaving record carries owed steps as data; driver chain.py outside the engine", "n/a"))
        continue
    if "files" in c:
        fs = list(c["files"])
    elif c.get("branch"):
        fs = files + c["add"]
    else:
        files = files + c["add"]
        fs = list(files)
    new = [f for f in fs if f not in seen and f not in CASES["base"]]
    seen.update(new)
    dl = sum(sum(1 for _ in open(os.path.join(HERE, "mods", f))) for f in new)
    st = [tuple(x) for x in c["stream"]]
    KEEP[c["id"]] = (fs, st)
    sf, pf, rf = attempt("frozen", "v1", fs, st)
    sv, pv, rv = attempt("v2", "v1", fs, st)
    P("   files: %s" % " ".join(fs))
    P("   new data files: %s (%d lines)" % (" ".join(new) or "none", dl))
    P("   frozen engine: %s" % rf)
    lock = None
    if sf:
        lock = show(sf, pf)
    same = sf is not None and sv is not None and digest(sf) == digest(sv)
    P("   engine v2: %s; output %s" % (rv, "IDENTICAL to frozen" if same else "DIFFERS from frozen"))
    if sv and not same:
        lock = show(sv, pv)
    hres = "n/a"
    if c.get("hand"):
        res = {}
        for eng in ("frozen", "v2"):
            res[eng] = hand(eng, "v1", fs)
        HAND0 = HAND0 or res["frozen"][0]
        ok = all(r[0] == HAND0 and not r[1] for r in res.values())
        hres = "hand A %s" % ("identical, %d toml sums agree, both engines" % res["frozen"][2] if ok else "FAILS %s" % res)
        P("   hand case A alone in this facility: %s" % hres)
    LEDGER.append((c["id"], c["what"], rf, dl, "ran on v2: %s; v2 = frozen: %s; lock: %s" % (rv, same, lock), hres))

P("\n== LEDGER (frozen-engine result | new data lines | note | regression)")
for row in LEDGER:
    P("   " + " | ".join(str(x) for x in row))
import bench_gates as gates
gates.main(P)
open(os.path.join(HERE, "mods_run.txt"), "w").write("\n".join(OUT) + "\n")
print("\n".join(OUT))
