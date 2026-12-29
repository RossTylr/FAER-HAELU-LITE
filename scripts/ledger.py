#!/usr/bin/env python3
"""The build ledger: a line in ledger.jsonl each time a turn is run, with the builder attempts it took. A run that failed is
a result and is recorded.

    ledger.py add --turn T03 --verdict BUILT|BLOCKED --attempt 1 --evaluate "<the evaluator's last line>" \\
                  --skeptic PASS|REVISE|n/a --findings-standing 0 [--findings "F1;F2"]
    ledger.py add --turn T03 --verdict ACCEPTED     a person at a terminal only
    ledger.py summary
    ledger.py clear-halt "what you did"             a person at a terminal only

BUILT is written only with a line such as the evaluator prints last, and only when it says that nothing failed.
Two BLOCKED rows in a row write learn/HALT, which stops every later run until a person clears it. One whose findings begin
"pins moved" does not count: the turn is built, and waits for the owner to read what it moved on purpose and pin again.
"""
import argparse
import datetime
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER, HALT = os.path.join(ROOT, "ledger.jsonl"), os.path.join(ROOT, "learn", "HALT")
CLEAN = r"[1-9]\d* pass, 0 fail, \d+ waiting; \d+ rows [\w ]+, \d+ cases pinned"


def rows():
    return [json.loads(line) for line in open(LEDGER)] if os.path.exists(LEDGER) else []


def built():
    return {r["turn"] for r in rows() if r.get("verdict") in ("BUILT", "ACCEPTED")}


def moved(row):
    """Whether a row is of a turn that waits only for the owner to read the pins it moved, and pin them again."""
    return row.get("verdict") == "BLOCKED" and row.get("findings", "").startswith("pins moved")


def write(row):
    row["at"] = datetime.datetime.now().isoformat(timespec="seconds")
    with open(LEDGER, "a") as f:
        f.write(json.dumps(row) + "\n")


def person(what):
    if not sys.stdin.isatty():
        sys.exit("%s is for a person at a terminal" % what)


def add(args):
    if args.verdict == "ACCEPTED":
        person("ACCEPTED")
    if args.verdict == "BUILT" and not re.fullmatch(CLEAN, args.evaluate):
        sys.exit("BUILT needs --evaluate with the evaluator's last line, and that line to say 0 fail")
    write({k: v for k, v in vars(args).items() if k != "cmd"} | {"by": "human" if args.verdict == "ACCEPTED" else "loop"})
    last = rows()[-2:]              # a halt cleared is a row of its own, and has no verdict
    if [r.get("verdict") for r in last if not moved(r)] == ["BLOCKED", "BLOCKED"]:
        os.makedirs(os.path.dirname(HALT), exist_ok=True)
        open(HALT, "w").write("Two attempts in a row BLOCKED: %s and %s.\nRead ledger.jsonl, deal with it, then: "
                              "python3 scripts/ledger.py clear-halt \"what you did\"\n" % tuple(r["turn"] for r in last))
        print("learn/HALT written")


def summary():
    tried = [r for r in rows() if r.get("verdict")]
    done = [r for r in tried if r["verdict"] == "BUILT"]
    print("turns built: %d | blocked rows: %d | built at first attempt: %d | findings standing: %d" % (
        len(built()), sum(r["verdict"] == "BLOCKED" for r in tried), sum(r.get("attempt", 1) == 1 for r in done),
        sum(r.get("findings_standing", 0) for r in done)))
    for r in tried:
        print("  %s %-8s attempt %s  %s  skeptic %s  standing %s" % (
            r["turn"], r["verdict"], r.get("attempt"), r.get("evaluate", ""), r.get("skeptic"), r.get("findings_standing")))


def clear_halt(reason):
    person("clear-halt")
    write({"event": "halt_cleared", "by": "human", "reason": reason})
    if os.path.exists(HALT):
        os.remove(HALT)
    print("halt cleared")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("--turn", required=True)
    a.add_argument("--verdict", required=True, choices=["BUILT", "BLOCKED", "ACCEPTED"])
    a.add_argument("--attempt", type=int, default=1)
    a.add_argument("--evaluate", default="")
    a.add_argument("--skeptic", default="n/a")
    a.add_argument("--findings-standing", type=int, default=0)
    a.add_argument("--findings", default="")
    sub.add_parser("summary")
    sub.add_parser("clear-halt").add_argument("reason")
    args = p.parse_args()
    add(args) if args.cmd == "add" else summary() if args.cmd == "summary" else clear_halt(args.reason)


if __name__ == "__main__":
    main()
