#!/usr/bin/env python3
"""Which turn is next, and may the loop start it? Deterministic: the first turn in turns.toml that the ledger
does not show as BUILT. Prints one JSON line with --json.

ready = false means the loop must stop and say why. The reasons are all the owner's to clear:
  - the turn's hand cases are not written yet (the owner writes them before any code): a case the turn names does not
    exist or has no [[expected]] block; a block the turn names is in none of its cases; or a block the turn depends on
    has no rows. A turn that names `blocks` depends on those blocks; a turn that names none depends on every block of
    each of its cases;
  - the engine is not under the engine directory yet, or kit.toml still points at the stand-in.
"""
import glob
import json
import os
import sys
import tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import ledger  # noqa: E402


def unwritten(t):
    """What the owner has still to write in the turn's hand cases, one line each; none when every case exists, has
    an [[expected]] block, holds each block the turn names, and every block the turn depends on has rows."""
    why, want, found = [], t.get("blocks", []), set()
    for name in t.get("cases", ()):
        path = os.path.join(ROOT, "cases", name + ".toml")
        if not os.path.exists(path):
            why.append("hand case cases/%s.toml does not exist" % name)
            continue
        expected = tomllib.load(open(path, "rb")).get("expected", [])
        if not expected:
            why.append("%s: the case has no [[expected]] block" % name)
        for b in expected:
            label = b.get("casualty") or b.get("platform_setting") or "all"
            found.add(label)
            if (not want or label in want) and not b.get("rows"):
                why.append("%s[%s]: the owner has not written the expected rows" % (name, label))
    cases = " or ".join("cases/%s.toml" % name for name in t.get("cases", ()))
    return why + ["no [[expected]] block %s in %s" % (b, cases) for b in want if b not in found]


def main():
    kit = tomllib.load(open(os.path.join(ROOT, "kit.toml"), "rb"))
    turns = tomllib.load(open(os.path.join(ROOT, "turns.toml"), "rb"))["turn"]
    done = ledger.built()
    for t in turns:
        if t["id"] in done:
            continue
        why = []
        if os.path.exists(os.path.join(ROOT, "learn", "HALT")):
            why.append("learn/HALT exists: a person must clear it")
        moved = ledger.awaiting_repin(turns)
        if moved:
            why.append("turn %s moved pins: the owner reviews what moved, re-pins, then records it with "
                       "ledger.py add --turn %s --verdict REPINNED --by human" % (", ".join(moved), moved[-1]))
        if t.get("owner"):
            why.append("this turn is the owner's: follow BUILD.md, then record it with ledger.py add --verdict ACCEPTED --by human")
        if t.get("needs_engine"):
            has_code = glob.glob(os.path.join(ROOT, kit["engine"]["dir"], "**", "*.py"), recursive=True)
            if not has_code and t["id"] != "T00":
                why.append("no engine under %s/ yet (turn T00)" % kit["engine"]["dir"])
            if kit["engine"].get("stand_in") and t["id"] != "T00":
                why.append("kit.toml still runs the stand-in engine")
        why += unwritten(t)
        out = dict(t, ready=not why, waiting_on=why)
        print(json.dumps(out) if "--json" in sys.argv else
              "%s %s\n  %s\n  ready: %s%s" % (t["id"], t["title"], t["mechanism"], not why,
                                               "".join("\n  waiting on: " + w for w in why)))
        return
    print(json.dumps({"done": True}) if "--json" in sys.argv else "every turn in turns.toml is built")


if __name__ == "__main__":
    main()
