"""Loader: merges data files into one facility, catalogue and stream. Generic; holds no name from the data."""
import copy
import json
import os
MODS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mods")


def merge(a, b, depth=2):
    """Section, then name, are merged; below a name a later file's field replaces the earlier one whole."""
    for k, v in b.items():
        if depth and isinstance(v, dict) and isinstance(a.get(k), dict):
            merge(a[k], v, depth - 1)
        elif k == "standing":
            a[k] = a.get(k, []) + v
        else:
            a[k] = copy.deepcopy(v)
    return a


def load(files):
    d = {}
    for f in files:
        merge(d, json.load(open(os.path.join(MODS, f))))
    return d


def patient(d, pid, name):
    t = d["types"][name]
    return {"id": pid, "prio": t["prio"], "s": dict(t["s"]), "route": copy.deepcopy(t["route"])}


def build(files, stream):
    d = load(files)
    fac = {k: d.get(k, {}) for k in ("res", "opt", "kinds")}
    fac["standing"] = d.get("standing", [])
    if fac["opt"].get("full"):                            # LOADER1: fully resourced bays, staff and equipment never limit
        for r in fac["res"].values():                     # LOADER1
            r["n"] = r["n"] if r.get("place") else 10 ** 6  # LOADER1
    return fac, d.get("ivs", {}), [(t, [patient(d, pid, name)]) for t, pid, name in stream]
