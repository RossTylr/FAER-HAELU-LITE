#!/usr/bin/env python3
"""HAELU-lite modularity gates M1..M5 and the ratchet R. Standard library only (Python 3.11+ for tomllib).
Layout: engine/ (code + schema.json), data/ (TOML/JSON), cases/ (hand cases, TOML), ratchet.json (owner-owned).
gates.py [root]: one PASS/FAIL line each, exit 1 on any FAIL. --record: OWNER ONLY, writes today's figures to
ratchet.json. --selftest: builds a tiny repository, shows all pass, then breaks each gate in turn."""
import ast, glob, hashlib, io, json, os, re, shutil, subprocess, sys, tempfile, tokenize, tomllib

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
                hits += ["%s:%d %s" % (base, t.start[0], w) for w in IDENT.findall(t.string) if w in clinical]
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

def m4(root, cases):
    """Each same-engine case must pass as written AND fail when one expected figure is nudged by one."""
    run = lambda c: subprocess.run([sys.executable, J(root, "engine", "__main__.py"), "--check", c], cwd=root,
                                   capture_output=True, timeout=60).returncode
    for c in cases:
        head, sep, tail = open(c).read().partition("[expected")
        nudged, n = re.subn(r"=\s*(\d+)", lambda g: "= %d" % (int(g.group(1)) + 1), tail, count=1)
        if not n or not os.path.isfile(J(root, "data", str(load(c).get("facility")))):
            return "%s: needs facility = a file in data/, and an [expected] table with a whole-number figure" % c
        if run(c) != 0:
            return "%s: engine does not reproduce the expected figures" % c
        tmp = c[:-5] + "__nudged.toml"
        open(tmp, "w").write(head + sep + nudged)
        hollow = run(tmp) == 0
        os.remove(tmp)
        if hollow:
            return "%s: engine still passes with an expected figure changed (the check is hollow)" % c
    return "" if cases else 'no case with kind = "same_engine" in cases/'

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
    out = [("M1 engine names nothing the data names (hits no higher than recorded; target 0)",
            ("" if len(m["clinical"]) >= 3 else "data/ and cases/ name fewer than three things; ")
            + ("schema.json claims planner names %s; " % m["stolen"] if m["stolen"] else "")
            + ("%s, first %s" % (hits[0], m["hits"][:3]) if hits else "")),
           ("M2 data is inert and the engine cannot execute it", "; ".join(m["bad"])),
           ("M3 a new data file lands with the engine untouched", "added %s while engine/ changed" % grew
            if grew and m["sha"] != r.get("engine_sha") else ""),
           ("M4 same engine, new data, expected figures met", m4(root, m["cases"])),
           ("M5 checker imports nothing from the scheduler", "; ".join(m["imports"]) or
            ("" if m["has_checker"] else "no checker file (%s) in engine/" % " or ".join(CHECKERS))),
           ("R  ratchet %s" % json.dumps(m["now"]), "; ".join(set(worse) - set(hits)) if r else "no ratchet.json")]
    for name, why in out:
        quiet or print("%s  %s%s" % ("FAIL" if why else "PASS", name, "  <- " + why if why else ""))
    return [name[:2].strip() for name, why in out if why]

ENGINE = '''import sys, tomllib, os
case = tomllib.load(open(sys.argv[2], "rb"))
fac = tomllib.load(open(os.path.join(os.path.dirname(sys.argv[2]), "..", "data", case["facility"]), "rb"))
used = {}
for s in case["step"]:
    assert s["pool"] in [p["name"] for p in fac["pool"]]
    used[s["pool"]] = used.get(s["pool"], 0) + s["minutes"]
sys.exit(0 if used == case["expected"] else 1)
'''
SCHEMA = ["facility", "pool", "name", "count", "step", "minutes", "expected", "kind", "same_engine"]
FAC = '[[pool]]\nname = "table"\ncount = 1\n[[pool]]\nname = "vent"\ncount = 1\n[[pool]]\nname = "itu_bay"\ncount = 1\n'
CASE = ('kind = "same_engine"\nfacility = "f1.toml"\n[[step]]\npool = "table"\nminutes = 150\n[[step]]\n'
        'pool = "vent"\nminutes = 300\n[expected]\ntable = 150\nvent = 300\n')
MAIN = "engine/__main__.py"
BREAKS = [("M1", "engine tests a pool by name", {MAIN: ENGINE.replace("assert", 'assert s["pool"] == "vent" or')}),
          ("M2", "a data file carries code", {"data/f1.toml": FAC + 'rule = "lambda p: p.dep == 3"\n'}),
          ("M3", "new facility file plus an engine edit", {"data/f2.toml": FAC, MAIN: ENGINE + " "}),
          ("M4", "engine reports success whatever it is given", {MAIN: ENGINE.replace("else 1", "else 0")}),
          ("M5", "checker imports the scheduler", {"engine/laws.py": "from flow import route\n"}),
          ("R", "a word added to schema.json, no waiver", {"engine/schema.json": json.dumps(SCHEMA + ["brings_vent"])})]

def selftest():
    write = lambda root, tree: [(os.makedirs(os.path.dirname(J(root, k)), exist_ok=True),
                                 open(J(root, k), "w").write(v)) for k, v in tree.items()]
    base = tempfile.mkdtemp()
    write(base, {"engine/__main__.py": ENGINE, "engine/laws.py": "import json\n", "data/f1.toml": FAC,
                 "engine/schema.json": json.dumps(SCHEMA), "cases/s1.toml": CASE})
    main(base, record=True)
    print("clean repository:")
    missed = main(base)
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
