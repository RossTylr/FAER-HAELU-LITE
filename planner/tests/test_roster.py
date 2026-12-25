"""A list as a grid: every list goes in and comes back as it was, a blank stays a blank, and the level of care follows
the needs."""

from copy import deepcopy

import pytest

from planner import design, roster, run, store, stream, words
from planner.tests.support import PLAYED

CATALOGUE = store.catalogue()
OPENING = run.load("01_110")["casualty"]


@pytest.mark.parametrize("case", PLAYED)
def test_every_list_comes_back_from_the_grid_as_it_went_in(case):
    rows = run.load(case)["casualty"]
    assert design.same(roster.rows(roster.cells(rows, CATALOGUE)), rows) and not [*roster.gaps(rows, CATALOGUE)]


def test_a_blank_cell_is_left_out_and_nothing_is_put_in_its_place():
    cells = roster.cells(OPENING, CATALOGUE)
    cells[1] |= {"surgery_min": None, "ventilated_after_surgery": None}
    assert roster.rows(cells)[1] == {k: v for k, v in OPENING[1].items()
                                     if k not in ("surgery_min", "ventilated_after_surgery")}
    blank = roster.rows([dict.fromkeys(cells[0])])
    assert blank == [{"arrives_resuscitated": True}]
    assert "missing" in run.refusal(run.world("x", run.load("01_110")["facility"], "y", blank))


def test_a_cell_emptied_in_a_grid_is_a_blank_as_one_never_written_in_is():
    """A browser hands over an emptied cell of text as "" or as nothing."""
    cells = roster.cells(OPENING, CATALOGUE)
    cells[0] |= {"id": "", "type": None}
    cells[1] |= {"id": None, "type": ""}
    assert not {"id", "type"} & (roster.rows(cells)[0].keys() | roster.rows(cells)[1].keys())
    assert roster.rows(cells)[2] == OPENING[2]


@pytest.mark.parametrize("critical, ward, level", [(5760, 8640, "critical care"), (1, 0, "critical care"),
                                                   (0, 4320, "ward care"), (0, 0, "none"), (None, 4320, "")])
@pytest.mark.parametrize("priority", stream.PRIORITIES)
def test_the_level_of_care_follows_the_needs_and_never_the_priority(critical, ward, level, priority):
    row = OPENING[0] | {"priority": priority, "critical_care_need_min": critical, "ward_need_min": ward}
    row = {k: v for k, v in row.items() if v is not None}
    assert roster.level(row, CATALOGUE) == level == roster.cells([row], CATALOGUE)[0][roster.LEVEL]


def test_arriving_resuscitated_is_a_column_only_when_a_row_says_otherwise():
    rows = deepcopy(OPENING)
    assert "arrives_resuscitated" not in roster.fields(rows, CATALOGUE) and roster.fields([], CATALOGUE)
    rows[2]["arrives_resuscitated"] = False
    cells = roster.cells(rows, CATALOGUE)
    assert [cell["arrives_resuscitated"] for cell in cells] == ["yes", "yes", "no"] and roster.rows(cells) == rows
    del rows[2]["arrives_resuscitated"]
    assert roster.rows(roster.cells(rows, CATALOGUE)) == rows


@pytest.mark.parametrize("field, value, takes", [
    ("surgery_min", "60", "a whole number"), ("surgery_min", -1, "a whole number"), ("surgery_min", True, "a whole"),
    ("priority", "T4", "T1, T2 or T3"), ("ventilated_after_surgery", 1, "yes or no"), ("id", "", "text"),
    ("type", 7, "text"), ("blood_units", 4, "no such figure")])
def test_what_no_grid_can_show_is_named(field, value, takes):
    who, name, wrote, said = next(roster.gaps([OPENING[0], OPENING[1] | {field: value}], CATALOGUE))
    assert who == "casualty 2" and wrote is value and takes in said and name == words.CASUALTY[field]


KIND, SPEC, DRAWN = {"weight": 1, "type": "x"}, stream.begun(OPENING), {"least": 1, "greatest": 2}
MIX, KINDS, NO_SUCH = "a weight for each of T1, T2 and T3", "a table for each", "no such figure"
FROM_0, FROM_1 = (f"a whole number from {n} to 1,000,000,000" for n in (0, 1))


@pytest.mark.parametrize("bad, what, wrote, takes", [
    (None, "The whole of it", None, "a table"), ([], "The whole of it", [], "a table"), ({}, "The mix by priority", None, MIX),
    ({"priority": [1, 2, 3]}, "The mix by priority", [1, 2, 3], MIX),
    ({"priority": {"T1": 1, "T9": 2}}, "Weight of T9", 2, NO_SUCH),
    ({"kind": []}, "The kinds of casualty", [], KINDS), ({"kind": 3}, "The kinds of casualty", 3, KINDS),
    ({"kind": [1]}, "The kinds of casualty", [1], KINDS), ({"seed": None}, "Seed", None, FROM_0),
    ({"seed": "7"}, "Seed", "7", FROM_0), ({"seed": 10**15}, "Seed", 10**15, FROM_0), ({"seed": True}, "Seed", True, FROM_0),
    ({"per_day": 2.5}, "Casualties a day", 2.5, FROM_1), ({"days": 0}, "Days", 0, FROM_1),
    ({"priority": {"T1": "x"}}, "Weight of T1", "x", FROM_0),
    ({"T2": "x", "priority": {"T1": 1}}, "Weight of T2", "x", FROM_0),
    ({"priority": {"T1": 5, "T2": -4}}, "Weight of T2", -4, FROM_0)])
def test_what_a_file_says_a_list_was_drawn_from_that_no_form_can_show_is_named(bad, what, wrote, takes):
    asked = SPEC | bad if bad else bad
    assert next(roster.unshown({"asked": asked, "drawn": "x"}, CATALOGUE)) == (what, wrote, takes)


@pytest.mark.parametrize("bad, what, wrote, takes", [
    ({"weight": None}, "weight", None, FROM_0), ({"weight": True}, "weight", True, FROM_0),
    ({"weight": "heavy"}, "weight", "heavy", FROM_0), ({"weight": DRAWN}, "weight", DRAWN, FROM_0),
    ({"type": None}, "type", None, "text"), ({"type": ""}, "type", "", "text"), ({"type": DRAWN}, "type", DRAWN, "text"),
    ({"id": "A"}, "id", "A", NO_SUCH), ({"arrives_min": 3}, "arrives_min", 3, NO_SUCH),
    ({"blood_units": 4}, "blood_units", 4, NO_SUCH),
    *(({"ventilated_after_surgery": bad}, "ventilated_after_surgery", bad, "true or false") for bad in ("yes", 1, DRAWN)),
    *(({"surgery_min": bad}, "surgery_min", bad, FROM_0) for bad in ("60", -1, 10**9 + 1, [1, 2]))])
def test_what_a_file_says_of_a_kind_that_no_form_can_show_is_named_by_the_kind_and_the_figure(bad, what, wrote, takes):
    kind = {f: v for f, v in ({"weight": 1, "type": "x"} | bad).items() if v is not None}
    found = next(roster.unshown({"asked": SPEC | {"kind": [KIND, kind]}, "drawn": "x"}, CATALOGUE))
    assert found == (f"Kind 2, {words.CASUALTY[what]}", wrote, takes)


@pytest.mark.parametrize("figure, part, wrote, takes", [
    ({"least": 1}, "greatest", None, FROM_0), ({}, "least", None, FROM_0), (DRAWN | {"least": "a"}, "least", "a", FROM_0),
    (DRAWN | {"least": -4}, "least", -4, FROM_0), (DRAWN | {"greatest": 10**9 + 1}, "greatest", 10**9 + 1, FROM_0),
    (DRAWN | {"likeliest": "1"}, "likeliest", "1", FROM_0), (DRAWN | {"most": 3}, "most", 3, NO_SUCH)])
def test_a_figure_to_be_drawn_that_no_form_can_show_is_named_by_the_very_part_it_cannot_show(figure, part, wrote, takes):
    kind = KIND | {"surgery_min": figure}
    assert next(roster.unshown({"asked": SPEC | {"kind": [kind]}, "drawn": "x"}, CATALOGUE)) == (
        f"Kind 1, surgery (minutes), {part}", wrote, takes)


@pytest.mark.parametrize("spec", [
    SPEC, SPEC | {"seed": 10**15 - 1, "per_day": 1000}, SPEC | {"priority": {}}, SPEC | {"priority": {"T1": 0, "T2": 0}},
    *(SPEC | {"kind": [KIND | some]} for some in (
        {"weight": 0}, {"weight": 10**12}, {"surgery_min": {"least": 90, "greatest": 30}},
        {"surgery_min": {"least": 1, "greatest": 2, "likeliest": 9}}))])
def test_what_the_form_can_show_and_no_draw_goes_by_is_not_among_them(spec):
    assert not [*roster.unshown({"asked": spec, "drawn": "x"}, CATALOGUE)]
    assert spec is SPEC or stream.faults(spec)  # which the form says when a draw is asked for
    what, wrote, _ = next(roster.unshown({"asked": spec}, CATALOGUE))
    assert what == "The digest of the rows as they were drawn" and wrote is None


def test_the_kinds_of_a_draw_come_back_from_their_grid_as_they_went_in():
    kinds = stream.kinds(OPENING)
    kinds[0]["surgery_min"] = {"least": 90, "greatest": 200, "likeliest": 150}
    cells = roster.kinds(kinds)
    assert cells[0]["surgery_min"] == "90 to 200, likeliest 150" and cells[1]["ventilated_after_surgery"] == "no"
    assert cells[1]["return_to_theatre_due_min"] is None and "arrives_resuscitated" not in cells[0]
    assert roster.asked(cells, kinds) == (kinds, [])


def test_the_kinds_of_a_draw_show_whether_each_arrives_resuscitated_when_one_does_not():
    given = stream.kinds([OPENING[0], OPENING[0] | {"arrives_resuscitated": False}])
    cells = roster.kinds(given)
    assert [cell["arrives_resuscitated"] for cell in cells] == ["yes", "no"] and roster.asked(cells, given) == (given, [])
    assert "arrives_resuscitated" in roster.fixed(cells)


def test_a_cell_that_asks_for_nothing_a_draw_can_give_is_named():
    kinds = stream.kinds(OPENING)
    cells = roster.kinds(kinds)
    cells[1] |= {"surgery_min": "an hour", "weight": None, "packaging_min": " "}
    found, faults = roster.asked(cells, kinds)
    assert [f[:26] for f in faults] == ["Kind 2, weight: nothing is", "Kind 2, surgery (minutes):"]
    assert faults[1].endswith("You wrote an hour.") and "packaging_min" not in found[1]


def test_the_casualties_of_each_level_of_care():
    rows = [*OPENING, {"id": "D"}, {}]
    assert roster.cared(rows, CATALOGUE) == {"critical care": ["A", "C"], "ward care": ["B"],
                                             roster.UNSAID: ["D", "no id yet"]}
