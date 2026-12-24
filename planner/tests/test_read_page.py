"""The Read page, driven as a reader drives it: what it opens on, what it says of each kind of run, what it leaves
out."""

from copy import deepcopy
from functools import cache
import json
import re

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from planner import run, words
from planner.facts import facts
from planner.tests.support import LOCKED, PLAYED, by_hand, played, reading, stretches, teller
from planner.words import plain


def opened(case: str = "", **state: str) -> AppTest:
    at = AppTest.from_file(str(run.ROOT / "planner" / "app.py"), default_timeout=30)
    for key, value in state.items():
        at.session_state[key] = value
    at.run()
    return chosen(at, case) if case else at


def chosen(at: AppTest, case: str) -> AppTest:
    at.selectbox(key="case").set_value(case).run()
    assert not at.exception, case
    return at


def text(at: AppTest) -> str:
    """Everything the page says, but for its tables and charts."""
    kinds = ("title", "subheader", "markdown", "caption", "info", "error", "warning", "code")
    return "\n".join(e.value for kind in kinds for e in getattr(at, kind))


def test_the_page_opens_on_a_finished_run_with_nothing_configured():
    at = opened()
    assert not at.exception and not at.warning and not at.error
    assert at.selectbox(key="case").value == "01_110" and at.selectbox(key="case").options == run.cases()
    assert plain("Run complete at minute 1,440") in at.info[0].value
    assert "synthetic model output" in text(at) and words.SATURATION in text(at)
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
                       for kind in ("error", "info", "warning", "code", "markdown", "table")}
    return found


def test_every_case_opens_and_a_locked_one_says_so_first():
    for case, page in every_case().items():
        assert len(page["error"]) == (case in LOCKED), case
        assert len(page["info"]) + len(page["error"]) + len(page["warning"]) == 1, case
        assert bool(page["warning"]) == bool(page["code"]) == (not page["table"]) == (case not in PLAYED), case
    page = every_case()["l2_c_at_539"]
    for said in ("Locked at minute 929", "C (T1) has waited since minute 929 for packaging to leave",
                 "held by B and C", "The chain closes on itself"):
        assert plain(said) in page["error"][0]
    assert any("The chain closes on itself" in told for told in page["markdown"])  # and again under the chain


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


def test_a_case_the_engine_does_not_play_shows_its_words_and_no_earlier_result():
    at = opened("02_held")
    with pytest.raises(run.Refused) as said:
        run.key(run.load("02_held"))
    assert at.code[0].value == str(said.value) and "does not play this case" in at.warning[0].value
    assert not at.info and not at.table and not at.subheader and not at.main.get("plotly_chart")
    assert [box.key for box in at.selectbox] == ["case"]


def test_a_stretch_chosen_from_the_list_tells_its_own_chain():
    at = opened()
    box = at.selectbox(key="stretch/01_110")
    assert box.value == "wanted/team//150" and len(box.options) == len(stretches("01_110"))
    for stretch in ("wanted/table//660", "waiting/C//60"):
        at.selectbox(key="stretch/01_110").set_value(stretch).run()
        assert not at.exception and not at.warning
        for link in teller("01_110").chain(stretches("01_110")[stretch])[0]:
            assert plain(link.head) in text(at) and all(plain(line) in text(at) for line in link.lines)
    assert plain("turnaround to 180)") in text(at) and plain("turnaround to 930") not in text(at)


def test_a_stretch_set_by_a_click_is_the_one_told_and_the_one_ringed():
    """A click on the chart sets the list's value, as is done here. Which stretch it sets is chain.picked's to say."""
    at = opened()
    at.session_state["stretch/01_110"] = "wanted/table//180"
    at.run()
    assert at.selectbox(key="stretch/01_110").value == "wanted/table//180" and not at.exception
    ring, = json.loads(at.main.get("plotly_chart")[0].proto.spec)["layout"]["shapes"]
    assert (ring["x0"], ring["x1"]) == (180, 480) and plain("itu bay: none free") in text(at)


def test_a_stretch_the_run_no_longer_has_gives_way_to_the_opening_one():
    at = opened(**{"stretch/01_110": "wanted/pump//180"})  # as when a case file is edited with the page open
    assert at.selectbox(key="stretch/01_110").value == "wanted/team//150" and not at.exception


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
    at = opened()
    assert not at.switch_page("pages/read.py").run().exception and at.title[0].value == "What each resource did"
