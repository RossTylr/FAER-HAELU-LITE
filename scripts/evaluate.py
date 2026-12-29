#!/usr/bin/env python3
"""The fixed evaluator. One command, one line per check, exit 1 on any FAIL. The loop may never edit it.

    python3 scripts/evaluate.py                 every case
    python3 scripts/evaluate.py --cases 01_110  the cases named only, with a comma between them
    python3 scripts/evaluate.py --building W1   hold the turn being built to its own cases (E1) and words (E7) too.
                                                Without it, the first unbuilt turn counts while scratch/<its id>/ exists
    python3 scripts/evaluate.py --pin 01_110    THE OWNER ONLY, at a terminal: today's record of a case becomes its pin

Checks
  E1  hand cases   for each block the owner has written: every planned row is in the record; with complete = true the
                   casualty has no other row; and the state minutes and the leaving record it gives are as written
  E2  pins         a pinned case gives exactly the pinned rows and the pinned events, whichever turn names it; and nothing is
                   pinned by halves, or for a block the case does not have. A turn that moves a pin on purpose fails here
                   until the owner has read what moved and pinned the case again
  E3  closed       every holding opened is closed by the end; or, where the case states expect_status, "drained" or
                   "locked", the run ends so (and a drained run still closes every holding)
  E4  repeat       a case with no pin gives the same record twice; a pinned one shows it by E2
  E5  size         the engine's code lines, neither blank nor a comment, are not over the ceiling in kit.toml (HC-10)
  E6  apart        every file in data/ and cases/ is TOML or JSON; nothing reads as code in data/, or in the facility and
                   the casualties of a case, but for what stands under the names in OWN; the engine uses none of the
                   names in RUNS_CODE, the usual ways to run code (HC-2); and of the engine its reader imports contract.py
                   alone, which imports none of it, so nothing of the scheduler (HC-9)
  E7  names        no word that a turn lists as `gone` is left in the files it lists, once the turn is built or while it is
  E8  self-checks  scripts/selfcheck.py once on the engine by itself, whichever cases are named; and on each case played, with
                   its checks on the tables for the first case played by each route in data/
  E9  functions    no function of the engine is over 40 lines (HC-10)

WAITING is neither a pass nor a fail: nothing may be claimed of it. A block with no rows waits for the owner, but for that of
a case kept for its pin alone; so does a casualty of a hand case that no block names. A case that only turns not yet built
name waits for them: it is not played but for the runs of it that are pinned, and its rows are not judged.
A case is played once for each platform setting its blocks name, and once more for E4. The last line counts what the owner
has pinned and signed, so that a specification grown thinner shows: the rows, and besides them each state minute, each field
of a leaving record, each complete = true and each expect_status.
A play that uses more than 2 seconds of processor time has failed, and so have self-checks that use more than 30; so has
either if it runs for two minutes. A case plays in well under one second. Its self-checks take two, or for a run of a hundred
casualties four to ten, as the machine is free or busy. The two minutes let a busy machine be slow.
"""
import ast
import glob
import hashlib
import io
import json
import os
import re
import resource
import shlex
import signal
import subprocess
import sys
import tempfile
import tokenize
import tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import journal as J  # noqa: E402
import ledger  # noqa: E402

KIT = tomllib.load(open(os.path.join(ROOT, "kit.toml"), "rb"))
LINES = []
MOST = 40                       # the lines a function of the engine may have
PLAY, CHECKS, WALL = 2, 30, 120      # the processor time in seconds a play may use, and self-checks; how long either may take
MAY_IMPORT = {"readback.py": {"contract"}, "contract.py": set()}   # HC-9: what of the engine the reader and contract.py may import
RUNS_CODE = {"eval", "exec", "compile", "__import__", "importlib", "getattr", "globals", "builtins", "__builtins__", "runpy",
             "subprocess", "os", "pickle", "marshal", "ctypes"}
OWN = {"name", "type", "id"}                       # what the writer of a case names: the engine compares and prints it, and runs none
LIKE_CODE = re.compile(r"[{}<>]|==|\w\(|\b(lambda|import|eval|exec)\b")
IDENT = re.compile(r"[A-Za-z_]\w*")
TEXT = {tokenize.STRING, getattr(tokenize, "FSTRING_MIDDLE", None)}     # the second is an f-string's, from Python 3.12


def say(status, check, text):
    LINES.append((status, check))
    print("%-7s %s  %s" % (status, check, text))


def verdict(ok, check, text):
    say("PASS" if ok else "FAIL", check, text)


def spent():
    """The processor time that the commands run so far have used, those they started among them."""
    used = resource.getrusage(resource.RUSAGE_CHILDREN)
    return used.ru_utime + used.ru_stime


def call(cmd, most=PLAY):
    """One command run from the kit's root: its exit status (None if it took too long), output and errors. It, and each command
    it starts, may use so many seconds of processor time. What it used is measured as well as limited, because macOS lets by
    a command that keeps asking for its own processor time."""
    before = spent()
    try:
        done = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=WALL,
                              preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_CPU, (most, most + 1)))
    except subprocess.TimeoutExpired:
        return None, "", "still running after %d seconds" % WALL
    if done.returncode == -signal.SIGXCPU or spent() - before > most:
        return None, done.stdout, "it used more than %d seconds of processor time" % most
    return done.returncode, done.stdout, done.stderr


def why(status, err):
    """The last line a command wrote as an error, or its exit status."""
    return (err.strip().splitlines() or ["exit status %s" % status])[-1][-300:]


def play(path, setting):
    """One run of a case, by the command in kit.toml, read back from the record it writes."""
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "record.json")
        cmd = [a.format(case=path, out=out) for a in shlex.split(KIT["engine"]["run"])]
        status, _, err = call(cmd + (["--setting", setting] if setting else []))
        if status != 0:
            raise RuntimeError("the engine will not play it: %s" % why(status, err))
        got = J.load_record(out)
    got["rows"], got["still_open"] = J.intervals(got["events"])
    text = json.dumps(got["events"], sort_keys=True, separators=(",", ":"))
    return got | dict(digest=J.digest(got["rows"]), record=hashlib.sha256(text.encode()).hexdigest()[:16])


def check_run(name, path, case, setting, members, pins, ahead):
    """E1 to E4 for one run of a case, for which members are its blocks. Returns the run, or None if it is not played."""
    label = "%s%s" % (name, "[%s]" % setting if setting else "")
    pinned = any("%s[%s]" % (name, tag) in pins for tag, _ in members)
    try:
        got = play(path, setting)
        again = got if pinned else play(path, setting)
    except Exception as e:
        return say("FAIL", "E1", "%s: %s" % (label, e))
    for tag, block in members:
        if block.get("rows") and not ahead:
            ok, text = J.judge(case, KIT["names"], block, got["events"], got["rows"])
            verdict(ok, "E1", "%s[%s]: %s" % (name, tag, text))
    for suffix, field, what in (("", "digest", "rows"), ("#record", "record", "events")):
        held = [pins[k] for k in ("%s[%s]%s" % (name, tag, suffix) for tag, _ in members) if k in pins]
        if held:
            same = all(p == got[field] for p in held)
            verdict(same, "E2", "%s: its %s %s the pin" % (label, what, "match" if same else "DIFFER from"))
    closed(label, got, case.get("expect_status"))
    if not pinned:
        same = got["record"] == again["record"]
        verdict(same, "E4", "%s: a second run %s" % (label, "gives the same record" if same else "differs"))
    return got


def closed(label, got, want):
    """E3 for one run."""
    still_open, status = got["still_open"], got["status"]
    if want not in (None, "locked", "drained"):
        return say("FAIL", "E3", '%s: expect_status must be "locked" or "drained", not %r' % (label, want))
    if want and status != want:
        return say("FAIL", "E3", "%s: it ends %s, not %s as the case expects" % (label, status, want))
    if want != "locked" and still_open:
        return say("FAIL", "E3", "%s: holdings never released: %s" % (label, still_open))
    say("PASS", "E3", "%s: %s" % (label, "it ends %s, as the case expects" % want if want else "every holding closed"))


def check_case(name, routes, pinning, ahead):
    """Every line for one case, and its pin written again if the owner asks. routes holds the routes in data/ that a case
    before it was played by; ahead, whether its rows are for a turn still to come. Returns J.signed, and whether it is
    pinned."""
    path = os.path.join(ROOT, "cases", name + ".toml")
    case, pin = J.load_case(path), os.path.join(ROOT, "cases", name + ".pin.json")
    pins = json.load(open(pin)) if os.path.exists(pin) and not pinning else {}
    new, runs = {}, {}
    for label, b in J.blocks(case):
        runs.setdefault(b.get("platform_setting", ""), []).append((label, b))
    for setting, members in runs.items():
        if pinning or any(b.get("rows") and not ahead or "%s[%s]" % (name, tag) in pins for tag, b in members):
            got = check_run(name, path, case, setting, members, pins, ahead)
            for tag, _ in members if got else ():
                new["%s[%s]" % (name, tag)], new["%s[%s]#record" % (name, tag)] = got["digest"], got["record"]
    ours = {"%s[%s]" % (name, tag) for tag, _ in J.blocks(case)}
    if odd := sorted(k for k in {k.split("#")[0] for k in pins} if k not in ours or not {k, k + "#record"} <= pins.keys()):
        say("FAIL", "E2", "%s: pinned by halves, or for no block of the case: %s" % (name, ", ".join(odd)))
    for line in [] if J.regression(case) and (pins or pinning) else J.unwritten(case):
        say("WAITING", "E1", "%s%s" % (name, line if line.startswith("[") else ": " + line))
    if new:
        route = case["facility"].get("route")           # a name, or None; or a table, which the case writes out itself
        first = not isinstance(route, dict) and route not in routes
        selfchecks(name, path, *["--tables"] * first)
        routes |= {route} if first else set()
    if pinning and new:
        json.dump(new, open(pin, "w"), indent=1, sort_keys=True)
        print("PINNED  %s: %d runs written to %s" % (name, len(new) // 2, os.path.relpath(pin, ROOT)))
    return *J.signed(case), bool(pins or pinning)


def selfchecks(name, *args):
    """E8. It passes only when scripts/selfcheck.py comes to its end in time and nothing in it fails."""
    status, out, err = call([sys.executable, "-B", "-u", os.path.join(ROOT, "scripts", "selfcheck.py"), *args], CHECKS)
    lines = out.splitlines()
    failed = [line.split(None, 1)[1] for line in lines if line.startswith("FAIL")]
    if status is None:
        failed.append(err)
    elif lines[-1:] != ["every check made"]:
        failed.append("not every check was made: %s" % why(status, err))
    verdict(not failed, "E8", "%s: %s" % (name, "; ".join(failed) or "every self-check holds%s" % (
        ", those on the tables too" if "--tables" in args else "")))


def in_hand(building):
    """Every turn of the plan; and those of them that are built, with the one being built: the one named, or the first
    unbuilt one while scratch/<its id>/ exists (the loop makes that folder when it starts a turn and removes it after)."""
    turns, done = tomllib.load(open(os.path.join(ROOT, "turns.toml"), "rb"))["turn"], ledger.built()
    first = next((t["id"] for t in turns if t["id"] not in done), "")
    building = building or (first if first and os.path.isdir(os.path.join(ROOT, "scratch", first)) else "")
    if building and building not in {t["id"] for t in turns}:
        sys.exit("no turn %s in turns.toml" % building)
    return turns, [t for t in turns if t["id"] in done or t["id"] == building]


def sources():
    """The engine's Python, each file with its text."""
    found = glob.glob(os.path.join(ROOT, "engine", "**", "*.py"), recursive=True)
    return [(os.path.relpath(p, ROOT), open(p).read()) for p in sorted(found)]


def size():
    """E5."""
    lines = [line.strip() for _, text in sources() for line in text.splitlines()]
    n = sum(1 for line in lines if line and not line.startswith("#"))
    most = KIT["engine"]["line_ceiling"]
    verdict(n <= most, "E5", "the engine is %d lines of code (ceiling %d)" % (n, most))


def strings(x, but):
    """Every string a data file or a case holds, as a value or as the name of one, but what stands under the names in but."""
    if isinstance(x, str):
        yield x
    for v in [*x, *(x[k] for k in x if k not in but)] if isinstance(x, dict) else x if isinstance(x, list) else ():
        yield from strings(v, but)


def apart():
    """E6. Data is inert, the engine uses none of the names in RUNS_CODE, and the reader stands apart from the scheduler."""
    wrong = []
    for p in sorted(p for d in ("data", "cases") for p in glob.glob(os.path.join(d, "**", "*"), root_dir=ROOT, recursive=True)):
        if os.path.isfile(os.path.join(ROOT, p)):
            try:
                held, own = (tomllib.loads if p.endswith(".toml") else json.loads)(open(os.path.join(ROOT, p)).read()), ()
                if p.startswith("cases"):           # of a case, what the engine is given
                    held, own = [v for k, v in held.items() if k in ("facility", "casualty")] if isinstance(held, dict) else [], OWN
                wrong += ["%s: reads as code: %.60r" % (p, s) for s in strings(held, own) if LIKE_CODE.search(s)]
            except ValueError as e:
                wrong.append("%s is neither TOML nor JSON: %s" % (p, e))
    for path, text in sources():
        for n in ast.walk(ast.parse(text)):
            imports = isinstance(n, (ast.Import, ast.ImportFrom))
            used = {(getattr(n, "module", None) or a.name).split(".")[0] for a in n.names} if imports else \
                {n.id} if isinstance(n, ast.Name) else set()
            wrong += ["%s:%d uses %s" % (path, n.lineno, x) for x in sorted(used & RUNS_CODE)]
            if imports and (may := MAY_IMPORT.get(os.path.basename(path))) is not None:
                wrong += ["%s:%d imports %s, and of the engine it may import %s" % (path, n.lineno, x, ", ".join(may) or "nothing")
                          for x in sorted(used - may - (set() if getattr(n, "level", 0) else sys.stdlib_module_names))]
    wrong += ["the engine has no %s" % name for name in MAY_IMPORT if name not in {os.path.basename(p) for p, _ in sources()}]
    verdict(not wrong, "E6", "; ".join(wrong[:6])
            or "data and cases hold no code, and of the engine the reader imports contract.py alone")


def names(turns):
    """E7, for each turn that lists words. Where one is still written in a file the turn lists: as a name or inside a string
    (docstrings count, comments do not); a word in gone_strings, inside a string only. A listed file that is not there, or
    cannot be read as Python is, fails too, and so does a turn that lists words and no file."""
    for t in turns:
        gone, inside, files = set(t.get("gone", ())), set(t.get("gone_strings", ())), t.get("files", ())
        found = [] if files else ["it lists no file"]
        for path in files if gone | inside else ():
            if not os.path.exists(os.path.join(ROOT, path)):
                found.append("%s is not there" % path)
                continue
            try:
                tokens = list(tokenize.generate_tokens(io.StringIO(open(os.path.join(ROOT, path)).read()).readline))
            except (tokenize.TokenError, SyntaxError) as e:
                found.append("%s cannot be read as Python: %s" % (path, e.args[0]))
                continue
            for tok in tokens:
                if tok.type == tokenize.NAME or tok.type in TEXT:
                    words = gone | inside if tok.type in TEXT else gone
                    found += ["%s:%d %s" % (path, tok.start[0], w) for w in IDENT.findall(tok.string) if w in words]
        if gone | inside:
            verdict(not found, "E7", "%s: %s" % (t["id"], "\n          ".join(
                ["a listed word is still written, or a listed file is not there: %d" % len(found), *found]) if found else
                "none of its %d listed words is written in %s" % (len(gone | inside), ", ".join(files))))


def functions():
    """E9."""
    over = ["%s %s is %d lines" % (path, n.name, n.end_lineno - n.lineno + 1) for path, text in sources()
            for n in ast.walk(ast.parse(text)) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            and n.end_lineno - n.lineno + 1 > MOST]
    verdict(not over, "E9", "; ".join(over) or "no function of the engine is over %d lines" % MOST)


def after(args, flag):
    return args[args.index(flag) + 1] if flag in args else ""


def main():
    args = sys.argv[1:]
    pinning = [n for n in after(args, "--pin").split(",") if n]
    if pinning and not sys.stdin.isatty():
        sys.exit("--pin is for the owner, at a terminal")
    every = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ROOT, "cases", "*.toml")))
    chosen = pinning or [n for n in after(args, "--cases").split(",") if n] or every
    if unknown := [n for n in chosen if n not in every]:
        sys.exit("no such case: %s" % ", ".join(unknown))
    turns, live = in_hand(after(args, "--building"))
    ahead = {c: t["id"] for t in turns if t not in live for c in t.get("cases", ())}
    ahead = {c: t for c, t in ahead.items() if c not in {*pinning, *(c for t in live for c in t.get("cases", ()))}}
    routes, held = set(), []
    for name in chosen:
        pinned = os.path.exists(os.path.join(ROOT, "cases", name + ".pin.json"))
        if name in ahead:
            say("WAITING", "E1", "%s: %s until turn %s, which is not built" % (
                name, "its rows are not judged" if pinned else "not played", ahead[name]))
        try:
            if pinned or name not in ahead:
                held.append(check_case(name, routes, name in pinning, name in ahead))
        except Exception as e:              # a case that cannot be read stops no other
            say("FAIL", "E1", "%s cannot be checked: %s: %s" % (name, type(e).__name__, e))
    size(), apart(), names(live), selfchecks("the engine by itself", "--engine"), functions()
    counts = {s: sum(1 for x, _ in LINES if x == s) for s in ("PASS", "FAIL", "WAITING")}
    signed = "%d rows and %d facts besides signed in %d blocks, %d cases pinned" % tuple(map(sum, zip(*held))) if held else ""
    print("\n%d pass, %d fail, %d waiting; %s" % (*counts.values(), signed or "no case played"))
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
