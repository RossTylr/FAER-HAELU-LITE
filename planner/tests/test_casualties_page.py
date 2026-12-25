"""The Casualties page, driven as a planner drives it: copied, changed in the grid, drawn, saved, opened, and read."""

import pytest
from streamlit.testing.v1 import AppTest

from planner import design, run, store, stream
from planner.tests.support import app, go, quiet, sent, text
from planner.tests.test_facts import NEVER
from planner.words import plain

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
    assert press != "save" or store.recalled("mine.toml").casualty == written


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
    assert in_hand(at).casualty == OPENING and at.dataframe[0].value["surgery_min"][0] == OPENING[0]["surgery_min"]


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
    assert "Saved" in text(at) and store.recalled("mine.toml") == in_hand(at)
    grid(at, edited_rows={0: {"surgery_min": 90}})
    assert "holds a list of the same name, mine, that is not the same as this one. Saving this one replaces it." in said(at)


def test_a_list_drawn_under_the_name_of_one_in_a_file_is_not_taken_for_a_later_state_of_it(streams):
    first = ask(app("casualties"), "day", seed=1, per_day=5)
    quiet(first.button(key="casualties/save it").click().run())
    at = ask(app("casualties"), "day", seed=2, per_day=9, days=3)
    assert "a list of the same name, day, that is not the same as this one" in said(at) and "saved before" not in said(at)
    quiet(at.button(key="casualties/save it").click().run())
    assert store.recalled("day.toml") == in_hand(first)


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
    assert at.dataframe[1].value["weight"].tolist() == [1, 5, 1] and at.dataframe[1].value["surgery_min"][2] == "40 to 80"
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


def test_a_list_put_in_hand_anew_under_the_same_name_has_a_form_of_its_own(streams):
    at = begun()
    quiet(at.button(key="casualties/save it").click().run())
    before = filled_in(at)
    quiet(next(b for b in at.number_input if b.key.endswith("/seed")).set_value(42).run())
    quiet(at.selectbox(key="casualties/file").set_value("mine.toml").run())
    quiet(at.button(key="casualties/open it").click().run())
    assert in_hand(at).name == "mine" and filled_in(at) == before and before[0] != 42


@pytest.mark.parametrize("bad", [{"seed": 2**53}, {"priority": {"T1": 10**17}}, {"kind": 10**19}])
def test_a_file_whose_specification_has_a_figure_no_box_takes_is_opened_as_a_list_and_the_page_stands(bad, streams):
    asked = stream.begun(OPENING)
    asked |= {"kind": [asked["kind"][0] | {"weight": bad["kind"]}]} if "kind" in bad else bad
    store.save(design.Casualties("big", OPENING, asked=asked, drawn="x"))
    at = opened("big.toml")  # which fails if anything is raised in the page
    assert in_hand(at).casualty == OPENING and in_hand(at).asked is None and at.info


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
    ({"per_day": 101, "days": 2}, "a draw asks for 200 at the most"), ({"T1": 0, "T2": 0}, "every weight is 0"),
    ({"per_day": 1, "seed": 8}, "Nobody arrives in the time asked for")])
def test_what_cannot_be_drawn_is_refused_and_the_list_in_hand_stays(figures, why):
    at = ask(app("casualties"), **figures)
    assert why in at.warning[0].value.replace("\\", "") and in_hand(at).name == "01_110"


def test_a_figure_turned_into_a_draw_is_drawn_and_one_that_cannot_be_read_is_named():
    at = ask(sent(app("casualties"), 1, edited_rows={1: {"surgery_min": "about an hour"}}))
    assert "Kind 2, surgery (minutes): write 45" in at.warning[0].value.replace("\\", "")
    ask(sent(at, 1, edited_rows={1: {"surgery_min": "40 to 80"}}), per_day=30, days=3)
    found = {row["surgery_min"] for row in in_hand(at).casualty if row["type"] == OPENING[1]["type"]}
    assert len(found) > 5 and min(found) >= 40 and max(found) <= 80


def test_whatever_is_written_in_the_grid_and_saved_is_opened_again_as_it_was(streams):
    at = grid(begun(), edited_rows={0: {"type": "two\u00a0words\u200b", "id": "a b"}}, added_rows=[{"type": " "}])
    quiet(at.button(key="casualties/save it").click().run())
    assert store.recalled("mine.toml") == in_hand(at) and in_hand(at).casualty[0]["type"] == "two\u00a0words\u200b"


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
    assert not NEVER.search(text(grid(at, deleted_rows=[0])))
