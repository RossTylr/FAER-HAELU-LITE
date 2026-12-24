"""The engine's edge: what goes in and comes out, and which module of the app may touch what."""

import ast
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

from engine import case as runner
import pytest

import planner
from planner import run
from planner.tests.support import played

HOME = Path(planner.__file__).parent
MODULES = {p.relative_to(HOME).as_posix(): p for p in HOME.rglob("*.py") if "tests" not in p.parts}


def imports(path: Path) -> set[str]:
    """The first name of everything a module imports, wherever in it the import stands."""
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {name.name.partition(".")[0] for name in node.names}
        elif isinstance(node, ast.ImportFrom):
            found.add("planner" if node.level else node.module.partition(".")[0])
    return found


def test_one_module_imports_the_engine_and_the_pages_alone_import_streamlit():
    by = {name: imports(path) for name, path in MODULES.items()}
    assert {name for name, found in by.items() if "engine" in found} == {"run.py"}
    assert {name for name, found in by.items() if "plotly" in found} == {"charts.py"}
    assert {name for name, found in by.items() if found & {"streamlit", "pandas"}} == {
        name for name in by if name == "app.py" or name.startswith("pages/")}


def test_nothing_is_imported_from_the_rest_of_the_repository():
    for name, path in MODULES.items():
        assert not imports(path) & {"scripts", "viewer", "design", "reference", "seed", "tests", "importlib", "journal",
                                    "ledger", "gates", "evaluate", "runpy"}, name
        assert path.stem not in ("ledger", "journal")


def test_the_app_writes_no_file_and_runs_no_text_as_code():
    never = {"open", "write_text", "write_bytes", "mkdir", "touch", "unlink", "rename", "remove", "rmtree", "dump",
             "exec", "eval", "compile", "__import__", "system", "Popen"}
    for name, path in MODULES.items():
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call):
                called = getattr(node.func, "id", getattr(node.func, "attr", ""))
                assert called not in never or ast.unparse(node.func) == "re.compile", f"{name}:{node.lineno} {called}"
        assert "unsafe_allow_html" not in path.read_text(encoding="utf-8"), name


def test_no_function_is_longer_than_forty_lines():
    for name, path in MODULES.items():
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.FunctionDef):
                assert node.end_lineno - node.lineno < 40, f"{name}: {node.name}"


def test_every_case_file_is_listed_and_every_one_that_is_not_played_says_why_in_the_engine_s_words():
    assert run.cases() == sorted(p.name[:-5] for p in (HOME.parent / "cases").glob("*.toml"))
    refused = 0
    for name in run.cases():
        try:
            theirs = runner.play(runner.world(run.CASES / f"{name}.toml"))
        except (ValueError, KeyError, TypeError) as exc:
            refused += 1
            with pytest.raises(run.Refused) as said:
                run.key(run.load(name))
            assert str(said.value) == str(exc)
        else:
            assert played(name)[1] == theirs
    assert refused


def test_what_the_facility_has_is_what_its_file_says():
    raw = run.load("s0_110_two_bays")
    assert run.capacities(raw) == {"table": 1, "team": 1, "bay": 2, "vent": 1, "nurse": 120, "doctor": 60, "vehicle": 2}
    assert [*run.capacities(raw)] == [row["name"] for row in run.pools()]


def test_a_run_is_kept_under_a_key_that_moves_with_the_plan_and_under_the_engine_s_own_source():
    raw = run.load("01_110")
    other = deepcopy(raw)
    other["casualty"][0]["arrives_min"] += 1
    assert run.key(raw) == run.key(deepcopy(raw)) != run.key(other)
    source = b"".join(p.read_bytes() for p in sorted((HOME.parent / "engine").glob("*.py")))
    assert run.ENGINE == sha256(source).hexdigest()


def test_playing_an_input_leaves_it_as_it_was():
    raw = run.load("01_110")
    before = deepcopy(raw)
    record = run.play(raw)
    record["input"]["facility"]["name"] = "changed"
    assert raw == before
