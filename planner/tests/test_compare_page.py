"""The Compare page, driven as a planner drives it."""

import json
import re

import pytest
from streamlit.testing.v1 import AppTest

from planner import run, store, words
from planner.catalogue import BIGGEST
from planner.design import Casualties, Laydown
from planner.tests.support import (EACH_TABLE, KINDS, ONE_BED, SENT_ON, SURGE, app, go, holding, locked_at_once, quiet,
                                   staff_limit, text)
from planner.tests.test_casualties_page import ask, grid
from planner.tests.test_compare import NEVER_HERE
from planner.tests.test_facts import NEVER
from planner.tests.test_laydown_page import BAYS, NURSES, begun, copy, put
from planner.words import plain


STILL = "nurse, casualties still short of it in the last minute read"


def said(at: AppTest) -> str:
    return text(at).replace("\\", "")


def pick(at: AppTest, *names: str) -> AppTest:
    return quiet(at.multiselect(key="compare/laydowns").set_value([*names]).run())


def two_bays(at: AppTest | None = None, name: str = "two", nurses: int = 2) -> AppTest:
    """The app with a design of two bays in hand beside what is there."""
    at = begun(name) if at is None else copy(go(at, "laydown"), name)
    return put(put(at, BAYS, 2), NURSES, nurses)


def test_opened_cold_there_is_one_laydown_and_the_page_says_how_to_have_another():
    at = app("compare")
    assert at.title[0].value == "Compare" and "Copy one on the Laydown page" in said(at)
    assert not at.main.get("plotly_chart") and not at.table and not at.error


def test_two_designs_are_compared_against_the_one_list_in_hand():
    at = go(two_bays(), "compare")
    assert at.multiselect(key="compare/laydowns").value == ["01_110", "two"]
    assert "the same for every laydown here: the list 01_110, 3 casualties" in said(at)
    differ, went, waited, staff = (t.value for t in at.table)
    assert differ.loc["itu bay, bays"].tolist() == ["1", "2"] and differ.loc["itu bay, nurses"].tolist() == ["1", "2"]
    assert ("2 figures differ, and 19 are the same. two differs from 01_110 in 2 of them, so a difference between "
            "those two cannot be put down to one alone.") in said(at)
    assert went.index[0] == plain("minutes the run is read for") and went.iloc[0].tolist() == [1440, 990, -450]
    assert "read to its own last minute and no further: 01_110 to minute 1,440 and two to minute 990." in said(at)
    assert ("Each account sums to what the design has times the minutes its run is read for, so where one is read for "
            "longer, part of a difference in the minutes free comes of that.") in said(at)
    assert "In casualty-minutes. The same in every design" in said(at)  # nobody waits still, so no row counts casualties
    assert went.loc["table, free but wanted"].tolist() == [570, 120, -450]
    assert [*went.columns] == [plain("01_110"), "two", f"two less {plain('01_110')}"]
    assert "table, working (360)" in said(at)
    assert waited.loc["itu bay, short of it"].tolist() == [1320, 300, -1020]
    assert staff.loc["nurse, present"].tolist() == [1, 2, 1] and "ventilator" in said(at)
    assert "which design is better, whether a difference is worth having" in said(at)
    assert "Free but wanted is part of free: of the unit-minutes free, those in which a waiting casualty" in said(at)


def test_a_surgical_team_is_compared_and_drawn_among_the_things_and_is_not_among_the_staff():
    """Ruling R31."""
    at = go(two_bays(), "compare")
    _, went, _, staff = (t.value for t in at.table)
    assert went.loc["surgical team, free but wanted"].tolist() == [630, 180, -450]
    assert "surgical team" in at.main.get("plotly_chart")[0].proto.spec
    alike, = (one.value for one in at.caption if one.value.startswith("In people, and person")
              and "The same in every design" in one.value)  # what is in both
    assert "nurse, present" in staff.index and "doctor, present" in alike
    assert "team" not in " ".join([*staff.index, alike])


@pytest.mark.usefixtures("staff_limit")
def test_a_third_that_locks_is_told_first_and_in_full():
    at = pick(go(two_bays(two_bays(), "one nurse", 1), "compare"), "01_110", "two", "one nurse")
    assert "one nurse. Locked at minute 780" in at.error[0].value.replace("\\", "") and len(at.info) == 2
    assert at.table[1].value.loc["itu bay, blocked"].tolist() == [0, 0, 90, 0, 90]  # as Read has it of this run alone
    assert at.table[2].value.loc[STILL].tolist() == [0, 0, 2, 0, 2]
    assert [one.type for one in at.main if one.type in ("error", "info")] == ["error", "info", "info"]
    assert "Of 3 casualties, had left: 3 in 01_110, 3 in two and 1 in one nurse." in said(at)


def test_of_three_the_page_says_which_of_them_differ_from_the_first_in_one_figure_and_which_in_more():
    at = pick(go(two_bays(two_bays(), "one nurse", 1), "compare"), "01_110", "two", "one nurse")
    assert ("2 figures differ, and 19 are the same. two differs from 01_110 in 2 of them, so a difference between "
            "those two cannot be put down to one alone. one nurse differs from 01_110 in 1 of them.") in said(at)
    pick(at, "one nurse", "01_110", "two")  # each now differs from the first in one figure, and not in the same one
    assert "cannot be put down" not in said(at) and said(at).count("differs from one nurse in 1 of them.") == 2


def side_by_side(*laydowns: Laydown) -> AppTest:
    """The page with these laydowns picked, in this order, against the casualties of hand case 12."""
    now = store.Hand(beside=tuple(one.name for one in laydowns))
    for one in (Casualties(ONE_BED, run.load(ONE_BED)["casualty"], own=True), *laydowns):
        now.put(one)
    return app("compare", **{store.HAND: now})


def test_one_ward_bed_beside_one_bed_and_a_surge_place_states_what_the_two_hand_cases_sign():
    """The bay blocked for 165 minutes and for none, and the run ended at 1,260 and at 1,095."""
    at = side_by_side(*(Laydown(case, run.load(case)["facility"], own=True) for case in (ONE_BED, SURGE)))
    assert f"the same for every laydown here: the list {ONE_BED}, 3 casualties" in said(at)
    differ, went, waited, _ = (t.value for t in at.table)
    assert {row: differ.loc[row].tolist() for row in differ.index} == {"ward, surge places": ["0", "1"]}
    assert went.loc["itu bay, blocked"].tolist() == [165, 0, -165]
    assert went.loc["minutes the run is read for"].tolist() == [1260, 1095, -165]
    assert went.loc["ward, surge"].tolist() == [0, 135, 135] and waited.loc["ward, short of it"].tolist() == [165, 0, -165]
    for told in ("**165 / 0** unit-minutes itu bay stood blocked", "**1,260 / 1,095** the last minute each run is read to",
                 "Itu bay, blocked: 165 unit-minutes in 12_ward_one_bed and 0 in 13_ward_surge.",
                 "12_ward_one_bed ended at minute 1,260 and 13_ward_surge ended at minute 1,095.",
                 "1 figure differs, and 23 are the same.", words.STRIP, f"Surge is {words.OVER_BEDS}."):
        assert told in said(at), told
    assert "do not all go by one route" not in said(at) and "<b>surge</b></span>" in at.main.get("html")[0].proto.body


@pytest.mark.parametrize("ward_first", [False, True])
def test_a_laydown_with_a_ward_is_compared_with_one_without_in_either_order_and_the_page_says_which_goes_by_which_route(
        ward_first):
    """No row of what the one without has not got is blank: it has no ward, and none of the minutes of one."""
    bare, ward = Laydown("bare", holding(*KINDS[:2])), Laydown("warded", holding(*KINDS))
    at = side_by_side(*((ward, bare) if ward_first else (bare, ward)))
    differ, went, *_ = (t.value for t in at.table)
    assert not at.warning and not at.error and differ["bare"].tolist() == ["no ward"] * 4
    assert differ["warded"].tolist() == ["1", "1", "30", "240"]
    assert went.loc["ward, how many", ["bare", "warded"]].tolist() == [0, 2] and went.loc["ward, surge", "bare"] == 0
    each = {"bare": "bare by the standard route", "warded": "warded by the route ward"}
    first, second = differ.columns
    assert f"The laydowns do not all go by one route: {each[first]} and {each[second]}." in said(at)
    assert not NEVER.search(told := said(at).replace("which design is better, whether a difference is worth having", "")
                            ) and not NEVER_HERE.search(told)


def test_a_third_laydown_with_a_ward_takes_nothing_from_what_the_page_says_of_two_without_one():
    """They differ in the levels of care their bay gives, which changes nothing in the run of the third. The first calls
    its bay what the third calls its ward, and the two are told apart."""
    one, two, ward = holding(*KINDS[:2]), holding(*KINDS[:2]), holding(*KINDS)
    one["module"][1]["name"], two["module"][1]["stands_in_for"] = "ward", []
    laydowns = Laydown("one", one), Laydown("two", two), Laydown("warded", ward)
    people = [c | {"ward_need_min": 0, "critical_care_need_min": 2880} for c in run.load(ONE_BED)["casualty"]]
    now = store.Hand(beside=("one", "two"))
    for each in (Casualties("critical care alone", people), *laydowns):
        now.put(each)
    at = app("compare", **{store.HAND: now})
    said_of_two, values = "two differs from one in 1 of them.", ["critical care and ward care", "critical care"]
    cares = plain("ward or itu bay (critical care place), levels of care it gives")
    assert at.table[0].value.loc[cares].tolist() == values and said_of_two in said(at)
    differ, went, *_ = (t.value for t in pick(at, "one", "two", "warded").table)
    assert differ.loc[cares].tolist() == [*values, "changes nothing in its run"] and len(differ) == 5
    assert f"5 figures differ, and 20 are the same. {said_of_two} warded differs from one in 4 of them" in said(at)
    called = {row.partition(",")[0] for row in [*differ.index, *went.index] if "ward" in row.partition(",")[0]}
    assert called == {plain(name) for name in ("ward (ward)", "ward or itu bay (bay)", "ward or itu bay (critical care place)")}


def test_laydowns_without_staff_are_compared_and_said_to_have_none():
    one = holding("theatre") | {"route": SENT_ON}
    two = one | {"module": [one["module"][0] | {"places": 2}]}
    at = side_by_side(Laydown("one table", one), Laydown("two tables", two))
    assert not at.warning and len(at.table) == 3 and "No place in these laydowns has staff." in said(at)
    assert "1 figure differs, and 10 are the same." in said(at) and "nurse" not in said(at)
    assert "surge" not in {word.lower() for word in re.findall(r"\w+", said(at))}  # nor has any of them a ward


def test_a_place_called_something_else_is_no_figure_and_what_differs_is_still_put_down_to_the_one_that_does():
    at = go(put(begun("two"), BAYS, 2), "compare")
    before = [t.value.to_numpy().tolist() for t in at.table]
    go(put(go(at, "laydown"), "module.1.name", "High care"), "compare")
    assert [t.value.to_numpy().tolist() for t in at.table] == before
    assert "1 figure differs, and 20 are the same." in said(at)
    assert "cannot be put down" not in said(at)
    assert [*at.table[0].value.index] == [plain("itu bay or High care (critical care place), bays")]
    go(put(go(at, "laydown"), BAYS, 1), "compare")
    assert "No figure that can change a run differs between these laydowns." in said(at)


def test_laydowns_that_differ_in_the_nurses_alone_differ_in_a_figure_and_none_is_said_to_change_the_run():
    """While no casualty waits for a nurse, how many of them there are changes no minute of any run."""
    at = go(put(begun("two"), NURSES, 2), "compare")
    assert "1 figure differs, and 20 are the same." in said(at) and "can change a run" not in said(at)
    assert said(at).count("Every figure is the same in every design.") == 2


def test_two_parts_of_one_name_have_a_row_each():
    at = put(begun("base"), "module.1.name", "theatre")
    go(put(put(copy(at, "next"), "module.0.turnaround_min", 45), "module.1.turnaround_min", 40), "compare")
    found = pick(at, "base", "next").table[0].value
    assert {row: [*found.loc[row]] for row in found.index} == {
        plain("theatre (theatre), turnaround (minutes)"): ["30", "45"],
        plain("theatre (critical care place), turnaround (minutes)"): ["30", "40"]}
    assert "2 figures differ, and 19 are the same." in said(at)


def test_a_design_called_as_a_difference_would_be_keeps_its_own_figures():
    at = begun("base")
    for bays, name in ((2, "two"), (3, "two less base")):
        put(copy(at, name), BAYS, bays)
    pick(go(at, "compare"), "base", "two", "two less base")
    went = at.table[1].value
    assert [*went.columns] == ["base", "two", "two less base", plain("difference: two less base"),
                                "two less base less base"]
    assert went.loc["itu bay, how many"].tolist() == [1, 2, 3, 1, 2]


def test_where_the_engine_refuses_the_laydowns_the_page_says_to_put_that_right_and_not_to_copy_another():
    at = go(two_bays(), "casualties")
    at.text_input(key="casualties/copy").set_value("mine")
    quiet(at.button(key="casualties/copy it").click().run())
    go(grid(at, edited_rows={0: {"surgery_min": None}}), "compare")
    assert len(at.warning) == 2 and said(at).count("Casualty A: nothing is written for surgery") == 2
    assert "What is said above is to be put right" in said(at) and "Copy one on the Laydown page" not in said(at)
    at = pick(go(two_bays(), "compare"), "two")  # and here nothing is refused: there is only one
    assert "Copy one on the Laydown page" in said(at) and "put right" not in said(at)


def test_every_laydown_can_be_taken_out_of_the_box_and_the_page_then_asks_for_two():
    at = pick(go(two_bays(), "compare"))
    assert at.multiselect(key="compare/laydowns").value == [] and not at.table
    assert "Two laydowns that are played are needed" in said(at)


def test_what_did_the_same_in_every_design_is_named_and_has_no_lane():
    at = go(two_bays(), "compare")
    assert ("Not drawn, because apart from standing free each did the same in every design, minute by minute: "
            "ventilator.") in said(at)
    drawn = at.main.get("plotly_chart")[0].proto.spec
    assert "surgical team" in drawn and "ventilator:" not in drawn


def test_a_wait_is_said_to_be_flow_and_held_to_no_standard_once_right_under_the_lanes():
    at = go(two_bays(), "compare")
    shown, flow = [*at.main], ("Waits are flow in a model: they are not a clinical result and are measured against no "
                               "time standard.")
    under = shown[next(n for n, one in enumerate(shown) if one.type == "plotly_chart") + 1]
    assert under.type == "caption" and under.value.startswith(f"{flow} A lane is a pool") and text(at).count(flow) == 1
    assert "The dotted line is a design's own last minute, and nothing it did is drawn after that." in under.value


def test_a_design_whose_capacity_was_exceeded_is_labelled_by_name_and_the_one_beside_it_is_not():
    """Twelve casualties over three days: one bay does not keep up with them, and two do."""
    at = go(ask(go(two_bays(), "casualties"), "Three days", seed=18, per_day=4, days=3), "compare")
    exceeded, = (one.value.replace("\\", "") for one in at.warning)
    assert ("01_110. Capacity exceeded from minute 2,305: arrivals outran the facility. The run went on to minute 5,752."
            in exceeded)
    assert [one.value.replace("\\", "").partition(" at ")[0] for one in at.info] == ["**two. Run complete"]
    label = f"**{plain('01_110: arrivals outran the facility from minute 2,305.')}**"
    shown = [*at.main]
    at_the_label = [n for n, one in enumerate(shown) if one.type == "caption" and one.value == label]
    assert [shown[n - 1].type for n in at_the_label] == ["markdown", "caption", "caption", "caption"]
    assert [shown[n - 2].type for n in at_the_label[1:]] == ["table"] * 3 and "two: arrivals outran" not in said(at)
    notes = json.loads(at.main.get("plotly_chart")[0].proto.spec)["layout"]["annotations"]
    assert "Upright dashed line: capacity exceeded from minute 2,305." in " ".join(
        note["text"].removeprefix("<b>").removesuffix("</b>") for note in notes)


@pytest.mark.usefixtures("staff_limit")
def test_a_lock_in_the_minute_its_first_waits_begin_is_not_shown_as_a_design_in_which_nobody_waits():
    """No wait has lasted a minute, and two casualties wait still, short of the nurse: a row, which counts casualties."""
    now, designs = store.Hand(), {"one nurse": locked_at_once(1), "two nurses": locked_at_once(2)}
    for name, t in designs.items():
        now.put(Laydown(name, t.reading.record["input"]["facility"]))
    now.put(Casualties("two at once", t.reading.record["input"]["casualty"]))
    now.beside = (*designs,)
    at = app("compare", **{store.HAND: now})
    waited = at.table[2].value
    assert [*waited.index] == [STILL] and waited.iloc[0].tolist() == [2, 0, -2]
    assert "In casualty-minutes, and casualties for those still waiting. The same in every design" in said(at)
    for none in ("Every figure is the same in every design.", "No place or thing differs", "are the same in every"):
        assert none not in said(at), none


def test_a_design_that_never_stops_is_compared_and_said_to_be_read_so_far_and_is_given_no_length():
    """Its ambulances take all the minutes the engine plays to for one trip, so it is cut short at 1,230: beside a run
    that is longer, and by its name."""
    at = go(put(begun("mine"), "platform.0.round_trip_min", BIGGEST), "compare")
    assert "mine. Read to minute 1,230 with the run still going" in said(at) and len(at.table) == 4
    assert "mine is read to minute 1,230, still going" in said(at) and "mine ended" not in said(at)
    assert at.table[1].value.loc["minutes the run is read for"].tolist() == [1440, 1230, -210]
    assert "length" not in " ".join([said(at), *(row for t in at.table for row in t.value.index)])


def test_what_tells_whether_capacity_was_exceeded_stands_under_the_status_of_each_design_that_drained():
    at = go(two_bays(), "compare")
    assert ["A list of fewer than 10 casualties is too short to judge capacity by." in one.value.replace("\\", "")
            for one in at.info] == [True, True]
    go(ask(go(at, "casualties"), "Three days", seed=18, per_day=4, days=3), "compare")
    one, = (box.value.replace("\\", "") for box in at.warning)
    two, = (box.value.replace("\\", "") for box in at.info)
    for box, then, before in ((one, 3, 1), (two, 0, 0)):
        assert (f"- Casualties waiting: {then} just before minute 3,775, when the last one arrived, and {before} at minute "
                "2,023, halfway from the first arrival to the last.") in box


def test_every_figure_of_free_but_wanted_is_said_to_be_for_every_waiting_casualty_and_no_row_repeats_it():
    at = go(two_bays(), "compare")
    fact = next(one for one in said(at).splitlines() if "free but wanted: 570" in one)
    assert f"Free but wanted is {words.TOGETHER}." in fact and words.TOGETHER in words.wanted()
    assert f"short of something else, {words.TOGETHER}." in said(at)
    assert words.TOGETHER not in " ".join(str(row) for t in at.table for row in t.value.index)


@pytest.mark.parametrize(**EACH_TABLE)
def test_the_key_of_both_pages_says_of_which_staff_free_but_wanted_is_never_said(limits, can, cannot, monkeypatch):
    """Of those nobody waits for, by their own names; and where a casualty can wait for all of them, of none."""
    staff_limit(monkeypatch, **limits)
    at, never = two_bays(), f"; never said of {cannot}, because no casualty waits for one" if cannot else ""
    for page in ("compare", "read"):
        _, _, means = go(at, page).main.get("html")[1].proto.body.partition(f"<b>{words.WANTED}</b>: ")
        assert re.split("</span>", means)[0] == (
            f"a waiting casualty asks for it and is short of something else; {words.TOGETHER}{never}"), page


def test_the_page_of_runs_that_kept_up_says_nothing_of_capacity_exceeded_and_promises_nothing():
    at = go(two_bays(), "compare")
    assert "exceeded" not in said(at) + at.main.get("plotly_chart")[0].proto.spec and "saturation" not in said(at)
    assert ("When a facility is overwhelmed the model shows blocking and waiting. It does not model what would then be "
            "done.") in said(at)


def test_the_order_is_the_order_they_are_picked_in_and_outlasts_a_look_at_another_page():
    at = pick(go(two_bays(), "compare"), "two", "01_110")
    assert at.table[1].value.loc["table, free but wanted"].tolist() == [120, 570, 450]
    go(go(at, "read"), "compare")
    assert at.multiselect(key="compare/laydowns").value == ["two", "01_110"]


def test_an_edit_on_the_laydown_page_and_another_list_are_followed():
    at = go(two_bays(), "compare")
    go(put(go(at, "laydown"), BAYS, 1), "compare")
    assert "1 figure differs, and 20 are the same." in said(at)
    at.selectbox(key="compare/casualties")
    go(at, "read").selectbox(key="read/case").set_value("03_priority").run()
    pick(go(at, "compare"), "01_110", "two")
    n = len(run.load("03_priority")["casualty"])
    assert f"the list 03_priority, {n} casualties" in said(at) and f"Of {n} casualties" in said(at)


def test_a_design_the_engine_refuses_is_named_and_the_others_are_still_compared():
    at = put(copy(two_bays(), "none"), BAYS, 0)
    pick(go(at, "compare"), "01_110", "none", "two")
    assert "none is not compared" in at.warning[0].value and "bays needs an integer >= 1" in text(at).replace(
        "\\", "").replace("\u2060", "")
    assert [*at.table[1].value.columns][:2] == [plain("01_110"), "two"]
    assert "Two laydowns that are played are needed" in said(pick(at, "01_110", "none"))


def test_a_copy_that_was_not_changed_differs_in_nothing():
    at = go(begun(), "compare")
    assert "No figure that can change a run differs between these laydowns." in said(at)
    assert said(at).count("Every figure is the same in every design.") == 3


def test_no_sentence_of_the_page_prefers_a_design():
    at = pick(go(two_bays(two_bays(), "one nurse", 1), "compare"), "01_110", "two", "one nurse")
    spoken = said(at).replace("which design is better, whether a difference is worth having", "")
    assert not NEVER.search(spoken) and not NEVER_HERE.search(spoken)


def test_a_closed_hand_keeps_no_design_picked_that_is_not_in_it():
    now = store.Hand(laydowns={"a": 1, "b": 2}, laydown="b")
    assert now.compared() == ["a", "b"]
    now.beside = ("b",)
    assert now.compared() == ["b"]


def test_the_names_a_planner_gives_are_no_markup_in_any_table():
    name = "a*b*c `d` $e$ :red[x]"
    at = put(go(two_bays(name=name), "laydown"), "module.1.name", "*ICU* [1](x)")
    differ, went, waited, _ = (t.value for t in go(at, "compare").table)
    assert [*differ.columns] == [plain("01_110"), plain(name)] and [*went.columns][1:] == [
        plain(name), f"{plain(name)} less {plain('01_110')}"] == [*waited.columns][1:]
    assert [*differ.index] == [plain(f"itu bay or *ICU* [1](x) (critical care place), {what}") for what in ("bays", "nurses")]


def test_runs_too_full_to_be_drawn_as_they_are_are_all_drawn_by_shares_and_the_page_says_what_a_bar_s_height_is():
    at = go(two_bays(), "compare")
    assert "cut into intervals of" not in text(at)
    at = go(ask(go(at, "casualties"), "Two days", seed=1, per_day=25, days=2), "compare")
    assert "time is cut into intervals of 240 minutes. The height of a bar under Casualties waiting is" in text(at)
    traces = json.loads(at.main.get("plotly_chart")[0].proto.spec)["data"]
    assert {trace["name"] for trace in traces} >= {"queue", "working"} and "waiting" not in [t["name"] for t in traces]
