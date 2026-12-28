"""The forms: that they come from the engine's own tables, show every figure, and say what each is."""

import ast
from copy import deepcopy
from dataclasses import replace
from itertools import permutations
import re

import pytest

import planner.catalogue
from planner import compare, run, words
from planner.catalogue import BIGGEST, Catalogue, kinds, read, typed, unrouted
from planner.design import at, put
from planner.pages import shared
from planner.tests.support import (EACH_TABLE, KINDS, NOBODY_TO, ONE_BED, PLAYED, SENT_ON, SURGE, WAYS, holding,
                                   staff_limit)

CATALOGUE = Catalogue(run.forms(), run.pools(), run.routes())


def leaves(value: object, path: tuple = ()) -> list[tuple]:
    """The path of every figure in a facility; a list of names is one figure."""
    rows = value.items() if isinstance(value, dict) else enumerate(value) if isinstance(value, list) and any(
        isinstance(x, dict) for x in value) else ()
    return [p for k, v in rows for p in leaves(v, (*path, k))] or [path]


@pytest.mark.parametrize("case", PLAYED)
def test_every_figure_of_every_case_has_one_box_that_holds_it_or_is_told_in_words(case):
    """But for a place's kind, which is what its form is for, and the laydown's name, which it is copied under. Where it
    has a ward, its route is told by the rules that are its own, and so is that a bay then gives no ward care."""
    facility, warded = run.load(case)["facility"], case in (ONE_BED, SURGE)
    found = [box.path for part in CATALOGUE.parts(facility) for box in part.boxes
             if box.field not in CATALOGUE.moot(facility)]
    told = [("policy", name) for name in (
        "admission", "send_on_when_fit", "surgery_reserves_itu_bay", "queue", "transfer")]
    ruled = [("route",), ("module", 1, "stands_in_for")] if warded else []
    held = [("module", n, "kind") for n in range(3 if warded else 2)]
    assert sorted(map(str, [("name",), *held, *told, *ruled, *found])) == sorted(map(str, leaves(facility)))
    rules = words.BY_ROUTE["ward"]["rules"] if warded else []
    assert CATALOGUE.facts(facility)[:len(rules)] == rules and len(CATALOGUE.facts(facility)) == len(rules) + len(told)
    assert not [*CATALOGUE.gaps(facility)]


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
    moot = Catalogue(run.forms(), run.pools(), run.routes()).moot(run.load("01_110")["facility"])
    assert moot == (set() if can else {".".join(ADMISSION)})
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
    tables = Catalogue(forms, pools, run.routes())
    parts = tables.parts(facility)
    assert "lamps" in [box.name for box in parts[0].boxes] and [p.kind for p in parts][2] == "holding"
    assert [(b.name, b.kind, b.group, b.scale, at(facility, b.path)) for b in parts[2].boxes] == [
        ("name", "text", "", 1, "tent"), ("cots", "number", "", 1, 6), ("porters", "number", "staff", 30, 2)]
    assert not [*tables.gaps(facility)]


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


# ---- the places a laydown holds, and the route that plays them

STANDARD, WARD = holding(*KINDS[:2]), holding(*KINDS) | {"route": "ward"}  # a planner's own, as the app composes each
STANDS_IN = ("module", 1, "stands_in_for")


@pytest.mark.parametrize("way", WAYS, ids=lambda way: " and ".join(way) or "none")
def test_a_facility_goes_by_the_one_route_that_the_engine_plays_it_by_and_by_none_where_there_is_none(way):
    """The eight ways to hold or lack a kind of place, each by every route there is, against three casualties: one
    ventilated, one in critical care and not, and one who needs ward care only. The engine refuses whoever asks for what is
    not there, and then a facility with a kind of place that the route does not use, by the very kinds that the app counts
    as used: so in the run of the one that it plays, somebody is in every place."""
    facility, plays = holding(*way), []
    for name, used in CATALOGUE.uses.items():
        raw = run.world("x", facility | ({"route": name} if name else {}), "y", run.load("01_110")["casualty"])
        try:
            held = {r for e in run.play(raw)["events"] for r, *_ in e.get("changes", ())}
        except run.Refused as said:
            assert (str(said) == NOBODY_TO.format(sorted({*way} - used))) == ({*way} > used), (name, str(said))
        else:
            assert {*way} == used and held == run.capacities(raw).keys(), name
            plays.append(name)
    chosen = {KINDS[:2]: "", KINDS: "ward"}.get(way)
    assert CATALOGUE.route(facility) == chosen and plays == ([] if chosen is None else [chosen])
    assert CATALOGUE.composed(facility) == (WARD if chosen else facility)


@pytest.mark.parametrize("way, addable, removable", [
    ((), KINDS, ()), (KINDS[:1], KINDS[1:], ()), (KINDS[1:2], ("theatre", "ward"), ()), (KINDS[2:], KINDS[:2], ()),
    (KINDS[:2], ("ward",), ()), (("theatre", "ward"), ("critical_care",), ()), (KINDS[1:], ("theatre",), ()),
    (KINDS, (), ("ward",))])
def test_a_place_may_be_added_that_some_route_uses_beside_the_rest_and_taken_away_where_a_route_plays_what_is_left(
        way, addable, removable):
    facility = CATALOGUE.composed(holding(*way))
    assert CATALOGUE.addable(facility) == [*addable] and CATALOGUE.removable(facility) == [*removable]


@pytest.mark.parametrize("kind, spare", [("ward", []), ("critical_care", ["ward"])])
def test_of_a_kind_of_place_that_a_file_writes_twice_none_may_be_taken_away(kind, spare):
    """Which of the two is to go is not said. One of another kind may go as before."""
    row = next(row for row in WARD["module"] if row["kind"] == kind)
    twice = WARD | {"module": [*WARD["module"], row | {"name": "the second"}]}
    assert CATALOGUE.removable(twice) == spare and CATALOGUE.removable(WARD) == ["ward"]


def test_a_route_is_changed_with_the_places_and_the_standard_one_is_gone_by_by_naming_none():
    assert CATALOGUE.composed(WARD | {"module": WARD["module"][:2]}) == STANDARD
    assert CATALOGUE.composed(STANDARD | {"route": "ward"}) == STANDARD and "route" not in STANDARD
    assert CATALOGUE.composed(WARD) is WARD and CATALOGUE.composed(STANDARD) is STANDARD  # and it is left where it fits


def test_a_route_put_beside_the_others_is_chosen_for_the_places_it_uses_and_of_two_alike_the_one_that_is_named():
    """By what its steps hold and what its requests ask for, and by no name that this app has for it."""
    tables = replace(CATALOGUE, routes=CATALOGUE.routes | {"straight on": SENT_ON, "another": CATALOGUE.routes[""]})
    assert tables.uses["straight on"] == {"theatre"} and tables.uses["another"] == tables.uses[""]
    alone = holding("theatre")
    assert tables.composed(alone) == alone | {"route": "straight on"} and CATALOGUE.composed(alone) is alone
    assert tables.addable(alone) == [*KINDS[1:]] and tables.removable(STANDARD) == ["critical_care"]
    named = STANDARD | {"route": "another"}
    assert tables.composed(named) is named and tables.composed(STANDARD) is STANDARD


@pytest.mark.parametrize("facility", [
    holding("theatre") | {"route": SENT_ON}, WARD | {"route": CATALOGUE.routes["ward"]}, WARD | {"route": "nowhere"},
    WARD | {"route": ["ward"]}, WARD | {"route": ""}, holding("theatre") | {"module": [{"kind": "tent"}]}, {"name": "x"},
    {}])
def test_a_route_written_out_or_that_there_is_not_and_a_place_that_there_is_not_are_left_as_they_stand(facility):
    """The engine plays the first two of these, and refuses each of the others in its own words."""
    assert not CATALOGUE.chooses(facility) and CATALOGUE.composed(facility) is facility
    assert CATALOGUE.addable(facility) == CATALOGUE.removable(facility) == []


def test_which_route_plays_a_laydown_and_why_is_told_in_one_line():
    """Of a hand case's own whose file goes by another route than its places are played by nothing is told: it is refused,
    by the name of both."""
    places = "because it has a theatre and a critical care place."
    ward = "because it has a theatre, a critical care place and a ward."
    for facility, own, told in (
            (STANDARD, False, f"This laydown goes by the standard route, which the app chose {places}"),
            (WARD, False, f"This laydown goes by the route ward, which the app chose {ward}"),
            (run.load("01_110")["facility"], True, f"This laydown goes by the standard route {places}"),
            (run.load(SURGE)["facility"], True, f"This laydown goes by the route ward {ward}"),
            (holding(*KINDS), True, ""), (run.load("01_110")["facility"] | {"route": "ward"}, True, ""),
            (holding("theatre"), False, ""), (WARD | {"route": "nowhere"}, False, ""),
            (WARD | {"route": SENT_ON}, False, "This laydown goes by a route of its own, which its file writes out and the "
                                               "app keeps, so no kind of place is added to it or taken away here.")):
        assert CATALOGUE.routed(facility, own) == told


@pytest.mark.parametrize("facility", [STANDARD, WARD], ids=["no ward", "a ward"])
def test_of_a_route_that_there_is_not_nothing_is_said_and_of_one_there_are_no_words_for_that_the_settings_may_not_tell_it(
        facility):
    """No run goes by the first. The settings of the policy are told of it as they are of a laydown that names none."""
    bare = CATALOGUE.facts(unrouted(facility))
    assert len(bare) == 5 and not [fact for fact in bare if "route" in fact]
    for route in ("nosuch", "", ["ward"], True, 3):
        assert CATALOGUE.facts(facility | {"route": route}) == bare, route
    tables = replace(CATALOGUE, routes=CATALOGUE.routes | {"straight on": SENT_ON})
    assert tables.facts(facility | {"route": "straight on"}) == [words.NAMED_ROUTE.format("straight on"), *bare]
    assert CATALOGUE.facts(facility | {"route": SENT_ON}) == [words.OWN_ROUTE, *bare]


@pytest.mark.parametrize("kind", KINDS)
def test_a_place_that_is_added_has_every_field_of_its_form_and_no_figure_in_any(kind):
    row = CATALOGUE.blank(kind)
    assert [*row] == CATALOGUE.form(kind)["fields"].split() and row["kind"] == kind
    assert row.get("name") in (None, words.KINDS[kind])  # where its form has a name, what its kind is called
    figures = [box for box in CATALOGUE.boxes(kind, ()) if box.kind != "text"]
    assert figures and all(at(row, box.path) is None and box.takes(None) for box in figures)


@pytest.mark.parametrize("value, moot", [([], True), (["ward"], True), (None, False), (["theatre"], False)])
def test_what_a_bay_stands_in_for_is_moot_where_there_is_a_ward_unless_the_engine_would_refuse_what_is_written(value, moot):
    """A bay added beside a ward has nothing written for it, and then a box, or the planner could not put that right."""
    facility, field = put(WARD, STANDS_IN, value), "critical_care.stands_in_for"
    raw = run.load(ONE_BED)
    assert (field in CATALOGUE.moot(facility)) == moot == (not run.refusal(raw | {"facility": facility}))
    assert field not in CATALOGUE.moot(put(STANDARD, STANDS_IN, value))
    if moot:  # it changes no run
        assert run.play(raw | {"facility": facility})["events"] == run.play(raw | {"facility": WARD})["events"]


def test_a_place_added_or_taken_away_is_told_as_a_whole_and_by_its_figures_and_the_route_the_app_chose_is_not():
    figures = {"beds": "1", "surge places": "1", "turnaround (minutes)": "30",
               "fit to step down (minutes in critical care)": "240"}
    assert CATALOGUE.changes(STANDARD, WARD) == [
        ("ward", ["none", "one"]), *((f"ward, {name}", ["nothing", value]) for name, value in figures.items())]
    assert CATALOGUE.changes(WARD, STANDARD) == [
        ("ward", ["one", "none"]), *((f"ward, {name}", [value, "nothing"]) for name, value in figures.items())]
    assert CATALOGUE.beside([STANDARD, WARD]) == ([
        (f"ward, {name}", ["no ward", value]) for name, value in figures.items()], 20)
    assert CATALOGUE.beside([WARD, STANDARD]) == ([
        (f"ward, {name}", [value, "no ward"]) for name, value in figures.items()], 20)


# two more whose files say that the bay gives critical care alone, which in the one with a ward changes nothing in a run
ALONE, BEDS = put(STANDARD, STANDS_IN, []), put(put(WARD, STANDS_IN, []), ("module", 2, "beds"), 2)


def test_a_figure_that_is_moot_in_one_laydown_is_told_so_there_and_differs_between_the_others():
    cares = "itu bay, levels of care it gives"
    values = ["critical care and ward care", "critical care"]
    assert CATALOGUE.beside([STANDARD, ALONE]) == ([(cares, values)], 20)
    found, same = CATALOGUE.beside([STANDARD, ALONE, WARD])
    assert found[0] == (cares, [*values, words.MOOT]) and len(found) == 5 and same == 20
    assert compare.apart(["A", "B", "C"], found, same) == (
        "5 figures differ, and 20 are the same. B differs from A in 1 of them. C differs from A in 4 of them, so a "
        "difference between those two cannot be put down to one alone.")
    for one in ([STANDARD, BEDS], [STANDARD, BEDS, STANDARD], [WARD, BEDS]):  # where none of the others differ
        assert cares not in dict(CATALOGUE.beside(one)[0])


@pytest.mark.parametrize("three", [*permutations((STANDARD, ALONE, WARD, BEDS), 3)])
def test_what_is_said_of_two_laydowns_is_the_same_whatever_stands_beside_them(three):
    """How many figures the second of them differs in from the first, and what each of those is in both."""
    found, same = CATALOGUE.beside([*three])
    said = compare.apart(["A", "B", "C"], found, same)
    for n, name in ((1, "B"), (2, "C")):
        alone = CATALOGUE.beside([three[0], three[n]])
        assert compare.apart(["A", name], *alone).partition(" are the same. ")[2] in said
        assert [values for _, values in alone[0]] == [
            [values[0], values[n]] for _, values in found if values[0] != values[n] and words.MOOT not in (
                values[0], values[n])]


def test_a_route_that_a_file_writes_out_is_a_figure_that_differs_and_one_that_a_file_names_is_none():
    assert unrouted(WARD) == {k: v for k, v in WARD.items() if k != "route"}
    written = STANDARD | {"route": CATALOGUE.routes[""]}
    assert unrouted(written) == written and CATALOGUE.changes(STANDARD, written) and CATALOGUE.beside([STANDARD, written])[0]


def test_beside_a_laydown_with_a_ward_a_figure_goes_by_the_name_that_is_true_of_both():
    later = put(WARD, ("policy", "fit_to_move_min"), 200)
    name = "policy, fit to move (minutes after admission from surgery, or after stepping down)"
    for pair, values in (([STANDARD, later], ["240", "200"]), ([later, STANDARD], ["200", "240"])):
        assert dict(CATALOGUE.beside(pair)[0])[name] == values
    assert dict(CATALOGUE.beside([STANDARD, put(STANDARD, ("policy", "fit_to_move_min"), 200)])[0]) == {
        "policy, fit to move (minutes after admission from surgery)": ["240", "200"]}


def test_who_goes_first_is_no_box_and_a_file_that_has_another_rule_is_told_as_it_is():
    facility = run.load("r_age")["facility"]
    assert facility["policy"]["queue"] == "age"
    assert any("the earlier to ask, whatever the priority" in fact for fact in CATALOGUE.facts(facility))
    assert ("policy", "queue") not in [box.path for part in CATALOGUE.parts(facility) for box in part.boxes]


THEATRE, BAY = run.load("01_110")["facility"]["module"]
BAY |= {"turnaround_min": 45}  # which is 30 in both of them there
BARE = {name: value for name, value in BAY.items() if name != "turnaround_min"}
NO_THEATRE = {"theatre": ["one", "none"], "theatre, tables": ["1", "nothing"],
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
