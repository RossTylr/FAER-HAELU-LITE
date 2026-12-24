"""The Compare page, driven as a planner drives it."""

from streamlit.testing.v1 import AppTest

from planner import run, store, words
from planner.tests.support import app, go, quiet, text
from planner.tests.test_casualties_page import grid
from planner.tests.test_compare import NEVER_HERE
from planner.tests.test_facts import NEVER
from planner.tests.test_laydown_page import BAYS, NURSES, begun, copy, put
from planner.words import plain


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
    assert "2 figures differ, and 20 are the same. A difference below cannot be put down to one of them alone." in said(at)
    assert went.loc["table, free but wanted"].tolist() == [570, 120, -450]
    assert [*went.columns] == [plain("01_110"), "two", f"two less {plain('01_110')}"]
    assert "table, working (360)" in said(at)
    assert waited.loc["itu bay, short of it"].tolist() == [1320, 300, -1020]
    assert staff.loc["nurse, present"].tolist() == [1, 2, 1] and "ventilator" in said(at)
    assert "which design is better, whether a difference is worth having" in said(at)
    assert "Free but wanted is part of free: of the unit-minutes free, those in which a waiting casualty" in said(at)


def test_a_third_that_locks_is_told_first_and_in_full():
    at = pick(go(two_bays(two_bays(), "one nurse", 1), "compare"), "01_110", "two", "one nurse")
    assert "one nurse. Locked at minute 780" in at.error[0].value.replace("\\", "") and len(at.info) == 2
    assert at.table[1].value.loc["itu bay, blocked"].tolist() == [0, 0, 1410, 0, 1410]
    assert [one.type for one in at.main if one.type in ("error", "info")] == ["error", "info", "info"]
    assert "Of 3 casualties, had left: 3 in 01_110, 3 in two and 1 in one nurse." in said(at)


def test_of_three_the_page_says_which_of_them_differ_from_the_first_in_one_figure_and_which_in_more():
    at = pick(go(two_bays(two_bays(), "one nurse", 1), "compare"), "01_110", "two", "one nurse")
    assert ("2 figures differ, and 20 are the same. two differs from 01_110 in 2 of them, so a difference between those "
            "two cannot be put down to one alone. one nurse differs from 01_110 in 1 of them.") in said(at)
    pick(at, "one nurse", "01_110", "two")  # each now differs from the first in one figure, and not in the same one
    assert "cannot be put down" not in said(at) and said(at).count("differs from one nurse in 1 of them.") == 2


def test_a_place_called_something_else_is_no_figure_and_what_differs_is_still_put_down_to_the_one_that_does():
    at = go(put(begun("two"), BAYS, 2), "compare")
    before = [t.value.to_numpy().tolist() for t in at.table]
    go(put(go(at, "laydown"), "module.1.name", "High care"), "compare")
    assert [t.value.to_numpy().tolist() for t in at.table] == before
    assert "1 figure differs, and 21 are the same." in said(at) and "cannot be put down" not in said(at)
    assert [*at.table[0].value.index] == ["itu bay or High care, bays"]
    go(put(go(at, "laydown"), BAYS, 1), "compare")
    assert "No figure differs: these laydowns are the same but for names." in said(at)


def test_two_parts_of_one_name_have_a_row_each():
    at = put(begun("base"), "module.1.name", "theatre")
    go(put(put(copy(at, "next"), "module.0.turnaround_min", 45), "module.1.turnaround_min", 40), "compare")
    found = pick(at, "base", "next").table[0].value
    assert {row: [*found.loc[row]] for row in found.index} == {
        plain("theatre (theatre), turnaround (minutes)"): ["30", "45"],
        plain("theatre (critical care place), turnaround (minutes)"): ["30", "40"]}
    assert "2 figures differ, and 20 are the same." in said(at)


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
    assert "Two laydowns that the engine plays are needed" in said(at)


def test_what_did_the_same_in_every_design_is_named_and_has_no_lane():
    at = go(two_bays(), "compare")
    assert "Not drawn, because each did the same in every design, minute by minute: ventilator." in said(at)
    drawn = at.main.get("plotly_chart")[0].proto.spec
    assert "surgical team" in drawn and "ventilator:" not in drawn


def test_the_order_is_the_order_they_are_picked_in_and_outlasts_a_look_at_another_page():
    at = pick(go(two_bays(), "compare"), "two", "01_110")
    assert at.table[1].value.loc["table, free but wanted"].tolist() == [120, 570, 450]
    go(go(at, "read"), "compare")
    assert at.multiselect(key="compare/laydowns").value == ["two", "01_110"]


def test_an_edit_on_the_laydown_page_and_another_list_are_followed():
    at = go(two_bays(), "compare")
    go(put(go(at, "laydown"), BAYS, 1), "compare")
    assert "1 figure differs, and 21 are the same." in said(at)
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
    assert "Two laydowns that the engine plays are needed" in said(pick(at, "01_110", "none"))


def test_a_copy_that_was_not_changed_differs_in_nothing():
    at = go(begun(), "compare")
    assert "No figure differs" in said(at) and said(at).count("Every figure is the same in every design.") == 3


def test_no_sentence_of_the_page_prefers_a_design():
    at = pick(go(two_bays(two_bays(), "one nurse", 1), "compare"), "01_110", "two", "one nurse")
    spoken = said(at).replace("which design is better, whether a difference is worth having", "").replace(
        words.SATURATION, "")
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
    assert [*differ.index] == [plain(f"itu bay or *ICU* [1](x), {what}") for what in ("bays", "nurses")]
