#!/usr/bin/env python3
"""The build ledger: one line per attempt in ledger.jsonl. A failed attempt is a result and is recorded.

    ledger.py add --turn T03 --verdict BUILT|BLOCKED --attempt 1 --evaluate "9 pass, 0 fail" \
                  --skeptic PASS|REVISE|n/a --findings-standing 0 [--findings "F1;F2"] [--by human]
    ledger.py summary
    ledger.py clear-halt "what you did"      a person at a terminal only

Two BLOCKED rows in a row write learn/HALT, which stops every later run until a person clears it.
"""
import argparse
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER, HALT = os.path.join(ROOT, "ledger.jsonl"), os.path.join(ROOT, "learn", "HALT")


def rows():
    return [json.loads(line) for line in open(LEDGER)] if os.path.exists(LEDGER) else []


def write(row):
    row["at"] = datetime.datetime.now().isoformat(timespec="seconds")
    with open(LEDGER, "a") as f:
        f.write(json.dumps(row) + "\n")


def awaiting_repin(turns, building=None):
    """The turns that may move pins (moves_pins = true), built or being built, whose pins the owner has not yet
    reviewed and re-recorded: the owner says so with `ledger.py add --turn <id> --verdict REPINNED --by human`."""
    done = {r["turn"] for r in rows() if r.get("verdict") == "BUILT"}   # a turn the owner ACCEPTED is the owner's own
    seen = {r["turn"] for r in rows() if r.get("verdict") == "REPINNED"}
    return [t["id"] for t in turns if t.get("moves_pins") and (t["id"] in done or t["id"] == building) and t["id"] not in seen]


def built():
    return {r["turn"] for r in rows() if r.get("verdict") in ("BUILT", "ACCEPTED")}


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("--turn", required=True)
    a.add_argument("--verdict", required=True, choices=["BUILT", "BLOCKED", "ACCEPTED", "REPINNED"])
    a.add_argument("--attempt", type=int, default=1)
    a.add_argument("--evaluate", default="")
    a.add_argument("--skeptic", default="n/a")
    a.add_argument("--findings-standing", type=int, default=0)
    a.add_argument("--findings", default="")
    a.add_argument("--by", default="loop")
    sub.add_parser("summary")
    c = sub.add_parser("clear-halt")
    c.add_argument("reason")
    args = p.parse_args()
    if args.cmd == "add":
        if args.verdict in ("ACCEPTED", "REPINNED") and args.by != "human":
            sys.exit("%s needs --by human" % args.verdict)
        write({k: v for k, v in vars(args).items() if k != "cmd"})
        tail = [r for r in rows() if r.get("verdict")]
        cut = max([i for i, r in enumerate(rows()) if r.get("event") == "halt_cleared"] + [-1])
        tail = [r for r in rows()[cut + 1:] if r.get("verdict")]
        if len(tail) >= 2 and all(r["verdict"] == "BLOCKED" for r in tail[-2:]):
            os.makedirs(os.path.dirname(HALT), exist_ok=True)
            open(HALT, "w").write("Two turns in a row BLOCKED: %s and %s.\nRead ledger.jsonl, deal with it, then: "
                                  "python3 scripts/ledger.py clear-halt \"what you did\"\n" % (tail[-2]["turn"], tail[-1]["turn"]))
            print("learn/HALT written")
    elif args.cmd == "summary":
        rs = [r for r in rows() if r.get("verdict")]
        first = sum(1 for r in rs if r["verdict"] == "BUILT" and r.get("attempt", 1) == 1)
        print("turns built: %d | blocked rows: %d | built at first attempt: %d | findings standing: %d" % (
            len(built()), sum(1 for r in rs if r["verdict"] == "BLOCKED"), first,
            sum(r.get("findings_standing", 0) for r in rs if r["verdict"] == "BUILT")))
        for r in rs:
            print("  %s %-8s attempt %s  %s  skeptic %s  standing %s" % (
                r["turn"], r["verdict"], r.get("attempt"), r.get("evaluate", ""), r.get("skeptic"), r.get("findings_standing")))
    else:
        if not sys.stdin.isatty():
            sys.exit("clear-halt is for a person at a terminal")
        write({"event": "halt_cleared", "by": "human", "reason": args.reason})
        if os.path.exists(HALT):
            os.remove(HALT)
        print("halt cleared")


if __name__ == "__main__":
    main()
