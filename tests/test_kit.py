"""The kit's own tests. They prove the evaluator and its parts can pass AND can fail. Standard library + pytest."""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tomllib

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import journal as J  # noqa: E402

PY = [sys.executable, "-I"]


def run(*args, cwd=ROOT):
    return subprocess.run(PY + list(args), cwd=cwd, capture_output=True, text=True)


def copy_kit(tmp_path):
    dst = tmp_path / "kit"
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns("__pycache__", ".git", "scratch", "ledger.jsonl"))
    return str(dst)


def staff_limit(kit):
    """In a copied kit, make staff limit again, as before ruling R18: no pool is measured. Since R18 it is the only way
    a run locks, and the tests of what a lock looks like still need one."""
    p = os.path.join(kit, "data", "pools.toml")
    text = open(p).read()
    assert "\nlimits = false\n" in text
    open(p, "w").write(text.replace("\nlimits = false\n", "\n"))
    return kit


STANDIN = 'run = "python3 -I reference/standin/run_case.py {case} --save {out} {only} {setting}"'


def use_standin(kit):
    """Point a copied kit at the stand-in, whatever engine the live kit.toml names, so a test that breaks the
    stand-in breaks the engine the copy's evaluator actually runs."""
    p = os.path.join(kit, "kit.toml")
    text = re.sub(r"(?m)^run = .*$", lambda _: STANDIN, open(p).read())
    open(p, "w").write(re.sub(r"(?m)^stand_in = \w+", "stand_in = true", text))


def standin_rows(tmp_path, only="A"):
    out = str(tmp_path / "j.json")
    assert run("reference/standin/run_case.py", "cases/01_110.toml", "--save", out, "--only", only).returncode == 0
    return J.intervals(J.load_events(out))


def test_intervals_merge_and_close(tmp_path):
    events = [{"t": 0, "who": "A", "changes": [["bed", "working", 1]]},
              {"t": 5, "who": "A", "changes": [["bed", "blocked", 1]]},
              {"t": 5, "who": "A", "changes": [["bed", "working", 1]]},
              {"t": 9, "who": "A", "changes": [["bed", "free", 0]]}]
    rows, still_open = J.intervals(events)
    assert rows == [("A", "bed", "working", 1, 0, 9)] and still_open == []


def test_open_holding_is_reported():
    rows, still_open = J.intervals([{"t": 0, "who": "A", "changes": [["bed", "working", 1]]},
                                    {"t": 7, "who": "A", "changes": []}])
    assert still_open == [("A", "bed")] and rows == [("A", "bed", "working", 1, 0, 7)]


def test_hand_case_01_casualty_A_matches_the_standin(tmp_path):
    rows, still_open = standin_rows(tmp_path)
    kit = tomllib.load(open(os.path.join(ROOT, "kit.toml"), "rb"))
    case = J.load_case(os.path.join(ROOT, "cases", "01_110.toml"))
    ap = J.planned(case, kit["names"], case["expected"][0])
    matched, missing, _ = J.compare(rows, ap)
    assert len(ap) == 14 and len(matched) == 14 and not missing and not still_open   # 14 since A was signed in full


def test_a_wrong_plan_row_is_caught(tmp_path):
    rows, _ = standin_rows(tmp_path)
    wrong = [("A", "table", "working", 1, 0, 151)]
    assert J.compare(rows, wrong)[1] == wrong


def test_evaluator_passes_as_delivered_and_reports_waiting():
    done = run("scripts/evaluate.py", "--json")
    summary = json.loads(done.stdout.strip().splitlines()[-1])
    assert done.returncode == 0 and summary["fail"] == 0 and summary["pass"] >= 4 and summary["waiting"] >= 5


def test_evaluator_fails_when_the_engine_is_broken(tmp_path):
    kit = copy_kit(tmp_path)
    use_standin(kit)
    p = os.path.join(kit, "reference", "standin", "tables.json")
    text = open(p).read()
    data = json.loads(text)
    step = next(s for s in data["steps"] if s.get("edits"))
    step["edits"] = step["edits"][1:]                      # the first step that takes anything now takes less
    open(p, "w").write(json.dumps(data))
    done = run("scripts/evaluate.py", cwd=kit)
    assert done.returncode == 1 and "FAIL" in done.stdout


def test_pin_then_drift_is_caught(tmp_path):
    kit = copy_kit(tmp_path)
    assert run("scripts/evaluate.py", "--pin", "01_110", cwd=kit).returncode == 0
    assert "E2" in run("scripts/evaluate.py", cwd=kit).stdout
    p = os.path.join(kit, "cases", "01_110.toml")
    text = open(p).read().replace("packaging_min = 45", "packaging_min = 46", 1)
    open(p, "w").write(text)
    done = run("scripts/evaluate.py", cwd=kit)
    assert done.returncode == 1 and "DIFFERS from the pin" in done.stdout


def test_next_turn_waits_for_the_owner(tmp_path):
    kit = copy_kit(tmp_path)                               # a fresh copy has no ledger, so T00 is next
    first = json.loads(run("scripts/next.py", "--json", cwd=kit).stdout)
    assert first["id"] == "T00" and first["ready"] is False


def test_next_refuses_a_turn_whose_cases_are_empty(tmp_path):
    kit = copy_kit(tmp_path)
    before = [t["id"] for t in tomllib.load(open(os.path.join(kit, "turns.toml"), "rb"))["turn"]]
    for t in before[:before.index("T06")]:               # every turn that needs no hand case
        assert run("scripts/ledger.py", "add", "--turn", t, "--verdict", "ACCEPTED", "--by", "human", cwd=kit).returncode == 0
    nxt = json.loads(run("scripts/next.py", "--json", cwd=kit).stdout)
    assert nxt["id"] == "T06" and nxt["ready"] is False
    assert any("has not written the expected rows" in w for w in nxt["waiting_on"])


ROW = '[["table", 1, 0, 150, "working"]]'          # a planned row; next.py reads only whether rows are written


def accept_until(kit, turn):
    """Record every turn before `turn` as accepted in a copied kit, so that next.py comes to `turn`."""
    ids = [t["id"] for t in tomllib.load(open(os.path.join(kit, "turns.toml"), "rb"))["turn"]]
    for t in ids[:ids.index(turn)]:
        added = run("scripts/ledger.py", "add", "--turn", t, "--verdict", "ACCEPTED", "--by", "human", cwd=kit)
        assert added.returncode == 0


def rewrite_expected(kit, name, blocks):
    """Replace every [[expected]] block of a copied case with the text given."""
    p = os.path.join(kit, "cases", name + ".toml")
    text = open(p).read()
    open(p, "w").write(text.split("[[expected]]")[0] + blocks)


def next_turn(kit):
    return json.loads(run("scripts/next.py", "--json", cwd=kit).stdout)


def test_next_waits_for_a_named_block_that_is_missing(tmp_path):
    """A turn that names blocks is ready only if each named block is in its case and has rows."""
    kit = copy_kit(tmp_path)
    accept_until(kit, "T06")                               # T06 names on_time and on_time_node_ventilator in 02_held
    on_time = '[[expected]]\nplatform_setting = "on_time"\nrows = %s\n' % ROW
    node = '[[expected]]\nplatform_setting = "on_time_node_ventilator"\nrows = %s\n' % ROW
    rewrite_expected(kit, "02_held", on_time + node)
    assert next_turn(kit)["ready"] is True                  # both blocks written: nothing else holds the turn
    for blocks in ("", on_time):                            # every block deleted; one of the two deleted
        rewrite_expected(kit, "02_held", blocks)
        nxt = next_turn(kit)
        assert nxt["id"] == "T06" and nxt["ready"] is False
        assert any("on_time_node_ventilator" in w for w in nxt["waiting_on"])


def test_next_waits_for_a_case_with_no_expected_block(tmp_path):
    """A turn that names cases without blocks is ready only if each case has an expected block, every one with rows."""
    kit = copy_kit(tmp_path)
    accept_until(kit, "T08")                               # T08 names 03_priority and 04_low_priority_waits
    rewrite_expected(kit, "04_low_priority_waits", "[[expected]]\nrows = %s\n" % ROW)
    rewrite_expected(kit, "03_priority", "[[expected]]\nrows = %s\n" % ROW)
    assert next_turn(kit)["ready"] is True
    rewrite_expected(kit, "03_priority", "")                # the case's only block deleted
    nxt = next_turn(kit)
    assert nxt["id"] == "T08" and nxt["ready"] is False
    assert any(w.startswith("03_priority") for w in nxt["waiting_on"])


def edit_case(kit, name, old, new):
    """Change one passage of a copied case, which must be written there once."""
    p = os.path.join(kit, "cases", name + ".toml")
    text = open(p).read()
    assert text.count(old) == 1, old
    open(p, "w").write(text.replace(old, new))


def lines_for(done, check, tag):
    """The evaluator's lines for one check and one tag, each with its continuation lines."""
    out = []
    for line in done.stdout.splitlines():
        if line.startswith(" ") and out and out[-1] is not None:
            out[-1] += "\n" + line
        else:
            out.append(line if "  %s  %s:" % (check, tag) in line else None)
    return [x for x in out if x]


A_ROW = 'casualty = "A"\n'                          # where a line is put into the block of casualty A in case 01


def test_e1_fails_a_state_minute_the_record_does_not_write(tmp_path):
    """A block's state is checked against the record: each minute it gives must be one at which the record writes a
    step of that casualty."""
    kit = copy_kit(tmp_path)
    held = lines_for(run("scripts/evaluate.py", "--cases", "01_110", cwd=kit), "E1", "01_110[A]")
    assert any(line.startswith("PASS") and "state" in line for line in held)
    edit_case(kit, "01_110", '[[150, "ventilated"]', '[[151, "ventilated"]')
    done = run("scripts/evaluate.py", "--cases", "01_110", cwd=kit)
    assert done.returncode == 1
    assert any(line.startswith("FAIL") and "151" in line for line in lines_for(done, "E1", "01_110[A]"))


def test_e1_fails_a_leaving_record_that_differs(tmp_path):
    """A block's leaves_with is checked against the leaving record the record writes for that casualty."""
    kit = copy_kit(tmp_path)
    right = '{ class = "critical_care", critical = 5520, ward = 8640, repeat_after_care = 1200 }'
    edit_case(kit, "01_110", A_ROW, A_ROW + "leaves_with = %s\n" % right)
    done = run("scripts/evaluate.py", "--cases", "01_110", cwd=kit)
    assert done.returncode == 0
    assert any(line.startswith("PASS") and "leaves_with" in line for line in lines_for(done, "E1", "01_110[A]"))
    edit_case(kit, "01_110", right, '{ class = "stretcher", critical = 5520 }')
    done = run("scripts/evaluate.py", "--cases", "01_110", cwd=kit)
    assert done.returncode == 1
    assert any(line.startswith("FAIL") and "stretcher" in line for line in lines_for(done, "E1", "01_110[A]"))


def test_e1_complete_fails_an_unplanned_row(tmp_path):
    """complete = true: a simulated row of the block's casualty that the plan does not give fails; without it, a
    note."""
    kit = copy_kit(tmp_path)
    edit_case(kit, "01_110", A_ROW, A_ROW + "complete = true\n")
    done = run("scripts/evaluate.py", "--cases", "01_110", cwd=kit)
    failed = [line for line in lines_for(done, "E1", "01_110[A]") if line.startswith("FAIL")]
    assert done.returncode == 1 and failed and "450, 630" in failed[0]          # the vehicle out on its trip
    edit_case(kit, "01_110", '"turnaround"],\n]', '"turnaround"],\n  ["platform critical care place", 1, 450, 630, '
                                                   '"working"],\n]')
    assert run("scripts/evaluate.py", "--cases", "01_110", cwd=kit).returncode == 0


def test_a_casualty_with_no_rows_of_its_own_is_waiting(tmp_path):
    """In a hand case each casualty with no expected rows of its own has its own WAITING line and no line that says
    PASS for it. Case 01 is signed for A, B and C (25 December 2026); here C's rows are taken out of a copy, then C's
    whole block. The pin itself is still held."""
    def lines(cwd):
        done = run("scripts/evaluate.py", "--cases", "01_110", cwd=cwd)
        assert done.returncode == 0
        return done.stdout.splitlines()
    held = lines(ROOT)
    for who in "ABC":                                      # each is signed and passes
        mine = [line for line in held if "01_110[%s]" % who in line]
        assert mine and all(line.startswith("PASS") for line in mine)
    assert any(line.startswith("PASS    E2  01_110") and "matches the pin" in line for line in held)
    kit = copy_kit(tmp_path)
    p = os.path.join(kit, "cases", "01_110.toml")
    text = open(p).read()
    block = re.search(r'\[\[expected\]\][^\n]*\ncasualty = "C"\n.*?(?=\n\[\[expected\]\]|\Z)', text, re.S)
    assert block
    empty = '[[expected]]\ncasualty = "C"\nrows = []\nstate = []\n'
    open(p, "w").write(text[:block.start()] + empty + text[block.end():])
    mine = [line for line in lines(kit) if "01_110[C]" in line]      # C has an empty block of its own
    assert mine and all(line.startswith("WAITING") for line in mine)
    open(p, "w").write(text[:block.start()] + text[block.end():])
    mine = [line for line in lines(kit) if "01_110[C]" in line]      # C now has no block at all
    assert len(mine) == 1 and mine[0].startswith("WAITING")


def test_e3_holds_a_case_to_the_status_it_expects(tmp_path):
    """A case may state expect_status: E3 then passes when the record's final status is the one stated and fails
    otherwise. Without the field a run that locks fails E3, as before. Case 01 with two ITU bays and its one nurse
    locks where staff limit (as before ruling R18); here it is kept as a regression pin."""
    kit = staff_limit(copy_kit(tmp_path))
    path = os.path.join(kit, "cases", "zz_lock.toml")
    base = open(os.path.join(kit, "cases", "01_110.toml")).read().split("[[expected]]")[0]
    base = base.replace('name = "01_110"\n', 'name = "zz_lock"\n')
    base = base.replace("places = 1\nventilators", "places = 2\nventilators")

    def e3(status):
        stated = 'expect_status = "%s"\n' % status if status else ""
        named = base.replace('name = "zz_lock"\n', 'name = "zz_lock"\n' + stated)
        open(path, "w").write(named + "[[expected]]\nrows = []\n")
        done = run("scripts/evaluate.py", "--cases", "zz_lock", cwd=kit)
        return [line for line in done.stdout.splitlines() if "  E3  zz_lock" in line]

    e3(None)
    run("scripts/evaluate.py", "--pin", "zz_lock", "--cases", "zz_lock", cwd=kit)  # the owner keeps it as a test
    unstated = e3(None)
    assert len(unstated) == 1 and unstated[0].startswith("FAIL") and "never released" in unstated[0]
    locked = e3("locked")
    assert len(locked) == 1 and locked[0].startswith("PASS")
    drained = e3("drained")
    assert len(drained) == 1 and drained[0].startswith("FAIL")


def test_two_blocked_in_a_row_write_halt(tmp_path):
    kit = copy_kit(tmp_path)
    for t in ("T01", "T02"):
        run("scripts/ledger.py", "add", "--turn", t, "--verdict", "BLOCKED", cwd=kit)
    assert os.path.exists(os.path.join(kit, "learn", "HALT"))
    assert run("scripts/ledger.py", "clear-halt", "x", cwd=kit).returncode != 0   # not a terminal: refused


def test_selfchecks_pass_on_the_kit_as_it_stands():
    done = run("scripts/evaluate.py")
    e8 = [line for line in done.stdout.splitlines() if "  E8  " in line]
    assert done.returncode == 0 and e8 and all(line.startswith("PASS") for line in e8)


def test_selfchecks_fail_when_a_timer_reads_the_wrong_figure(tmp_path):
    kit = copy_kit(tmp_path)
    p = os.path.join(kit, "data", "route.toml")
    text = open(p).read()
    timer = re.compile(r'\{ after = (\["facility", "\w+"\]), then')     # a step's timer, not a late pool's
    first = timer.search(text)
    wrong = next(f for f in timer.findall(text) if f != first.group(1))
    open(p, "w").write(text[:first.start(1)] + wrong + text[first.end(1):])   # the first timer reads another figure
    done = run("scripts/evaluate.py", "--cases", "01_110", cwd=kit)
    # since ruling R21 (turn L1) the laws no longer restate the route, so a wrong timer is caught by the hand case and
    # the pin (E1, E2), not by a self-check
    assert done.returncode == 1 and any(line.startswith("FAIL") and ("  E1  " in line or "  E2  " in line)
                                        for line in done.stdout.splitlines())


def test_selfchecks_fail_when_the_first_row_stands_for_the_start(tmp_path):
    kit = copy_kit(tmp_path)
    p = os.path.join(kit, "engine", "readback.py")
    text = open(p).read()
    start = 'first = [s for s in steps if "start" in s]'
    assert text.count(start) == 1
    open(p, "w").write(text.replace(start, "first = steps[:1]"))     # the reader takes the first [[step]] row as the start
    done = run("scripts/evaluate.py", "--cases", "01_110", cwd=kit)
    assert done.returncode == 1 and any(line.startswith("FAIL") and "  E8  " in line and "rows reversed" in line
                                        for line in done.stdout.splitlines())


def test_gates_counts_the_engine_as_e5_does():
    """One definition of engine size: the figure gates.py holds the engine to is the one E5 prints."""
    import gates
    done = run("scripts/evaluate.py", "--cases", "01_110")
    e5 = int(re.search(r"E5  engine is (\d+) lines", done.stdout).group(1))
    assert gates.measure(ROOT)["lines"] == e5


def pad(kit, lines, listed=None):
    """Put a toy function of `lines` lines, `padded`, at the end of a copied kit's engine/allocation.py; with
    `listed`, write it on the copy's scripts/long_functions.txt at that length. No real engine function is used."""
    p, toy = os.path.join(kit, "engine", "allocation.py"), "\n\ndef padded() -> None:\n"
    text = open(p).read().split(toy)[0]                     # a padded function already put there is replaced
    open(p, "w").write(text + toy + "    x = 1\n" * (lines - 1))
    if listed:
        open(os.path.join(kit, "scripts", "long_functions.txt"), "a").write("engine/allocation.py padded %d\n" % listed)


def test_e9_fails_a_new_or_longer_long_function(tmp_path):
    """HC-10: E9 lists the engine's functions over 40 lines. The list in scripts/long_functions.txt passes as it
    stands; a function not on it that is over 40 lines fails, and so does one on it that grows."""
    def e9(cwd):                                            # E9's first line, with the reasons printed under it
        done = run("scripts/evaluate.py", "--cases", "01_110", cwd=cwd)
        return ["\n".join(x for x in entry.splitlines() if x) for entry in re.split(r"\n(?! )", done.stdout)
                if "  E9  " in entry and "functions over" in entry]
    held = e9(ROOT)
    assert len(held) == 1 and held[0].startswith("PASS")
    kit = copy_kit(tmp_path)
    pad(kit, 41)                                            # 41 lines, on no list
    new = e9(kit)
    assert len(new) == 1 and new[0].startswith("FAIL") and "padded is 41 lines and not listed" in new[0]
    pad(kit, 41, listed=41)                                 # listed at its length
    assert e9(kit)[0].startswith("PASS") and "padded 41" in e9(kit)[0]
    pad(kit, 42)                                            # on the list, one line longer
    grown = e9(kit)
    assert len(grown) == 1 and grown[0].startswith("FAIL") and "padded is 42 lines, listed at 41" in grown[0]


TOY_ENGINE = '''import json, os, sys, tomllib
case = tomllib.load(open(sys.argv[1], "rb"))
fac = tomllib.load(open(os.path.join(os.path.dirname(sys.argv[1]), "..", "data", case["facility"]), "rb"))
t, events = 0, []
for s in case["step"]:
    assert s["pool"] in [p["name"] for p in fac["pool"]]
    events += [dict(t=t, who="", changes=[[s["pool"], "working", 1]]),
               dict(t=t + s["minutes"], who="", changes=[[s["pool"], "free", 0]])]
    t += s["minutes"]
json.dump(dict(events=events), open(sys.argv[2], "w"))
'''
TOY_ECHO = '''import json, sys, tomllib
case = tomllib.load(open(sys.argv[1], "rb"))
events = [dict(t=t, who="", changes=[[pool, mode, units] if t == start else [pool, "free", 0]])
          for b in case["expected"] for pool, units, start, end, mode in b["rows"] for t in (start, end)]
json.dump(dict(events=events), open(sys.argv[2], "w"))
'''


def test_gates_m4_plays_a_same_engine_case_and_judges_its_rows(tmp_path):
    """M4 plays each same-engine case by the command in kit.toml and judges the record as E1 does: the case passes
    as written and fails once one planned minute is moved by one. An engine whose record misses the plan fails, and
    an engine that writes back the plan it is given passes both and is failed as hollow."""
    root = tmp_path / "toy"
    command = shlex.quote(sys.executable) + " -I engine/__main__.py {case} {out}"
    tree = {"kit.toml": "[engine]\nrun = %s\n" % json.dumps(command),
            "engine/__main__.py": TOY_ENGINE,
            "data/f1.toml": '[[pool]]\nname = "table"\ncount = 1\n[[pool]]\nname = "vent"\ncount = 1\n',
            "cases/s1.toml": 'kind = "same_engine"\nfacility = "f1.toml"\n[[step]]\npool = "table"\nminutes = 150\n'
                             '[[step]]\npool = "vent"\nminutes = 300\n[[expected]]\n'
                             'rows = [["table", 1, 0, 150, "working"], ["vent", 1, 150, 450, "working"]]\n'}
    for k, v in tree.items():
        os.makedirs(os.path.dirname(root / k), exist_ok=True)
        (root / k).write_text(v)

    def m4():
        return [line for line in run("scripts/gates.py", str(root)).stdout.splitlines() if " M4 " in line]
    assert len(m4()) == 1 and m4()[0].startswith("PASS")
    (root / "engine" / "__main__.py").write_text(TOY_ENGINE.replace('t + s["minutes"]', 't + s["minutes"] + 1'))
    late = m4()                                                 # the table is released a minute after the plan
    assert len(late) == 1 and late[0].startswith("FAIL") and "does not meet the plan" in late[0]
    (root / "engine" / "__main__.py").write_text(TOY_ECHO)
    hollow = m4()
    assert len(hollow) == 1 and hollow[0].startswith("FAIL") and "hollow" in hollow[0]
    assert not list((root / "cases").glob("*nudged*"))          # the moved copy of the case is not left behind


def test_gates_selftest():
    done = run("scripts/gates.py", "--selftest")
    assert done.returncode == 0 and "SELFTEST PASSED" in done.stdout


def test_no_agent_file_names_another_agent():
    builder = open(os.path.join(ROOT, ".claude", "agents", "builder.md")).read()
    skeptic = open(os.path.join(ROOT, ".claude", "agents", "skeptic.md")).read()
    assert "skeptic" not in builder.split("---", 2)[2].lower()
    assert "builder" not in skeptic.split("---", 2)[2].lower()


def test_gantt_figures_build(tmp_path):
    sys.path.insert(0, os.path.join(ROOT, "viewer"))
    try:
        from gantt import super_gantt, time_account_bars
    except ModuleNotFoundError:
        import pytest
        pytest.skip("plotly not installed")
    rows, _ = standin_rows(tmp_path)
    fig = super_gantt(rows, [("A", "table", "working", 1, 0, 150), ("A", "table", "working", 1, 0, 99)])
    red = [t for t in fig.data if t.marker.line.color == "#b00020"]
    assert len(fig.data) == len(rows) + 2 and len(red) == 1          # the wrong planned row is outlined in red
    assert len(time_account_bars(J.shares(rows, {"table": 1}, 480)).data) >= 2   # a class and the free share


def test_names_line_fails_then_passes(tmp_path):
    """E7 holds a turn to its `gone` list only while it is being built or once it is built."""
    kit = copy_kit(tmp_path)
    os.makedirs(os.path.join(kit, "probe"))
    src = os.path.join(kit, "probe", "x.py")
    open(src, "w").write('"""A zebra crossing."""\nstripes = "zebra"\nokapi = 1  # zebra in a comment does not count\n'
                         'seen = f"a zebra {okapi}"\n')       # the text of an f-string, and a name in its braces
    open(os.path.join(kit, "turns.toml"), "w").write(
        '[[turn]]\nid = "X1"\ntitle = "t"\nmechanism = "m"\nrule = "identical"\nfiles = ["probe/x.py"]\n'
        'gone = ["okapi"]\ngone_strings = ["zebra"]\n')
    quiet = run("scripts/evaluate.py", "--cases", "01_110", cwd=kit)
    assert "E7" not in quiet.stdout
    building = run("scripts/evaluate.py", "--cases", "01_110", "--building", "X1", cwd=kit)
    assert building.returncode == 1 and "FAIL    E7  X1: 5 listed words still written" in building.stdout
    assert "probe/x.py:4 zebra" in building.stdout and "probe/x.py:4 okapi" in building.stdout
    os.makedirs(os.path.join(kit, "scratch", "X1"))                               # the loop has started the turn
    assert "FAIL    E7  X1" in run("scripts/evaluate.py", "--cases", "01_110", cwd=kit).stdout
    shutil.rmtree(os.path.join(kit, "scratch"))
    open(src, "w").write('"""A crossing."""\nstripes = 2  # zebra, okapi\n')
    assert "PASS    E7  X1" in run("scripts/evaluate.py", "--cases", "01_110", "--building", "X1", cwd=kit).stdout
    run("scripts/ledger.py", "add", "--turn", "X1", "--verdict", "BUILT", cwd=kit)
    open(src, "a").write('okapi = 3\n')
    held = run("scripts/evaluate.py", "--cases", "01_110", cwd=kit)                # built: held from now on
    assert held.returncode == 1 and "FAIL    E7  X1" in held.stdout


def test_pin_holds_every_event(tmp_path):
    kit = copy_kit(tmp_path)
    assert run("scripts/evaluate.py", "--pin", "01_110", "--cases", "01_110", cwd=kit).returncode == 0
    pins = json.load(open(os.path.join(kit, "cases", "01_110.pin.json")))
    assert any(k.endswith("#record") for k in pins)
    assert "every event matches the pin" in run("scripts/evaluate.py", "--cases", "01_110", cwd=kit).stdout


def toml_of(world):
    """A world, the engine's input, written as TOML with every table inline."""
    def value(v):
        if isinstance(v, dict):
            return "{ " + ", ".join("%s = %s" % (json.dumps(k), value(x)) for k, x in v.items()) + " }"
        return "[" + ", ".join(value(x) for x in v) + "]" if isinstance(v, list) else json.dumps(v)
    return "".join("%s = %s\n" % (json.dumps(k), value(v)) for k, v in world.items())


@pytest.fixture(scope="module")
def cut_records(tmp_path_factory):
    """Three records saved by `python3 -m engine run` from case 01's world: (a) as the case is written, cut at minute
    300 with B and C still waiting; (b) with two bays and one nurse, cut at minute 1,440, locked; (c) with two bays
    and two nurses, run to its end at minute 990. They are played in a copy where staff limit, as before ruling R18,
    because (b) locks only there; (a) and (c) are the same either way."""
    tmp = tmp_path_factory.mktemp("cut")
    played = staff_limit(copy_kit(tmp))
    engine = [sys.executable, "-B", "-m"]
    assert subprocess.run(engine + ["engine.case", "cases/01_110.toml", "--save", str(tmp / "01.json")],
                          cwd=played).returncode == 0
    out = {}
    for name, until, bays, nurses in (("a", 300, None, None), ("b", 1440, 2, 1), ("c", 990, 2, 2)):
        world = json.load(open(tmp / "01.json"))["input"]
        bay = next(m for m in world["facility"]["module"] if m["kind"] == "critical_care")
        bay["places"], bay["staff"]["nurse"] = bays or bay["places"], nurses or bay["staff"]["nurse"]
        (tmp / (name + ".toml")).write_text(toml_of(world))
        out[name] = str(tmp / (name + ".json"))
        done = subprocess.run(engine + ["engine", "run", str(tmp / (name + ".toml")), "--until", str(until),
                                        "--save", out[name]], cwd=played, capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
    return out


SHOW_PAGE = r"""// Run a page's own script against a stand-in document, press End, and print the text of each element.
const fs = require("fs"), vm = require("vm"), html = fs.readFileSync(process.argv[1], "utf8"), els = {};
const el = id => els[id] || (els[id] = {html: "", className: "", value: "", hidden: false, style: {}, attrs: {},
  get innerHTML() { return this.html }, set innerHTML(v) { this.html = String(v) },
  get textContent() { return this.html.replace(/<[^>]+>/g, "") }, set textContent(v) { this.html = String(v) },
  setAttribute(k, v) { this.attrs[k] = v }});
vm.runInNewContext(html.slice(html.lastIndexOf("<script>") + 8, html.lastIndexOf("</script>")),
                   {document: {getElementById: el}});
els.end.onclick();
const out = {};
for (const id in els) out[id] = els[id].hidden ? "" : els[id].html.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
out.bars = (els.pools.html.match(/<div class="track".*?<\/div>/g) || []).map(t =>
  [...t.matchAll(/width:([\d.e+-]+)%/g)].reduce((a, m) => a + Number(m[1]), 0));
console.log(JSON.stringify(out));
"""


def test_page_measures_to_the_cutoff_and_shares_against_the_records_facility(cut_records, tmp_path):
    """The page's window is the record's own cutoff. A wait still open there is measured to it and marked open; a
    locked record says so first, with what each waiting casualty is short of; and each resource's share is of what
    the record's own facility gives, so no bar comes to more than the whole."""
    sys.path.insert(0, os.path.join(ROOT, "viewer"))
    import page
    a, b, c = (page.build(cut_records[n], kit_path=os.path.join(ROOT, "kit.toml")) for n in "abc")
    assert (a["until"], a["status"], a["waited"]) == (300, "pending", {"by": {"B": 270, "C": 240}, "total": 510})
    assert sorted((w["who"], w["end"]) for w in a["waits"] if w["open"]) == [("B", 300), ("C", 300)]
    assert (b["until"], b["status"], b["waited"]["total"]) == (1440, "locked", 2100)
    assert [(x["who"], x["short"].split(",")[0]) for x in b["locked"]] == [("C", "nurse: needs 30"),
                                                                           ("B", "nurse: needs 30")]
    assert c["capacity"]["bay"] == 2 and "%.2f" % c["shares"]["bay"]["share"] == "65.15"
    if not shutil.which("node"):
        pytest.skip("node is not installed: the page's own script was not run")
    shown = {}
    for name in "abc":
        html = str(tmp_path / (name + ".html"))
        assert run("viewer/page.py", cut_records[name], "--out", html).returncode == 0
        done = subprocess.run(["node", "-e", SHOW_PAGE, html], capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        shown[name] = json.loads(done.stdout)
    assert "cut at minute 300" in shown["a"]["cut"] and "510 minutes waited in all: B 270, C 240" in shown["a"]["facts"]
    assert shown["b"]["cut"].startswith("LOCKED at minute 1440") and "2100 minutes waited" in shown["b"]["facts"]
    assert "C has waited since minute 690 for “package”, short of nurse: needs 30, 0 free" in shown["b"]["cut"]
    assert "held 1290 of 1980, 65.15%" in shown["c"]["pools"]
    assert all(0 < bar <= 100 + 1e-9 for name in "abc" for bar in shown[name]["bars"])


def test_app_measures_to_the_cutoff_and_shares_against_the_records_facility(cut_records, tmp_path):
    """The Streamlit viewer gives the same figures as the page for the same records."""
    testing = pytest.importorskip("streamlit.testing.v1")
    kit = copy_kit(tmp_path)
    shown = {}
    for name in "abc":
        shutil.copy(cut_records[name], os.path.join(kit, "viewer", "records", "zz_%s.json" % name))
        at = testing.AppTest.from_file(os.path.join(kit, "viewer", "app.py"), default_timeout=60).run()
        at.selectbox(key="journal_pick").select("viewer/records/zz_%s.json" % name).run()
        assert not at.exception
        tables = [d.value for d in at.dataframe]
        charts = [json.loads(chart.proto.spec) for chart in at.get("plotly_chart")]
        shown[name] = dict(text=[m.value for m in at.markdown] + [e.value for e in list(at.info) + list(at.error)],
                           waits=next(t for t in tables if "short of" in t.columns).to_dict("records"),
                           time=next(t for t in tables if "held, per cent" in t.columns).to_dict("records"),
                           bars=[sum(t["x"][i] for t in f["data"] if t.get("type") == "bar" and "base" not in t)
                                 for f in charts if f["layout"]["xaxis"].get("range") == [0, 100]
                                 for i in range(len(f["data"][0]["y"]))])
    assert "**510 minutes waited in all**: B 270, C 240" in shown["a"]["text"]
    assert any("cut at minute 300" in t for t in shown["a"]["text"])
    assert [(w["casualty"], w["to"], w["minutes"], w["still open at the cutoff"]) for w in shown["a"]["waits"]] == [
        ("B", 300, 270, True), ("C", 300, 240, True)]
    assert "**2100 minutes waited in all**: B 1110, C 990" in shown["b"]["text"]
    assert any(t.startswith("**LOCKED** at minute 1440") and "- **C** has waited since minute 690 for “package”, "
               "short of nurse: needs 30, 0 free" in t for t in shown["b"]["text"])
    assert next(r for r in shown["c"]["time"] if r["pool"] == "bay")["held, per cent"] == "65.15"
    assert shown["c"]["bars"] and all(0 < bar <= 100 + 1e-9 for name in "abc" for bar in shown[name]["bars"])


def test_both_viewers_name_the_chain_of_a_lock_and_only_of_a_lock(tmp_path):
    """A locked record names who waits on whom, from the record alone, in both viewers: in l1 (two bays, one nurse)
    B and C each hold half the nurse and wait for the other half. A record that is not locked names no chain. The
    records are played in a copy where staff limit, as before ruling R18: l1 locks only there."""
    records, played = {}, staff_limit(copy_kit(tmp_path / "played"))
    for name, case in (("l1", "cases/l1_two_bays_one_nurse.toml"), ("one", "cases/01_110.toml")):
        records[name] = str(tmp_path / (name + ".json"))
        assert subprocess.run([sys.executable, "-B", "-m", "engine.case", case, "--save", records[name]],
                              cwd=played).returncode == 0
    sys.path.insert(0, os.path.join(ROOT, "viewer"))
    import page
    built = {n: page.build(records[n], kit_path=os.path.join(ROOT, "kit.toml")) for n in records}
    chain = "C waits for nurse points held by B; B waits for nurse points held by C. The chain closes."
    assert (built["l1"]["status"], built["l1"]["chain"]) == ("locked", chain)
    assert (built["one"]["status"], built["one"]["chain"]) == ("drained", None)
    if shutil.which("node"):
        for n in records:
            html = str(tmp_path / (n + ".html"))
            assert run("viewer/page.py", records[n], "--out", html).returncode == 0
            done = subprocess.run(["node", "-e", SHOW_PAGE, html], capture_output=True, text=True)
            assert done.returncode == 0, done.stderr
            shown = json.loads(done.stdout)
            assert ("Who waits on whom: " + chain in shown["cut"]) if n == "l1" else not shown["cut"]
    testing = pytest.importorskip("streamlit.testing.v1")
    kit = copy_kit(tmp_path)
    for n in records:
        shutil.copy(records[n], os.path.join(kit, "viewer", "records", "zz_%s.json" % n))
        at = testing.AppTest.from_file(os.path.join(kit, "viewer", "app.py"), default_timeout=60).run()
        at.selectbox(key="journal_pick").select("viewer/records/zz_%s.json" % n).run()
        assert not at.exception
        said = [e.value for e in at.error]
        if n == "l1":
            assert any(t.startswith("**LOCKED**") and t.endswith("**Who waits on whom:** " + chain) for t in said)
        else:
            assert not said and not any("waits on whom" in m.value for m in at.markdown)


def test_e9_holds_a_turn_to_its_short_list(tmp_path):
    """A turn may list `short`: while it is being built, and once built, each named engine function is 40 lines or fewer."""
    kit = copy_kit(tmp_path)
    pad(kit, 41, listed=41)                                 # a listed long function, so E9's first line passes
    turn = ('[[turn]]\nid = "X1"\ntitle = "t"\nmechanism = "m"\nrule = "identical"\nshort = ["%s"]\n')
    open(os.path.join(kit, "turns.toml"), "w").write(turn % "engine/allocation.py padded")
    assert "E9  X1" not in run("scripts/evaluate.py", "--cases", "01_110", cwd=kit).stdout
    building = run("scripts/evaluate.py", "--cases", "01_110", "--building", "X1", cwd=kit)
    assert "PASS    E9  1 functions over 40 lines: padded 41" in building.stdout
    assert building.returncode == 1 and "FAIL    E9  X1: engine/allocation.py padded is 41 lines" in building.stdout
    assert "must be 40 or fewer" in building.stdout
    open(os.path.join(kit, "turns.toml"), "w").write(turn % "engine/allocation.py no_such_function")
    assert "PASS    E9  X1" in run("scripts/evaluate.py", "--cases", "01_110", "--building", "X1", cwd=kit).stdout


def test_a_turn_that_moves_pins_is_held_for_the_owners_repin(tmp_path):
    """moves_pins: a pin that differs reads MOVED while the turn is built or being built, the next turn waits, and
    once the owner records REPINNED a pin that still differs fails again."""
    kit = copy_kit(tmp_path)
    open(os.path.join(kit, "turns.toml"), "w").write(
        '[[turn]]\nid = "X1"\ntitle = "t"\nmechanism = "m"\nrule = "identical"\nmoves_pins = true\n'
        '[[turn]]\nid = "X2"\ntitle = "t"\nmechanism = "m"\nrule = "identical"\n')
    p = os.path.join(kit, "cases", "r_alone.toml")
    text = open(p).read()
    changed = re.sub(r"surgery_min = (\d+)", lambda m: "surgery_min = %d" % (int(m.group(1)) + 7), text, count=1)
    assert changed != text
    open(p, "w").write(changed)
    plain = run("scripts/evaluate.py", "--cases", "r_alone", cwd=kit)
    assert plain.returncode == 1 and "FAIL    E2" in plain.stdout
    building = run("scripts/evaluate.py", "--cases", "r_alone", "--building", "X1", cwd=kit)
    assert building.returncode == 0 and "MOVED   E2" in building.stdout and "pins moved" in building.stdout
    run("scripts/ledger.py", "add", "--turn", "X1", "--verdict", "BUILT", cwd=kit)
    nxt = json.loads(run("scripts/next.py", "--json", cwd=kit).stdout)
    assert nxt["id"] == "X2" and nxt["ready"] is False and any("REPINNED" in w for w in nxt["waiting_on"])
    assert run("scripts/ledger.py", "add", "--turn", "X1", "--verdict", "REPINNED", cwd=kit).returncode != 0   # not a human
    assert run("scripts/ledger.py", "add", "--turn", "X1", "--verdict", "REPINNED", "--by", "human", cwd=kit).returncode == 0
    assert json.loads(run("scripts/next.py", "--json", cwd=kit).stdout)["ready"] is True
    assert "FAIL    E2" in run("scripts/evaluate.py", "--cases", "r_alone", cwd=kit).stdout
