"""The Read page, driven as a reader drives it: what it opens on, what it says of each kind of run, what it leaves
out."""

from collections import Counter
from copy import deepcopy
import json
import re
from time import process_time

import pytest
import streamlit as st
from streamlit.proto.WidgetStates_pb2 import WidgetState
from streamlit.testing.v1 import AppTest

from planner import account, chain, charts, design, run, store, words
from planner.facts import facts, growing, headline, lined, numerals, status
from planner.tests.support import (EACH_TABLE, ONE_BED, PLAYED, SENT_ON, SURGE, app, by_hand, by_table, cut, drawn,
                                   facing, go, holding, played, quiet, reading, staff_limit, staff_measured, stretches,
                                   teller, text)
from planner.tests.test_account import QUEUES
from planner.ui import tokens
from planner.ui.style import SHEET
from planner.words import plain

EXCEEDED = {case: since for case, (*_, since) in QUEUES.items() if since is not None}
STANDING = ("When a facility is overwhelmed the model shows blocking and waiting. It does not model what would then be "
            "done.")


def opened(case: str = "", **state: str) -> AppTest:
    at = app(**state)
    return chosen(at, case) if case else at


def chosen(at: AppTest, case: str) -> AppTest:
    return quiet(at.selectbox(key="read/case").set_value(case).run())


def pair(at: AppTest) -> str:
    """Which laydown the page says it plays against which casualties, on its charts, and what else both of them say."""
    titles = {json.loads(chart.proto.spec)["layout"]["title"]["text"] for chart in at.main.get("plotly_chart")}
    return " ".join(titles.pop().split("<br>")[1:]) if len(titles) == 1 else ""


def stretch(at: AppTest):
    """The list of stretches, which has a place of its own for each pair in hand."""
    return next(box for box in at.selectbox if box.key.startswith("stretch/"))


@pytest.mark.usefixtures("staff_limit")
def test_the_page_opens_on_a_finished_run_with_nothing_configured():
    at = opened()
    assert not at.exception and not at.warning and not at.error
    assert [box.value for box in at.selectbox][:3] == ["01_110", "01_110", None]
    assert at.selectbox(key="read/case").options == run.cases()
    assert pair(at) == "laydown 01_110 (1/1/0) against casualties 01_110"
    assert plain("Run complete at minute 1,440") in at.info[0].value
    assert "synthetic model output" in text(at) and STANDING in text(at)
    assert all(plain(fact) in text(at) for fact in facts(reading("01_110"), teller("01_110").names))
    where, short, staff = (t.value for t in at.table)
    assert [*where["free but wanted"]] == [570, 630, 0, 0, 0] and [*where["all states"]] == [1440] * 4 + [2880]
    assert [*where["= have × run"]] == ["= 1 × 1,440"] * 4 + ["= 2 × 1,440"]
    assert [*short.iloc[:, 0]] == [450, 360, 1320, 0, 0, 0, 0] and [*staff["present"]] == [1, 1]
    assert "working + blocked + reserved + turnaround + off + free = have × 1,440" in text(at)
    assert run.ENGINE[:12] in text(at)


@pytest.mark.parametrize("case, absent", [
    ("01_110", {"blocked", "off"}), ("r_delay", {"free but wanted"}), ("r_w01", set()),
    ("r_alone", {"blocked", "off", "free but wanted"})])
def test_every_state_is_in_the_key_and_one_the_run_does_not_have_is_said_to_be_absent(case, absent):
    items = keyed(opened(case))
    assert [*items] == [*words.STATES, "free but wanted"]
    assert {state for state, item in items.items() if "none in this run" in item} == absent


def keyed(at: AppTest) -> dict[str, str]:
    """The key to the states at the head of the lanes: each entry as it is drawn, by what it names."""
    key = at.main.get("html")[0].proto.body
    return {item.partition("<b>")[2].partition("</b>")[0]: item for item in key.split("<span>")[1:]}


@by_table
def every_case() -> dict[str, dict[str, list]]:
    """What the page shows of each case, all of them opened one after another in one sitting."""
    at, found = opened(), {}
    for case in run.cases():
        chosen(at, case)
        found[case] = {kind: [e.value for e in getattr(at, kind)]
                       for kind in ("error", "info", "warning", "caption", "markdown", "table")}
        found[case] |= {"pair": pair(at), "boxes": [box.value for box in at.selectbox][:3]}
    return found


@pytest.mark.usefixtures("staff_limit")
def test_every_case_that_writes_both_opens_and_says_in_one_box_how_it_ended():
    """A lock in red, capacity exceeded as a warning, and in blue a run that is complete: each in its own words."""
    for case in PLAYED:
        page, locked = every_case()[case], reading(case).status == "locked"
        kind = "error" if locked else "warning" if case in EXCEEDED else "info"
        assert {k: len(page[k]) for k in ("error", "warning", "info")} == {
            k: k == kind for k in ("error", "warning", "info")} and len(page["table"]) == 3, case
        head, lines = status(reading(case), teller(case))
        assert page[kind] == [f"**{plain(head)}**\n\n" + "\n".join(f"- {plain(line)}" for line in lines)], case
        assert page["boxes"] == [case, case, None], case  # the box a case is opened by does not say it is what is shown
        assert page["pair"] == " ".join(f"laydown {case} ({run.load(case)['facility']['name']}) against casualties "
                                        f"{case} {lined(reading(case))}".split()), case
    page = every_case()["l2_c_at_539"]
    for said in ("Locked at minute 929", "C (T1) has waited since minute 929 for packaging to leave",
                 "held by B and C", "The chain closes on itself"):
        assert plain(said) in page["error"][0]
    assert any("The chain closes on itself" in told for told in page["markdown"])  # and again under the chain


@pytest.mark.parametrize(**EACH_TABLE)
def test_every_case_opens_by_the_pool_table_as_it_may_stand_and_says_of_its_staff_what_is_true_by_it(
        limits, can, cannot, monkeypatch):
    """Whether staff limit or are measured, which data/pools.toml says, and says of each kind: a page has the words of
    one, and not the other's, for each by its own name. No sentence is about staff as a whole, for a surgical team that
    a casualty waited for is no staff, and a reader may take it for some (ruling R31)."""
    staff_limit(monkeypatch, **limits)
    for case in PLAYED:
        page, r = every_case()[case], reading(case)
        some = any(rows[one].waited for rows in (r.rows, r.last) for one in ("nurse", "doctor"))  # or began to, as it locked
        asked = words.CHOICES[r.record["input"]["facility"]["policy"]["admission"]]
        assert page[("error" if r.status == "locked" else "info" if r.exceeded is None else "warning")] and len(
            page["table"]) == 3, case
        said = "\n".join(line for kind in ("caption", "markdown") for line in page[kind]).replace("\\", "")
        waits = (f"a casualty can wait for {can}, and none is drawn beyond those present",
                 f": as the engine stands, a casualty can wait for {can}." if some else f"No casualty waited for {can}.")
        never = ("What is drawn above it is short", f"As the engine stands, no casualty waits for {cannot}: what is ",
                 f"surgery asks for {asked}, and no casualty waits for {cannot}")
        assert [x in said for x in (*waits, *never)] == [bool(can)] * 2 + [bool(cannot)] * 3, case
        assert ("surgery waits for the staff" in said) == (not cannot) and "a casualty back" not in said, case


@pytest.mark.usefixtures("staff_limit")
def test_the_figures_of_an_exceeded_run_are_labelled_wherever_they_stand_and_no_page_says_it_of_another():
    """Of every case: no other page has the word, so none promises what it does not show."""
    for case in PLAYED:
        page = every_case()[case]
        said = "\n".join(line for kind in ("error", "info", "warning", "caption", "markdown") for line in page[kind])
        label = f"**{plain(growing(reading(case)))}**"
        assert page["caption"].count(label) == 5 * (case in EXCEEDED), case
        assert (len(re.findall("exceeded|outran", said + page["pair"])) > 0) == (case in EXCEEDED), case
        assert "grows" not in said + page["pair"], case
        assert STANDING in said and "saturation" not in said, case
        assert "The level dashed line is those present." in said, case  # and the upright one is named at the head


@pytest.mark.parametrize("case, since", [("r_w07", 0), ("r_w14", 24)])  # in r_w07 somebody waits from the first minute
def test_the_label_stands_right_after_the_chain_each_table_and_the_facts_in_full(case, since):
    at = opened(case)
    label = f"**{plain(f'Arrivals outran the facility from minute {since}.')}**"
    for one in (stretch(at).value, [*stretches(case)][-1]):  # the chain it opens on, and another that is chosen
        shown = [*quiet(stretch(at).set_value(one).run()).main]
        after = [shown[n - 1] for n, at_it in enumerate(shown) if at_it.type == "caption" and at_it.value == label]
        assert [found.type for found in after] == ["markdown", "table", "table", "markdown", "table"]
        assert after[3].value == "\n".join(f"- {plain(x)}" for x in facts(reading(case), teller(case).names))
        waited = teller(case).chain(stretches(case)[one])[0][-1]
        assert plain(waited.head) in after[0].value and plain(waited.lines[-1]) in after[0].value


def test_a_wait_is_said_to_be_flow_and_held_to_no_standard_once_under_the_lanes():
    at = opened()
    shown, flow = [*at.main], ("Waits are flow in a model: they are not a clinical result and are measured against no "
                               "time standard.")
    lanes = next(n for n, one in enumerate(shown) if one.type == "plotly_chart")
    assert shown[lanes + 1].type == "caption" and shown[lanes + 1].value.startswith(f"{flow} A lane is a pool")
    assert text(at).count(flow) == 1


def test_a_case_that_writes_no_laydown_says_why_not_and_what_was_in_hand_stays_and_is_said_to_be_what_is_shown():
    before, others = "", []
    for case in run.cases():
        page = every_case()[case]
        if case not in PLAYED:
            others.append(case)
            sentence, *told = page["warning"]
            assert told == [w for w in every_case()[before]["warning"] if "in hand still" not in w]
            assert plain(f"The hand case {case} writes no laydown") in sentence and "in hand still" in sentence
            assert plain(run.refusal(run.load(case))) in "\n".join(page["caption"])
            assert page["boxes"] == every_case()[before]["boxes"] and page["pair"] == every_case()[before]["pair"]
            assert case not in page["pair"]
        else:
            before = case
    assert len(others) == 6


@pytest.mark.parametrize(**EACH_TABLE)
def test_the_line_under_the_account_lists_all_that_stood_free_but_wanted_staff_among_it_where_they_limit(
        limits, can, cannot, monkeypatch):
    """In every case, by the count by hand. What was lacking is told in the same minutes, parts that together cover
    it."""
    staff_limit(monkeypatch, **limits)
    for case in PLAYED:
        line, = [m for m in every_case()[case]["markdown"] if m.startswith("Free but wanted is part of free: ")]
        line, names = re.sub(r"\\(.)", r"\1", line), teller(case).names  # as it is read, its marks no longer escaped
        wanted = {r: n for r, n in by_hand(case)["wanted"].items() if n}
        assert ("none in this run" in line) == (not wanted), case
        for r, n in wanted.items():
            _, found, rest = line.partition(f"{names.of(r)}, {names.minutes(r, n)}, for want of ")
            parts = [float(part.replace(",", "")) for part in re.findall(r"\(([\d,.]+)\)", rest.partition(";")[0])]
            assert found and max(parts) - 0.01 <= n / names.scale[r] <= sum(parts) + 0.01, (case, r)


def test_a_laydown_is_read_against_other_casualties_than_its_own():
    at = chosen(opened(), "s0_110_two_bays")
    quiet(at.selectbox(key="read/laydown").set_value("01_110").run())
    assert pair(at) == "laydown 01_110 (1/1/0) against casualties s0_110_two_bays"
    raw = run.world("", run.load("01_110")["facility"], "x", run.load("s0_110_two_bays")["casualty"])
    assert plain(f"minute {run.play(raw)['until']:,}") in at.info[0].value
    quiet(at.selectbox(key="read/casualties").set_value("01_110").run())
    assert pair(at) == "laydown 01_110 (1/1/0) against casualties 01_110"


def test_a_pair_the_engine_does_not_play_is_said_in_a_planner_s_words_and_no_earlier_result_is_shown():
    at = chosen(opened("r_w05"), "01_110")
    quiet(at.selectbox(key="read/laydown").set_value("r_w05").run())
    raw = run.world("", run.load("r_w05")["facility"], "x", run.load("01_110")["casualty"])
    assert "Casualty A is ventilated after surgery" in at.warning[0].value
    assert plain(run.refusal(raw)) == plain("A unsupported ventilation") and "A unsupported ventilation" in text(at)
    assert not at.info and not at.table and not at.subheader and not at.main.get("plotly_chart")
    assert [box.key for box in at.selectbox] == ["read/laydown", "read/casualties", "read/case"]


def test_a_stretch_chosen_from_the_list_tells_its_own_chain():
    at = opened()
    assert stretch(at).value == "wanted/team//150" and len(stretch(at).options) == len(stretches("01_110"))
    for one in ("wanted/table//660", "waiting/C//60"):
        quiet(stretch(at).set_value(one).run())
        assert not at.warning
        for link in teller("01_110").chain(stretches("01_110")[one])[0]:
            assert plain(link.head) in text(at) and all(plain(line) in text(at) for line in link.lines)
    assert plain("turnaround to 180)") in text(at) and plain("turnaround to 930") not in text(at)


def test_a_stretch_set_by_a_click_is_the_one_told_and_the_one_ringed():
    """A click on the chart sets the list's value, as is done here. Which stretch it sets is chain.picked's to say."""
    at = opened()
    at.session_state[stretch(at).key] = "wanted/table//180"
    quiet(at.run())
    assert stretch(at).value == "wanted/table//180"
    ring, = json.loads(at.main.get("plotly_chart")[0].proto.spec)["layout"]["shapes"]
    assert (ring["x0"], ring["x1"]) == (180, 480) and plain("itu bay: none free") in text(at)


@pytest.mark.parametrize("mark, stretch_, said", [
    (["free", "bay", "", 1290, 1440], "wanted/team//150", True), (["working", "vent", "A", 150, 450], "wanted/team//150", True),
    (["wanted", "table", "", 180, 480], "wanted/table//180", False)])
def test_a_click_on_what_held_nobody_up_says_that_of_it_alone_and_leaves_the_stretch_as_it_was(mark, stretch_, said):
    at = opened()
    states = at._tree.get_widget_states()
    states.widgets.append(WidgetState(id=at.main.get("plotly_chart")[0].proto.id, string_value=json.dumps(
        {"selection": {"points": [{"customdata": [*mark, "its words"]}], "point_indices": [0], "box": [], "lasso": []}})))
    quiet(at._run(states, 30))
    assert stretch(at).value == stretch_ and [one.value for one in at.toast] == [
        "What you clicked held nobody up, so the stretch shown is the one shown before."] * said


def test_a_stretch_the_run_no_longer_has_gives_way_to_the_opening_one():
    at = opened(**{stretch(opened()).key: "wanted/pump//180"})  # as when a figure is changed on the other page
    assert stretch(at).value == "wanted/team//150"


@pytest.mark.usefixtures("staff_limit")
def test_the_staff_table_counts_the_minutes_casualties_waited_for_them_as_the_record_has_them():
    at = opened("r_half")
    waited = at.table[2].value["casualty-minutes waited for them"]
    assert dict(waited) == {"nurse": 120, "doctor": 0} and by_hand("r_half")["waited"]["nurse"] == 120


@pytest.mark.parametrize("limits, columns, never, waits", [
    (dict(nurse=False, doctor=False), [], "As the engine stands, no casualty waits for a nurse or a doctor", ""),
    (dict(nurse=False), ["casualty-minutes waited for them"], "No casualty waited for a doctor. As the engine stands, "
     "no casualty waits for a nurse", " As the engine stands, a casualty can wait for a doctor, and none is drawn "
     "beyond those present: the last column counts those waits.")])
def test_staff_drawn_beyond_those_present_are_told_as_a_load_and_as_the_engine_counts_them(
        limits, columns, never, waits, monkeypatch):
    """l1, two bays and one nurse, played as if she were measured, and the doctor with her or not: 4,050 points in all are
    drawn beyond her 60, half a person at the most, and nobody waits for her."""
    staff_measured(monkeypatch, **limits)
    at = opened("l1_two_bays_one_nurse")
    said, staff = said_of(at), at.table[2].value
    assert not at.error and plain("Run complete at minute 990.") in at.info[0].value
    assert [*staff.columns] == ["present", "person-minutes drawn", "most drawn at once", "drawn beyond those present",
                                "person-minutes short", "unit-minutes short", *columns]
    assert [*staff.loc["nurse"]][:6] == [1, 585, 1.5, 0.5, 67.5, 4050] and not any(staff.loc["doctor"][3:])
    assert (f"Most staff drawn at once: nurse 1.5 of 1 present and doctor 0.5 of 1 present. {never}: what is drawn "
            "beyond those present is counted as short.") in said
    assert ("turnaround + off + free − short = have × 990 minutes, the length of the run. Short is what was drawn of "
            "staff beyond those present.") in said
    assert f"The level dashed line is those present. What is drawn above it is short.{waits}" in [
        c.value for c in at.caption]
    assert "admission after surgery asks for the staff needed at that moment" in said
    assert "fit to move and what that waits for is free" in said


def test_a_surgical_team_has_its_lane_and_its_row_among_the_things_and_nothing_said_of_staff_covers_it():
    """Ruling R31. Casualties of l1 wait 360 minutes short of a surgical team, and none for a nurse or a doctor."""
    at = opened("l1_two_bays_one_nurse")
    where, short, staff = (t.value for t in at.table)
    assert [*where.index] == ["table", "surgical team", "itu bay", "ventilator", "ambulance"]
    assert short.loc["surgical team"].tolist() == [360] and [*staff.index] == ["nurse", "doctor"]
    lanes, load = map(json.dumps, figures(at))
    assert "surgical team" in lanes and "surgical team" not in load
    assert "360 short of surgical team" in said_of(at) and "no casualty waits for a nurse or a doctor" in said_of(at)
    assert not [line for line in said_of(at).splitlines() if re.search("staff", line, re.I) and "team" in line]


def test_the_page_says_that_lanes_are_pools_and_when_there_is_no_chain_to_show():
    at = opened("r_alone")
    assert "A lane is a pool, not a bed or a vehicle" in text(at) and "drawing convention" in text(at)
    assert "Nothing was held up in this run" in text(at) and "Free but wanted is part of free: none" in text(at)


def test_a_record_that_does_not_add_up_shows_no_figure(monkeypatch):
    record = deepcopy(played("01_110")[1])
    record["events"][1]["changes"][0][2] = 2  # one more table than there is
    monkeypatch.setattr(run, "play", lambda raw: record)
    st.cache_data.clear()
    st.cache_resource.clear()
    try:
        at = opened()
        assert "does not add up" in at.error[0].value and not at.exception
        assert not at.info and not at.table and not at.main.get("plotly_chart")
    finally:
        st.cache_data.clear()
        st.cache_resource.clear()


def test_a_name_in_a_case_file_is_shown_as_it_is_written(monkeypatch):
    raw = deepcopy(played("r_delay")[0])
    raw["facility"]["platform"][0]["name"] = "**van** <b>1</b> :red[x] $x$"
    monkeypatch.setattr(run, "load", lambda name: raw)
    monkeypatch.setattr(run, "assumed", lambda name: {})
    at = opened("r_delay")
    assert plain("**van** <b>1</b> :red[x] $x$") in text(at) and "**van**" not in text(at)
    assert not at.exception and plain("**van** <b>1</b> :red[x] $x$") in at.table[0].value.index


def test_the_read_page_is_found_by_its_own_name():
    assert go(opened(), "read").title[0].value == "What each resource did"


def test_the_account_of_a_run_cut_short_is_said_to_be_for_the_minutes_it_is_read_for_and_not_for_its_length(monkeypatch):
    assert plain("= have × 1,440 minutes, the length of the run.").replace("\\", "") in said_of(opened("01_110"))
    monkeypatch.setattr(store, "record", lambda raw: cut("01_110", 100)[0])
    st.cache_resource.clear()  # where the run is kept as it was read above
    try:
        told = said_of(opened("01_110"))
    finally:
        st.cache_resource.clear()
    assert "= have × 100 minutes, which the run is read for." in told and "length of the run" not in told


def said_of(at: AppTest) -> str:
    return text(at).replace("\\", "")


def test_the_page_says_for_whom_free_but_wanted_is_counted_under_its_headline_and_beside_each_figure_of_it():
    at = opened("01_110")
    assert said_of(at).lower().count(words.TOGETHER) == 3 and words.TOGETHER in words.wanted()
    assert "Free but wanted is part of free: table, 570 unit-minutes" in said_of(at)


# ---- a ward, and a laydown without one kind of place or another


def test_a_ward_has_its_lane_and_the_time_above_its_beds_is_marked_as_surge_in_the_lanes_and_in_the_account():
    """13_ward_surge: W and B are both in the ward of one bed from 300 to 435 (ruling R25). It is a part of the time they
    are treated in, so the states of the account go on summing to what there is times the length of the run."""
    at = opened(SURGE)
    lanes, _ = figures(at)
    strip, = (one for one in lanes["data"] if one["name"] == "surge")
    assert (strip["base"], strip["x"]) == ([300], [135]) and "ward<br>1 bed, 1 surge" in lanes["layout"]["yaxis"]["ticktext"]
    assert "none in this run" not in keyed(at)["surge"] and words.STRIP in said_of(at)
    where = at.table[0].value
    assert dict(where["surge"]) == dict.fromkeys(where.index, 0) | {"ward": 135}
    assert [*where["all states"]] == [have * 1095 for have in where["have"]] and where["blocked"].sum() == 0
    assert "Surge is part of working and blocked: ward, 135 unit-minutes beyond its 1 bed." in said_of(at)
    assert words.OVER_BEDS in " ".join(one.proto.body for one in at.main.get("html"))  # in what each state means


def test_a_ward_never_fuller_than_its_beds_is_said_to_be_so_and_a_page_with_no_ward_has_no_word_of_surge():
    at = opened(ONE_BED)
    assert "none in this run" in keyed(at)["surge"] and words.STRIP not in said_of(at)  # and has no strip to be read
    assert "surge" not in {one["name"] for one in figures(at)[0]["data"]} and "ward" in figures(at)[0]["layout"]["yaxis"][
        "ticktext"]
    assert "ward, none beyond its 1 bed." in said_of(at) and at.table[0].value["surge"].sum() == 0
    for case in PLAYED:
        page = every_case()[case]
        said = "\n".join([*page["caption"], *page["markdown"], *(str([*one.columns]) for one in page["table"])])
        assert bool(re.search(r"\bsurge\b", said, re.I)) == ("ward" in reading(case).have) == (case in (ONE_BED, SURGE)), case


def test_a_bay_that_a_full_ward_blocks_is_shown_so_with_the_ward_at_the_head_of_its_chain():
    """12_ward_one_bed, as a planner reads it: the bay's lane, its row in the account, and the stretch chosen from the
    list or by a click on it, which sets the list. What each box says is held in test_chain."""
    at = opened(ONE_BED)
    bay, = (one for one in figures(at)[0]["data"] if one["name"] == "blocked")
    assert (bay["base"], bay["x"], bay["text"]) == ([300], [165], ["B"])
    assert at.table[0].value.loc["itu bay", "blocked"] == 165
    quiet(stretch(at).set_value("blocked/bay/B/300").run())
    boxes = [one.value.replace("\\", "") for one in at.markdown if "none free**" in one.value or "→" in one.value]
    assert [box.partition("\n")[0] for box in boxes] == [
        "**ward: none free**", "**→ itu bay: blocked**", "**→ B (T1) and C (T2) waited**"]
    ring, = json.loads(at.main.get("plotly_chart")[0].proto.spec)["layout"]["shapes"]
    assert (ring["x0"], ring["x1"]) == (300, 465)


def test_a_laydown_that_has_no_staff_is_read_and_said_to_have_none():
    """A theatre alone, by a route that its file writes out."""
    at = opened(SURGE)  # of whose casualties none is ventilated, for which a place is needed that has the staff for it
    at.session_state[store.HAND].put(design.Laydown("tent", holding("theatre") | {"route": SENT_ON}))
    at = quiet(at.run())
    assert not at.warning and not at.error and "Run complete" in at.info[0].value
    assert [*at.table[0].value.index] == ["table", "surgical team", "ambulance"] and len(at.table) == len(figures(at)) + 1 == 2
    assert said_of(at).count(words.UNSTAFFED) == 2 and "nurse" not in "".join(map(json.dumps, figures(at)))


# ---- a day's stream


def streamed(per_day: int, case: str = "") -> AppTest:
    """The page with two days of casualties in hand, drawn from the opening case's list."""
    at = opened(case)
    at.session_state[store.HAND].put(design.Casualties("stream", drawn(1, per_day, 2)))
    return quiet(at.run())


def figures(at: AppTest) -> list[dict]:
    return [json.loads(chart.proto.spec) for chart in at.main.get("plotly_chart")]


def test_a_day_s_stream_is_drawn_whole_and_under_it_the_stretch_that_is_chosen():
    at, small = streamed(25), opened()
    whole, part, staff = figures(at)
    assert len(figures(small)) == 2 and "cut into intervals of" not in text(small) and "Minutes " not in text(small)
    assert "too many waits or blocks here for each to be drawn, so time is cut into intervals of 240 minutes" in text(at)
    under = [x.value for x in at.caption if "The letters in a block" in x.value or "A lane is a pool" in x.value]
    assert text(at).count("A lane is a pool") == 1
    assert ["The height of a bar under Casualties waiting" in x for x in under] == [True, False]
    assert ["The letters in a block" in x for x in under] == [False, True]
    assert "click a bar on either chart." in stretch(at).label and "or a wait on the chart." in stretch(small).label
    found = facing(*drawn(1, 25, 2)).found
    for _ in range(2):
        s = next(s for s in found if s.id == stretch(at).value)
        said = f"Minutes {max(0, s.start - max(60, (s.end - s.start) // 4)):,} to "
        assert said in figures(at)[1]["layout"]["title"]["text"] and said in at.main.get("plotly_chart")[1].proto.alt
        ring, = (x for x in figures(at)[1]["layout"]["shapes"] if x["type"] == "rect" and x.get("name") != "lane")
        assert (ring["x0"], ring["x1"]) == (s.start, s.end) and figures(at)[0]["layout"]["xaxis"] == whole["layout"]["xaxis"]
        quiet(stretch(at).set_value(next(o.id for o in found if o.end < s.start or o.start > s.end)).run())
    assert figures(at)[1]["layout"]["xaxis"] != part["layout"]["xaxis"] and at.main.get("plotly_chart")[0].proto.alt


def test_under_a_stretch_drawn_by_shares_of_its_own_minutes_the_page_says_how_long_its_intervals_are():
    t = facing(*drawn(1, 100, 2))
    things = charts.lanes_of(t.reading, t.names)
    long, step = next((s, part.step) for s in sorted(t.found, key=lambda s: s.end - s.start)[::25]
                      if (part := charts.near(t.reading, things, s)).step)
    at = streamed(100)
    quiet(stretch(at).set_value(long.id).run())
    whole, own = (x.value for x in at.caption if "cut into intervals of" in x.value)
    assert f"cut into intervals of {step:,} minutes" in own and "under Casualties waiting" not in own
    assert "cut into intervals of" in whole and f"intervals of {step:,} minutes" not in whole


def test_a_run_is_read_once_whatever_is_looked_at_and_on_whichever_page(monkeypatch):
    st.cache_resource.clear()
    found = facing(*drawn(1, 25, 2), case="s0_110_two_bays").found
    read, told_, times = account.read, chain.Teller.waited, Counter()
    monkeypatch.setattr(account, "read", lambda *given: times.update(["read"]) or read(*given))
    monkeypatch.setattr(chain.Teller, "waited", lambda *given: times.update(["chain"]) or told_(*given))
    at = streamed(25, "s0_110_two_bays")
    first, before = stretch(at).value, Counter(times)
    other = next(s.id for s in found if s.id != first)
    quiet(stretch(at).set_value(other).run())
    assert times - before == {"chain": 1}
    quiet(stretch(at).set_value(first).run())
    assert times - before == {"chain": 1}
    go(at, "compare")  # which reads the two runs it has not seen, or fewer
    after = Counter(times)
    go(at, "read"), go(at, "compare")
    assert times == after and (after - before)["read"] == len(at.multiselect(key="compare/laydowns").value) - 1


@pytest.mark.parametrize("case", ["01_110", "r_w14"])
def test_a_day_s_stream_is_read_told_and_drawn_well_within_the_time_a_planner_waits(case):
    """220 casualties. Loosely: on the machine this was written on, half a second in all and a tenth to a chain, the one
    the page opens on, of 80 casualties over 50,000 minutes, among them."""
    raw = run.load(case) | {"casualty": drawn(1, 110, 2)}
    record, have = run.play(raw), run.capacities(raw)
    begun = process_time()
    t = chain.Teller(account.read(record, have, run.measured()), words.names(run.pools(), raw["facility"]))
    charts.lanes(t.reading, t.names, "", t.found[0])
    charts.staff(t.reading, t.names, "")
    assert len(raw["casualty"]) > 200 and process_time() - begun < 3
    for s in [chain.opening(t.reading, t.found), *t.found[::60]]:
        begun = process_time()
        t.chain(s)
        assert process_time() - begun < 0.4, s


def test_of_a_long_run_in_which_nobody_waited_nothing_is_explained_that_is_not_drawn():
    at, one = opened(), next(c for c in run.load("01_110")["casualty"] if c["id"] == "B")
    at.session_state[store.HAND].put(design.Casualties("apart", [
        one | {"id": f"{n:02}", "arrives_min": 3000 * n} for n in range(70)]))
    at = quiet(at.run())
    said, = (x.value for x in at.caption if "A lane is a pool" in x.value)
    assert "cut into intervals of" in said and "Casualties waiting" not in said and "letters in a block" not in said
    assert "<b>Nobody waited</b>" in [x["text"] for x in figures(at)[0]["layout"]["annotations"]]


def test_every_table_is_given_the_width_of_the_page_whatever_its_figures_come_to(monkeypatch):
    """At 340 pixels the last digits of a long run's waits were cut through, and at 1,000 the figures of a third laydown.
    A table takes no more than it needs. If the page is laid out otherwise, the tables go with it."""
    assert f"max-width: {tokens.WIDTH}px; padding: 0 {tokens.PAGE}px" in SHEET
    given, table = [], st.table
    monkeypatch.setattr(st, "table", lambda *of, **how: given.append(how["width"]) or table(*of, **how))
    at = streamed(25)
    assert len(given) > 5 and {*given} == {tokens.WIDTH - 2 * tokens.PAGE}
    given.clear()
    monkeypatch.setattr(tokens, "WIDTH", tokens.WIDTH + 100)
    monkeypatch.setattr(tokens, "PAGE", tokens.PAGE + 10)
    at.session_state[store.HAND].put(design.Laydown(SURGE, run.load(SURGE)["facility"], own=True))
    go(at, "compare")
    assert len(given) > 3 and {*given} == {tokens.WIDTH - 2 * tokens.PAGE}


# ---- the head of the page


def test_the_page_leads_with_one_sentence_four_numerals_and_then_how_the_run_ended():
    at = opened()
    r, names = reading("01_110"), teller("01_110").names
    shown = [one for one in at.main if one.type in ("markdown", "info", "plotly_chart")][2:]  # after the masthead
    assert shown[0].value == plain(headline(r, names)[0])
    assert [one.value for one in shown[1:5]] == [f"**{plain(n)}** {plain(line)}" for n, line in numerals(r, names)]
    assert [one.type for one in shown[5:7]] == ["info", "plotly_chart"]


@pytest.mark.usefixtures("staff_limit")
def test_a_lock_is_said_before_anything_else():
    at = opened("l2_c_at_539")
    assert [one.type for one in at.main if one.type in ("markdown", "error")][:4] == [
        "markdown", "markdown", "error", "markdown"]
    assert "Locked at minute 929, 2 waiting" in said_of(at)


@pytest.mark.parametrize("page", ["read", "laydown", "casualties", "compare"])
def test_every_page_has_the_masthead_with_what_is_in_hand_and_how_it_stands_and_the_one_line_under_it_once(page):
    at = go(opened(), page)
    assert [one.proto.label for one in at.main.get("page_link")] == ["Read", "Laydown", "Casualties", "Compare"]
    assert at.markdown[0].value == "HAELU-lite" and at.markdown[1].value.replace("\\", "") == (
        "01_110 (1/1/0) against 01_110 · **Run complete at minute 1,440**")
    assert at.caption[0].value == words.SYNTHETIC and text(at).count(words.SYNTHETIC) == 1


def test_a_bar_of_shares_says_the_figures_the_table_does_and_they_fill_it():
    at = opened()
    bars = next(one.proto.body for one in at.main.get("html") if "ui-bars" in one.proto.body)
    assert 'aria-label="table: working 360, turnaround 90, free but wanted 570, free 420"' in bars
    for bar in bars.split("ui-bar\"")[1:]:
        assert sum(map(float, re.findall(r"width:([\d.]+)%", bar))) == pytest.approx(100, abs=0.01)
