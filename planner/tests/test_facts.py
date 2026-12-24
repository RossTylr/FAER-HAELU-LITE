"""The sentences: that their wording follows the figures in every kind of run, and what they never say."""

from copy import deepcopy
import re

import pytest

from planner import run, words
from planner.account import read
from planner.chain import Teller
from planner.facts import assumptions, facts, status
from planner.tests.support import (LOCKED, PINNED, PLAYED, by_hand, cut, locked_at_once, played, reading, stretches,
                                   teller)


def said(case: str) -> str:
    return "\n".join(facts(reading(case), teller(case).names))


def test_the_opening_case_in_four_sentences():
    assert facts(reading("01_110"), teller("01_110").names) == [
        "The run played 3 casualties and ended at minute 1,440, when the last of what was in use came free: ambulance.",
        "Place or thing whose units were held for the largest part of the run: itu bay, 1,290 of 1,440 unit-minutes. "
        "Casualties waited 1,320 casualty-minutes in all, all 1,320 short of itu bay, 450 short of table and 360 short "
        "of surgical team.",
        "Nothing stood blocked. Free but wanted most: surgical team, 630 unit-minutes, for want of itu bay (630) and "
        "table (60).",
        "Most staff drawn at once: nurse 1 of 1 present and doctor 0.5 of 1 present. No casualty waited for staff."]
    assert status(reading("01_110"), teller("01_110")) == (
        "Run complete at minute 1,440. 3 of 3 casualties have left, and nobody was waiting at the end.", [])


@pytest.mark.parametrize("case", PLAYED)
def test_a_platform_not_yet_open_is_not_said_to_be_held(case):
    """The place or thing held for longest, and for how long, is what a count of what casualties held finds."""
    _, record, have = played(case)
    names, held = teller(case).names, by_hand(case)["held"]
    part = {r: held[r] / (n * record["until"]) for r, n in have.items() if n and not names.staff(r)}
    longest = [f"{names.of(r)}, {words.number(held[r])} of {words.number(have[r] * record['until'])} unit-minutes"
               for r in part if part[r] == max(part.values())]
    assert facts(reading(case), names)[1].startswith(
        f"Place or thing whose units were held for the largest part of the run: {words.listed(longest)}. ")


@pytest.mark.parametrize("case", PLAYED)
def test_nothing_is_said_to_have_stood_free_only_where_nothing_did_staff_among_it(case):
    names, wanted = teller(case).names, by_hand(case)["wanted"]
    minutes = {r: n / names.scale[r] for r, n in wanted.items()}  # of one unit, or of one person
    _, _, told = facts(reading(case), names)[2].partition("Free but wanted most: ")
    assert ("Nothing stood free while a waiting casualty asked for it." in said(case)) == (not any(wanted.values()))
    for r in [r for r in wanted if wanted[r] and minutes[r] == max(minutes.values())]:
        assert names.of(r) in told and names.minutes(r, wanted[r]) in told


@pytest.mark.parametrize("case", PLAYED)
def test_the_minutes_to_being_fit_to_move_run_from_the_step_the_sentence_names(case):
    """The engine counts them from admission, which is later than the end of surgery wherever admission waits."""
    _, record, _ = played(case)
    at = {(e["event"], e["who"]): e["t"] for e in record["events"] if "who" in e}
    told = "\n".join(assumptions(reading(case), teller(case).names, {}, ""))
    minutes, step = re.search(r"^a casualty is fit to move (\d+) minutes after (.+)$", told, re.M).groups()
    since = {"it is admitted from surgery": "admit", "surgery": "finished"}[step]
    fit = [who for event, who in at if event == "fit"]
    assert fit and {at["fit", who] - at[since, who] for who in fit} == {int(minutes)}


def test_a_run_in_which_nobody_waits_says_so():
    for sentence in ("Nobody waited for anything.", "Nothing stood blocked.", "No casualty waited for staff.",
                     "Nothing stood free while a waiting casualty asked for it."):
        assert sentence in said("r_alone")
    head, _ = status(reading("r_alone"), teller("r_alone"))
    assert head.startswith("Run complete at minute 630. The one casualty has left")


def test_a_run_that_locks_in_the_minute_its_waits_begin_says_who_waits_and_what_stands_so():
    """The waits, the blocked bays and the idle ambulances have no length then, and stand so all the same."""
    t = locked_at_once()
    assert t.reading.end == 300 and {(w.start, w.end, w.open) for w in t.reading.waits} == {(300, 300, True)}
    _, held, stood, staff = facts(t.reading, t.names)
    for none in ("Nobody waited", "Nothing stood blocked", "Nothing stood free", "No casualty waited for staff"):
        assert none not in " ".join((held, stood, staff)), none
    assert held.endswith("2 casualties began to wait in the run's last minute, short of nurse, and wait still.")
    assert stood == ("Blocked from the run's last minute: itu bay, the casualty there being short of nurse. Free but "
                     "wanted from the run's last minute: ambulance, for want of nurse.")
    assert "2 casualties wait for nurse from the run's last minute: as the engine stands, staff can" in staff


def test_what_a_free_unit_is_wanted_for_is_what_the_casualty_it_would_go_to_lacks():
    """r_o01, 168 to 328: two bays free, D (T1) short of the team, and E of the team and the ventilator. One bay is idle
    for want of a ventilator then, and not both."""
    r = reading("r_o01")
    during = [i for i in r.intervals if 168 <= i.start < 328]
    assert {i.free["bay"] for i in during} == {2} and sum(i.length for i in during) == 160
    assert [(who, {*i.lacks(who)}) for i in during[:1] for who in i.asks] == [
        ("D", {"team"}), ("E", {"team", "vent"})]
    assert r.rows["bay"].wanted == 559 and r.rows["bay"].wants == {"team": 559, "vent": 256, "table": 46}


def test_a_facility_with_none_of_a_resource_is_not_said_to_have_drawn_it():
    assert played("r_w04")[2]["doctor"] == 0 and "doctor none, there being none here" in said("r_w04")
    assert played("r_w05")[2]["vent"] == 0 and "ventilator" not in said("r_w05")


def test_resources_blocked_together_are_named_together_and_staff_that_held_a_casualty_back_are_named():
    assert "Blocked most: table and surgical team, 172 unit-minutes each, the casualty there being short of " \
           "nurse (172)." in said("r_w05")
    assert "Casualties waited 172 casualty-minutes short of nurse: as the engine stands, staff can still hold a " \
           "casualty back." in said("r_w05")


def test_a_lock_is_told_in_full_and_the_most_needed_first():
    """The minute; then each casualty, by priority before time of asking: since when, for what, short of what, whose."""
    head, lines = status(reading("l2_c_at_539"), teller("l2_c_at_539"))
    assert head == "Locked at minute 929. Nothing further is due, and 2 casualties are still waiting."
    assert lines == [
        "C (T1) has waited since minute 929 for packaging to leave, short of nurse (0.5 asked for, 0 free), held by B "
        "and C",
        "B (T2) has waited since minute 690 for packaging to leave, short of nurse (0.5 asked for, 0 free), held by B "
        "and C",
        "The chain closes on itself: B and C wait for nurse, and B and C hold all of it that is in use. Nothing "
        "further is due, so nothing is given back."]


@pytest.mark.parametrize("case", PINNED)
def test_a_run_is_said_to_be_locked_when_it_is_and_every_casualty_left_waiting_is_named(case):
    head, lines = status(reading(case), teller(case))
    waiting = {who for _, _, who in played(case)[1]["state"]["waiting"]}
    assert head.startswith("Locked at minute" if case in LOCKED else "Run complete at minute")
    assert {line.partition(" ")[0] for line in lines if "has waited since" in line} == waiting


def test_a_run_cut_short_is_not_said_to_have_ended():
    record, have = cut("01_110", 100)
    r = read(record, have)
    head, _ = status(r, Teller(r, teller("01_110").names))
    assert head.startswith("Read to minute 100 with the run still going, and 2 casualties waiting then.")
    assert "read to minute 100 with the run still going" in facts(r, teller("01_110").names)[0]


def test_what_nobody_stated_is_said_to_be_assumed():
    given = run.assumed("l1_two_bays_one_nurse")
    assert given["facility", "policy", "queue"] == "priority_age" and run.assumed("r_delay") == {}
    filled = {path[-1]: value for path, value in given.items()}
    told = assumptions(reading("l1_two_bays_one_nurse"), teller("l1_two_bays_one_nurse").names, filled, run.ENGINE)
    assert any("does not state queue = priority_age" in x and "working assumptions" in x for x in told)
    assert any(run.ENGINE[:12] in x and played("l1_two_bays_one_nurse")[1]["state"]["world"][:12] in x for x in told)


def test_who_goes_first_is_told_as_the_facility_sets_it():
    assert "the higher priority, then the earlier to ask" in words.setting("queue", "priority_age")
    assert "whatever the priority" in words.setting("queue", "age")
    assert words.setting("queue", "lottery") == "queue = lottery"  # no word for it: as it is written, and not guessed


@pytest.mark.parametrize("points", [10, 30, 45, 60])
def test_the_packaging_figure_is_said_to_be_drawn_where_the_casualty_s_care_does_not_draw_more(points):
    """The engine draws the larger of the two, so under what the care draws the figure alone is not what is drawn."""
    raw = deepcopy(run.load("01_110"))
    raw["facility"]["policy"]["nonvent_packaging_points"] = points
    drawn = {(e["event"], e["who"]): units for e in run.play(raw)["events"]
             for r, _, units in e.get("changes", ()) if r == "nurse"}
    for who in "BC":  # neither is ventilated, and the care of each draws 30
        assert drawn["admit", who] == 30 and drawn["package", who] == max(points, 30)
    assert words.setting("nonvent_packaging_points", points) == (
        f"nurse points drawn while a casualty who is not ventilated is packaged: {points}, or what its care draws where "
        "that is more")
    assert "where its care does not draw more" in words.figure("nonvent_packaging_points", 60)


def test_a_place_and_a_platform_go_by_the_planner_s_own_names():
    facility = {"module": [{"kind": "theatre"}, {"kind": "critical_care", "name": "Pod 3"}],
                "platform": [{"name": "Merlin"}]}
    names = words.names(run.pools(), facility)
    assert (names.of("bay"), names.of("vehicle"), names.of("table")) == ("Pod 3", "Merlin", "table")
    assert names.of("scanner") == "scanner" and words.request("scan/scanner=1") == "scan"
    assert names.amount("nurse", 30) == "0.5" and names.staff("nurse") and not names.staff("bay")


def test_two_things_the_planner_calls_alike_are_told_apart():
    facility = {"module": [{"kind": "theatre"}, {"kind": "critical_care", "name": "table"}],
                "platform": [{"name": "ventilator"}]}
    names = words.names(run.pools(), facility)
    assert [names.of(r) for r in ("table", "bay", "vent", "vehicle", "nurse")] == [
        "table (table)", "table (bay)", "ventilator (ventilator)", "ventilator (vehicle)", "nurse"]
    assert len({names.of(r) for r in names.resources}) == len(names.resources)


def test_a_name_is_shown_as_it_is_written_whatever_marks_it_holds():
    for mark in "\\`*_{}[]()#+-.!|$:~<>&^=":
        assert words.plain(f"a{mark}b") == f"a\\{mark}b"
    assert words.plain("itu bay 2, C (T1)") == "itu bay 2, C \\(T1\\)"
    for sign in ("<->", "->", "<-", "--", ">=", "<=", "~="):  # Streamlit draws each as one sign if it stands whole
        shown = re.sub(r"\\(.)", r"\1", words.plain(f"a {sign} 1"))
        assert sign not in shown and shown.replace("\u2060", "") == f"a {sign} 1"


# what the app may not say: a verdict, a word of advice, or a word about how a patient fares
NEVER = re.compile(r"\b(should|ought|must|only|enough|too (few|many|much)|better|worse|best|worst|optimal|ideal|"
                   r"recommend\w*|suggest\w*|improv\w*|surviv\w*|deteriorat\w*|mortality|die[sd]?|harm\w*|target\w*|"
                   r"breach\w*|exceeded)\b", re.I)


@pytest.mark.parametrize("case", PINNED)
def test_no_sentence_of_any_case_gives_advice_a_verdict_or_an_outcome(case):
    r, t = reading(case), teller(case)
    head, lines = status(r, t)
    links = [link for s in stretches(case).values() for link in t.chain(s)[0]]
    everything = [head, *lines, *facts(r, t.names), *assumptions(r, t.names, {}, run.ENGINE),
                  *map(t.label, stretches(case).values()), *(x for link in links for x in (link.head, *link.lines))]
    assert not [x for x in everything if NEVER.search(x)]
