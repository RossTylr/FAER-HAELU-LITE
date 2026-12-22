#!/usr/bin/env python3
"""The fixed evaluator. One command, one line per check, exit 1 on any FAIL.

    python3 scripts/evaluate.py                 every case
    python3 scripts/evaluate.py --cases 01_110  named cases only
    python3 scripts/evaluate.py --pin 01_110    OWNER ONLY: record today's rows for a case as its pin
    python3 scripts/evaluate.py --json          also print one JSON line for the ledger
    python3 scripts/evaluate.py --building N01  also hold the turn being built to its E7 line. Without the flag, the
                                                first unbuilt turn counts as being built while scratch/<its id>/ exists

Checks
  E1  hand cases     every row the owner planned (AP) is present in the simulated record (AS)
  E2  pins           a pinned case still yields exactly the pinned rows, and where the pin holds one, exactly the
                     pinned record of events (behaviour held identical)
  E3  closed         every holding opened in a record is closed by its end
  E4  repeat         the same case run twice gives the same record
  E5  size           Python lines in the engine are under the ceiling in kit.toml
  E6  modularity     scripts/gates.py passes (only once the owner has recorded ratchet.json)
  E7  names          for a turn that lists words as `gone` from named files: none of them is left there. Held for
                     every turn the ledger shows as built, and for the turn named by --building

A case whose [[expected]] rows are still empty is WAITING for the owner. WAITING is not a pass and not a fail:
nothing may be claimed about that case, and the build loop will not start a turn that depends on it.
The loop may never edit this file, kit.toml, cases/, turns.toml or ratchet.json.
"""
import glob
import hashlib
import io
import json
import os
import shlex
import subprocess
import sys
import re
import tempfile
import tokenize
import tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import journal as J  # noqa: E402
import ledger  # noqa: E402

KIT = tomllib.load(open(os.path.join(ROOT, "kit.toml"), "rb"))
LINES = []


def say(status, check, text):
    LINES.append((status, check))
    print("%-7s %s  %s" % (status, check, text))


def run(case_path, only="", setting=""):
    out = tempfile.NamedTemporaryFile(suffix=".json", delete=False).name
    cmd = KIT["engine"]["run"].format(case=shlex.quote(case_path), out=shlex.quote(out),
                                      only=("--only " + shlex.quote(only)) if only else "",
                                      setting=("--setting " + shlex.quote(setting)) if setting else "")
    done = subprocess.run(cmd, shell=True, cwd=ROOT, capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError("engine command failed: %s\n%s" % (cmd, done.stderr.strip()[-400:]))
    events = J.load_events(out)
    rows, still_open = J.intervals(events)
    os.unlink(out)
    record = hashlib.sha256(json.dumps(events, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:16]
    return rows, still_open, record


def blocks(case):
    for b in case.get("expected", ()):
        label = b.get("casualty") or b.get("platform_setting") or "all"
        yield label, b


IDENT = re.compile(r"[A-Za-z_]\w*")


def left(path, gone, gone_strings):
    """Where a listed word is still written in a Python file: as a name or inside any string (docstrings count,
    comments do not). Words in gone_strings are looked for inside strings only."""
    found = []
    for t in tokenize.generate_tokens(io.StringIO(open(os.path.join(ROOT, path)).read()).readline):
        if t.type in (tokenize.NAME, tokenize.STRING):
            words = gone | gone_strings if t.type == tokenize.STRING else gone
            found += ["%s:%d %s" % (path, t.start[0], w) for w in IDENT.findall(t.string) if w in words]
    return found


def names(building):
    """E7. A turn may list `files`, with words `gone` (and `gone_strings`) from them. The loop cannot edit the list."""
    turns = tomllib.load(open(os.path.join(ROOT, "turns.toml"), "rb"))["turn"]
    done = ledger.built()
    first = next((t["id"] for t in turns if t["id"] not in done), None)
    if building is None and first and os.path.isdir(os.path.join(ROOT, "scratch", first)):
        building = first                      # the loop makes scratch/<id>/ when it starts a turn and removes it after
    for t in turns:
        if not (t.get("gone") or t.get("gone_strings")) or (t["id"] not in done and t["id"] != building):
            continue
        found = []
        for path in t.get("files", ()):
            if os.path.exists(os.path.join(ROOT, path)):
                found += left(path, set(t.get("gone", ())), set(t.get("gone_strings", ())))
        say("FAIL" if found else "PASS", "E7", "%s: %s" % (t["id"], "%d listed words still written%s" % (
            len(found), "".join("\n          " + f for f in found[:8])) if found else
            "none of its %d listed words is written in %s" % (
                len(t.get("gone", ())) + len(t.get("gone_strings", ())), ", ".join(t.get("files", ())))))


def main():
    args = sys.argv[1:]
    only_cases = args[args.index("--cases") + 1].split(",") if "--cases" in args else None
    pin_name = args[args.index("--pin") + 1] if "--pin" in args else None
    stand_in = KIT["engine"].get("stand_in")
    if stand_in:
        print("NOTE    the engine command in kit.toml is the STAND-IN (one casualty alone). Results say the kit works,")
        print("        not that the product does.")
    waiting = 0
    for path in sorted(glob.glob(os.path.join(ROOT, "cases", "*.toml"))):
        name = os.path.splitext(os.path.basename(path))[0]
        if only_cases and name not in only_cases:
            continue
        case = J.load_case(path)
        pin_path = os.path.join(ROOT, "cases", name + ".pin.json")
        pins = json.load(open(pin_path)) if os.path.exists(pin_path) else {}
        new_pins = {}
        if not case.get("expected"):
            waiting += 1
            say("WAITING", "E1", "%s: the case has no [[expected]] block" % name)
        for label, block in blocks(case):
            only = block.get("casualty", "") if stand_in else ""
            setting = block.get("platform_setting", "")
            tag = "%s[%s]" % (name, label)
            ap = J.planned(case, KIT["names"], block)
            if not ap and tag not in pins and pin_name != name:
                waiting += 1
                say("WAITING", "E1", "%s: the owner has not written expected rows" % tag)
                continue
            try:
                rows, still_open, record = run(path, only, setting)
                again, _, record_again = run(path, only, setting)
            except Exception as e:
                say("FAIL", "E1", "%s: %s" % (tag, e))
                continue
            if ap:
                matched, missing, unplanned = J.compare(rows, ap)
                say("FAIL" if missing else "PASS", "E1", "%s: %d of %d planned rows found%s" % (
                    tag, len(matched), len(ap), "".join("\n          missing %s" % (m,) for m in missing[:6])))
                if unplanned:
                    print("          note: %d simulated rows on the same pools are not in the plan" % len(unplanned))
            if tag in pins:
                same = pins[tag] == J.digest(rows)
                say("PASS" if same else "FAIL", "E2", "%s: record %s the pin" % (tag, "matches" if same else "DIFFERS from"))
            if tag + "#record" in pins:
                same = pins[tag + "#record"] == record
                say("PASS" if same else "FAIL", "E2", "%s: every event %s the pin" % (tag, "matches" if same else "DIFFERS from"))
            say("FAIL" if still_open else "PASS", "E3", "%s: %s" % (
                tag, "holdings never released: %s" % still_open if still_open else "every holding closed"))
            twice = rows == again and record == record_again
            say("PASS" if twice else "FAIL", "E4", "%s: second run %s" % (tag, "identical" if twice else "differs"))
            new_pins[tag] = J.digest(rows)
            new_pins[tag + "#record"] = record
        if pin_name == name:
            json.dump(new_pins, open(pin_path, "w"), indent=1, sort_keys=True)
            print("PINNED  %s: %d records written to %s (owner action)" % (name, len(new_pins) // 2, os.path.relpath(pin_path, ROOT)))
    engine_dir = os.path.join(ROOT, KIT["engine"]["dir"])
    n = sum(1 for p in glob.glob(os.path.join(engine_dir, "**", "*.py"), recursive=True)
            for line in open(p) if line.strip() and not line.strip().startswith("#"))
    ceiling = KIT["engine"]["line_ceiling"]
    say("PASS" if n <= ceiling else "FAIL", "E5", "engine is %d lines of Python (ceiling %d)" % (n, ceiling))
    if os.path.exists(os.path.join(ROOT, "ratchet.json")):
        g = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "gates.py"), ROOT], capture_output=True, text=True)
        say("PASS" if g.returncode == 0 else "FAIL", "E6", "modularity gates\n" + "".join(
            "          " + line + "\n" for line in g.stdout.strip().splitlines()).rstrip())
    else:
        print("NOT ARMED E6  modularity gates: the owner has not recorded ratchet.json (python3 scripts/gates.py . --record)")
    names(args[args.index("--building") + 1] if "--building" in args else None)
    fails = sum(1 for s, _ in LINES if s == "FAIL")
    passes = sum(1 for s, _ in LINES if s == "PASS")
    print("\n%d pass, %d fail, %d waiting for the owner" % (passes, fails, waiting))
    if "--json" in args:
        print(json.dumps({"pass": passes, "fail": fails, "waiting": waiting, "stand_in": bool(stand_in)}))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
