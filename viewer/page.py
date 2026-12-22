#!/usr/bin/env python3
"""Write one self-contained page for a saved run record. No server, no network, no Streamlit, no library.

    python3 viewer/page.py RECORD.json --out page.html [--case cases/01_110.toml] [--title "..."] [--source "commit ..."]

Everything on the page is computed from the record: holdings, waits (a request joined and not yet taken) and the
reason for each wait (the record's own barrier lines, which name the pool that was short and who held it).
The hand case, if given, adds the owner's planned rows as outlines. How much of each pool the facility has is read
from the record's own input through data/pools.toml; where that cannot be done, kit.toml's [capacity] is used, and
a pool with neither shows its held time only, with no free share claimed.
"""
import argparse
import json
import os
import sys
import tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import journal as J  # noqa: E402


def capacities(record_path, pools_path, fallback):
    """Units of each pool the facility in this record gives: the field data/pools.toml names, times its scale."""
    try:
        facility = json.load(open(record_path))["input"]["facility"]
        out = {}
        for row in tomllib.load(open(pools_path, "rb"))["pool"]:
            homes = facility.get(row["module"]) or [m for m in facility["module"] if m.get("kind") == row["module"]]
            value = homes[0] if isinstance(homes, list) else homes
            for key in row["field"]:
                value = value[key]
            out[row["name"]] = value * row["scale"]
        return out, "the record's own facility"
    except (OSError, KeyError, IndexError, TypeError, ValueError):
        return dict(fallback), "kit.toml" if fallback else ""


def build(record_path, case_path=None, kit_path=None, title="", source="", pools_path=None):
    events = J.load_events(record_path)
    rows, still_open = J.intervals(events)
    kit = tomllib.load(open(kit_path, "rb")) if kit_path and os.path.exists(kit_path) else {}
    planned, name = [], os.path.splitext(os.path.basename(record_path))[0]
    if case_path:
        case = J.load_case(case_path)
        name = case.get("name", name)
        for block in case.get("expected", ()):
            planned += J.planned(case, kit.get("names", {}), block)
    have = set(rows)
    waits, joined, barriers, marks, left = [], {}, [], [], {}
    for e in events:
        who = e.get("who", "")
        if e["event"] == "barrier":
            barriers.append(dict(t=e["t"], line=e["line"], missing=[
                dict(pool=m[0], need=m[1], free=m[2], holders=m[3]) for m in e.get("missing", ())]))
            continue
        if e.get("take") and (who, e["take"]) in joined:
            start = joined.pop((who, e["take"]))
            waits.append(dict(who=who, line=e["take"], start=start, end=e["t"]))
        if e.get("join"):
            joined[(who, e["join"])] = e["t"]
        if not who.startswith("@"):
            marks.append(dict(t=e["t"], who=who, event=e["event"]))
            if "onward" in e:                                     # the step that writes the leaving record
                left[who] = e["t"]
    horizon = max([r[5] for r in rows] + [e["t"] for e in events])
    for (who, line), start in joined.items():                     # still waiting when the record ends
        waits.append(dict(who=who, line=line, start=start, end=horizon, open=True))
    pools = []
    for r in list(planned) + list(rows):
        if r[1] not in pools:
            pools.append(r[1])
    capacity, capacity_from = capacities(record_path, pools_path or os.path.join(ROOT, "data", "pools.toml"),
                                         kit.get("capacity", {}))
    people = sorted({m["who"] for m in marks}, key=lambda p: min(m["t"] for m in marks if m["who"] == p))
    return dict(name=name, title=title, source=source, horizon=horizon, pools=pools, people=people,
                capacity=capacity, capacity_from=capacity_from, rows=[list(r) for r in rows],
                planned=[list(r) + [tuple(r) in have] for r in planned], waits=waits, barriers=barriers,
                marks=marks, still_open=[list(x) for x in still_open], left=left,
                last={p: max(m["t"] for m in marks if m["who"] == p) for p in people},
                first={p: min(m["t"] for m in marks if m["who"] == p) for p in people},
                final={p: max((m for m in marks if m["who"] == p), key=lambda m: m["t"])["event"] for p in people})


def main():
    a = argparse.ArgumentParser()
    a.add_argument("record"); a.add_argument("--out", required=True); a.add_argument("--case")
    a.add_argument("--kit", default=os.path.join(ROOT, "kit.toml")); a.add_argument("--title", default="")
    a.add_argument("--source", default=""); a.add_argument("--pools")
    o = a.parse_args()
    data = build(o.record, o.case, o.kit, o.title, o.source, o.pools)
    template = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "page_template.html")).read()
    open(o.out, "w").write(template.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")).replace("</", "<\\/")))
    print("%s: %d holdings, %d waits, %d planned rows" % (o.out, len(data["rows"]), len(data["waits"]), len(data["planned"])))


if __name__ == "__main__":
    main()
