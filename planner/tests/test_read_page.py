"""The Read page, driven as a reader drives it: what it opens on, what it says of each kind of run, what it leaves
out."""

from copy import deepcopy
from functools import cache
import json
import re

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from planner import run, store, words
from planner.facts import facts, growing, lined, status
from planner.tests.support import LOCKED, PLAYED, app, by_hand, cut, go, played, quiet, reading, stretches, teller, text
from planner.tests.test_account import QUEUES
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


@pytest.mark.parametrize("case, absent", [("01_110", {"blocked", "off"}), ("r_delay", set()),
                                          ("r_alone", {"blocked", "off", "free but wanted"})])
def test_every_state_is_in_the_key_and_one_the_run_does_not_have_is_said_to_be_absent(case, absent):
    key = opened(case).main.get("html")[0].proto.body
    items = {item.partition("<b>")[2].partition("</b>")[0]: item for item in key.split("<span>")[1:]}
    assert [*items] == [*words.STATES, "free but wanted"]
    assert {state for state, item in items.items() if "none in this run" in item} == absent


@cache
def every_case() -> dict[str, dict[str, list]]:
    """What the page shows of each case, all of them opened one after another in one sitting."""
    at, found = opened(), {}
    for case in run.cases():
        chosen(at, case)
        found[case] = {kind: [e.value for e in getattr(at, kind)]
                       for kind in ("error", "info", "warning", "caption", "markdown", "table")}
        found[case] |= {"pair": pair(at), "boxes": [box.value for box in at.selectbox][:3]}
    return found


def test_every_case_that_writes_both_opens_and_says_in_one_box_how_it_ended():
    """A lock in red, capacity exceeded as a warning, and in blue a run that is complete: each in its own words."""
    for case in PLAYED:
        page, kind = every_case()[case], "error" if case in LOCKED else "warning" if case in EXCEEDED else "info"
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


def test_the_figures_of_an_exceeded_run_are_labelled_wherever_they_stand_and_no_page_says_it_of_another():
    """Of every case: no other page has the word, so none promises what it does not show."""
    for case in PLAYED:
        page = every_case()[case]
        said = "\n".join(line for kind in ("error", "info", "warning", "caption", "markdown") for line in page[kind])
        label = f"**{plain(growing(reading(case)))}**"
        assert page["caption"].count(label) == 5 * (case in EXCEEDED), case
        assert (len(re.findall("exceeded|only grows", said + page["pair"])) > 0) == (case in EXCEEDED), case
        assert STANDING in said and "saturation" not in said, case
        assert "The level dashed line is those present." in said, case  # and the upright one is named at the head


@pytest.mark.parametrize("case, since", [("r_w07", 0), ("r_w14", 24)])  # in r_w07 somebody waits from the first minute
def test_the_label_stands_right_after_the_facts_the_chain_and_each_table(case, since):
    at = opened(case)
    label = f"**{plain(f'Figures after minute {since} are those of a queue that only grows.')}**"
    for one in (stretch(at).value, [*stretches(case)][-1]):  # the chain it opens on, and another that is chosen
        shown = [*quiet(stretch(at).set_value(one).run()).main]
        after = [shown[n - 1] for n, at_it in enumerate(shown) if at_it.type == "caption" and at_it.value == label]
        assert [found.type for found in after] == ["markdown", "markdown", "table", "table", "table"]
        assert after[0].value == "\n".join(f"- {plain(x)}" for x in facts(reading(case), teller(case).names))
        waited = teller(case).chain(stretches(case)[one])[0][-1]
        assert plain(waited.head) in after[1].value and plain(waited.lines[-1]) in after[1].value


def test_a_wait_is_said_to_be_flow_and_held_to_no_standard_under_the_lanes_and_by_the_table_of_waits():
    at = opened()
    shown, flow = [*at.main], ("Waits are flow in a model: they are not a clinical result and are measured against no "
                               "time standard.")
    lanes = next(n for n, one in enumerate(shown) if one.type == "plotly_chart")
    assert shown[lanes + 1].type == "caption" and shown[lanes + 1].value.startswith(f"{flow} A lane is a pool")
    short = next(n for n, one in enumerate(shown) if one.type == "table" and "itu bay" in one.value.index
                 and len(one.value.columns) == 1)
    assert flow in shown[short + 1].value and text(at).count(flow) == 2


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


def test_the_line_under_the_account_lists_all_that_stood_free_but_wanted_staff_among_it():
    """In every case, by the count by hand. What was lacking is told in the same minutes, parts that together cover
    it."""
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


def test_a_stretch_the_run_no_longer_has_gives_way_to_the_opening_one():
    at = opened(**{stretch(opened()).key: "wanted/pump//180"})  # as when a figure is changed on the other page
    assert stretch(at).value == "wanted/team//150"


def test_the_staff_table_counts_the_minutes_casualties_waited_for_them_as_the_record_has_them():
    at = opened("r_half")
    waited = at.table[2].value["casualty-minutes waited for them"]
    assert dict(waited) == {"nurse": 120, "doctor": 0} and by_hand("r_half")["waited"]["nurse"] == 120


def test_the_page_says_that_lanes_are_pools_and_when_there_is_no_chain_to_show():
    at = opened("r_alone")
    assert "A lane is a pool, not a bed or a vehicle" in text(at) and "drawing convention" in text(at)
    assert "Nothing was held up in this run" in text(at) and "Free but wanted is part of free: none" in text(at)


def test_a_record_that_does_not_add_up_shows_no_figure(monkeypatch):
    record = deepcopy(played("01_110")[1])
    record["events"][1]["changes"][0][2] = 2  # one more table than there is
    monkeypatch.setattr(run, "play", lambda raw: record)
    st.cache_data.clear()
    try:
        at = opened()
        assert "does not add up" in at.error[0].value and not at.exception
        assert not at.info and not at.table and not at.main.get("plotly_chart")
    finally:
        st.cache_data.clear()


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
    told = said_of(opened("01_110"))
    assert "= have × 100 minutes, which the run is read for." in told and "length of the run" not in told


def said_of(at: AppTest) -> str:
    return text(at).replace("\\", "")


def test_the_page_says_for_whom_free_but_wanted_is_counted_in_its_key_and_beside_each_figure_of_it():
    at = opened("01_110")
    assert said_of(at).lower().count(words.TOGETHER) == 2 and words.TOGETHER in words.WANTED_MEANS
    assert "Free but wanted is part of free: table, 570 unit-minutes" in said_of(at)
