"""The Casualties page, driven as a planner drives it: copied, changed in the grid, drawn, saved, opened, and read."""

import json
import re

import pytest
from streamlit.testing.v1 import AppTest

from planner import design, run, store, stream
from planner.catalogue import read
from planner.tests.support import app, go, quiet, sent, text
from planner.tests.test_facts import NEVER
from planner.tomlio import dumps
from planner.words import CASUALTY, plain

OPENING = run.load("01_110")["casualty"]
WHOLE = dict(id="D", type="walking", arrives_min=200, priority="T3", surgery_min=30, ventilated_after_surgery="no",
             critical_care_need_min=0, ward_need_min=900, packaging_min=15, handover_min=15)


def begun(name: str = "mine") -> AppTest:
    """The page with a copy of the opening case's list in hand."""
    at = app("casualties")
    at.text_input(key="casualties/copy").set_value(name)
    return quiet(at.button(key="casualties/copy it").click().run())


def in_hand(at: AppTest) -> design.Casualties:
    now = at.session_state[store.HAND]
    return now.lists[now.casualties]


def grid(at: AppTest, **written: object) -> AppTest:
    """Write in the grid as the browser does: over what it was begun from, by row and field."""
    at.session_state[at.session_state["casualties/base"][0]] = {
        "edited_rows": {}, "added_rows": [], "deleted_rows": []} | written
    return quiet(at.run())


def said(at: AppTest) -> str:
    """What the page says, as a planner reads it."""
    return text(at).replace("\\", "")


def weights(at: AppTest) -> list:
    """What stands in the weights of the grid of kinds; None for a blank."""
    return [None if weight != weight else weight for weight in at.dataframe[1].value["weight"].astype(float)]


def opened(name: str) -> AppTest:
    """The page with a file of streams/ opened in it."""
    at = quiet(app("casualties").selectbox(key="casualties/file").set_value(name).run())
    return quiet(at.button(key="casualties/open it").click().run())


def ask(at: AppTest, name: str = "drawn", **figures: int) -> AppTest:
    """Fill in the form and draw."""
    for field, value in figures.items():
        quiet(next(b for b in at.number_input if b.key.endswith(f"/{field}")).set_value(value).run())
    next(b for b in at.text_input if b.key.endswith("/name")).set_value(name)
    return quiet(at.button(key="casualties/draw it").click().run())


def test_a_hand_case_s_own_list_is_shown_and_cannot_be_changed():
    at = app("casualties")
    assert at.title[0].value == "Casualties" and "Copy it to change it" in text(at)
    assert "it is an input to a run, and not a forecast" in text(at)
    assert plain("The engine plays 01_110 against the laydown in hand, 01_110.") in at.info[0].value
    assert "casualties/save it" not in [b.key for b in at.button]
    grid(at, edited_rows={0: {"surgery_min": 1}}, deleted_rows=[1])
    assert in_hand(at).casualty == OPENING


def test_a_cell_changed_a_row_added_and_a_row_taken_away_reach_the_run():
    at = grid(begun(), edited_rows={0: {"surgery_min": 90}})
    assert in_hand(at).casualty == [OPENING[0] | {"surgery_min": 90}, *OPENING[1:]]
    grid(at, added_rows=[WHOLE], deleted_rows=[2])
    rows = in_hand(at).casualty
    assert [row["id"] for row in rows] == ["A", "B", "D"] and rows[2] == WHOLE | {
        "ventilated_after_surgery": False, "arrives_resuscitated": True}
    assert at.info and go(at, "read").selectbox(key="read/casualties").value == "mine"
    assert "The run played 3 casualties" in text(at).replace("\\", "")
    assert [row["id"] for row in in_hand(go(at, "casualties")).casualty] == ["A", "B", "D"]


def test_the_level_of_care_in_the_grid_follows_a_change_of_the_needs():
    at = begun()

    def shown() -> list[str]:
        return [*at.dataframe[0].value["level of care"]]

    assert shown() == ["critical care", "ward care", "critical care"]
    before = at.session_state["casualties/base"][0]
    grid(at, added_rows=[{}])  # a row with nothing in it changes no level, so the grid is not begun again under it
    assert at.session_state["casualties/base"][0] == before
    grid(at, edited_rows={1: {"critical_care_need_min": 900, "priority": "T3"}})
    assert shown() == ["critical care"] * 3 and in_hand(at).casualty[1]["priority"] == "T3"
    assert "critical care (3)" in text(at).replace("\\", "")


@pytest.mark.parametrize("press", ["choose", "copy", "save"])
def test_a_cell_written_in_the_step_in_which_a_button_is_pressed_is_in_the_list_the_button_acts_on(press, streams):
    """A browser can send both at once, and what a button does is done before the page is drawn."""
    at, written = begun(), [OPENING[0] | {"surgery_min": 90}, *OPENING[1:]]
    at.session_state[at.session_state["casualties/base"][0]] = {
        "edited_rows": {0: {"surgery_min": 90}}, "added_rows": [], "deleted_rows": []}
    if press == "choose":
        at.selectbox(key="casualties/in hand").set_value("01_110")
    elif press == "copy":
        at.text_input(key="casualties/copy").set_value("another")
        at.button(key="casualties/copy it").click()
    else:
        at.button(key="casualties/save it").click()
    quiet(at.run())
    assert at.session_state[store.HAND].lists["mine"].casualty == written
    assert press != "copy" or in_hand(at).name == "another" and in_hand(at).casualty == written
    assert press != "choose" or in_hand(at).name == "01_110" and in_hand(at).casualty == OPENING
    assert press != "save" or store.opened("mine.toml", design.Casualties).casualty == written


@pytest.mark.parametrize("then", ["leave", "open", "draw"])
def test_a_cell_sent_in_the_step_in_which_the_grid_is_left_behind_is_in_its_list(then, streams):
    """As a browser sends it: the page is left, a file is opened or a list is drawn before the grid is drawn again."""
    store.save(design.Casualties("other", OPENING))
    at = quiet(begun().selectbox(key="casualties/file").set_value("other.toml").run())
    if then == "leave":
        at.switch_page("pages/read.py")
    elif then == "open":
        at.button(key="casualties/open it").click()
    else:
        next(b for b in at.text_input if b.key.endswith("/name")).set_value("other")
        at.button(key="casualties/draw it").click()
    sent(at, 0, edited_rows={1: {"critical_care_need_min": 900}})  # which changes a level, and so begins the grid again
    assert at.session_state[store.HAND].lists["mine"].casualty == [
        OPENING[0], OPENING[1] | {"critical_care_need_min": 900}, OPENING[2]]
    assert in_hand(at).name == ("mine" if then == "leave" else "other") and at.title[0].value == (
        "What each resource did" if then == "leave" else "Casualties")


def test_what_a_browser_sends_stays_in_the_list_when_the_page_is_left_and_come_back_to():
    at = sent(begun(), 0, edited_rows={0: {"surgery_min": 90}}, added_rows=[WHOLE], deleted_rows=[1])
    rows = in_hand(at).casualty
    assert [row["id"] for row in rows] == ["A", "C", "D"] and rows[0]["surgery_min"] == 90
    go(go(at, "read"), "casualties")
    assert in_hand(at).casualty == rows and [*at.dataframe[0].value["id"]] == ["A", "C", "D"]
    sent(at, 0, deleted_rows=[0])
    assert [row["id"] for row in in_hand(at).casualty] == ["C", "D"]


def test_opening_a_file_over_a_list_changed_since_says_so_and_changes_nothing_without_a_tick(streams):
    at = begun()
    quiet(at.button(key="casualties/save it").click().run())
    sent(at, 0, edited_rows={0: {"surgery_min": 90}})
    quiet(at.selectbox(key="casualties/file").set_value("mine.toml").run())
    assert "1 figure of it is not what the file holds" in said(at)
    quiet(at.button(key="casualties/open it").click().run())
    assert in_hand(at).casualty[0]["surgery_min"] == 90
    quiet(at.checkbox(key="casualties/lose/mine").check().run())
    quiet(at.button(key="casualties/open it").click().run())
    assert in_hand(at).casualty == OPENING and at.dataframe[0].value["surgery_min"][0] == str(OPENING[0]["surgery_min"])


def test_two_rows_of_one_id_are_refused_by_that_id_and_a_new_id_puts_it_right():
    at = grid(begun(), edited_rows={1: {"id": "A"}})
    assert "more than one has the id A" in at.warning[0].value and not at.info
    assert not grid(at, edited_rows={1: {"id": "B2"}}).warning and at.info
    assert [row["id"] for row in in_hand(at).casualty] == ["A", "B2", "C"]


def test_the_strip_says_how_many_it_draws_and_that_the_others_have_no_minute_or_no_priority():
    at = grid(begun(), added_rows=[{}, {"id": "E", "priority": "T1", "ward_need_min": 900, "critical_care_need_min": 0}])
    assert "3 casualties drawn, a mark to each" in said(at) and "ward care (1)." in said(at)
    assert "2 casualties not drawn, with no minute or no priority written yet." in said(at) and "not known" not in said(at)
    at = grid(begun(), added_rows=[{"arrives_min": 5, "priority": "T1"}])
    assert "4 casualties drawn" in said(at) and "✕ not known yet (1)" in said(at) and "not drawn" not in said(at)
    assert "Nobody is in this list." in said(grid(at, deleted_rows=[0, 1, 2])) and "0 casualties" not in said(at)


def test_a_casualty_who_does_not_arrive_resuscitated_is_shown_as_one_and_the_page_never_says_that_all_do(streams):
    rows = [OPENING[0], OPENING[1] | {"arrives_resuscitated": False}, OPENING[2]]
    store.save(design.Casualties("raw", rows))
    at = opened("raw.toml")
    assert [*at.dataframe[0].value["arrives_resuscitated"]] == ["yes", "no", "yes"] and in_hand(at).casualty == rows
    assert "Casualty B, arrives resuscitated: the engine plays no resuscitation" in said(at) and not at.info
    assert "The engine plays casualties who arrive resuscitated, and no resuscitation" in said(at)
    assert "very casualty arrives resuscitated" not in said(at) and "very casualty here arrives" not in said(at)
    assert '"default": "yes"' in at.dataframe[0].proto.columns  # what a row added in the browser begins with
    assert [*at.dataframe[1].value["arrives_resuscitated"]] == ["yes", "no", "yes"]
    assert not grid(at, edited_rows={1: {"arrives_resuscitated": "yes"}}).warning and in_hand(at).casualty == OPENING


def test_a_change_of_level_in_the_grid_leaves_the_form_for_a_draw_as_the_planner_filled_it_in():
    at = begun()
    quiet(next(b for b in at.number_input if b.key.endswith("/seed")).set_value(7).run())
    grid(at, edited_rows={1: {"critical_care_need_min": 900}})
    assert next(b for b in at.number_input if b.key.endswith("/seed")).value == 7


def test_an_unfinished_row_is_named_with_what_it_still_needs_and_read_shows_no_run():
    at = grid(begun(), added_rows=[{}])
    assert "Casualty number 4 in the list" in at.warning[0].value.replace("\\", "") and not at.info
    grid(at, added_rows=[{k: v for k, v in WHOLE.items() if k != "surgery_min"}])
    said = at.warning[0].value.replace("\\", "")
    assert "Casualty D: nothing is written for surgery (minutes)" in said and "surgery_min" not in in_hand(at).casualty[3]
    assert not go(at, "read").table
    go(at, "casualties")
    assert not grid(at, edited_rows={3: {"surgery_min": 30}}).warning and at.info


def test_the_page_says_whether_what_is_in_the_grid_is_what_is_saved(streams):
    at = begun()
    quiet(at.button(key="casualties/save it").click().run())
    assert "Saved" in text(at) and store.opened("mine.toml", design.Casualties) == in_hand(at)
    grid(at, edited_rows={0: {"surgery_min": 90}})
    assert "holds a list of the same name, mine, that is not the same as this one. Saving this one replaces it." in said(at)


def test_a_list_drawn_under_the_name_of_one_in_a_file_is_not_taken_for_a_later_state_of_it(streams):
    first = ask(app("casualties"), "day", seed=1, per_day=5)
    quiet(first.button(key="casualties/save it").click().run())
    at = ask(app("casualties"), "day", seed=2, per_day=9, days=3)
    assert "a list of the same name, day, that is not the same as this one" in said(at) and "saved before" not in said(at)
    quiet(at.button(key="casualties/save it").click().run())
    assert store.opened("day.toml", design.Casualties) == in_hand(first)


def test_what_is_filled_in_for_a_draw_is_there_still_when_the_page_is_come_back_to():
    at = app("casualties")
    for field, value in dict(seed=7, per_day=20, days=2, T3=4).items():
        quiet(next(b for b in at.number_input if b.key.endswith(f"/{field}")).set_value(value).run())
    next(b for b in at.text_input if b.key.endswith("/name")).set_value("later")
    sent(at, 1, edited_rows={1: {"weight": 5}})
    at.switch_page("pages/read.py")
    sent(at, 1, edited_rows={1: {"weight": 5, "surgery_min": "40 to 80"}})  # written in the step the page is left in
    go(at, "casualties")
    assert {b.key.rpartition("/")[2]: b.value for b in at.number_input} == dict(
        seed=7, per_day=20, days=2, T1=2, T2=1, T3=4)
    assert weights(at) == [1, 5, 1] and at.dataframe[1].value["surgery_min"][2] == "40 to 80"
    asked = in_hand(quiet(at.button(key="casualties/draw it").click().run())).asked
    assert in_hand(at).name == "later" and (asked["seed"], asked["days"], asked["priority"]["T3"]) == (7, 2, 4)
    assert asked["kind"][1]["surgery_min"] == {"least": 40, "greatest": 80} and asked["kind"][1]["weight"] == 5


def filled_in(at: AppTest) -> tuple:
    """What stands in the form for a draw: its seed, its casualties a day, and its name."""
    boxes = {b.key.rpartition("/")[2]: b.value for b in [*at.number_input, *at.text_input] if "/draw/" in b.key}
    return boxes["seed"], boxes["per_day"], boxes["name"]


@pytest.mark.parametrize("then", ["a laydown copied", "the list copied", "a list drawn", "a list opened"])
def test_what_is_filled_in_for_a_draw_stays_with_its_list_whatever_else_is_put_in_hand(then, streams):
    store.save(design.Casualties("kept", OPENING))
    at = begun()
    for field, value in dict(seed=42, per_day=12).items():
        quiet(next(b for b in at.number_input if b.key.endswith(f"/{field}")).set_value(value).run())
    quiet(next(b for b in at.text_input if b.key.endswith("/name")).set_value("later").run())
    if then == "a laydown copied":
        go(at, "laydown").text_input(key="laydown/copy").set_value("my pod")
        quiet(at.button(key="laydown/copy it").click().run())
        go(at, "casualties")
    elif then == "the list copied":
        at.text_input(key="casualties/copy").set_value("second")
        quiet(at.button(key="casualties/copy it").click().run())
    elif then == "a list drawn":
        quiet(at.button(key="casualties/draw it").click().run())
    else:
        quiet(at.selectbox(key="casualties/file").set_value("kept.toml").run())
        quiet(at.button(key="casualties/open it").click().run())
    if in_hand(at).name != "mine":
        quiet(at.selectbox(key="casualties/in hand").set_value("mine").run())
    # a list that was drawn has the name: it is no name for the next
    assert in_hand(at).name == "mine" and filled_in(at) == (42, 12, "" if then == "a list drawn" else "later")


def fill(at: AppTest, **figures: float) -> AppTest:
    """Write in the form's boxes, and draw nothing."""
    for field, value in figures.items():
        quiet(next(b for b in at.number_input if b.key.endswith(f"/{field}")).set_value(value).run())
    return at


def form(at: AppTest) -> dict[str, float]:
    """What the form's six boxes for a number show."""
    return {b.key.rpartition("/")[2]: b.value for b in at.number_input if "/draw/" in b.key}


def reopen(at: AppTest, file: str, tick: bool = False) -> str:
    """Choose a file of streams/, tick what is asked if it is to be ticked, and open it; and what was said of it."""
    quiet(at.selectbox(key="casualties/file").set_value(file).run())
    said_ = " ".join(w.value for w in at.warning).replace("\\", "")
    if tick:
        quiet(at.checkbox(key=f"casualties/lose/{in_hand(at).name}").check().run())
    quiet(at.button(key="casualties/open it").click().run())
    return said_


FILLED = "what is filled in to draw another list from it has not been drawn"
BEGINS = "the figures a draw from it begins from are not those the file holds"


def test_opening_a_file_over_figures_filled_in_and_not_drawn_says_so_and_takes_them_only_if_that_is_ticked(streams):
    at = begun()
    quiet(at.button(key="casualties/save it").click().run())
    before = form(at)
    sent(fill(at, seed=42), 1, edited_rows={1: {"weight": 5}})
    said_ = reopen(at, "mine.toml")
    assert f"A list called mine is in hand already, and {FILLED}. Opening the file throws those away." in said_
    assert form(at)["seed"] == 42 and weights(at) == [1, 5, 1]  # it was not opened
    reopen(at, "mine.toml", tick=True)
    assert form(at) == before != form(fill(at, seed=42)) and weights(at) == [1, 1, 1]


@pytest.mark.parametrize("drawn", [False, True])
def test_opening_a_file_says_what_was_filled_in_before_a_row_was_changed_unless_a_list_was_drawn_from_it(drawn, streams):
    """It is held until the file is opened: the row put back brings it back."""
    at = begun()
    quiet(at.button(key="casualties/save it").click().run())
    sent(at, 1, edited_rows={1: {"weight": "5", "surgery_min": "30 to 60"}})
    if drawn:
        ask(at)
        quiet(at.selectbox(key="casualties/in hand").set_value("mine").run())
    sent(at, 0, edited_rows={0: {"surgery_min": "151"}})
    assert weights(at) == [1, 1, 1] and (FILLED in reopen(at, "mine.toml")) is not drawn
    if not drawn:
        sent(at, 0, edited_rows={0: {"surgery_min": "150"}})
        assert weights(at) == [1, 5, 1] and at.dataframe[1].value["surgery_min"][2] == "30 to 60"


@pytest.mark.parametrize("name, said_so", [("later", True), ("  ", False)])
def test_opening_a_file_says_that_a_name_filled_in_for_the_next_list_goes_too(name, said_so, streams):
    at = begun()
    quiet(at.button(key="casualties/save it").click().run())
    quiet(next(b for b in at.text_input if b.key.endswith("/name")).set_value(name).run())
    assert (FILLED in reopen(at, "mine.toml")) is said_so


def test_opening_a_file_over_a_list_drawn_from_other_figures_says_so_though_no_row_would_be_lost(streams):
    """The same rows in the file, and in hand as they were drawn: what they were drawn from is in the hand alone."""
    at = ask(app("casualties"), "day", seed=7, per_day=12, days=2)
    drawn, asked = form(at), in_hand(at).asked
    store.save(design.Casualties("day", in_hand(at).casualty))
    quiet(at.run())
    assert f"day is in hand already, and {BEGINS}. Opening" in reopen(at, "day.toml")
    assert in_hand(at).asked == asked and form(at) == drawn == dict(seed=7, per_day=12, days=2, T1=2, T2=1, T3=0)
    reopen(at, "day.toml", tick=True)
    assert in_hand(at).asked is None and form(at)["per_day"] == len(in_hand(at).casualty) != 12


def test_every_loss_is_said_at_once_and_the_form_is_the_file_s_only_after_the_tick(streams):
    at = ask(app("casualties"), "day", seed=7, per_day=12, days=2)
    quiet(at.button(key="casualties/save it").click().run())
    one = in_hand(at)
    store.save(design.Casualties("day", one.casualty, asked=one.asked | {"seed": 8}, drawn=one.drawn),
               over=store.kept(design.Casualties("day", one.casualty)).mark)
    grid(fill(at, days=5), edited_rows={0: {"surgery_min": 999}})
    assert f"day is in hand already, and 1 figure of it is not what the file holds, {BEGINS} and {FILLED}. Opening" in (
        reopen(at, "day.toml"))
    reopen(at, "day.toml", tick=True)
    assert form(at) == dict(seed=8, per_day=12, days=2, T1=2, T2=1, T3=0) and in_hand(at).casualty == one.casualty


@pytest.mark.parametrize("filled", [{}, {"seed": 42, "per_day": 12}, {"seed": 1}])
def test_opening_a_file_that_loses_nothing_says_nothing_and_changes_nothing_in_the_form(filled, streams):
    """Nothing filled in, or figures that a list in hand was drawn from since, or figures as they were at first."""
    at = begun()
    quiet(at.button(key="casualties/save it").click().run())
    fill(at, **filled)
    if "per_day" in filled:
        ask(at, "drawn")
        quiet(at.selectbox(key="casualties/in hand").set_value("mine").run())
    before = form(at)
    assert "in hand already" not in reopen(at, "mine.toml") and not at.checkbox
    assert in_hand(at).name == "mine" and form(at) == before and before["seed"] == filled.get("seed", 1)
    assert at.selectbox(key="casualties/file").value is None  # it was opened


def test_the_form_for_a_draw_follows_rows_written_by_hand_and_keeps_what_was_filled_in():
    """Of a list that was not drawn. What a list was drawn from does not follow it."""
    at = begun()
    assert form(at) == dict(seed=1, per_day=3, days=1, T1=2, T2=1, T3=0) and len(at.dataframe[1].value) == 3
    sent(at, 0, added_rows=[WHOLE])
    assert form(at) == dict(seed=1, per_day=4, days=1, T1=2, T2=1, T3=1) and len(at.dataframe[1].value) == 4
    fill(at, per_day=30, T1=9)
    sent(at, 0, added_rows=[WHOLE], edited_rows={0: {"priority": "T3"}}, deleted_rows=[1])
    assert form(at) == dict(seed=1, per_day=30, days=1, T1=9, T2=0, T3=3) and len(at.dataframe[1].value) == 3
    go(go(at, "read"), "casualties")
    assert form(at) == dict(seed=1, per_day=30, days=1, T1=9, T2=0, T3=3)
    asked = in_hand(ask(at)).asked
    assert (asked["per_day"], asked["priority"]) == (30, {"T1": 9, "T2": 0, "T3": 3}) and len(asked["kind"]) == 3
    before = form(at)
    grid(at, added_rows=[WHOLE])
    assert form(at) == before


FIGURES = {"arrives_min", "surgery_min", "critical_care_need_min", "ward_need_min", "return_to_theatre_due_min",
           "packaging_min", "handover_min"}


def test_a_figure_that_may_be_written_in_a_grid_stands_in_a_column_of_text_with_no_limit():
    """A column of numbers drops in the browser, and says nothing of it, a whole number past 2**53 - 1, 1e5 or 1,500;
    and a fraction too, if it is of whole numbers or has a step."""
    grid = begun().dataframe[0]
    columns, frame = json.loads(grid.proto.columns), grid.value
    assert FIGURES <= {*frame.columns} and "number" not in grid.proto.columns
    assert all(columns[f] == {"label": columns[f]["label"], "alignment": "right", "type_config": {"type": "text"}}
               for f in FIGURES)
    assert all(isinstance(cell, str) for f in FIGURES for cell in frame[f].dropna())


def test_a_weight_stands_in_a_column_of_numbers_that_cuts_none_and_has_no_least_and_no_greatest():
    """What it does not take, such as 1,500, never stands in its cell: the weight that was there does, and is drawn by."""
    grid = begun().dataframe[1]
    assert json.loads(grid.proto.columns)["weight"] == {"label": "Weight", "type_config": {"type": "number"}}
    assert grid.value["weight"].dtype.kind == "f"  # and so not of whole numbers, which would drop a fraction


def test_figures_are_sorted_as_figures_wherever_a_browser_sorts():
    """It sorts no grid that rows are added to. It sorts numbers as numbers, and text from its first letter on."""
    at = app("casualties")  # with a hand case in hand, which nobody writes in
    columns, frame = json.loads(at.dataframe[0].proto.columns), at.dataframe[0].value
    assert {f for f in frame.columns if columns[f].get("type_config", {}).get("type") == "number"} == FIGURES
    assert frame["surgery_min"].tolist() == [row["surgery_min"] for row in OPENING]
    ask(sent(at, 1, edited_rows={0: {"weight": 10}, 1: {"weight": "1,500"}, 2: {"weight": 2}}), "drawn")
    assert at.dataframe[1].value["weight"].tolist() == [10, 1500, 2]  # text that a session held from before among them


def test_the_grid_of_kinds_is_never_begun_again_while_it_is_written_in_and_nothing_written_in_it_is_lost():
    """A browser begins a grid again when its key changes, and drops the cell that is being written in."""
    at, over = begun(), {}
    was = at.dataframe[1].proto.id
    for row, cells in ((0, {"weight": 10}), (1, {"weight": 7}), (1, {"surgery_min": "30 to 60"}), (2, {"weight": 1500}),
                       (0, {"weight": 7.5}), (0, {"weight": None}), (2, {"surgery_min": "45"})):
        over[row] = over.get(row, {}) | cells
        assert sent(at, 1, edited_rows=over).dataframe[1].proto.id == was
        assert weights(at)[row] == over[row].get("weight", 1)
    assert at.dataframe[1].value["surgery_min"].tolist()[1:] == ["30 to 60", "45"] and weights(at) == [None, 7, 1500]
    assert weights(go(go(at, "read"), "casualties")) == [None, 7, 1500]


@pytest.mark.parametrize("typed, wrote, needs", [
    ("1.5", "1.5", "needs a whole number, 1 or more"), ("-7", "-7", "needs a whole number, 1 or more"),
    ("about an hour", "about an hour", "needs a whole number, 1 or more"),
    ("1_5", "1_5", "needs a whole number, 1 or more"), ("0,500", "0,500", "needs a whole number, 1 or more"),
    ("59.99999999999999999", "59.99999999999999999", "needs a whole number, 1 or more"),
    ("5000000000", "5,000,000,000", "takes no figure over 1,000,000,000"),
    ("9007199254740992", "9,007,199,254,740,992", "takes no figure over 1,000,000,000"),
    ("9007199254740993", "9,007,199,254,740,993", "takes no figure over 1,000,000,000"),
    ("12345678901234567890", "12,345,678,901,234,567,890", "takes no figure over 1,000,000,000")])
@pytest.mark.parametrize("field", ["surgery_min", "arrives_min"])
def test_a_cell_typed_with_what_the_model_does_not_take_is_refused_in_words_and_is_in_the_list_as_it_was_typed(
        field, typed, wrote, needs):
    at = sent(begun(), 0, edited_rows={0: {field: typed}, 1: {field: "45"}})
    said_, needs = at.warning[0].value.replace("\\", ""), needs.replace("1 or", "0 or" if field == "arrives_min" else "1 or")
    assert f"{CASUALTY[field]}: the model {needs}" in said_ and f"You wrote {wrote}" in said_ and not at.info
    assert [row[field] for row in in_hand(at).casualty[:2]] == [read(typed), 45] and not go(at, "read").table
    assert go(at, "casualties").dataframe[0].value[field][0] == typed


def test_a_figure_typed_in_the_short_way_is_quoted_as_the_figure_it_is():
    at = sent(begun(), 0, edited_rows={0: {"surgery_min": "1e23"}})
    assert "You wrote 100,000,000,000,000,000,000,000" in at.warning[0].value.replace("\\", "") and not at.info


@pytest.mark.parametrize("weight", ["1_5", "0,500", "59.99999999999999999", 7.5, -1])
def test_a_weight_that_is_no_whole_number_is_refused_in_words_and_nothing_is_drawn(weight):
    at = ask(sent(begun(), 1, edited_rows={0: {"weight": weight}}))
    assert f"You wrote {weight}" in said(at) and in_hand(at).name == "mine"


def test_a_figure_put_right_a_blank_and_a_row_added_by_hand_reach_the_run_from_cells_of_text():
    at = sent(begun(), 0, edited_rows={0: {"surgery_min": "12345678901234567890"}})
    assert at.warning and not at.info
    row = {f: str(v) if isinstance(v, int) else v for f, v in WHOLE.items()}
    sent(at, 0, edited_rows={0: {"surgery_min": "1,500"}, 1: {"ward_need_min": " 900 "}}, added_rows=[row])
    rows = in_hand(at).casualty
    assert at.info and rows[0]["surgery_min"] == 1500 and rows[1]["ward_need_min"] == 900
    assert rows[3] == WHOLE | {"ventilated_after_surgery": False, "arrives_resuscitated": True}
    for blank in ("", None, "  "):
        sent(at, 0, edited_rows={0: {"surgery_min": blank}})
        assert "nothing is written for surgery (minutes)" in said(at) and "surgery_min" not in in_hand(at).casualty[0]


@pytest.mark.parametrize("bad", [{"seed": 2**53}, {"priority": {"T1": 10**17}}, {"kind": 10**19}])
def test_a_file_whose_specification_has_a_figure_no_box_takes_is_opened_as_a_list_and_the_page_stands(bad, streams):
    asked = stream.begun(OPENING)
    asked |= {"kind": [asked["kind"][0] | {"weight": bad["kind"]}]} if "kind" in bad else bad
    store.save(design.Casualties("big", OPENING, asked=asked, drawn="x"))
    at = opened("big.toml")  # which fails if anything is raised in the page
    assert in_hand(at).casualty == OPENING and in_hand(at).asked is None and at.info
    assert "Opened from a file. What the file said it was drawn from was left out" in said(at)
    assert in_hand(at).left in said(at) and in_hand(at).left.endswith(
        " was written there, and a whole number from 0 to 1,000,000,000 is asked for.")


def by_hand(asked: object, streams) -> AppTest:
    """The page with a file opened in it that says what its list was drawn from as a hand has written it."""
    text = dumps({"name": "x", "planner": {"asked": asked, "drawn": design.digest(OPENING)}, "casualty": OPENING})
    streams.mkdir(exist_ok=True)
    (streams / "x.toml").write_text(text, encoding="utf-8")
    return opened("x.toml")


@pytest.mark.parametrize("bad, why", [
    ({"seed": 5 * 10**9}, "Seed: no figure over 1,000,000,000 is taken. You wrote 5,000,000,000."),
    ({"per_day": 1000}, "a draw asks for 300 at the most"), ({"priority": {}}, "The mix by priority: every weight is 0"),
    ({"priority": {"T1": 0, "T2": 0, "T3": 0}}, "The mix by priority: every weight is 0"),
    ({"kind": [{"type": "x", "weight": 0}]}, "The kinds of casualty: every weight is 0"),
    ({"kind": [{"type": "x", "weight": 1, "surgery_min": {"least": 90, "greatest": 30}}]},
     "Kind 1, surgery (minutes): the least, 90, is more than the greatest, 30."),
    ({"kind": [{"type": "x", "weight": 1, "surgery_min": {"least": 1, "greatest": 3, "likeliest": 9}}]},
     "Kind 1, surgery (minutes): the likeliest, 9, is not between the least, 1, and the greatest, 3.")])
def test_a_file_whose_figures_no_draw_goes_by_is_opened_with_them_and_the_form_says_so_when_a_draw_is_asked_for(
        bad, why, streams):
    asked = stream.begun(OPENING) | {"seed": 7} | bad
    at = by_hand(asked, streams)
    assert in_hand(at).asked == asked and f"Drawn with seed {asked['seed']}." in said(at) and at.info
    assert "Asked for, and drawn" in [head.value for head in at.subheader] and "the file said" not in said(at)
    assert why not in said(at) and why in said(ask(at)) and in_hand(at).name == "x"
    assert in_hand(ask(at, "again", seed=7, per_day=12, days=2, T1=1)).name == ("x" if "kind" in bad else "again")


KIND, DRAWN = {"type": "x", "weight": 1}, {"least": 1, "greatest": 2}


@pytest.mark.parametrize("bad, why", [
    ({"seed": 10**400}, f"Seed: 1{'0' * 400} was written there"),
    ({"seed": "3"}, 'Seed: the text "3" was written there, and a whole number from 0 to 1,000,000,000 is asked for.'),
    ({"seed": " "}, "Seed: a blank was written there"),
    ({"days": 0}, "Days: 0 was written there, and a whole number from 1 to 1,000,000,000 is asked for."),
    ({"priority": {"T1": "x"}}, 'Weight of T1: the text "x" was written there'),
    ({"priority": {"T1": 10**400, "T2": 1 - 10**400}}, "Weight of T1: 1"),
    ({"priority": {"T1": 1, "T9": 2}}, "Weight of T9: 2 was written there, and no such figure is asked for."),
    ({"priority": 3}, "The mix by priority: 3 was written there, and a weight for each of T1, T2 and T3 is asked for."),
    ({"kind": []}, "The kinds of casualty: an empty list was written there"),
    ({"kind": [{"weight": 1}]}, "Kind 1, type: nothing was written there, and text is asked for."),
    ({"kind": [KIND | {"type": DRAWN}]}, "Kind 1, type: a table was written there, and text is asked for."),
    ({"kind": [KIND | {"ventilated_after_surgery": "yes"}]},
     'Kind 1, ventilated after surgery: the text "yes" was written there, and true or false is asked for.'),
    ({"kind": [KIND | {"ventilated_after_surgery": DRAWN}]}, "Kind 1, ventilated after surgery: a table was written there"),
    ({"kind": [KIND, {"type": "y"}]}, "Kind 2, weight: nothing was written there"),
    ({"kind": [KIND | {"weight": "heavy"}]}, 'Kind 1, weight: the text "heavy" was written there'),
    ({"kind": [KIND | {"surgery_min": [1, 2]}]}, "Kind 1, surgery (minutes): a list was written there"),
    ({"kind": [KIND | {"surgery_min": DRAWN | {"least": "a"}}]},
     'Kind 1, surgery (minutes), least: the text "a" was written there'),
    ({"kind": [KIND | {"<b>`x`</b>": 4}]}, "Kind 1, <b>`x`</b>: 4 was written there, and no such figure is asked for.")])
def test_a_file_whose_draw_the_form_cannot_show_is_opened_as_a_list_and_the_page_says_what_is_left_out_and_why(
        bad, why, streams):
    at = by_hand(stream.begun(OPENING) | bad, streams)
    assert in_hand(at).casualty == OPENING and in_hand(at).asked is None and at.info
    source = next(c.value for c in at.caption if "It is in hand until this page is closed" in c.value)
    assert plain(f"Opened from a file. What the file said it was drawn from was left out, because this app could not show "
                 f"it as it stood. {why}") in source
    assert "Drawn with" not in said(at) and "Asked for, and drawn" not in [head.value for head in at.subheader]
    assert in_hand(ask(at, "again", seed=7, per_day=12, days=2)).name == "again"  # from the kinds of the list itself


def test_a_file_that_says_what_it_was_drawn_from_in_no_table_at_all_is_told_of_too(streams):
    assert "The whole of it: 3 was written there, and a table is asked for." in said(by_hand(3, streams))


def test_what_was_left_out_of_a_file_is_said_until_the_file_is_saved_again_and_never_of_a_copy(streams):
    at = by_hand(stream.begun(OPENING) | {"seed": -1}, streams)
    sent(at, 0, edited_rows={0: {"surgery_min": "151"}})
    assert "Opened from a file. What the file said" in said(at) and "Seed: -1 was written there" in said(at)
    at.text_input(key="casualties/copy").set_value("second")
    quiet(at.button(key="casualties/copy it").click().run())
    assert "A copy of x. It is in hand" in said(at) and "the file said" not in said(at)
    quiet(at.selectbox(key="casualties/in hand").set_value("x").run())
    assert "Seed: -1 was written there" in said(at)  # its file says so still
    quiet(next(box for box in at.checkbox if "/over/" in box.key).check().run())
    quiet(at.button(key="casualties/save it").click().run())
    assert "Saved: streams/x.toml holds it as it is now." in said(at) and "the file said" not in said(at)
    assert in_hand(at) == store.opened("x.toml", design.Casualties) and in_hand(at).casualty[0]["surgery_min"] == 151


def test_a_list_drawn_twice_from_one_seed_is_one_list_and_read_plays_it():
    at = ask(app("casualties"), "first", seed=7, per_day=12, days=2, T3=3)
    one = in_hand(at)
    assert one.name == "first" and one.asked["priority"] == {"T1": 2, "T2": 1, "T3": 3} and len(one.casualty) > 12
    assert "Drawn with seed 7." in text(at).replace("\\", "") and [*at.table[0].value.columns] == ["asked for", "drawn"]
    assert at.table[0].value.loc["casualties"].tolist() == ["24 (12 a day for 2 days)", str(len(one.casualty))]
    ask(at, "second")
    assert in_hand(at).name == "second" and in_hand(at).casualty == one.casualty
    assert ask(at, "third", seed=8) and in_hand(at).casualty != one.casualty
    go(at, "read")
    assert f"The run played {len(in_hand(at).casualty)} casualties" in text(at).replace("\\", "")


def test_a_drawn_list_changed_by_hand_says_so_and_asked_against_drawn_tells_it_as_it_is():
    at = ask(app("casualties"), seed=7, per_day=12, days=2)
    n = len(in_hand(at).casualty)
    grid(at, deleted_rows=[0])
    assert "changed by hand since" in text(at)
    assert at.table[0].value.loc["casualties", "in the list as it is now"] == str(n - 1)


def test_asked_against_drawn_is_told_truly_when_as_many_are_drawn_as_were_asked_for():
    seed = next(n for n in range(99) if len([*stream.arrivals({"seed": n, "per_day": 3, "days": 1})]) == 3)
    at = ask(app("casualties"), seed=seed)
    assert at.table[0].value.loc["casualties"].tolist() == ["3 (3 a day for 1 day)", "3"]
    assert "There may be more casualties or fewer than were asked for" in said(at)
    assert "the shares of a short list may lie far from those asked for" in said(at) and "is not the number" not in said(at)


def test_asked_against_drawn_tells_the_levels_of_care_of_the_list_as_it_is():
    at = ask(app("casualties"), seed=7, per_day=12, days=2)
    critical = sum(row["critical_care_need_min"] > 0 for row in in_hand(at).casualty)
    cell = at.table[0].value.loc[plain("level of care: critical care"), "drawn"]
    assert cell == f"{critical}, {stream.share(critical, len(in_hand(at).casualty))}"


def test_the_form_says_whose_kinds_it_offers():
    at = begun()
    assert "The kinds are those of the list in hand" in said(at)
    ask(at, seed=7, per_day=12, days=2)
    assert "The kinds are those this list was drawn from" in said(at) and "those of the list in hand" not in said(at)
    kinds = at.dataframe[1].value
    grid(at, added_rows=[WHOLE])
    assert at.dataframe[1].value.equals(kinds) and "The kinds are those this list was drawn from" in said(at)


def test_what_is_written_for_one_kind_is_never_asked_of_another():
    """Taking one kind from the list and adding another leaves as many, with another in the third place."""
    at = sent(begun(), 1, edited_rows={2: {"weight": 50}})
    grid(at, added_rows=[WHOLE], deleted_rows=[1])
    ask(at)
    assert [(kind["type"], kind["weight"]) for kind in in_hand(at).asked["kind"]] == [
        (OPENING[0]["type"], 1), (OPENING[2]["type"], 1), ("walking", 1)]


def test_a_draw_from_an_unfinished_row_leaves_out_what_it_leaves_out_and_the_engine_names_who_lacks_it():
    at = grid(begun(), added_rows=[{"type": "unfinished", "ward_need_min": 900}, {"id": "Z"}], deleted_rows=[0, 1, 2])
    ask(at, per_day=6, T1=1)
    rows = in_hand(at).casualty
    assert in_hand(at).name == "drawn" and rows and all("surgery_min" not in row for row in rows)
    assert f"{rows[0]['id']}" in at.warning[0].value and "nothing is written for" in at.warning[0].value


def test_a_copy_of_a_drawn_list_says_both_what_it_is_a_copy_of_and_what_was_asked_for():
    at = ask(app("casualties"), "first", seed=7, per_day=12, days=2)
    grid(at, deleted_rows=[0])
    at.text_input(key="casualties/copy").set_value("second")
    quiet(at.button(key="casualties/copy it").click().run())
    assert "A copy of first. Drawn with seed 7, and changed by hand since." in said(at) and at.table
    ask(at, "third")
    assert len(in_hand(at).casualty) == len(at.session_state[store.HAND].lists["first"].casualty) + 1


def test_a_drawn_list_is_saved_and_opened_again_with_no_generator(streams, monkeypatch):
    at = ask(app("casualties"), "Day one", seed=7, per_day=12, days=2)
    quiet(at.button(key="casualties/save it").click().run())
    monkeypatch.setattr(stream, "draw", lambda spec: pytest.fail("the generator was called"))
    fresh = app("casualties")
    fresh.selectbox(key="casualties/file").set_value("Day-one.toml").run()
    quiet(fresh.button(key="casualties/open it").click().run())
    assert in_hand(fresh) == in_hand(at) and len(go(fresh, "read").table) == 3  # and it is played


@pytest.mark.parametrize("figures, why", [
    ({"per_day": 0}, "Casualties a day: 1 or more is asked for. You wrote 0."),
    ({"per_day": 151, "days": 2}, "a draw asks for 300 at the most"), ({"T1": 0, "T2": 0}, "every weight is 0"),
    ({"per_day": 1, "seed": 8}, "Nobody arrives in the time asked for"),
    ({"per_day": 1.5}, "Casualties a day: a whole number is asked for. You wrote 1.5."),
    ({"seed": 5e9}, "Seed: no figure over 1,000,000,000 is taken. You wrote 5,000,000,000."),
    ({"T2": -1}, "Weight of T2: 0 or more is asked for. You wrote -1.")])
def test_what_cannot_be_drawn_is_refused_and_the_list_in_hand_stays(figures, why):
    at = ask(app("casualties"), **figures)
    assert why in at.warning[0].value.replace("\\", "") and in_hand(at).name == "01_110"
    assert figures.items() <= form(at).items()  # each box goes on showing what was typed in it


@pytest.mark.parametrize("typed, stands, why", [
    (1.5, 1.5, "a whole number is asked for. You wrote 1.5."), (None, None, "nothing is written there."),
    (9007199254740992, 9007199254740992, "no figure over 1,000,000,000 is taken. You wrote 9,007,199,254,740,992."),
    ("a few", None, "a whole number is asked for. You wrote a few.")])  # which only a session begun before this can hold
def test_a_weight_that_no_draw_goes_by_is_declined_in_words_and_neither_dropped_nor_cut(typed, stands, why):
    at = ask(sent(app("casualties"), 1, edited_rows={1: {"weight": typed}}))
    assert f"Kind 2, weight: {why}" in at.warning[0].value.replace("\\", "")
    assert in_hand(at).name == "01_110" and weights(at) == [1, stands, 1]


def test_a_figure_turned_into_a_draw_is_drawn_and_one_that_cannot_be_read_is_named():
    at = ask(sent(app("casualties"), 1, edited_rows={1: {"surgery_min": "about an hour"}}))
    assert "Kind 2, surgery (minutes): write 45" in at.warning[0].value.replace("\\", "")
    ask(sent(at, 1, edited_rows={1: {"surgery_min": "40 to 80"}}), per_day=30, days=3)
    found = {row["surgery_min"] for row in in_hand(at).casualty if row["type"] == OPENING[1]["type"]}
    assert len(found) > 5 and min(found) >= 40 and max(found) <= 80


def test_whatever_is_written_in_the_grid_and_saved_is_opened_again_as_it_was(streams):
    at = grid(begun(), edited_rows={0: {"type": "two\u00a0words\u200b", "id": "a b"}}, added_rows=[{"type": " "}])
    quiet(at.button(key="casualties/save it").click().run())
    assert store.opened("mine.toml", design.Casualties) == in_hand(at)
    assert in_hand(at).casualty[0]["type"] == "two\u00a0words\u200b"


def test_a_list_with_every_row_taken_away_is_refused_and_there_is_no_kind_to_draw():
    at = ask(grid(begun(), deleted_rows=[0, 1, 2]))
    said = "\n".join(w.value for w in at.warning).replace("\\", "")
    assert in_hand(at).casualty == [] and not at.info and "there is none in it to draw" in said
    assert [row["id"] for row in in_hand(grid(at, added_rows=[WHOLE], deleted_rows=[0, 1, 2])).casualty] == ["D"]


def test_the_page_opened_at_its_own_address_before_the_app_has_run_is_the_app_s_page(monkeypatch):
    from streamlit.runtime.pages_manager import PagesManager
    monkeypatch.setattr(PagesManager, "uses_pages_directory", True)
    at = AppTest.from_file(str(run.ROOT / "planner" / "app.py"), default_timeout=30)
    quiet(at.switch_page("pages/casualties.py").run())
    assert at.title[0].value == "Casualties" and PagesManager.uses_pages_directory is False


def test_no_sentence_of_the_page_gives_advice_or_an_outcome():
    at = ask(app("casualties"), seed=7, per_day=12, days=2)
    said_ = text(grid(at, deleted_rows=[0])).replace("\\", "")
    said_ = re.sub(r"\*\*Capacity exceeded from minute [\d,]+\*\*", "", said_)  # which the masthead says, by ruling R26
    assert not NEVER.search(said_)
