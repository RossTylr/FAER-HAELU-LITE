"""A list as a grid: every list goes in and comes back as it was, a blank stays a blank, and the level of care follows
the needs."""

from copy import deepcopy

import pytest

from planner import design, roster, run, store, stream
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
    assert who == "casualty 2" and wrote is value and takes in said and name == roster.called(field)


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
