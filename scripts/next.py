#!/usr/bin/env python3
"""Which turn is next, and may the loop start it? Deterministic: the first turn in turns.toml that the ledger
does not show as BUILT. Prints one JSON line with --json.

ready = false means the loop must stop and say why. The two reasons are both the owner's to clear:
  - the turn's hand cases have no expected rows yet (the owner writes them before any code);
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
        if t.get("owner"):
            why.append("this turn is the owner's: follow BUILD.md, then record it with ledger.py add --verdict ACCEPTED --by human")
        if t.get("needs_engine"):
            has_code = glob.glob(os.path.join(ROOT, kit["engine"]["dir"], "**", "*.py"), recursive=True)
            if not has_code and t["id"] != "T00":
                why.append("no engine under %s/ yet (turn T00)" % kit["engine"]["dir"])
            if kit["engine"].get("stand_in") and t["id"] != "T00":
                why.append("kit.toml still runs the stand-in engine")
        for name in t.get("cases", ()):
            path = os.path.join(ROOT, "cases", name + ".toml")
            if not os.path.exists(path):
                why.append("hand case cases/%s.toml does not exist" % name)
                continue
            case = tomllib.load(open(path, "rb"))
            want = set(t.get("blocks", ()))
            for b in case.get("expected", ()):
                label = b.get("casualty") or b.get("platform_setting") or "all"
                if (not want or label in want) and not b.get("rows"):
                    why.append("%s[%s]: the owner has not written the expected rows" % (name, label))
        out = dict(t, ready=not why, waiting_on=why)
        print(json.dumps(out) if "--json" in sys.argv else
              "%s %s\n  %s\n  ready: %s%s" % (t["id"], t["title"], t["mechanism"], not why,
                                               "".join("\n  waiting on: " + w for w in why)))
        return
    print(json.dumps({"done": True}) if "--json" in sys.argv else "every turn in turns.toml is built")


if __name__ == "__main__":
    main()
