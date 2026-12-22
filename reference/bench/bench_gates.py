#!/usr/bin/env python3
"""Modularity gates. Each returns (passed, detail). python3 -I gates.py   (or called by run_mods.py)"""
import hashlib
import importlib
import json
import os
import re
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
MODS = os.path.join(HERE, "mods")
DATA = sorted(f for f in os.listdir(MODS) if f != "cases.json")
NAMEMAPS = {"res", "kinds", "ivs", "types", "when", "place", "bill", "s", "sets"}


def src(*files):
    return "\n".join(open(os.path.join(HERE, f)).read() for f in files)


def walk(x, names, keys, parent=None):
    """Splits the data into names the user made up and keys of the grammar the code must read."""
    if isinstance(x, dict):
        for k, v in x.items():
            (names if parent in NAMEMAPS else keys).add(k)
            if k in ("kind", "iv", "level") and isinstance(v, str):
                names.add(v)
            if k in ("pre", "reset", "clocks"):
                names.update(v)
            if k in ("until", "gate", "if"):
                names.add(v[0])
            walk(v, names, keys, k)
    elif isinstance(x, list):
        if len(x) == 3 and x[0] == "by":
            names.add(x[1])
        for v in x:
            walk(v, names, keys, parent if parent in ("standing", "route", "on") else None)


def vocab():
    names, keys = set(), set()
    for f in DATA:
        walk(json.load(open(os.path.join(MODS, f))), names, keys)
    return names, keys


def g1():
    bad = [ln.split()[1] for ln in open(os.path.join(HERE, "frozen.sha256"))
           if hashlib.sha256(open(os.path.join(HERE, ln.split()[1]), "rb").read()).hexdigest() != ln.split()[0]]
    return not bad, "changed: %s" % bad if bad else "3 recorded hashes match with %d data files present" % len(DATA)


def g2(*files):
    text = src(*files)
    hit = sorted(n for n in vocab()[0] if re.search(r"\b%s\b" % re.escape(n), text))
    return not hit, "names from data found in code: %s" % hit if hit else "%d names, none in %s" % (len(vocab()[0]), "+".join(files))


def g3(*files):
    text = src(*files)
    miss = sorted(k for k in vocab()[1] if '"%s"' % k not in text)
    return not miss, "keys in data that no code reads: %s" % miss if miss else "%d keys, all read by %s" % (len(vocab()[1]), "+".join(files))


def g6():
    bad = [f for f in os.listdir(MODS) if not f.endswith(".json")]
    for f in os.listdir(MODS):
        try:
            json.load(open(os.path.join(MODS, f)))
        except Exception:
            bad.append(f)
    return not bad, "not pure data: %s" % bad if bad else "%d files, all JSON, no code" % len(os.listdir(MODS))


def case(cid):
    cs, files = json.load(open(os.path.join(MODS, "cases.json"))), None
    files = list(cs["base"])
    for c in cs["cases"]:
        if "add" in c and not c.get("branch"):
            files = files + c["add"]
        if c["id"] == cid:
            return (c.get("files") or (files + c["add"] if c.get("branch") else files)), [tuple(x) for x in c["stream"]]


def g7(engine, cid):
    """No patient may enter a place that holds nothing (a route step the facility cannot give)."""
    fac, ivs, lifts = importlib.import_module("load_v1").build(*case(cid))
    s = importlib.import_module(engine).Sim(fac, ivs, lifts).run(400000)
    bad = [(t, i, x.split(",")[0]) for t, i, k, x in s.rec if k == "move" and x.split("holding ")[1].startswith("{}")]
    return not bad, "%s on %s: %s" % (cid, engine, bad or "every place entered holds something")


def g8(cid):
    """Facility check: every pool named by a bill that can be reached in this facility exists in it."""
    d = importlib.import_module("load_v1").load(case(cid)[0])
    have = {w["kind"] for w in d["standing"] if all(d["res"].get(r, {}).get("n") for r in w["place"])}
    reach, need = set(), set()
    for t in d["types"].values():
        for st in t["route"]:
            if st["kind"] in have:
                reach.update(st.get("pre", []) + [tr["iv"] for tr in st.get("on", []) if "iv" in tr])
    for w in d["standing"]:
        if w["kind"] in have:
            need.update(w["bill"])
    for n in reach:
        need.update(d["ivs"].get(n, {"bill": {"(no catalogue row: %s)" % n: 1}})["bill"])
    miss = sorted(need - set(d["res"]))
    return not miss, "%s: %s" % (cid, "pools billed but absent: %s" % miss if miss else "every reachable bill names a pool that exists")


def g9(f):
    hit = [ln.strip() for ln in open(os.path.join(HERE, f)) if re.match(r"\s*(import|from)\s", ln)]
    return not hit, "%s imports: %s" % (f, hit or "nothing")


GATES = [
    ("G1 frozen code unchanged while data files were added", g1, ()),
    ("G2 no name from the data in the engine (frozen)", g2, ("engine_frozen.py",)),
    ("G2 no name from the data in the engine (v2), loader, driver, runner", g2, ("engine_v2.py", "load_v2.py", "chain.py", "run_mods.py")),
    ("G3 every data key is read by code (frozen engine + loader v1)", g3, ("engine_frozen.py", "load_v1.py")),
    ("G3 every data key is read by code (engine v2 + loader v2)", g3, ("engine_v2.py", "load_v2.py")),
    ("G6 data is data", g6, ()),
    ("G7 no place that holds nothing (frozen)", g7, ("engine_frozen", "A7s")),
    ("G7 no place that holds nothing (v2)", g7, ("engine_v2", "A7s")),
    ("G8 facility check, Role 1+ with the catalogue as it stands", g8, ("A7",)),
    ("G8 facility check, Role 1+ with its own staff named", g8, ("A7s",)),
    ("G8 facility check, full facility", g8, ("A6",)),
    ("G9 the engine imports nothing (frozen)", g9, ("engine_frozen.py",)),
    ("G9 the engine imports nothing (v2)", g9, ("engine_v2.py",)),
]


def main(P=print):
    P("\n== GATES")
    for name, fn, args in GATES:
        ok, detail = fn(*args)
        P("   %-4s %s: %s" % ("PASS" if ok else "FAIL", name, detail))


if __name__ == "__main__":
    main()
