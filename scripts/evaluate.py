#!/usr/bin/env python3
"""The fixed evaluator. One command, one line per check, exit 1 on any FAIL.

    python3 scripts/evaluate.py                 every case
    python3 scripts/evaluate.py --cases 01_110  named cases only
    python3 scripts/evaluate.py --pin 01_110    OWNER ONLY: record today's rows for a case as its pin
    python3 scripts/evaluate.py --json          also print one JSON line for the ledger
    python3 scripts/evaluate.py --building N01  also hold the turn being built to its E7 line. Without the flag, the
                                                first unbuilt turn counts as being built while scratch/<its id>/ exists

Checks
  E1  hand cases     (a signed case named only by turns not yet built reads AHEAD where it differs, and does not fail)
  E1  hand cases     every row the owner planned (AP) is present in the simulated record (AS); where a block gives
                     them, its state minutes and its leaves_with are what the record writes, and with complete = true
                     every simulated row of its casualty is planned (scripts/journal.py, judge)
  E2  pins           (a turn that lists moves_pins = true changes behaviour on purpose: while it is being built, and
                     until the owner records REPINNED for it, a pin that differs reads MOVED and does not fail)
                     a pinned case still yields exactly the pinned rows, and where the pin holds one, exactly the
                     pinned record of events (behaviour held identical)
  E3  closed         every holding opened in a record is closed by its end. A case that states expect_status =
                     "locked" or "drained" passes instead when the record's final status is the one stated, and fails
                     otherwise (a drained record must still close every holding): so a run meant to lock can be kept
  E4  repeat         the same case run twice gives the same record
  E5  size           Python lines in the engine are under the ceiling in kit.toml, counted by scripts/gates.py's
                     code_lines (every line neither blank nor a comment), as the ratchet counts them
  E6  modularity     scripts/gates.py passes (only once the owner has recorded ratchet.json)
  E7  names          for a turn that lists words as `gone` from named files: none of them is left there. Held for
                     every turn the ledger shows as built, and for the turn named by --building
  E8  self-checks    scripts/selfcheck.py holds the engine to its own laws, once for each case that is run: timers and
                     bills with every figure set apart, refusal when a pool is scarce, refusal of each change
                     scripts/refusals.toml makes, the record opened at each minute, the same events with every data
                     table's rows in reverse order, a saved state refused by a copy of the engine whose route reads a
                     timer from another figure, and a record whose arrivals are not the stated ones refused by the
                     reader
  E9  functions      the engine's functions over 40 lines (HC-10), listed. A turn may also list `short`, as
                     "engine/file.py function": for the turn being built, and every built turn, each must be 40
                     lines or fewer (a function no longer there counts as done). Fails when one not on
                     scripts/long_functions.txt is over 40 lines, or one on it is longer than the lines it gives

A block whose [[expected]] rows are still empty is WAITING for the owner, and so is each casualty of a hand case
that no block names (a casualty with no expected block of its own). WAITING is not a pass and not a fail: nothing may
be claimed about that casualty, and the build loop will not start a turn that depends on it. A case is played once for
each run its blocks name (each platform setting, and with the stand-in each casualty): E2, E3 and E4 judge the whole
record of that run, so they are labelled by the run, not by a casualty, and no casualty passes on the record alone.
A regression pin (every block names no casualty and no setting, and plans no row) is held by E2 alone and waits only
until it is pinned.
The engine playing a case and the self-checks on a case are each stopped after 10 seconds, or once they have used 10
seconds of processor time: a case plays in well under one. A command stopped so has failed. (scripts/gates.py, for
E6, sets its own limit on each play it starts.)
The loop may never edit this file, kit.toml, cases/, turns.toml or ratchet.json.
"""
import glob
import hashlib
import io
import json
import os
import resource
import subprocess
import sys
import re
import tempfile
import tokenize
import tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import gates  # noqa: E402
import journal as J  # noqa: E402
import ledger  # noqa: E402

KIT = tomllib.load(open(os.path.join(ROOT, "kit.toml"), "rb"))
LINES = []
MOVING = []   # turns that may move pins and still wait for the owner's re-pin (set in main)
AHEAD = set() # signed cases named only by turns not yet built or being built: the specification is ahead of the build
LONG, MOST = os.path.join(ROOT, "scripts", "long_functions.txt"), 40   # HC-10: no function over 40 lines
LIMIT = 10   # seconds. A case plays in well under one: a command still running after LIMIT is taken never to end.
# The checks scripts/selfcheck.py makes, by name. E8 passes only when each of them says PASS.
SELF_CHECKS = ("timers and bills", "scarce", "refusals", "opened", "rows reversed", "restore", "arrivals")


def say(status, check, text):
    LINES.append((status, check))
    print("%-7s %s  %s" % (status, check, text))


def limited():
    """Run in each command the evaluator starts, just before it starts: the command, and each command it starts in
    turn, is stopped once it has used LIMIT seconds of processor time."""
    resource.setrlimit(resource.RLIMIT_CPU, (LIMIT, LIMIT))


def call(cmd, shell=False):
    """One command run from the kit's root: its exit status, output and errors. A command still running after LIMIT
    seconds is stopped, and its exit status is None."""
    try:
        done = subprocess.run(cmd, shell=shell, cwd=ROOT, capture_output=True, text=True, timeout=LIMIT,
                              preexec_fn=limited)
    except subprocess.TimeoutExpired as e:
        out, err = (b.decode(errors="replace") if isinstance(b, bytes) else b or "" for b in (e.stdout, e.stderr))
        return None, out, err + "\nstill running after %d seconds: taken never to end" % LIMIT
    return done.returncode, done.stdout, done.stderr


def run(case_path, only="", setting=""):
    out = tempfile.NamedTemporaryFile(suffix=".json", delete=False).name
    cmd = gates.command(KIT["engine"]["run"], case_path, out, only, setting)
    status, _, err = call(cmd, shell=True)
    if status != 0:
        raise RuntimeError("engine command failed: %s\n%s" % (cmd, (err.strip() or "exit status %s" % status)[-400:]))
    written = J.load_record(out)
    events = written["events"]
    rows, still_open = J.intervals(events)
    os.unlink(out)
    record = hashlib.sha256(json.dumps(events, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:16]
    return dict(events=events, rows=rows, still_open=still_open, record=record, status=written["status"])


def blocks(case):
    for b in case.get("expected", ()):
        label = b.get("casualty") or b.get("platform_setting") or "all"
        yield label, b


def runs(case, stand_in):
    """The case's blocks by the run each names: the casualty played alone (with the stand-in only) and the platform
    setting. The blocks of one run are judged on one record."""
    out = {}
    for label, b in blocks(case):
        key = (b.get("casualty", "") if stand_in else "", b.get("platform_setting", ""))
        out.setdefault(key, []).append((label, b))
    return out


def regression(case):
    """Whether the case is a regression pin: no block names a casualty or a setting, and none plans a row."""
    return all(label == "all" and not b.get("rows") for label, b in blocks(case))


def check_run(name, path, case, key, members, pins):
    """E1 for each block of one run that plans rows; then E2, E3 and E4 on the run's whole record, labelled by the
    run. Returns the record's figures, or None when the engine would not play it."""
    only, setting = key
    label = name + ("[%s]" % ",".join(x for x in key if x) if only or setting else "")
    try:
        got, again = run(path, only, setting), run(path, only, setting)
    except Exception as e:
        say("AHEAD" if name in AHEAD else "FAIL", "E1", "%s: %s" % (label, e))   # ahead: the engine cannot play it yet
        return None
    for tag, block in members:
        if block.get("rows"):
            for ok, text in J.judge(case, KIT["names"], block, got["events"], got["rows"]):
                say("PASS" if ok else "AHEAD" if name in AHEAD else "FAIL", "E1", "%s[%s]: %s%s" % (
                    name, tag, text, "" if ok or name not in AHEAD else "\n          signed ahead of its turn, which is not built yet: not a failure"))
    got["digest"], tags = J.digest(got["rows"]), ["%s[%s]" % (name, t) for t, _ in members]
    for suffix, field, what in (("", "digest", "record"), ("#record", "record", "every event")):
        pinned = [pins[t + suffix] for t in tags if t + suffix in pins]
        if pinned:
            same = all(p == got[field] for p in pinned)
            say("PASS" if same else "MOVED" if MOVING else "FAIL", "E2", "%s: %s %s the pin%s" % (
                label, what, "matches" if same else "DIFFERS from",
                "" if same or not MOVING else " (turn %s moves pins; the owner re-pins)" % ", ".join(MOVING)))
    closed(label, got, case.get("expect_status"))
    twice = got["rows"] == again["rows"] and got["record"] == again["record"]
    say("PASS" if twice else "FAIL", "E4", "%s: second run %s" % (label, "identical" if twice else "differs"))
    return got


def closed(label, got, want):
    """E3 for one run: every holding closed; or, where the case states expect_status, the record's final status is
    the one stated, and a drained record closes every holding."""
    still_open, status = got["still_open"], got["status"]
    if want is None:
        return say("FAIL" if still_open else "PASS", "E3", "%s: %s" % (
            label, "holdings never released: %s" % still_open if still_open else "every holding closed"))
    ok = want in ("locked", "drained") and status == want and not (want == "drained" and still_open)
    # a stated status is a pin of the status: it moves with a turn that moves pins, and a case signed ahead of its turn
    # states the status that turn will give
    soft = want in ("locked", "drained") and status != want
    word = "PASS" if ok else "AHEAD" if soft and label.split("[")[0] in AHEAD else "MOVED" if soft and MOVING else "FAIL"
    say(word, "E3", "%s: the record's final status is %s%s" % (label, status, "" if ok else (
        ", not %s as the case expects" % want if status != want else ", with holdings never released: %s" % still_open)
        if want in ("locked", "drained") else '; expect_status must be "locked" or "drained", not %r' % (want,)))


def unwritten(name, case, pins, pinning):
    """WAITING lines, and how many: each block with no rows, and in a hand case each casualty no block names. A
    regression pin's empty block waits only while it is not pinned. Returns the count."""
    lines, regress = [], regression(case)
    for label, b in blocks(case):
        tag = "%s[%s]" % (name, label)
        if not b.get("rows") and not (regress and (tag in pins or pinning)):
            lines.append("%s: the owner has not written expected rows" % tag)
    named = {J.who_of(case, b) for _, b in blocks(case)}
    if not regress:
        lines += ["%s[%s]: no expected block of its own" % (name, c.get("id")) for c in case.get("casualty", ())
                  if c.get("id") not in named]
    for line in lines:
        say("WAITING", "E1", line)
    return len(lines)


def check_case(path, name, pin_name, stand_in):
    """Every line for one case: each run its blocks name, what is still WAITING, and its self-checks (E8). Writes
    the case's pins when the owner asks. Returns how many lines say WAITING."""
    case = J.load_case(path)
    pin_path = os.path.join(ROOT, "cases", name + ".pin.json")
    pins = json.load(open(pin_path)) if os.path.exists(pin_path) else {}
    new_pins, ran, waiting = {}, False, 0
    if not case.get("expected"):
        waiting += 1
        say("WAITING", "E1", "%s: the case has no [[expected]] block" % name)
    for key, members in runs(case, stand_in).items():
        tags = ["%s[%s]" % (name, label) for label, _ in members]
        if not any(b.get("rows") for _, b in members) and not any(t in pins for t in tags) and pin_name != name:
            continue
        ran = True
        got = check_run(name, path, case, key, members, pins)
        for tag in tags if got else ():
            new_pins[tag], new_pins[tag + "#record"] = got["digest"], got["record"]
    waiting += unwritten(name, case, pins, pin_name == name)
    if ran and not stand_in:
        selfchecks(path, name)
    if pin_name == name:
        json.dump(new_pins, open(pin_path, "w"), indent=1, sort_keys=True)
        print("PINNED  %s: %d records written to %s (owner action)" % (name, len(new_pins) // 2, os.path.relpath(pin_path, ROOT)))
    return waiting


IDENT = re.compile(r"[A-Za-z_]\w*")


# The text of a string. From Python 3.12 the text of an f-string arrives as FSTRING_MIDDLE, not STRING; the names in
# its braces are NAME tokens.
TEXT = {tokenize.STRING, getattr(tokenize, "FSTRING_MIDDLE", None)}


def left(path, gone, gone_strings):
    """Where a listed word is still written in a Python file: as a name or inside any string, f-strings included
    (docstrings count, comments do not). Words in gone_strings are looked for inside strings only."""
    found = []
    for t in tokenize.generate_tokens(io.StringIO(open(os.path.join(ROOT, path)).read()).readline):
        if t.type == tokenize.NAME or t.type in TEXT:
            words = gone | gone_strings if t.type in TEXT else gone
            found += ["%s:%d %s" % (path, t.start[0], w) for w in IDENT.findall(t.string) if w in words]
    return found


def in_hand(building):
    """The plan's turns, the built ones, and the turn being built: the one named, or the first unbuilt turn while
    scratch/<its id>/ exists (the loop makes that folder when it starts a turn and removes it after)."""
    turns = tomllib.load(open(os.path.join(ROOT, "turns.toml"), "rb"))["turn"]
    done = ledger.built()
    first = next((t["id"] for t in turns if t["id"] not in done), None)
    if building is None and first and os.path.isdir(os.path.join(ROOT, "scratch", first)):
        building = first
    return turns, done, building


def names(building):
    """E7. A turn may list `files`, with words `gone` (and `gone_strings`) from them. The loop cannot edit the list."""
    turns, done, building = in_hand(building)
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


def long_functions(building=None):
    """E9. The engine's functions over MOST lines, each held to the length scripts/long_functions.txt gives it; and
    for a turn that lists `short`, built or being built, each function it names at MOST lines or fewer."""
    listed = {}
    for line in open(LONG):
        if line.strip() and not line.startswith("#"):
            path, name, n = line.split()
            listed[path, name] = int(n)
    found = sorted((f for f in gates.functions(ROOT, KIT["engine"]["dir"]) if f[2] > MOST), key=lambda f: -f[2])
    new = ["%s %s is %d lines and not listed" % f for f in found if f[:2] not in listed]
    grown = ["%s %s is %d lines, listed at %d" % (*f, listed[f[:2]]) for f in found if listed.get(f[:2], f[2]) < f[2]]
    each = ", ".join("%s %d" % (name, n) for _, name, n in found)
    say("FAIL" if new or grown else "PASS", "E9", "%d functions over %d lines: %s%s" % (
        len(found), MOST, each, "".join("\n          " + x for x in new + grown) if new or grown else
        "; each is on scripts/long_functions.txt and none is longer than listed"))
    lengths = {"%s %s" % f[:2]: f[2] for f in gates.functions(ROOT, KIT["engine"]["dir"])}
    turns, done, building = in_hand(building)
    for t in turns:
        if t.get("short") and (t["id"] in done or t["id"] == building):
            over = ["%s is %d lines" % (k, lengths[k]) for k in t["short"] if lengths.get(k, 0) > MOST]
            say("FAIL" if over else "PASS", "E9", "%s: %s" % (t["id"], "; ".join(over) + " (must be %d or fewer)" % MOST
                if over else "each of its %d named functions is %d lines or fewer" % (len(t["short"]), MOST)))


def selfchecks(path, name):
    """E8. scripts/selfcheck.py on one case: one line. It passes only when every check in SELF_CHECKS says PASS and
    nothing fails, and otherwise names each check that failed or gave no result."""
    status, out, err = call([sys.executable, "-B", "-u", os.path.join(ROOT, "scripts", "selfcheck.py"), path])
    lines = out.splitlines()
    failed = [line.split(None, 1)[1] for line in lines if line.startswith("FAIL")]
    told = {line.split(None, 1)[1].split(":")[0] for line in lines if line.startswith(("PASS", "FAIL"))}
    unsaid = [c for c in SELF_CHECKS if c not in told]
    if status == 0 and not failed and not unsaid:
        return say("PASS", "E8", "%s: every self-check holds" % name)
    if unsaid and not any(f.startswith("the case:") for f in failed):
        failed.append("no result from %s: %s" % (", ".join(unsaid), (err.strip().splitlines() or ["none"])[-1][-200:]))
    unplayed = name in AHEAD and any(f.startswith("the case:") for f in failed)     # signed ahead, not yet playable
    say("AHEAD" if unplayed else "FAIL", "E8", "%s: %s" % (name, "; ".join(failed) or err.strip()[-300:] or "exit status %s" % status))


def main():
    args = sys.argv[1:]
    only_cases = args[args.index("--cases") + 1].split(",") if "--cases" in args else None
    pin_name = args[args.index("--pin") + 1] if "--pin" in args else None
    stand_in = KIT["engine"].get("stand_in")
    if stand_in:
        print("NOTE    the engine command in kit.toml is the STAND-IN (one casualty alone). Results say the kit works,")
        print("        not that the product does.")
    waiting = 0
    turns, done, building = in_hand(args[args.index("--building") + 1] if "--building" in args else None)
    MOVING[:] = ledger.awaiting_repin(turns, building)
    named = {c for t in turns for c in t.get("cases", ())}
    AHEAD.update(named - {c for t in turns if t["id"] in done or t["id"] == building for c in t.get("cases", ())})
    for path in sorted(glob.glob(os.path.join(ROOT, "cases", "*.toml"))):
        name = os.path.splitext(os.path.basename(path))[0]
        if not only_cases or name in only_cases:
            waiting += check_case(path, name, pin_name, stand_in)
    engine_dir = os.path.join(ROOT, KIT["engine"]["dir"])
    n = sum(gates.code_lines(open(p).read()) for p in glob.glob(os.path.join(engine_dir, "**", "*.py"), recursive=True))
    ceiling = KIT["engine"]["line_ceiling"]
    say("PASS" if n <= ceiling else "FAIL", "E5", "engine is %d lines of Python (ceiling %d)" % (n, ceiling))
    if os.path.exists(os.path.join(ROOT, "ratchet.json")):
        g = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "gates.py"), ROOT], capture_output=True, text=True)
        say("PASS" if g.returncode == 0 else "FAIL", "E6", "modularity gates\n" + "".join(
            "          " + line + "\n" for line in g.stdout.strip().splitlines()).rstrip())
    else:
        print("NOT ARMED E6  modularity gates: the owner has not recorded ratchet.json (python3 scripts/gates.py . --record)")
    names(args[args.index("--building") + 1] if "--building" in args else None)
    long_functions(args[args.index("--building") + 1] if "--building" in args else None)
    fails = sum(1 for s, _ in LINES if s == "FAIL")
    passes = sum(1 for s, _ in LINES if s == "PASS")
    moved = sum(1 for s, _ in LINES if s == "MOVED")
    print("\n%d pass, %d fail, %d waiting for the owner%s" % (
        passes, fails, waiting, ", %d pins moved (the owner re-pins)" % moved if moved else ""))
    if "--json" in args:
        print(json.dumps({"pass": passes, "fail": fails, "waiting": waiting, "moved": moved, "stand_in": bool(stand_in)}))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
