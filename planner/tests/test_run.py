"""The engine's edge: what goes in and comes out, and which module of the app may touch what."""

import ast
from copy import deepcopy
from datetime import date
from hashlib import sha256
from pathlib import Path

from engine import case as runner, engine
from engine.contract import digest
from engine.readback import inspect
import pytest

import planner
from planner import run, store
from planner.catalogue import BIGGEST
from planner.design import put
from planner.tests.support import DESIGNS, KINDS, NOBODY_TO, ONE_BED, SENT_ON, SURGE, holding, played, staff_limit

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


# ---- a kind of place that the route takes nobody to: the engine refuses to play it, whoever comes

BARE, WARDS = run.routes()[""], run.routes()["ward"]
B, W, C = run.load(SURGE)["casualty"]  # W needs ward care alone, and the others critical care too; nobody is ventilated
VENTILATED = [B | {"ventilated_after_surgery": True}]
LEVELS = {"vent": True}, {"vent": False, "critical": True}, {"vent": False, "critical": False}


def but(route: dict, part: str, n: int, **changed: object) -> dict:
    """A route with one of its rows changed."""
    return route | {part: [row | changed if k == n else row for k, row in enumerate(route[part])]}


def asked(people: list[dict], has: tuple[str, ...], route: dict | None = None) -> dict:
    """These casualties and a facility with these kinds of place, by a route written out or by none, as the engine's
    input."""
    return run.world("mine", holding(*has) | ({"route": route} if route else {}), "some", people)


def held(raw: dict) -> set[str]:
    """The resources that anybody holds in the run of an input."""
    return {r for e in run.play(raw)["events"] for r, state, _ in e.get("changes", ()) if state != "free"}


PAST = {  # each route, the kinds of place there are, and those of them that it goes past
    "none named": (None, KINDS, ["ward"]), "the standard one": (BARE, KINDS, ["ward"]),
    "past the bay": (SENT_ON, KINDS[:2], ["critical_care"]), "past two": (SENT_ON, KINDS, ["critical_care", "ward"]),
    "asked for": (but(BARE, "bill", 0, units=BARE["bill"][0]["units"] | {"ward": 1}), KINDS, ["ward"]),
    "given back": (but(BARE, "step", 0, hold=[["ward", "free", 1]]), KINDS, ["ward"]),
    "opens late": (but(BARE, "late", 0, pool="ward"), KINDS, ["ward"]),
    # by one level that never names it, and by two that draw nought of it
    "never drawn": (WARDS | {"level": [level | {"draw": {name: {r: 0 if r == "ward" else n for r, n in units.items()}
                                                         for name, units in level["draw"].items()}}
                                       for level in WARDS["level"]]}, KINDS, ["ward"])}


@pytest.mark.parametrize("people", [[B, W, C], [W], VENTILATED], ids=["all", "ward care", "ventilated"])
@pytest.mark.parametrize("route, has, idle", PAST.values(), ids=PAST)
def test_a_facility_with_a_kind_of_place_that_its_route_takes_nobody_to_is_refused_whoever_comes_and_the_kind_is_named(
        route, has, idle, people):
    with pytest.raises(run.Refused) as said:
        run.play(asked(people, has, route))
    assert str(said.value) == NOBODY_TO.format(idle)


# with a table and neither a team nor a vehicle; and with a vehicle and nothing else
ON_FOOT = but(SENT_ON, "step", 1, hold=[["table", "working", 1]], timer=[{"after": ["casualty", "surgery"], "then": "exit"}]) | {
    "bill": [{"request": "operate", "units": {"table": 1}}]}
ON_FOOT["step"][2:] = [{"name": "exit", "leave": True, "hold": [["table", "free", 0]]}]
CARRIED = but(but(SENT_ON, "step", 0, ask="package"), "step", 3, hold=[["vehicle", "working", 1]]) | {
    "bill": SENT_ON["bill"][1:]}
del CARRIED["step"][1:3]


@pytest.mark.parametrize("route, has, people, used", [
    (WARDS, KINDS, VENTILATED, {"table", "team", "bay", "vent", "nurse", "doctor", "vehicle"}),
    (WARDS, KINDS, [W], {"table", "team", "ward", "nurse", "vehicle"}),
    (None, KINDS[:2], [W], {"table", "team", "bay", "nurse", "vehicle"}), (ON_FOOT, KINDS[:1], [W], {"table"}),
    (CARRIED, (), [W], {"vehicle"})],
    ids=["nobody for the ward", "nobody for the bay", "ward care in a bay", "no team and no vehicle", "no place"])
def test_a_facility_is_played_whose_route_goes_to_each_kind_of_place_though_nobody_who_comes_does(route, has, people, used):
    """It is a matter of the facility and its route as they are written. To go to a kind of place is to use any one of the
    resources that it gives. Nor is the platform a kind of place: every facility has to have one, and a route need not use
    it."""
    assert held(asked(people, has, route)) == used


@pytest.mark.parametrize("n", range(3))
def test_a_kind_of_place_is_used_that_the_casualties_of_one_level_of_care_go_to_whichever_that_is(n):
    route = but(but(SENT_ON, "step", 1, hold=[["table", "working", 1], ["team", "working", 1], ["ward", "working", "care"]]),
                "step", 3, hold=[["table", "free", 0], ["ward", "free", 0], ["vehicle", "working", 1]])
    route = but(route, "bill", 0, units={"table": 1, "team": 1, "ward": "care"}) | {
        "level": [{"when": when, "draw": {"care": {"ward": int(k == n)}}} for k, when in enumerate(LEVELS)]}
    assert ("ward" in held(asked([W], ("theatre", "ward"), route))) == (n == 2)  # which is the level that W is of


@pytest.mark.parametrize("path, value, said", [
    (("facility", "module", 0, "turnaround_min"), 0, "theatre turnaround needs an integer >= 1"),
    (("casualty", 0, "ward_need_min"), 0, "W no supported post-op place"),
    (("facility", "module"), holding("theatre", "ward")["module"], "W asks for bay, which the facility does not have"),
    (("facility", "route"), "nowhere", "No route 'nowhere' in data/routes/, nor one written out"),
    (("facility", "route"), but(BARE, "late", 0, holder="W", after=["facility", "trip"]),
     "A late pool's holder has a patient's id: ['W']")])
def test_what_was_refused_before_of_a_facility_with_such_a_place_is_refused_first_and_in_the_same_words(path, value, said):
    raw = asked([W], KINDS)
    for given, words in ((raw, NOBODY_TO.format(["ward"])), (put(raw, path, value), said)):
        with pytest.raises(run.Refused) as refused:
            run.play(given)
        assert str(refused.value) == words


def test_a_record_of_a_run_that_the_engine_would_not_play_now_is_read_still(monkeypatch):
    """It refuses to play such a facility, and not to read what was played before it did."""
    raw = asked([B, W, C], KINDS)
    with monkeypatch.context() as before:
        before.setattr(engine, "unvisited", lambda *given: [])
        record = run.play(raw)
    report = inspect(record, digest(record))
    assert report["status"] == "drained" and report["totals"]["ward"]["free"] == 2 * record["until"]
    with pytest.raises(run.Refused, match="takes nobody to"):
        run.play(raw)
