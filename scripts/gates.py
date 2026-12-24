#!/usr/bin/env python3
"""HAELU-lite modularity gates M1..M5 and the ratchet R. Standard library only (Python 3.11+ for tomllib).
Layout: engine/ (code + schema.json), data/ (TOML/JSON), cases/ (hand cases, TOML), ratchet.json (owner-owned).
gates.py [root]: one PASS/FAIL line each, exit 1 on any FAIL. --record: OWNER ONLY, writes today's figures to
ratchet.json. --selftest: builds a tiny repository, shows all pass, then breaks each gate in turn.
M4 plays each same-engine case that plans rows by the command in the root's kit.toml and judges the record with
scripts/journal.py, the evaluator's own comparison of planned rows; a case that plans none is named as waiting. A case's facility is a file in data/ or a [facility] table written
in the case (the owner's ruling R11)."""
import ast, glob, hashlib, io, json, keyword, os, re, shlex, shutil, subprocess, sys, tempfile, tokenize, tomllib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # found under python -I too
import journal  # noqa: E402  the evaluator's reading of a record and its comparison of planned rows (line E1)

IDENT, J = re.compile(r"[A-Za-z_]\w*"), os.path.join
CODEY = re.compile(r"[{}<>]|==|\w\(|\b(lambda|import|eval|exec)\b")
BANNED, CHECKERS = {"eval", "exec", "compile", "__import__", "importlib", "getattr", "globals"}, ("laws.py", "readback.py")
SHARED = {"contract", "laws", "readback"}   # HC-9: a checker may read the input contract and the other checker, never the scheduler

def load(p):
    return (tomllib.loads if p.endswith(".toml") else json.loads)(open(p).read())

def walk(x, key=None):   # yields (key, None) for every key and (key, leaf) for every value
    if not isinstance(x, (dict, list)):
        yield key, x
    for k, v in (x.items() if isinstance(x, dict) else [(key, v) for v in x] if isinstance(x, list) else []):
        if isinstance(x, dict):
            yield k, None
        yield from walk(v, k)

def code_lines(src):
    """The size of Python source, as HC-10 and evaluator line E5 count it: every line that is neither blank nor a
    comment. The one definition of engine size: E5 and the ratchet's engine_lines both use it."""
    return sum(1 for line in src.splitlines() if line.strip() and not line.strip().startswith("#"))

def functions(root, sub="engine"):
    """Every function in the engine's Python, as (path from root, qualified name, lines from its def line to its last
    line). A method is named Class.method and a function inside another outer.inner."""
    out = []
    def visit(node, path, prefix):
        for child in ast.iter_child_nodes(node):
            named = isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                out.append((path, prefix + child.name, child.end_lineno - child.lineno + 1))
            visit(child, path, prefix + child.name + "." if named else prefix)
    for p in files(root, sub, ".py"):
        visit(ast.parse(open(p).read()), os.path.relpath(p, root), "")
    return out

def files(root, sub, ext=""):
    found = glob.glob(J(root, sub, "**", "*" + ext), recursive=True)
    return sorted(p for p in found if os.path.isfile(p) and not p.endswith(".pyc"))

def measure(root):
    bad, words, named, hits, banned, imports, lines, h = [], set(), set(), [], [], [], 0, hashlib.sha256()
    for p in files(root, "data") + files(root, "cases"):
        try:
            if not p.endswith((".toml", ".json")):
                raise ValueError("not TOML or JSON")
            for k, v in walk(load(p)):
                bad += ["code-like text in %s: %r" % (p, v)] if isinstance(v, str) and CODEY.search(v) else []
                ident = isinstance(v, str) and IDENT.fullmatch(v)  # free-text labels are not vocabulary
                words |= {k} if v is None else {v} if ident else set()
                named |= {v} if ident and k == "name" else set()
        except Exception as e:
            bad.append("%s: %s" % (p, e))
    schema = set(sum((load(p) for p in files(root, "engine", "schema.json")), []))
    clinical, code = words - schema - {""}, files(root, "engine", ".py")
    for p in code:
        src, base = open(p).read(), os.path.basename(p)
        h.update(os.path.relpath(p, root).encode() + b"\0" + src.encode())
        lines += code_lines(src)
        for t in tokenize.generate_tokens(io.StringIO(src).readline):
            if t.type in (tokenize.NAME, tokenize.STRING, getattr(tokenize, "FSTRING_MIDDLE", None)):  # f-string text
                own = t.type == tokenize.NAME and keyword.iskeyword(t.string)   # the language's own word, never a data word
                hits += ["%s:%d %s" % (base, t.start[0], w) for w in IDENT.findall(t.string) if w in clinical and not own]
        for n in ast.walk(ast.parse(src)):
            mods = [a.name.split(".")[0] for a in n.names] if isinstance(n, ast.Import) else \
                [(n.module or "").split(".")[0]] if isinstance(n, ast.ImportFrom) else \
                [n.id] if isinstance(n, ast.Name) and n.id in BANNED else []
            banned += ["%s:%d uses %s" % (base, n.lineno, x) for x in mods if x in BANNED]
            if base in CHECKERS:                    # a checker may import the standard library and SHARED only
                imports += ["%s imports %r" % (base, x) for x in mods if x not in sys.stdlib_module_names | SHARED]
    cases = [p for p in files(root, "cases", ".toml") if load(p).get("kind") == "same_engine"]
    now = {"clinical_hits": len(hits), "schema_words": len(schema), "same_engine_cases": len(cases)}
    return dict(bad=bad + banned, clinical=clinical, stolen=sorted(schema & named), hits=hits, imports=imports, now=now,
                lines=lines, has_checker=any(os.path.basename(p) in CHECKERS for p in code), cases=cases,
                sha=h.hexdigest() + str(sorted(schema)), data=[os.path.relpath(p, root) for p in files(root, "data")])

# A planned row, [resource, units, from, to, class]: the group is its "to" minute.
ROW = re.compile(r'\[\s*"[^"\n]*"\s*,\s*\d+\s*,\s*\d+\s*,\s*(\d+)\s*,\s*"[^"\n]*"\s*\]')

def command(run, case, out, only="", setting=""):
    """The shell command kit.toml's [engine] run gives for one case, its placeholders {case} {out} {only} {setting}
    filled in and each value quoted. The evaluator and gate M4 both play a case by it."""
    q = shlex.quote
    return run.format(case=q(case), out=q(out), only="--only " + q(only) if only else "",
                      setting="--setting " + q(setting) if setting else "")

def played(root, run, case, only="", setting=""):
    """The events of one run of the case, played from root by the kit's command."""
    out = tempfile.NamedTemporaryFile(suffix=".json", delete=False).name
    try:
        done = subprocess.run(command(run, os.path.abspath(case), out, only, setting), shell=True, cwd=root,
                              capture_output=True, text=True, timeout=60)
        if done.returncode:
            raise RuntimeError("the engine command failed: %s" % (done.stderr.strip()[-300:] or done.returncode))
        return journal.load_events(out)
    finally:
        os.remove(out)

def misses(root, kit, path):
    """What evaluator line E1 finds wrong once the case at path is played: each [[expected]] block that plans rows,
    judged by journal.judge against the run its casualty (stand-in only) and platform setting name."""
    case, runs, wrong = load(path), {}, []
    for block in (b for b in case.get("expected", ()) if b.get("rows")):
        key = (block.get("casualty", "") if kit["engine"].get("stand_in") else "", block.get("platform_setting", ""))
        events = runs[key] = runs.get(key) or played(root, kit["engine"]["run"], path, *key)
        rows = journal.intervals(events)[0]
        wrong += [text for ok, text in journal.judge(case, kit.get("names", {}), block, events, rows) if not ok]
    return wrong

def moved(text):
    """The case's text with one planned minute moved by one: the end of its first planned row, read back to make sure
    that minute, and nothing else, has moved. Empty when the case plans no row."""
    flat = lambda t: [x for b in tomllib.loads(t).get("expected", ()) for row in b.get("rows", ()) for x in row]
    was = flat(text)
    for m in ROW.finditer(text):
        new = text[:m.start(1)] + str(int(m.group(1)) + 1) + text[m.end(1):]
        now = flat(new)
        changed = [(a, b) for a, b in zip(was, now) if a != b]
        if len(now) == len(was) and len(changed) == 1 and changed[0][1] == changed[0][0] + 1:
            return new
    return ""

def planned(path):
    """Whether the case at path plans a row. A same-engine case that plans none is waiting for the owner."""
    return any(b.get("rows") for b in load(path).get("expected", ()))

def m4(root, cases):
    """Each same-engine case is played by the command in kit.toml and judged as evaluator line E1 judges it: it must
    pass as written AND fail once one planned minute is moved by one. The moved copy is played afresh, so an engine
    that writes back the plan it is given passes both, and fails here as hollow."""
    kit = load(J(root, "kit.toml")) if os.path.isfile(J(root, "kit.toml")) else {}
    if not cases:
        return 'no case with kind = "same_engine" in cases/'
    if not kit.get("engine", {}).get("run"):
        return "kit.toml gives no [engine] run to play a case by"
    if not any(planned(c) for c in cases):                  # every one waiting: nothing is judged, so M4 fails
        return "no same-engine case plans a row yet (all %d waiting)" % len(cases)
    for c in (c for c in cases if planned(c)):
        text, tmp, wrong, hollow = open(c).read(), c[:-5] + "__nudged.toml", [], False
        fac = load(c).get("facility")                       # R11: a file in data/, or a table in the case
        if not (isinstance(fac, dict) or os.path.isfile(J(root, "data", str(fac)))) or not moved(text):
            return ("%s: needs a facility, a file in data/ or a [facility] table in the case, and an [[expected]] "
                    "block with planned rows" % c)
        try:
            wrong = misses(root, kit, c)
            if not wrong:
                open(tmp, "w").write(moved(text))
                hollow = not misses(root, kit, tmp)
        except Exception as e:
            return "%s: %s" % (c, e)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
        if wrong:
            return "%s: the engine's record does not meet the plan: %s" % (c, " ".join(wrong[0].split()))
        if hollow:
            return "%s: the record still meets the plan with a planned minute moved by one (the check is hollow)" % c
    return ""

def main(root, record=False, quiet=False):
    m, rp = measure(root), J(root, "ratchet.json")
    r = load(rp) if os.path.exists(rp) else {}
    if record:
        keep = dict(m["now"], engine_sha=m["sha"], data_files=m["data"], waivers=[])
        return json.dump(dict(keep, engine_lines_max=r.get("engine_lines_max", 1300)), open(rp, "w"), indent=1)
    waived = lambda f, v: any(w.get("field") == f and w.get("to") == v for w in r.get("waivers", []))
    grew = sorted(set(m["data"]) - set(r.get("data_files", m["data"])))
    worse = ["%s %s -> %s with no waiver" % (f, r[f], v) for f, v in m["now"].items() if f in r and not waived(f, v)
             and (v < r[f] if f == "same_engine_cases" else v > r[f])]
    worse += ["engine_lines %d over ceiling" % m["lines"]] * (m["lines"] > r.get("engine_lines_max", 1e9))
    hits = [w for w in worse if w.startswith("clinical_hits")]
    waiting = [os.path.basename(c)[:-5] for c in m["cases"] if not planned(c)]
    out = [("M1 engine names nothing the data names (hits no higher than recorded; target 0)",
            ("" if len(m["clinical"]) >= 3 else "data/ and cases/ name fewer than three things; ")
            + ("schema.json claims planner names %s; " % m["stolen"] if m["stolen"] else "")
            + ("%s, first %s" % (hits[0], m["hits"][:3]) if hits else "")),
           ("M2 data is inert and the engine cannot execute it", "; ".join(m["bad"])),
           ("M3 a new data file lands with the engine untouched", "added %s while engine/ changed" % grew
            if grew and m["sha"] != r.get("engine_sha") else ""),
           ("M4 same engine, new data, planned rows met" + ("; waiting for planned rows: %s" % ", ".join(waiting)
                                                            if waiting else ""), m4(root, m["cases"])),
           ("M5 checker imports nothing from the scheduler", "; ".join(m["imports"]) or
            ("" if m["has_checker"] else "no checker file (%s) in engine/" % " or ".join(CHECKERS))),
           ("R  ratchet %s" % json.dumps(m["now"]), "; ".join(set(worse) - set(hits)) if r else "no ratchet.json")]
    for name, why in out:
        quiet or print("%s  %s%s" % ("FAIL" if why else "PASS", name, "  <- " + why if why else ""))
    return [name[:2].strip() for name, why in out if why]

ENGINE = '''import json, os, sys, tomllib
case = tomllib.load(open(sys.argv[1], "rb"))
fac = case["facility"]
if not isinstance(fac, dict):
    fac = tomllib.load(open(os.path.join(os.path.dirname(sys.argv[1]), "..", "data", fac), "rb"))
t, events = 0, []
for s in case["step"]:
    assert s["pool"] in [p["name"] for p in fac["pool"]]
    events += [dict(t=t, who="", changes=[[s["pool"], "working", 1]]),
               dict(t=t + s["minutes"], who="", changes=[[s["pool"], "free", 0]])]
    t += s["minutes"]
json.dump(dict(events=events), open(sys.argv[2], "w"))
'''
ECHO = '''import json, sys, tomllib
case = tomllib.load(open(sys.argv[1], "rb"))
events = [dict(t=t, who="", changes=[[pool, mode, units] if t == start else [pool, "free", 0]])
          for b in case["expected"] for pool, units, start, end, mode in b["rows"] for t in (start, end)]
json.dump(dict(events=events), open(sys.argv[2], "w"))
'''
SCHEMA = ["facility", "pool", "name", "count", "step", "minutes", "expected", "rows", "working", "kind", "same_engine"]
FAC = '[[pool]]\nname = "table"\ncount = 1\n[[pool]]\nname = "vent"\ncount = 1\n[[pool]]\nname = "itu_bay"\ncount = 1\n'
CASE = ('kind = "same_engine"\nfacility = "f1.toml"\n[[step]]\npool = "table"\nminutes = 150\n[[step]]\n'
        'pool = "vent"\nminutes = 300\n[[expected]]\n'
        'rows = [["table", 1, 0, 150, "working"], ["vent", 1, 150, 450, "working"]]\n')
CASE2 = CASE.replace('facility = "f1.toml"\n', "") + FAC.replace("[[pool]]", "[[facility.pool]]")   # its own (R11)
STUB = CASE.replace('rows = [["table", 1, 0, 150, "working"], ["vent", 1, 150, 450, "working"]]', "rows = []")   # a same-engine case that plans no row yet: waiting
KIT = "[engine]\nrun = %s\n" % json.dumps(shlex.quote(sys.executable) + " -I engine/__main__.py {case} {out}")
MAIN = "engine/__main__.py"
BREAKS = [("M1", "engine tests a pool by name", {MAIN: ENGINE.replace("assert", 'assert s["pool"] == "vent" or')}),
          ("M2", "a data file carries code", {"data/f1.toml": FAC + 'rule = "lambda p: p.dep == 3"\n'}),
          ("M3", "new facility file plus an engine edit", {"data/f2.toml": FAC, MAIN: ENGINE + " "}),
          ("M4", "engine writes back the plan it is given", {MAIN: ECHO}),
          ("M4", "every same-engine case is waiting", {"cases/s1.toml": STUB, "cases/s2.toml": STUB}),
          ("M5", "checker imports the scheduler", {"engine/laws.py": "from flow import route\n"}),
          ("R", "a word added to schema.json, no waiver", {"engine/schema.json": json.dumps(SCHEMA + ["brings_vent"])})]

def selftest():
    write = lambda root, tree: [(os.makedirs(os.path.dirname(J(root, k)), exist_ok=True),
                                 open(J(root, k), "w").write(v)) for k, v in tree.items()]
    base = tempfile.mkdtemp()
    write(base, {"engine/__main__.py": ENGINE, "engine/laws.py": "import json\n", "data/f1.toml": FAC,
                 "engine/schema.json": json.dumps(SCHEMA), "cases/s1.toml": CASE, "cases/s2.toml": CASE2,
                 "cases/s3.toml": STUB, "kit.toml": KIT})
    main(base, record=True)
    print("clean repository:")
    missed = main(base)
    r = shutil.copytree(base, tempfile.mkdtemp(), dirs_exist_ok=True)      # a data key spelt like a Python keyword
    write(r, {"data/f1.toml": FAC + 'class = "x"\n', MAIN: ENGINE + "class _Toy:\n    pass\n"})
    stray = [x for x in measure(r)["hits"] if x.endswith(" class")]
    missed += ["M1 keyword"] if stray else []
    print("%s  a data key named like a keyword, and that keyword in the engine: hits = %s" % ("MISS" if stray else "ok  ", stray))
    for want, what, tree in BREAKS:
        r = shutil.copytree(base, tempfile.mkdtemp(), dirs_exist_ok=True)
        write(r, tree)
        got = main(r, quiet=True)
        missed += [] if got == [want] else [want]
        print("%s  break %-2s (%s): failing = %s" % ("ok  " if got == [want] else "MISS", want, what, got))
    print("SELFTEST " + ("FAILED %s" % missed if missed else "PASSED: clean passes; each break fails its own gate"))
    return missed

if __name__ == "__main__":
    root = next((x for x in sys.argv[1:] if not x.startswith("--")), ".")
    sys.exit(1 if (selftest() if "--selftest" in sys.argv else main(root, "--record" in sys.argv)) else 0)
