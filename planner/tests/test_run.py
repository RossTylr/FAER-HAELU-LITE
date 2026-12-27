"""The engine's edge: what goes in and comes out, and which module of the app may touch what."""

import ast
from copy import deepcopy
from datetime import date
from hashlib import sha256
from pathlib import Path

from engine import case as runner
import pytest

import planner
from planner import run, store
from planner.catalogue import BIGGEST
from planner.tests.support import DESIGNS, ONE_BED, SENT_ON, SURGE, holding, played, staff_limit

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


def test_one_module_imports_the_engine_and_the_pages_and_the_store_alone_import_streamlit():
    by = {name: imports(path) for name, path in MODULES.items()}
    pages = {name for name in by if name.startswith("pages/")}
    assert {name for name, found in by.items() if "engine" in found} == {"run.py"}
    assert {name for name, found in by.items() if "plotly" in found} == {"charts.py"}
    assert {name for name, found in by.items() if "streamlit" in found} == {"app.py", "store.py", "ui/blocks.py"} | pages
    assert {name for name, found in by.items() if "pandas" in found} <= {"ui/blocks.py"} | pages


def test_nothing_is_imported_from_the_rest_of_the_repository():
    for name, path in MODULES.items():
        assert not imports(path) & {"scripts", "viewer", "design", "reference", "seed", "tests", "importlib", "journal",
                                    "ledger", "gates", "evaluate", "runpy"}, name
        assert path.stem not in ("ledger", "journal")


def test_one_module_writes_a_file_and_touches_what_is_in_hand_and_none_runs_text_as_code():
    writes = {"open", "write_text", "write_bytes", "mkdir", "touch", "unlink", "rename", "remove", "rmdir", "rmtree",
              "dump", "symlink_to", "hardlink_to", "copy", "copy_into", "move", "move_into"}
    runs = {"exec", "eval", "compile", "__import__", "system", "Popen"}
    for name, path in MODULES.items():
        source = path.read_text(encoding="utf-8")
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Call):
                called, whole = getattr(node.func, "id", getattr(node.func, "attr", "")), ast.unparse(node.func)
                assert called not in runs or whole == "re.compile", f"{name}:{node.lineno} {whole}"
                if name != "store.py":
                    assert called not in writes or whole == "store.copy", f"{name}:{node.lineno} {whole}"
        assert "unsafe_allow_html" not in source, name
        if name != "store.py":
            assert not imports(path) & {"os", "shutil", "tempfile", "io", "subprocess", "socket", "urllib"}, name
            assert "HAND" not in source and f'"{store.HAND}"' not in source, name


def test_a_laydown_is_kept_in_the_folder_designs_of_the_repository():
    assert DESIGNS == HOME.parent / "designs" and not (HOME.parent / "cases").is_relative_to(DESIGNS)


def test_the_greatest_figure_a_box_or_a_cell_takes_is_the_last_minute_the_engine_plays_to():
    assert BIGGEST == runner.FAR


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


def test_what_the_facility_has_is_what_its_file_says_and_nothing_of_a_kind_of_place_that_it_lacks():
    raw = run.load("s0_110_two_bays")
    assert run.capacities(raw) == {"table": 1, "team": 1, "bay": 2, "vent": 1, "nurse": 120, "doctor": 60, "vehicle": 2}
    listed = [row["name"] for row in run.pools()]
    assert [*run.capacities(raw)] == [name for name in listed if name != "ward"] and run.beds(raw) == {}
    for case, places in ((ONE_BED, 1), (SURGE, 2)):  # one bed in each, and a surge place in the second
        raw = run.load(case)
        assert [*run.capacities(raw)] == listed and run.capacities(raw)["ward"] == places and run.beds(raw) == {"ward": 1}


def test_a_theatre_alone_has_what_a_theatre_gives_and_the_platform():
    raw = run.load(SURGE) | {"facility": holding("theatre") | {"route": SENT_ON}}
    assert run.capacities(raw) == {"table": 1, "team": 1, "vehicle": 2} and run.beds(raw) == {}


def test_the_routes_are_the_standard_one_and_each_file_that_the_engine_keeps_beside_it():
    """A facility that names one of them is played by it, and one that names none by the standard one."""
    kept = HOME.parent / "data" / "routes"
    assert [*run.routes()] == ["", *sorted(p.stem for p in kept.glob("*.toml"))] and "ward" in run.routes()
    raw = run.load(SURGE)
    for name, route in run.routes().items():
        bare = {k: v for k, v in raw["facility"].items() if k != "route"} | ({"route": name} if name else {})
        assert run.key(raw | {"facility": bare}) == run.key(raw | {"facility": bare | {"route": route}}), name


def test_a_run_is_kept_under_a_key_that_moves_with_the_plan_and_under_the_engine_s_own_source():
    raw = run.load("01_110")
    other = deepcopy(raw)
    other["casualty"][0]["arrives_min"] += 1
    assert run.key(raw) == run.key(deepcopy(raw)) != run.key(other)
    source = b"".join(p.read_bytes() for p in sorted((HOME.parent / "engine").glob("*.py")))
    assert run.ENGINE == sha256(source).hexdigest()


def test_a_laydown_with_a_value_no_key_can_be_made_of_is_refused_in_words_and_not_by_a_traceback():
    """TOML writes dates and numbers that are none. A key is made of the route a laydown carries, as it is written."""
    raw = run.load("01_110")
    for value in (date(2026, 12, 26), float("nan")):
        with pytest.raises(run.Refused):
            run.key(raw | {"facility": raw["facility"] | {"route": {"step": value}}})


def test_what_is_measured_is_what_the_pool_table_says_does_not_limit(monkeypatch):
    """Nurse and doctor time, if anything (ruling R18): every place and thing limits."""
    assert run.measured() in (frozenset(), {"nurse", "doctor"})
    staff_limit(monkeypatch, nurse=False, doctor=True)
    assert run.measured() == {"nurse"}


def test_a_run_in_which_staff_limit_is_not_taken_for_one_played_by_the_table_as_it_stands(monkeypatch):
    raw = run.load("01_110")
    key, measured = run.key(raw), run.measured()
    staff_limit(monkeypatch)
    assert run.measured() == frozenset() and (run.key(raw) != key) == bool(measured)


def test_playing_an_input_leaves_it_as_it_was():
    raw = run.load("01_110")
    before = deepcopy(raw)
    record = run.play(raw)
    record["input"]["facility"]["name"] = "changed"
    assert raw == before
