"""The kit's own tests. They prove the evaluator and its parts can pass AND can fail. Standard library + pytest."""
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib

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
    assert len(ap) == 13 and len(matched) == 13 and not missing and not still_open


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
    for t in ("T00", "T01", "T02", "T03", "T04", "T05"):
        assert run("scripts/ledger.py", "add", "--turn", t, "--verdict", "ACCEPTED", "--by", "human", cwd=kit).returncode == 0
    nxt = json.loads(run("scripts/next.py", "--json", cwd=kit).stdout)
    assert nxt["id"] == "T06" and nxt["ready"] is False
    assert any("has not written the expected rows" in w for w in nxt["waiting_on"])


def test_two_blocked_in_a_row_write_halt(tmp_path):
    kit = copy_kit(tmp_path)
    for t in ("T01", "T02"):
        run("scripts/ledger.py", "add", "--turn", t, "--verdict", "BLOCKED", cwd=kit)
    assert os.path.exists(os.path.join(kit, "learn", "HALT"))
    assert run("scripts/ledger.py", "clear-halt", "x", cwd=kit).returncode != 0   # not a terminal: refused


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
    assert len(time_account_bars(J.time_account(rows), {"table": 1}, 480).data) >= 2
