#!/usr/bin/env python3
"""Write one self-contained page for a saved run record. No server, no network, no Streamlit, no library.

    python3 viewer/page.py RECORD.json --out page.html [--case cases/01_110.toml] [--title "..."] [--source "commit ..."]

Everything on the page is computed from the record: holdings, waits (a request joined and not yet taken) and the
reason for each wait (the record's own barrier lines, which name the pool that was short and who held it).
The time window runs to the minute the record was cut at (its until); a holding or a wait still open there is
measured to it and marked open. A record whose final status is locked says so at the top, with what each waiting
casualty is short of. The hand case, if given, adds the owner's planned rows as outlines. How much of each pool the
facility has is read from the record's own input through data/pools.toml; a pool whose figure cannot be read shows
its held time only, with no share and no free time.
"""
import argparse
import json
import os
import sys
import tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import journal as J  # noqa: E402


def build(record_path, case_path=None, kit_path=None, title="", source="", pools_path=None):
    record = J.load_record(record_path)
    events, (until, said) = record["events"], J.cutoff(record)
    rows, still_open = J.intervals(events, close_at=until)
    kit = tomllib.load(open(kit_path, "rb")) if kit_path and os.path.exists(kit_path) else {}
    planned, name = [], os.path.splitext(os.path.basename(record_path))[0]
    if case_path:
        case = J.load_case(case_path)
        name = case.get("name", name)
        for block in case.get("expected", ()):
            planned += J.planned(case, kit.get("names", {}), block)
    have, marks, left = set(rows), [], {}
    for e in events:
        who = e.get("who", "")
        if e["event"] != "barrier" and not who.startswith("@"):
            marks.append(dict(t=e["t"], who=who, event=e["event"]))
            if "onward" in e:                                     # the step that writes the leaving record
                left[who] = e["t"]
    waits, barriers = J.waits(events, until), J.barriers(events)
    pools = []
    for r in list(planned) + list(rows):
        if r[1] not in pools:
            pools.append(r[1])
    facility = record["input"].get("facility") if isinstance(record["input"], dict) else None
    capacity = J.capacities(facility, pools_path or os.path.join(ROOT, "data", "pools.toml"))
    by, total = J.waited(waits)
    locked = [dict(who=w["who"], line=w["line"], since=w["start"], short=J.short_of(barriers, w["line"], until))
              for w in sorted(waits, key=lambda w: w["start"]) if w["open"]] if record["status"] == "locked" else None
    people = sorted({m["who"] for m in marks}, key=lambda p: min(m["t"] for m in marks if m["who"] == p))
    return dict(name=name, title=title, source=source, until=until, until_said=said, status=record["status"],
                locked=locked, waited=dict(by=by, total=total), pools=pools, people=people, capacity=capacity,
                shares=J.shares(rows, capacity, until), rows=[list(r) + [r[:2] in still_open and r[5] == until]
                                                              for r in rows],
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
    print("%s: %d holdings, %d waits, %d planned rows, cut at minute %d%s" % (
        o.out, len(data["rows"]), len(data["waits"]), len(data["planned"]), data["until"],
        ", LOCKED" if data["locked"] is not None else ""))


if __name__ == "__main__":
    main()
