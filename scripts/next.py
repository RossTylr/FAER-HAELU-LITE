#!/usr/bin/env python3
"""Which turn is next, and may the loop start it? The first turn in turns.toml that the ledger does not show as built; but
one that has moved pins, by a row in the ledger, before any other. Prints one JSON line with --json.

ready = false means the loop must stop and say why. The reasons are all the owner's to clear: learn/HALT exists; the turn
is the owner's own; or its hand cases are not written, for the owner writes them before any code. A turn with rule =
"cases" names at least one case. Each case it names is there with its rows: every block of it, and a block for every
casualty; or, where the turn names `blocks`, each of those in every one of its cases that has it. An identical turn may name
a case that is kept for its pin alone.
"""
import json
import os
import sys
import tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import journal  # noqa: E402
import ledger  # noqa: E402


def unwritten(turn):
    """What the owner has still to write in the turn's hand cases, one line each."""
    names, why, there = turn.get("cases", ()), [], {}
    if turn.get("rule") not in ("identical", "cases"):
        return ['its rule must be "identical" or "cases", not %r' % turn.get("rule")]
    if turn["rule"] == "cases" and not names:
        return ["the turn is held by its hand cases, and names none"]
    for name in names:
        try:
            there[name] = journal.load_case(os.path.join(ROOT, "cases", name + ".toml"))
        except FileNotFoundError:
            why.append("hand case cases/%s.toml does not exist" % name)
        except ValueError as e:
            why.append("hand case cases/%s.toml cannot be read: %s" % (name, e))
    if want := turn.get("blocks", ()):
        found = [(name, label, b.get("rows"))
                 for name, case in there.items() for label, b in journal.blocks(case) if label in want]
        why += ["%s: no block [%s]" % (" or ".join(names), w) for w in want if w not in {label for _, label, _ in found}]
        return why + ["%s: [%s]: the owner has not written the expected rows" % (name, label)
                      for name, label, rows in found if not rows]
    return why + ["%s: %s" % (name, line) for name, case in there.items()
                  if turn["rule"] == "cases" or not journal.regression(case) for line in journal.unwritten(case)]


def main():
    done = ledger.built()
    turns = tomllib.load(open(os.path.join(ROOT, "turns.toml"), "rb"))["turn"]
    moved = {r["turn"] for r in ledger.rows() if ledger.moved(r)}
    left = sorted((t for t in turns if t["id"] not in done), key=lambda t: t["id"] not in moved)
    turn = left[0] if left else None
    if turn is None:
        return print(json.dumps({"done": True}) if "--json" in sys.argv else "every turn in turns.toml is built")
    why = ["learn/HALT exists: a person must clear it"] if os.path.exists(ledger.HALT) else []
    if turn.get("owner"):
        why.append("this turn is the owner's own: once it is done, ledger.py add --turn %s --verdict ACCEPTED" % turn["id"])
    why += unwritten(turn)
    if "--json" in sys.argv:
        return print(json.dumps(dict(turn, ready=not why, waiting_on=why)))
    print("%s %s\n  %s\n  ready: %s%s" % (turn["id"], turn["title"], turn["mechanism"], not why,
                                         "".join("\n  waiting on: " + w for w in why)))


if __name__ == "__main__":
    main()
