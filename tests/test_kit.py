"""The kit's own tests: each line of the evaluator, and each thing next.py and the ledger decide, is seen to go both ways.
Standard library and pytest. Most tests play a small copy of the kit, changed in one place. Some of the places are passages of
the engine, quoted here: when a turn rewrites one, its test fails until the owner quotes it anew."""
import json
import os
import pty
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import journal as J  # noqa: E402
import selfcheck  # noqa: E402
from engine import readback  # noqa: E402

TURN = '\n[[turn]]\nid = "%s"\ntitle = "t"\nmechanism = "m"\nrule = "%s"\n'
EVALUATED = "9 pass, 0 fail, 0 waiting; 1 rows and 0 facts besides signed in 1 blocks, 0 cases pinned"


@pytest.fixture
def kit(tmp_path):
    """A copy of what the scripts read, with one turn, which the ledger shows as built."""
    for part in ("engine", "data", "cases", "scripts"):
        shutil.copytree(ROOT / part, tmp_path / part, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(ROOT / "kit.toml", tmp_path)
    (tmp_path / "turns.toml").write_text(TURN % ("X0", "identical"))
    (tmp_path / "ledger.jsonl").write_text('{"turn": "X0", "verdict": "BUILT"}\n')
    return tmp_path


def run(kit, script, *args, terminal=False):
    """One of the kit's scripts, from its root; at a terminal if asked."""
    given = pty.openpty() if terminal else ()
    done = subprocess.run([sys.executable, "-B", "-I", f"scripts/{script}.py", *args], cwd=kit, capture_output=True, text=True,
                          stdin=given[1] if terminal else subprocess.DEVNULL)
    for end in given:
        os.close(end)
    return done


def edit(kit, path, old, new):
    """One passage of a file of the copy, which is written there once, changed."""
    text = (kit / path).read_text()
    assert text.count(old) == 1, (path, old)
    (kit / path).write_text(text.replace(old, new))


def lines(done, check, tag=""):
    """The lines the evaluator printed for one check that say this, each with the lines printed under it."""
    return [line for line in re.split(r"\n(?! )", done.stdout) if f" {check}  " in line and tag in line]


def held(kit, check, tag="", cases="01_110", *args):
    """The one line of a check that says this: whether it passed, and the line. A failure anywhere makes the exit status 1."""
    done = run(kit, "evaluate", "--cases", cases, *args)
    found = lines(done, check, tag)
    assert len(found) == 1 and done.returncode == bool(re.search("^FAIL", done.stdout, re.M)), done.stdout + done.stderr
    return found[0].startswith("PASS"), found[0]


# ---- the record, read


def test_a_record_s_rows_merge_and_what_is_never_released_is_told():
    twice = [dict(t=0, who="A", changes=[["bed", "working", 1]]), dict(t=5, who="A", changes=[["bed", "working", 1]])]
    assert J.intervals([*twice, dict(t=9, who="A", changes=[["bed", "free", 0]])]) == (
        [("A", "bed", "working", 1, 0, 9)], [])
    assert J.intervals([*twice, dict(t=7, who="A", changes=[])]) == ([("A", "bed", "working", 1, 0, 7)], [("A", "bed")])


# ---- the evaluator, line by line


def test_a_sound_case_passes_every_line_and_the_last_counts_what_is_signed_and_pinned(kit):
    edit(kit, "cases/01_110.toml", "ward = 8640 }", 'ward = 8640, repeat_after_care = "" }')           # C's, which the record leaves empty
    done = run(kit, "evaluate", "--cases", "01_110")
    assert done.returncode == 0 and not re.search("^(FAIL|WAITING)", done.stdout, re.M), done.stdout
    assert done.stdout.endswith(", 0 fail, 0 waiting; 36 rows and 31 facts besides signed in 3 blocks, 1 cases pinned\n")


@pytest.mark.parametrize("old, new, says", [
    ('  ["platform critical care place",  1,  450,  630, "working"],\n', "", "not planned"),
    ('  ["platform critical care place",  1,  450,  630, "working"],\n',
     '  ["platform critical care place",  1,  450,  631, "working"],\n', "missing"),
    ('[150, "in the bay; ventilated"]', '[151, "in the bay; ventilated"]', "no step of A at minute 151"),
    ("ward = 8640, repeat_after_care = 1200", "ward = 8641, repeat_after_care = 1200", "leaves_with differs"),
    ("ward = 8640, repeat_after_care = 1200", 'ward = 8640, repeat_after_care = ""', "leaves_with differs"),
])
def test_e1_fails_a_row_a_state_and_a_leaving_record_that_are_not_the_record_s(kit, old, new, says):
    assert held(kit, "E1", "[A]")[0]
    edit(kit, "cases/01_110.toml", old, new)
    ok, said = held(kit, "E1", "[A]")
    assert not ok and says in said


def test_what_the_owner_has_not_written_waits_and_is_counted_neither_way(kit):
    text = (kit / "cases/01_110.toml").read_text()
    block = re.search(r'\[\[expected\]\][^\n]*\ncasualty = "C"\n.*?(?=\n\[\[expected\]\]|\Z)', text, re.S)
    for left, pinned in (('[[expected]]\ncasualty = "C"\nrows = []\n', 1), ("", 0)):      # its rows taken out; its whole block
        if not pinned:
            (kit / "cases/01_110.pin.json").unlink()
        (kit / "cases/01_110.toml").write_text(text.replace(block[0], left))
        done = run(kit, "evaluate", "--cases", "01_110")
        assert done.returncode == 0 and [x[:7] for x in lines(done, "E1", "[C]")] == ["WAITING"]
        assert done.stdout.endswith(f", 1 waiting; 25 rows and 20 facts besides signed in 2 blocks, {pinned} cases pinned\n")


def test_a_case_signed_ahead_of_its_turn_is_not_played_until_that_turn_is_in_hand_unless_it_is_pinned(kit):
    with open(kit / "turns.toml", "a") as f:
        f.write(TURN % ("X1", "cases") + 'cases = ["03_priority", "01_110"]\n')
    with open(kit / "cases/01_110.toml", "a") as f:                     # rows for a setting the engine does not play yet
        f.write('\n[[expected]]\nplatform_setting = "late"\nrows = [["itu bay", 1, 0, 5, "working"]]\n')
    ahead = run(kit, "evaluate", "--cases", "03_priority,01_110")
    assert ahead.returncode == 0 and [x[:7] for x in lines(ahead, "E1")] == ["WAITING"] * 2 and "turn X1" in ahead.stdout
    assert [x[:4] for check in ("E2", "E3", "E8") for x in lines(ahead, check, "01_110")] == ["PASS"] * 4
    assert held(kit, "E1", "[A]", "03_priority", "--building", "X1")[0]
    os.makedirs(kit / "scratch/X1")                                     # as the loop does when it starts a turn
    assert held(kit, "E1", "[A]", "03_priority")[0]


def test_a_case_that_cannot_be_played_or_read_fails_and_stops_no_other(kit):
    edit(kit, "cases/01_110.toml", '["platform critical care place",  1,  450,  630, "working"]', '["platform critical care place", 1]')
    text = (kit / "cases/02_held.toml").read_text()                     # its facility is the name of a file
    (kit / "cases/02_held.toml").write_text(text.replace("rows = []", 'rows = [["itu bay", 1, 0, 5, "working"]]', 1))
    done = run(kit, "evaluate", "--cases", "01_110,02_held,03_priority")
    assert "FAIL    E1  01_110 cannot be checked: ValueError" in done.stdout and lines(done, "E1", "03_priority[A]")[0][:4] == "PASS"
    assert "02_held[on_time]: the engine will not play it: python3 -m engine.case: error: Unsupported" in done.stdout
    assert done.returncode == 1


def test_a_command_that_uses_too_much_time_fails_whether_or_not_the_system_stops_it(kit):
    edit(kit, "scripts/evaluate.py", "PLAY, CHECKS, WALL = 2, 30, 120", "PLAY, CHECKS, WALL = 1, 1, 120")
    edit(kit, "scripts/selfcheck.py", 'print("every check made")\n',
         'while sum(os.times()[:2]) < 1.5:\n        sum(range(10**6))\n    print("every check made")\n')
    slow = "it used more than 1 seconds of processor time"
    for limit in ("(most, most + 1)", "(60, 61)"):                      # the second as if the system let it by
        edit(kit, "scripts/evaluate.py", "(most, most + 1)", limit)
        ok, said = held(kit, "E8", "r_alone", "r_alone")
        assert not ok and slow in said
    edit(kit, "engine/engine.py", "        while self.due and self.due[0][0] <= until:\n", "        while True:\n            continue\n")
    edit(kit, "scripts/evaluate.py", "(60, 61)", "(most, most + 1)")
    assert slow in held(kit, "E1", "03_priority", "03_priority")[1]


def test_e2_fails_when_a_row_or_only_an_event_moves_and_the_owner_alone_pins(kit):
    assert held(kit, "E2", "rows")[0] and held(kit, "E2", "events")[0]
    at = [kit / f"cases/{name}.pin.json" for name in ("01_110", "r_alone")]
    pins = [json.loads(p.read_text()) for p in at]
    for p, was in zip(at, pins):
        p.write_text(json.dumps(was | {k: "0" * 16 for k in was if k.endswith("#record")}))
    assert held(kit, "E2", "rows")[0] and not held(kit, "E2", "events")[0]
    refused = run(kit, "evaluate", "--cases", "01_110", "--pin", "01_110,r_alone")
    assert refused.returncode != 0 and "at a terminal" in refused.stderr
    assert run(kit, "evaluate", "--pin", "01_110,r_alone", terminal=True).returncode == 0
    assert [json.loads(p.read_text()) for p in at] == pins
    text = (kit / "cases/01_110.toml").read_text()
    (kit / "cases/01_110.toml").write_text(text.replace("packaging_min = 45", "packaging_min = 46", 1))
    assert not held(kit, "E2", "rows")[0]
    at[1].rename(kit / "cases/03_priority.pin.json")                    # a pin that no block of its case is held by
    assert "for no block of the case: r_alone[all]" in held(kit, "E2", "", "03_priority")[1]


def test_e3_holds_a_case_to_the_status_it_states_and_any_other_to_releasing_everything(kit):
    """A run locks only where staff limit, as they did before ruling R18."""
    path = kit / "data/pools.toml"
    path.write_text(path.read_text().replace("\nlimits = false\n", "\n"))
    case = "l1_two_bays_one_nurse"
    ok, said = held(kit, "E3", case, case)
    assert not ok and "it ends locked, not drained" in said
    edit(kit, f"cases/{case}.toml", 'expect_status = "drained"\n', 'expect_status = "locked"\n')
    assert held(kit, "E3", case, case)[0]
    edit(kit, f"cases/{case}.toml", 'expect_status = "locked"\n', 'expect_status = "ended"\n')
    assert "must be" in held(kit, "E3", case, case)[1]
    edit(kit, f"cases/{case}.toml", 'expect_status = "ended"\n', "")
    ok, said = held(kit, "E3", case, case)
    assert not ok and "never released" in said


def test_e4_fails_a_case_with_no_pin_that_does_not_play_the_same_twice(kit):
    assert held(kit, "E4", "", "03_priority")[0] and not lines(run(kit, "evaluate", "--cases", "01_110"), "E4")
    edit(kit, "engine/case.py", "events=part.events, state=part.state)",
         'events=[*part.events[:-1], part.events[-1] | {"by": __import__("os").getpid()}], state=part.state)')
    edit(kit, "engine/case.py", "    inspect(record, digest(record))\n", "")
    assert not held(kit, "E4", "", "03_priority")[0]


def test_e5_fails_an_engine_over_its_ceiling(kit):
    assert held(kit, "E5")[0]
    edit(kit, "kit.toml", "line_ceiling = 1300", "line_ceiling = 900")
    assert not held(kit, "E5")[0]


@pytest.mark.parametrize("path, code, says", [
    ("data/pools.toml", '\n[note]\nrule = "lambda p: p.dep == 3"\n', "reads as code"),
    ("engine/case.py", "\n\ndef fetch(s: str) -> object:\n    return eval(s)\n", "uses eval"),
    ("engine/readback.py", "\nfrom .flow import Route  # noqa\n", "imports flow"),
    ("engine/readback.py", "\nfrom .queue import Bank  # noqa\n", "imports queue"),       # as a module of Python's own is named
    ("engine/contract.py", "\nfrom .allocation import Bank  # noqa\n", "imports allocation"),      # the reader may import it from there
])
def test_e6_fails_code_in_data_an_engine_that_can_run_it_and_a_reader_that_imports_the_scheduler(kit, path, code, says):
    edit(kit, "cases/01_110.toml", 'name = "01_110"\n', 'name = "01_110"\nnote = "A -> C(2)"\n')         # the owner's own words
    for was, now in (('"in the bay; ventilated"', '"table -> bay{1}"'), ('"D3 limb gunshot wound"', '"burns >40%, limb(s)"')):
        edit(kit, "cases/01_110.toml", was, now)
    edit(kit, "engine/readback.py", "from .contract import", "from . import contract  # noqa\nfrom .contract import")
    (kit / "data/priorities.json").write_text('["T1", "T2", "T3"]\n')
    assert held(kit, "E6")[0]
    with open(kit / path, "a") as f:
        f.write(code)
    ok, said = held(kit, "E6")
    assert not ok and says in said


def test_e7_holds_a_turn_to_the_words_it_lists_from_when_it_is_in_hand(kit):
    (kit / "turns.toml").write_text(TURN % ("X1", "identical")
                                    + 'files = ["engine/x.py"]\ngone = ["okapi"]\ngone_strings = ["zebra"]\n')
    source = kit / "engine/x.py"
    source.write_text('"""A zebra crossing."""\nokapi = 1  # an okapi in a comment does not count\nseen = f"a zebra {okapi}"\n')
    assert not lines(run(kit, "evaluate", "--cases", "01_110"), "E7")
    ok, said = held(kit, "E7", "", "01_110", "--building", "X1")
    assert not ok and "not there: 4" in said and "engine/x.py:3 zebra" in said
    assert run(kit, "ledger", "add", "--turn", "X1", "--verdict", "BUILT", "--evaluate", EVALUATED).returncode == 0
    assert not held(kit, "E7")[0]                                       # built: held from now on
    source.write_text("stripes = 2  # zebra, okapi\n")
    assert held(kit, "E7")[0]
    source.unlink()
    ok, said = held(kit, "E7")
    assert not ok and "engine/x.py is not there" in said
    (kit / "notes.md").write_text("An okapi's stripes, and no Python.\n")
    edit(kit, "turns.toml", 'files = ["engine/x.py"]\n', 'files = ["notes.md"]\n')
    assert "notes.md cannot be read as Python" in held(kit, "E7")[1]
    edit(kit, "turns.toml", 'files = ["notes.md"]\n', "")
    assert "it lists no file" in held(kit, "E7")[1]


READER, CONTRACT, ENGINE = "engine/readback.py", "engine/contract.py", "engine/engine.py"


@pytest.mark.parametrize("path, old, new, says", [
    # a report miscounts who has come in; a saved state does not name its own minute; the reader takes the first row of the
    # route as its start
    (READER, "entered=len(r.people), exited", "entered=len(r.people) + 1, exited", "opened"),
    (ENGINE, "time=until,", "time=self.now,", "saved"),
    (READER, 'first = [s for s in steps if "start" in s]', "first = steps[:1]", "rows reversed"),
    # a ventilated casualty is taken by a facility that cannot ventilate; a refusal the owner lists is worded otherwise; the
    # engine refuses nothing
    (CONTRACT, "require(not vent or (cc and ventilates), ", "require(not vent or cc, ", "scarce"),
    (CONTRACT, '"Duplicate module kind"', '"Twice"', "refusals"),
    (CONTRACT, "    if not ok:\n", "    if False:\n", "refusals"),
    # a record is resumed without what it held, or never kept, and a restored one is not kept; a pin is printed with no file; a
    # state is played on by other rules than it was saved by; and the reader takes each arrival from the route's figure
    ("engine/__main__.py", "events=prefix + segment.events", "events=segment.events", "commands"),
    ("engine/__main__.py", "write(a.save, value)", "write(a.save, state)", "commands"),
    ("engine/__main__.py", "        keep(a, continuation, segment.state)\n", "", "commands"),
    ("engine/__main__.py", 'print(f"{path}  {digest(value)}", file=sys.stderr)', "print(digest(value), file=sys.stderr)", "commands"),
    (ENGINE, ' and state["world"] == world.key, "Different plan', ', "Different plan', "restore"),
    # that a state saved by other rules is refused at all is a crash, which ends as a refusal does
    (ENGINE, ' and state["world"] == world.key, "Different plan', ' and (state["world"] == world.key or {}["x"]), "Different plan',
     "restore"),
    (READER, "due = [(j.entry, route.first, pid)", "due = [(figure(plan, j, *next(s for s in plan.route['step'] if 'start' in s)"
                                                   "['start']), route.first, pid)", "arrivals"),
    # the self-checks stop before their end
    ("scripts/selfcheck.py", '            print("PASS    %s" % name)\n', "            os._exit(0)\n", "not every check was made"),
])
def test_e8_fails_a_rule_taken_out_of_the_engine_that_no_case_misses(kit, path, old, new, says):
    edit(kit, path, old, new)
    done = run(kit, "evaluate", "--cases", "01_110")
    assert done.returncode == 1 and any(x[:4] == "FAIL" and says in x for x in lines(done, "E8")), done.stdout


def silent(ask, words):
    """ask, but that it never refuses anything in words that end so."""
    def asked(*given):
        try:
            return ask(*given)
        except ValueError as e:
            if not str(e).endswith(words):
                raise
    return asked


def test_e8_fails_when_the_reader_no_longer_asks_a_rule_that_a_record_can_break(monkeypatch):
    broken = dict(selfcheck.by_itself())["broken records"]
    asks = {name: getattr(readback, name) for name in ("require", "schema", "number", "label", "read_when")}
    broken()
    for words in {"Wrong record digest", *dict(selfcheck.WHOLE), *dict(selfcheck.ROUTE), *dict(selfcheck.SPOILT)}:
        for name, ask in asks.items():
            monkeypatch.setattr(readback, name, silent(ask, words))
        with pytest.raises(Exception):
            broken()


def test_e8_checks_each_case_the_tables_by_the_first_of_each_route_and_the_engine_by_itself_once(kit):
    own = tomllib.loads((kit / "cases/03_priority.toml").read_text())     # a case that writes its route out goes by no table
    own["facility"]["route"] = tomllib.loads((kit / "data/route.toml").read_text())
    (kit / "cases/own.toml").write_text(selfcheck.written(own))
    route = (kit / "data/route.toml").read_text()       # one step more, that some come to as they leave; and leaving is asked for
    (kit / "data/route.toml").write_text(route + '\n[[step]]\nname = "gone"\n\n[[step]]\nname = "ready"\nask = "exit"\n'
                                         '\n[[bill]]\nrequest = "exit"\nunits = { team = 1 }\n')
    edit(kit, "data/route.toml", '["casualty", "handover"], then = "exit"', '["casualty", "handover"], then = "ready"')
    edit(kit, "cases/01_110.toml", "round_trip_min = 180", "round_trip_min = 181")     # no two things then fall due in one minute
    edit(kit, "data/route.toml", '  { after = ["facility", "bay_reset"], then = "bay_ready" },\n',
         '  { after = ["casualty", "pack"], then = "gone", when = { vent = false } },\n'
         '  { after = ["facility", "bay_reset"], then = "bay_ready" },\n')
    done = run(kit, "evaluate", "--cases", "12_ward_one_bed,13_ward_surge,own,r_delay,01_110")     # r_delay's platform opens late
    holds, tables = "every self-check holds", ", those on the tables too"
    assert [x.split("E8  ")[1].strip() for x in lines(done, "E8")] == [
        f"12_ward_one_bed: {holds}{tables}", f"13_ward_surge: {holds}", f"own: {holds}", f"r_delay: {holds}{tables}",
        f"01_110: {holds}", f"the engine by itself: {holds}"], done.stdout


def test_a_long_run_is_opened_and_cut_at_a_hundred_minutes_from_its_first_to_its_last():
    every = [{"t": 3 * n} for n in range(1000)]
    assert selfcheck.minutes([*every[:100], *every[:100]]) == [e["t"] for e in every[:100]]
    some = selfcheck.minutes(every)
    assert len(set(some)) == 100 and some == sorted(some) and (some[0], some[-1]) == (0, 2997)


def test_e9_fails_a_function_over_forty_lines(kit):
    path = kit / "engine/allocation.py"
    text = path.read_text() + "\n\ndef padded() -> None:\n"
    path.write_text(text + "    x = 1\n" * 39)
    assert held(kit, "E9")[0]
    path.write_text(text + "    x = 1\n" * 40)
    ok, said = held(kit, "E9")
    assert not ok and "padded is 41 lines" in said


@pytest.mark.parametrize("args, says", [(("--cases", "01_110,01_11"), "no such case: 01_11"), (("--building", "X9"), "no turn X9")])
def test_a_case_or_a_turn_that_is_not_there_is_not_passed_over(kit, args, says):
    done = run(kit, "evaluate", *args)
    assert done.returncode == 1 and says in done.stderr


# ---- which turn is next


@pytest.mark.parametrize("turn, waits", [
    ('cases = ["01_110"]\n', ""),
    ("", "names none"),
    ('cases = ["zz"]\n', "cases/zz.toml does not exist"),
    ('cases = ["slip"]\n', "cases/slip.toml cannot be read"),
    ('cases = ["01_110", "02_held"]\n', "02_held: [held]: the owner has not written the expected rows"),
    ('cases = ["01_110"]\nblocks = ["C", "D"]\n', "01_110: no block [D]"),
    ('cases = ["01_110", "02_held"]\nblocks = ["C", "held"]\n', "02_held: [held]: the owner has not written the expected rows"),
    ('cases = ["01_110"]\nblocks = ["C"]\n', ""),
    ('cases = ["r_alone"]\n', "r_alone: [all]: the owner has not written the expected rows"),
    ('cases = ["01_110"]\nowner = true\n', "the owner's own"),
])
def test_a_turn_is_ready_only_when_the_owner_has_written_what_holds_it(kit, turn, waits):
    (kit / "cases/slip.toml").write_text("rows = [[\n")
    with open(kit / "turns.toml", "a") as f:
        f.write(TURN % ("X1", "cases") + turn)
    said = json.loads(run(kit, "next", "--json").stdout)
    assert said["id"] == "X1" and said["ready"] == (not waits) and waits in "; ".join(said["waiting_on"])


def test_past_the_last_turn_there_is_none_an_identical_one_waits_for_no_rows_and_one_of_no_known_rule_is_not_ready(kit):
    assert json.loads(run(kit, "next", "--json").stdout) == {"done": True}
    with open(kit / "turns.toml", "a") as f:
        f.write(TURN % ("X1", "identical") + 'cases = ["r_alone"]\n')
    assert json.loads(run(kit, "next", "--json").stdout)["ready"]
    edit(kit, "turns.toml", 'rule = "identical"\ncases', 'rule = "case"\ncases')
    assert "its rule must be" in json.loads(run(kit, "next", "--json").stdout)["waiting_on"][0]


# ---- the ledger


def test_two_blocked_in_a_row_stop_the_loop_until_a_person_clears_it(kit):
    with open(kit / "turns.toml", "a") as f:
        f.write(TURN % ("X1", "identical"))
    blocked, halt = ("add", "--turn", "X1", "--verdict", "BLOCKED"), kit / "learn/HALT"
    run(kit, "ledger", *blocked)
    assert not halt.exists() and json.loads(run(kit, "next", "--json").stdout)["ready"]
    run(kit, "ledger", *blocked)
    assert halt.exists() and not json.loads(run(kit, "next", "--json").stdout)["ready"]
    assert run(kit, "ledger", "clear-halt", "x").returncode != 0 and halt.exists()
    assert run(kit, "ledger", "clear-halt", "x", terminal=True).returncode == 0 and not halt.exists()
    run(kit, "ledger", *blocked)                                        # the count begins again
    assert not halt.exists()


def test_a_turn_whose_pins_moved_is_no_failed_attempt_and_comes_before_any_other(kit):
    with open(kit / "turns.toml", "a") as f:
        f.write(TURN % ("X1", "identical") + TURN % ("X2", "identical"))
    row = ("add", "--turn", "X2", "--verdict")
    for findings in ("E1 03_priority[A]", "pins moved: r_alone", "E1 03_priority[A]"):
        run(kit, "ledger", *row, "BLOCKED", "--findings", findings)
    assert not (kit / "learn/HALT").exists() and json.loads(run(kit, "next", "--json").stdout)["id"] == "X2"
    run(kit, "ledger", *row, "BUILT", "--evaluate", EVALUATED)
    assert json.loads(run(kit, "next", "--json").stdout)["id"] == "X1"


def test_a_turn_is_built_on_a_clean_evaluator_and_accepted_by_a_person_only(kit):
    built = ("add", "--turn", "X1", "--verdict", "BUILT", "--evaluate")
    before = (kit / "ledger.jsonl").read_text()
    for said in ("", "all well", EVALUATED.replace("0 fail", "1 fail")):
        assert run(kit, "ledger", *built, said).returncode != 0
    accepted = ("add", "--turn", "X1", "--verdict", "ACCEPTED")
    assert run(kit, "ledger", *accepted).returncode != 0 and (kit / "ledger.jsonl").read_text() == before
    assert run(kit, "ledger", *built, EVALUATED).returncode == 0
    assert run(kit, "ledger", *accepted, terminal=True).returncode == 0
    assert run(kit, "ledger", "add", "--turn", "X2", "--verdict", "ACCEPTED", terminal=True).returncode == 0      # never BUILT
    assert "turns built: 3 | blocked rows: 0" in run(kit, "ledger", "summary").stdout


def test_no_agent_file_names_another_agent():
    builder, skeptic = ((ROOT / ".claude" / "agents" / f"{name}.md").read_text() for name in ("builder", "skeptic"))
    assert "skeptic" not in builder.split("---", 2)[2].lower() and "builder" not in skeptic.split("---", 2)[2].lower()
