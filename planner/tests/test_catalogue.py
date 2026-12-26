"""The forms: that they come from the engine's own tables, show every figure, and say what each is."""

import ast
from copy import deepcopy
import re

import pytest

import planner.catalogue
from planner import run
from planner.catalogue import BIGGEST, Catalogue, read, typed
from planner.design import at, put
from planner.pages import shared
from planner.tests.support import EACH_TABLE, PLAYED, staff_limit

CATALOGUE = Catalogue(run.forms(), run.pools())


def leaves(value: object, path: tuple = ()) -> list[tuple]:
    """The path of every figure in a facility; a list of names is one figure."""
    rows = value.items() if isinstance(value, dict) else enumerate(value) if isinstance(value, list) and any(
        isinstance(x, dict) for x in value) else ()
    return [p for k, v in rows for p in leaves(v, (*path, k))] or [path]


@pytest.mark.parametrize("case", PLAYED)
def test_every_figure_of_every_case_has_one_box_that_holds_it_or_is_told_in_words(case):
    """But for a place's kind, which is what its form is for, and the laydown's name, which it is copied under."""
    facility = run.load(case)["facility"]
    found = [box.path for part in CATALOGUE.parts(facility) for box in part.boxes if box.path not in CATALOGUE.moot]
    told = [("policy", name) for name in (
        "admission", "send_on_when_fit", "surgery_reserves_itu_bay", "queue", "transfer")]
    kinds = [("module", 0, "kind"), ("module", 1, "kind")]
    assert sorted(map(str, [("name",), *kinds, *told, *found])) == sorted(map(str, leaves(facility)))
    assert len(CATALOGUE.facts(facility)) == len(told) and not [*CATALOGUE.gaps(facility)]


ADMISSION = ("policy", "admission")


def ran(case: str, value: str) -> dict:
    """A case's run under one value of the admission setting: what is taken, held and given back in each minute, and who
    waits, but not the words of the request itself."""
    raw = run.load(case)
    record = run.play(raw | {"facility": put(raw["facility"], ADMISSION, value)})
    return dict(until=record["until"], held=record["state"]["held"], events=[
        {k: bool(v) if k in ("join", "take") else v for k, v in e.items() if k != "line"} for e in record["events"]])


@pytest.mark.parametrize(**EACH_TABLE)
def test_the_admission_setting_is_moot_while_no_casualty_can_wait_for_any_staff_and_it_then_changes_no_run(
        limits, can, cannot, monkeypatch):
    """It says how many staff admission after surgery asks for, so it changes who waits where one of them limits."""
    staff_limit(monkeypatch, **limits)
    assert Catalogue(run.forms(), run.pools()).moot == (set() if can else {ADMISSION})
    changed = [case for case in PLAYED if ran(case, "coverage") != ran(case, "packaging_margin")]
    assert bool(changed) == bool(can), changed


def test_a_new_kind_of_place_and_a_new_field_appear_as_the_tables_write_them():
    forms, pools = deepcopy(run.forms()), deepcopy(run.pools())
    forms["module"][0]["fields"] += " lamps"
    forms["module"].append(dict(kind="holding", count=1, fields="kind name cots staff", check={
        "name": {"label": "holding.name"}, "staff": {"label": "holding.staff", "keys": "porter"}}))
    pools.append(dict(name="porter", module="holding", field=["staff", "porter"], counts="porters", least=1, scale=30))
    facility = deepcopy(run.load("01_110")["facility"])
    facility["module"][0]["lamps"] = 4
    facility["module"].append(dict(kind="holding", name="tent", cots=6, staff=dict(porter=2)))
    parts = Catalogue(forms, pools).parts(facility)
    assert "lamps" in [box.name for box in parts[0].boxes] and [p.kind for p in parts][2] == "holding"
    assert [(b.name, b.kind, b.group, b.scale, at(facility, b.path)) for b in parts[2].boxes] == [
        ("name", "text", "", 1, "tent"), ("cots", "number", "", 1, 6), ("porters", "number", "staff", 30, 2)]
    assert not [*Catalogue(forms, pools).gaps(facility)]


def test_the_forms_and_the_pages_name_no_kind_of_place_and_no_field_of_one():
    known = {word for row in [*run.forms()["module"], run.forms()["platform"]]
             for word in [row.get("kind"), *row["fields"].split(), *(k for c in row.get("check", {}).values()
                                                                     for k in c.get("keys", "").split())]}
    known |= {row["name"] for row in run.pools()} - {"table"}  # Streamlit's own word for a table
    known -= {None, "kind", "name"}
    for path in (planner.catalogue.__file__, shared.__file__, shared.__file__.replace("shared", "laydown")):
        with open(path, encoding="utf-8") as file:
            words = {node.value for node in ast.walk(ast.parse(file.read()))
                     if isinstance(node, ast.Constant) and isinstance(node.value, str)}
        assert not words & known, path


def test_which_places_stand_in_is_a_level_of_care_and_no_box_speaks_of_priority():
    facility = run.load("01_110")["facility"]
    boxes = {box.field: box for part in CATALOGUE.parts(facility) for box in part.boxes}
    care = boxes["critical_care.stands_in_for"]
    assert care.name == "levels of care it gives"
    assert care.choices == {"critical care": [], "critical care and ward care": ["ward"]}
    said = " ".join(f"{box.name} {' '.join(box.choices)}" for box in boxes.values())
    assert not re.search(r"\bT[1-3]\b|priorit|\bage\b", said, re.I)
    assert boxes["critical_care.patients_per.nurse_ventilated"].name == \
        "patients to each nurse, for a casualty who is ventilated"


def test_who_goes_first_is_no_box_and_a_file_that_has_another_rule_is_told_as_it_is():
    facility = run.load("r_age")["facility"]
    assert facility["policy"]["queue"] == "age"
    assert any("the earlier to ask, whatever the priority" in fact for fact in CATALOGUE.facts(facility))
    assert ("policy", "queue") not in [box.path for part in CATALOGUE.parts(facility) for box in part.boxes]


THEATRE, BAY = run.load("01_110")["facility"]["module"]
BAY |= {"turnaround_min": 45}  # which is 30 in both of them there
BARE = {name: value for name, value in BAY.items() if name != "turnaround_min"}
NO_THEATRE = {"module.0.kind": ['"theatre"', "nothing"], "theatre, tables": ["1", "nothing"],
              "theatre, surgical teams": ["1", "nothing"], "theatre, turnaround (minutes)": ["30", "nothing"]}
NO_TURNAROUND = {"itu bay, turnaround (minutes)": ["45", "nothing"]}


@pytest.mark.parametrize("before, after, found", [
    ([THEATRE, BAY], [BAY], NO_THEATRE), ([THEATRE, BAY], [BARE], NO_THEATRE | NO_TURNAROUND),
    ([THEATRE, BAY], [BARE, THEATRE], NO_TURNAROUND), ([THEATRE, BAY], [BAY, THEATRE], {}),
    ([BAY], [THEATRE, BAY], {figure: [*reversed(told)] for figure, told in NO_THEATRE.items()}),
    ([THEATRE, BAY], [THEATRE, BAY | {"name": "Pod", "places": 2}], {
        "Pod, name": ["itu bay", "Pod"], "Pod, bays": ["1", "2"]})])
def test_what_has_changed_is_told_of_the_place_it_is_in_and_what_is_nothing_now_of_the_place_it_was_in(before, after, found):
    was = run.load("01_110")["facility"]
    assert dict(CATALOGUE.changes(was | {"module": before}, was | {"module": after})) == found


@pytest.mark.parametrize("path, value, takes", [
    (("module", 0, "places"), 1.5, "whole number"), (("module", 0, "places"), "1", "whole number"),
    (("module", 0, "places"), True, "whole number"), (("module", 0, "places"), -1, "whole number"),
    (("module", 0, "places"), BIGGEST + 1, "whole number"), (("module", 0, "places"), None, "whole number"),
    (("module", 1, "name"), 7, "text"), (("module", 1, "name"), "a\nb", "text"),
    (("module", 1, "stands_in_for"), ["theatre"], 'these: [] (critical care); ["ward"] (critical care and ward care)'),
    (("policy", "admission"), "never", "packaging to leave"), (("module", 1), "itu", "a table with its kind"),
    (("policy",), [], "a table of settings"), (("platform",), {}, "a list of platforms")])
def test_what_no_box_can_hold_is_found_and_named(path, value, takes):
    facility = deepcopy(run.load("01_110")["facility"])
    at(facility, path[:-1])[path[-1]] = value
    (figure, written, form), = [*CATALOGUE.gaps(facility)]
    assert figure and written == value and takes in form


@pytest.mark.parametrize("value, there", [(2.0, 2), (1e5, 100000), (1.5, 1.5), (-1.0, -1), (0.0, 0), (5e9, 5 * 10**9),
                                          (float("inf"), float("inf")), (3, 3), ("3", "3"), (None, None), (True, True),
                                          (1e23, 10**23)])
def test_what_is_typed_is_handed_over_as_it_is_written_and_a_whole_number_is_an_int(value, there):
    assert typed(value) == there and type(typed(value)) is type(there)


@pytest.mark.parametrize("cell, there", [
    ("30", 30), (" 45 ", 45), ("0", 0), ("-7", -7), ("+5", 5), ("007", 7), ("1.5", 1.5), ("2.0", 2), ("1e5", 100000),
    ("1,440", 1440), ("12,345,678", 12345678), ("5000000000", 5 * 10**9), (30, 30), (1.5, 1.5), ("", None), ("  ", None),
    (None, None), ("9007199254740992", 2**53), ("9007199254740993", 2**53 + 1),
    ("12345678901234567890", 12345678901234567890), ("1e23", 10**23), ("-1,440.5", -1440.5),
    *((words, words) for words in ("abc", "1,5", "1,5000", "30 to 60", "nan", "inf", "1e400", "9" * 400, "0" * 5000,
                                   "1_5", "30_60", "0,500", "1234,567", "\uff11\uff15", "1e1000000",
                                   "59.99999999999999999", "1.00000000000000001", "0.1000000000000000055"))])
def test_what_a_cell_of_text_holds_is_read_to_its_last_digit_and_what_is_no_number_stands_as_it_is(cell, there):
    """1,5 may be meant for 1.5 or for 15, so it is neither. A chart takes no number that is too large for a float, and
    a number that a float would round is not the one that was written."""
    assert read(cell) == there and type(read(cell)) is type(there)
