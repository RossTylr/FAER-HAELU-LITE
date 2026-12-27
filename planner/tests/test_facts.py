"""The sentences: that their wording follows the figures in every kind of run, and what they never say."""

from collections import Counter
from copy import deepcopy
from dataclasses import replace
from datetime import date
import re
import tomllib

import pytest

from planner import run, words
from planner.account import Reading, read
from planner.chain import Teller
from planner.facts import assumptions, facts, growing, headline, idle, lined, numerals, staffed, status, surged
from planner.tests.support import (EACH_TABLE, LOCKED, ONE_BED, PINNED, PLAYED, SENT_ON, SURGE, arriving, by_hand, cut,
                                   drawn, facing, holding, locked_at_once, overdrawn, played, reading, staff_limit,
                                   stretches, teller, warded)
from planner.tests.support import told as played_and_read
from planner.tests.test_account import QUEUES
from planner.words import number


def said(case: str) -> str:
    return "\n".join(facts(reading(case), teller(case).names))


@pytest.mark.usefixtures("staff_limit")
def test_the_opening_case_in_four_sentences():
    assert facts(reading("01_110"), teller("01_110").names) == [
        "The run played 3 casualties and ended at minute 1,440, when the last of what was in use came free: ambulance.",
        "Place or thing whose units were held for the largest part of the run: itu bay, 1,290 of 1,440 unit-minutes. "
        "Casualties waited 1,320 casualty-minutes in all, all 1,320 short of itu bay, 450 short of table and 360 short "
        "of surgical team.",
        "Nothing stood blocked. Free but wanted most, counted for every waiting casualty together, each free unit once: "
        "surgical team, 630 unit-minutes, for want of itu bay (630) and table (60).",
        "Most staff drawn at once: nurse 1 of 1 present and doctor 0.5 of 1 present. No casualty waited for a nurse or "
        "a doctor."]
    assert status(reading("01_110"), teller("01_110")) == (
        "Run complete at minute 1,440. 3 of 3 casualties have left, and nobody was waiting at the end.",
        ["The last casualty arrived at minute 60. A list of fewer than 10 casualties is too short to judge capacity "
         "by."])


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


@pytest.mark.parametrize(**EACH_TABLE)
@pytest.mark.parametrize("case", PLAYED)
def test_nothing_is_said_to_have_stood_free_only_where_nothing_did_staff_among_it_where_they_limit(
        case, limits, can, cannot, monkeypatch):
    staff_limit(monkeypatch, **limits)
    names, wanted = teller(case).names, by_hand(case)["wanted"]
    minutes = {r: n / names.scale[r] for r, n in wanted.items()}  # of one unit, or of one person
    _, _, told = facts(reading(case), names)[2].partition(f"Free but wanted most, {words.TOGETHER}: ")
    assert ("Nothing stood free but wanted." in said(case)) == (not any(wanted.values()))
    for r in [r for r in wanted if wanted[r] and minutes[r] == max(minutes.values())]:
        assert names.of(r) in told and names.minutes(r, wanted[r]) in told


@pytest.mark.parametrize("case", PLAYED)
def test_the_minutes_to_being_fit_to_move_run_from_the_step_the_sentence_names(case):
    """The engine counts them from admission, which is later than the end of surgery wherever admission waits; and, for a
    casualty who has stepped down to a ward, from then (ruling R41)."""
    raw, record, _ = played(case)
    at = {(e["event"], e["who"]): e["t"] for e in record["events"] if "who" in e}
    told = "\n".join(assumptions(reading(case), teller(case).names, raw["facility"], {}, ""))
    minutes, since = re.search(r"^a casualty is fit to move (\d+) minutes after (.+)$", told, re.M).groups()
    steps = {"it is admitted from surgery": ("admit",),
             "it comes into the place it leaves from: the ward or, if it is ventilated, the critical care place": (
                 "step_down", "admit")}[since]
    assert (len(steps) == 2) == (case in (ONE_BED, SURGE))
    fit = [who for event, who in at if event == "fit"]
    came = {who: next(at[step, who] for step in steps if (step, who) in at) for who in fit}
    assert fit and {at["fit", who] - came[who] for who in fit} == {int(minutes)}


@pytest.mark.usefixtures("staff_limit")
def test_a_run_in_which_nobody_waits_says_so():
    for sentence in ("Nobody waited for anything.", "Nothing stood blocked.", "Nothing stood free but wanted.",
                     "No casualty waited for a nurse or a doctor."):
        assert sentence in said("r_alone")
    head, _ = status(reading("r_alone"), teller("r_alone"))
    assert head.startswith("Run complete at minute 630. The one casualty has left")


@pytest.mark.usefixtures("staff_limit")
def test_a_run_that_locks_in_the_minute_its_waits_begin_says_who_waits_and_what_stands_so():
    """The waits, the blocked bays and the idle ambulances have no length then, and stand so all the same."""
    t = locked_at_once()
    assert t.reading.end == 300 and {(w.start, w.end, w.open) for w in t.reading.waits} == {(300, 300, True)}
    _, held, stood, staff = facts(t.reading, t.names)
    for none in ("Nobody waited", "Nothing stood blocked", "Nothing stood free", "No casualty waited for"):
        assert none not in " ".join((held, stood, staff)), none
    assert held.endswith("2 casualties began to wait in the run's last minute, short of nurse, and wait still.")
    assert stood == ("Blocked most: itu bay, from the run's last minute, for want of nurse. Free but wanted most, "
                     f"{words.TOGETHER}: ambulance, from the run's last minute, for want of nurse.")
    assert staff.endswith("2 casualties wait for nurse from the run's last minute: as the engine stands, a casualty "
                          "can wait for a nurse or a doctor.")


def test_nobody_is_said_to_wait_for_staff_that_are_measured_and_what_is_drawn_beyond_those_present_to_be_short():
    """By their own names, and no more of them than the run has: the record written by hand has a nurse alone."""
    staff, names = frozenset({"nurse", "doctor"}), teller("01_110").names
    waits = ("As the engine stands, no casualty waits for {}: what is drawn beyond those present is counted as "
             "short.")
    assert facts(read(*overdrawn(), staff), names)[3] == (
        f"Most staff drawn at once: nurse 1.75 of 1 present. {waits.format('a nurse')}")
    assert facts(read(*played("r_alone")[1:], staff), names)[3].endswith(
        f" of 1 present. {waits.format('a nurse or a doctor')}")


@pytest.mark.usefixtures("staff_limit")
def test_a_run_in_which_staff_held_nobody_back_is_told_alike_where_they_are_measured_but_for_what_is_said_of_staff():
    """Every pinned case in which no request was short of staff: the same account, stretches and facts, and the same
    chains, but for two things. None of the staff is free but wanted; and the rule of a request that asks for staff
    waits for all else that it asks for. Where some of them were wanted, all that is said of what stood free is held to
    a count by hand, above and in the tests of the chain, and is left out here."""
    staff, alike = frozenset({"nurse", "doctor"}), Counter()
    free = re.compile("unusable|nothing else stood|Nothing stood free|Free but wanted most")
    for case in PINNED:
        one = teller(case)
        if any(staff & i.lacks(who).keys() for i in one.reading.intervals for who in i.asks):
            continue
        other, rows = Teller(read(*played(case)[1:], staff), one.names), one.reading.rows
        wanted = any(rows[r].wanted for r in staff)
        alike[wanted] += 1
        assert other.found == one.found and other.reading.rows == rows | {
            r: replace(rows[r], wanted=0, wants={}) for r in staff}, case

        def told(lines: list[str]) -> list[str]:
            return [x for line in lines for x in re.split("; |(?<=[.]) ", line) if not (wanted and free.search(x))]

        assert told(facts(other.reading, one.names)[:3]) == told(facts(one.reading, one.names)[:3]), case
        for s in one.found:
            was, now = ([line for link in t.chain(s)[0] for line in (link.head, *link.lines)] for t in (one, other))
            assert told(now) == told([line.replace("until all are", f"until {one.names.of('vehicle')} is")
                                      if staff & {*re.split("[, ]+", line)} else line for line in was]), (case, s)
    assert alike[False] >= 11 and alike.total() >= 22


@pytest.mark.usefixtures("staff_limit")
def test_where_one_kind_of_staff_is_measured_and_another_limits_each_is_told_by_its_own_name():
    """r_half: casualties wait 120 minutes for the nurse, and none for a doctor. r_alone: nobody waits for anything."""
    none = ("As the engine stands, no casualty waits for a doctor: what is drawn beyond those present is counted as "
            "short.")
    for case, waits in (("r_half", "Casualties waited 120 casualty-minutes short of nurse: as the engine stands, a "
                                   "casualty can wait for a nurse."), ("r_alone", "No casualty waited for a nurse.")):
        assert staffed(read(*played(case)[1:], frozenset({"doctor"})), teller(case).names).endswith(f". {waits} {none}")


def test_a_setting_that_speaks_of_waiting_for_staff_is_told_otherwise_where_they_are_measured_and_no_other_is():
    policy = run.load("01_110")["facility"]["policy"]
    told = {k: (words.setting(k, v), words.setting(k, v, "a nurse")) for k, v in policy.items()}
    assert {k: two for k, two in told.items() if two[0] != two[1]} == {
        "admission": ("admission after surgery waits for the staff needed at that moment",
                      "admission after surgery asks for the staff needed at that moment, and no casualty waits for a "
                      "nurse"),
        "send_on_when_fit": tuple(f"a casualty is packaged to leave once it is fit to move and what that {verb} for is free"
                                  for verb in ("asks", "waits"))}
    assert all(words.UNWAITED[k].keys() == words.SETTINGS[k].keys() for k in words.UNWAITED)
    assert [k for k in words.FIGURES if words.figure(k, 60) != words.figure(k, 60, {"nurse"})] == ["admission"]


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


@pytest.mark.usefixtures("staff_limit")
def test_resources_blocked_together_are_each_named_and_staff_that_held_a_casualty_back_are_named():
    assert "Blocked most: table, 172 unit-minutes, for want of nurse (172); surgical team, 172 unit-minutes, for " \
           "want of nurse (172)." in said("r_w05")
    assert "Casualties waited 172 casualty-minutes short of nurse: as the engine stands, a casualty can wait for a " \
           "nurse or a doctor." in said("r_w05")


@pytest.mark.usefixtures("staff_limit")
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


@pytest.mark.usefixtures("staff_limit")
@pytest.mark.parametrize("case", PINNED)
def test_every_run_is_told_by_the_one_status_that_fits_and_a_locked_one_names_all_who_wait(case):
    """Locked; capacity exceeded, for the cases and from the minutes that the events alone give; or complete."""
    r, (head, lines) = reading(case), status(reading(case), teller(case))
    half, before, last, then, since = QUEUES.get(case, (None, None, max(r.queue)[0], None, None))
    waiting = {who for _, _, who in played(case)[1]["state"]["waiting"]}
    assert {line.partition(" ")[0] for line in lines if "has waited since" in line} == waiting
    left = f"{len(r.priority)} of {len(r.priority)} casualties have left, and nobody was waiting at the end."
    if case in LOCKED:
        assert head.startswith(f"Locked at minute {number(r.end)}. Nothing further is due")
        assert not re.search("arriv|exceeded|outran|too short", " ".join([head, *lines]))  # and is not judged
        return
    assert head == (f"Run complete at minute {number(r.end)}. {left}" if since is None else
                    f"Capacity exceeded from minute {since}: arrivals outran the facility. The run went on to minute "
                    f"{number(r.end)}. {left}").replace("1 of 1 casualties have", "The one casualty has")
    assert lines == [f"Casualties waiting: {then} just before minute {last}, when the last one arrived, and {before} at "
                     f"minute {half}, halfway from the first arrival to the last." if case in QUEUES else
                     f"The last casualty arrived at minute {number(last)}. A list of fewer than 10 casualties is too "
                     "short to judge capacity by."]


def test_a_long_enough_list_that_a_facility_kept_up_with_is_told_with_the_figures_it_is_judged_by():
    t = facing(*drawn(18, 4, 3), case="s0_110_two_bays")
    assert status(t.reading, t) == (
        "Run complete at minute 4,549. 12 of 12 casualties have left, and nobody was waiting at the end.",
        ["Casualties waiting: 0 just before minute 3,775, when the last one arrived, and 0 at minute 2,023, halfway "
         "from the first arrival to the last."])
    assert growing(t.reading) == growing(t.reading, "two") == lined(t.reading) == ""
    one = facing(*drawn(18, 4, 3))  # the same list, and one bay fewer
    head, _ = status(one.reading, one)
    assert head.startswith("Capacity exceeded from minute 2,305: arrivals outran the facility. The run went on to minute "
                           "5,752.")


def test_ten_casualties_are_judged_and_nine_or_ten_that_all_arrive_in_one_minute_are_too_short_a_list():
    nine, one, ten = (status(t.reading, t) for t in map(lambda at: arriving(*at), (range(9), [30] * 10, range(10))))
    for (head, lines), of in ((nine, "of fewer than 10 casualties"), (one, "whose casualties all arrive in one minute")):
        assert head.startswith("Run complete") and len(lines) == 1
        assert lines[0].endswith(f". A list {of} is too short to judge capacity by.")
    assert ten[0].startswith("Capacity exceeded from minute 1: ") and "too short" not in " ".join(ten[1])


@pytest.mark.usefixtures("staff_limit")
@pytest.mark.parametrize("case, until", [("01_110", 100), ("r_w02", 400), ("r_w02", 4000)])
def test_a_run_cut_short_is_not_said_to_have_ended_and_is_not_judged(case, until):
    """r_w02 is exceeded when it is read to its end. Cut at 400, or at 4,000, it is still going, and that is told."""
    record, have = cut(case, until)
    r = read(record, have)
    head, lines = status(r, Teller(r, teller(case).names))
    assert head.startswith(f"Read to minute {number(until)} with the run still going, and ") and lines == []
    assert f"read to minute {number(until)} with the run still going" in facts(r, teller(case).names)[0]


@pytest.mark.usefixtures("staff_limit")
def test_a_run_that_is_exceeded_when_it_is_read_to_its_end_is_not_judged_where_it_is_cut_short_after_its_last_arrival():
    """r_w02's twelve have all come by minute 360, and more wait then than halfway there. Cut at 400 it is going still."""
    whole, part = reading("r_w02"), read(*cut("r_w02", 400))
    assert len(part.priority) >= 10 and part.queue == whole.queue and part.queue[1][0] < part.end == 400
    assert whole.exceeded == 22 and part.exceeded is None and growing(part) == lined(part) == ""


@pytest.mark.usefixtures("staff_limit")
def test_what_begins_as_a_run_is_cut_short_is_not_said_to_begin_in_its_last_minute():
    """Cut at 300 the two begin to wait in the last minute that is read, which is no last minute of the run."""
    t = locked_at_once()
    cut_there = Teller(replace(t.reading, record=t.reading.record | {"state": t.reading.record["state"] | {
        "status": "pending"}}), t.names)
    told = " ".join(facts(cut_there.reading, t.names))
    assert told.count("the last minute read") == 4 and "the run's last minute" not in told
    assert "the last minute read" not in " ".join(facts(t.reading, t.names))


def test_the_sentence_under_the_account_says_for_whom_free_but_wanted_is_counted():
    assert idle(reading("01_110"), teller("01_110").names).endswith(
        ". Counted for every waiting casualty together, each free unit once.")
    assert idle(reading("r_alone"), teller("r_alone").names) == "none in this run."


@pytest.mark.usefixtures("staff_limit")
def test_the_figures_of_an_exceeded_run_are_labelled_by_its_name_and_in_a_chart_with_what_its_line_is():
    for case, since in (("r_w02", 22), ("r_w07", 0)):  # in the second somebody waits from the first minute on
        r, label = reading(case), f"rrivals outran the facility from minute {since}."
        assert growing(r) == f"A{label}" and growing(r, "Pod 3") == f"Pod 3: a{label}"
        assert lined(r) == f"Upright dashed line: capacity exceeded from minute {since}."
    for case in ("01_110", "l1_two_bays_one_nurse", "r_l01"):
        assert growing(reading(case)) == growing(reading(case), "x") == lined(reading(case)) == ""


def test_what_nobody_stated_is_said_to_be_assumed():
    given = run.assumed("l1_two_bays_one_nurse")
    assert given["facility", "policy", "queue"] == "priority_age" and run.assumed("r_delay") == {}
    filled = {path[-1]: value for path, value in given.items()}
    _, record, _ = played("l1_two_bays_one_nurse")
    told = assumptions(reading("l1_two_bays_one_nurse"), teller("l1_two_bays_one_nurse").names,
                       record["input"]["facility"], filled, run.ENGINE)
    assert any("does not state queue = priority_age" in x and "working assumptions" in x for x in told)
    assert any(run.ENGINE[:12] in x and record["state"]["world"][:12] in x for x in told)


def test_who_goes_first_is_told_as_the_facility_sets_it():
    assert "the higher priority, then the earlier to ask" in words.setting("queue", "priority_age")
    assert "whatever the priority" in words.setting("queue", "age")
    assert words.setting("queue", "lottery") == 'queue = "lottery"'  # no word for it: as it is written, and not guessed
    odd = {"a b": ["true", True, 1.5, date(2026, 12, 26), []], "c": {}}  # some of which this app writes in no file
    assert words.setting("queue", odd) == 'queue = { "a b" = ["true", true, 1.5, 2026-12-26, []], c = {} }'
    assert tomllib.loads(words.setting("queue", odd)) == {"queue": odd}
    assert words.setting("queue", "age\u200b") == 'queue = "age\\u200B"'  # what does not print is not left unseen
    assert words.setting("queue", "age\ud800") == 'queue = "age\\uD800"'  # nor half a character, which no page can show


@pytest.mark.parametrize("value", [
    "C:\\age\u200b", 'the "age"\u200b', "priority_age\u00a0", "a\x1f\n\\\U000e0041", "日本 \u3000"])
def test_what_a_file_says_is_told_so_that_it_reads_back_as_the_very_value_with_nothing_in_it_left_unseen(value):
    told = words.filed({"a": [value]})
    assert told.isprintable() and tomllib.loads(f"queue = {told}") == {"queue": {"a": [value]}}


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


# ---- a ward, and a laydown without one kind of place or another


def at_the_ward(points: int, packing: int) -> tuple[dict, dict[str, dict]]:
    """An input with a ward of one bed, and by casualty what the record of its run says each held: V, who is ventilated;
    two in critical care who are not; and two who need ward care and no critical care."""
    ventilated = next(c for c in run.load("01_110")["casualty"] if c["ventilated_after_surgery"])
    critical, _, ward = sorted(run.load(ONE_BED)["casualty"], key=lambda c: "BCW".index(c["id"]))
    people = [one | {"id": who, "arrives_min": minute} for who, one, minute in (
        ("V", ventilated, 0), ("K", critical, 10), ("L", critical, 20), ("W", ward, 30), ("X", ward, 40))]
    raw = warded(people, 1, 0)
    raw["facility"]["policy"].update(ward_nurse_points=points, nonvent_packaging_points=packing, fit_to_move_min=200)
    held = {who: {} for who in "VKLWX"}  # by casualty and step: the minute, and what it holds from then on
    for e in run.play(raw)["events"]:
        if e.get("who") in held:
            before = next(reversed(held[e["who"]].values()), (0, {}))[1]
            held[e["who"]][e["event"]] = e["t"], before | {r: (state, units) for r, state, units in e["changes"]}
    return raw, held


@pytest.mark.parametrize("points, packing", [(20, 45), (50, 40), (30, 60)])
def test_what_is_said_of_a_run_by_the_ward_s_route_is_what_its_record_does(points, packing):
    """Every rule and every setting whose words are not the standard route's (rulings R25 and R37 to R41), and the names
    of the figures that mean something else there."""
    raw, held = at_the_ward(points, packing)
    said = "\n".join(words.settings(raw["facility"], ""))
    assert said.startswith("\n".join(words.BY_ROUTE["ward"]["rules"])) and "standard" not in said
    places = {who: {r for _, there in steps.values() for r in ("bay", "ward") if r in there} for who, steps in held.items()}
    assert places == {"V": {"bay"}, "K": {"bay", "ward"}, "L": {"bay", "ward"}, "W": {"ward"}, "X": {"ward"}}
    leaves = {who: [r for r in ("bay", "ward") if steps["handover"][1].get(r, ("free",))[0] == "working"]
              for who, steps in held.items()}
    assert leaves == {"V": ["bay"], **dict.fromkeys("KLWX", ["ward"])}
    waited = 0
    for who in "KL":
        (admitted, _), (fit, blocked), (down, _) = (held[who][step] for step in ("admit", "fit_to_step_down", "step_down"))
        waited += down - fit
        assert blocked["bay"][0] == "blocked" and fit - admitted == 240
    assert waited and "is fit to step down 240 minutes after it is admitted from surgery" in said
    for who in "WXKL":  # in the ward each draws the points of ward care, and packaged no fewer than those of packaging
        assert held[who]["fit"][1]["nurse"][1] == held[who]["handover"][1]["nurse"][1] == points
        assert held[who]["package"][1]["nurse"][1] == max(points, packing)
        assert who in "WX" or held[who]["admit"][1]["nurse"][1] == 30
    assert f"drawn for a casualty in the ward, whatever care it came for: {points}\n" in said + "\n"
    assert f"is packaged: {packing}, or what its care in the ward draws where that is more" in said


def test_a_figure_that_means_more_by_the_ward_s_route_has_another_name_there_and_no_other_figure_has():
    renamed = {field for field in words.FIGURES if words.figure(field, 60) != words.figure(field, 60, (), ["ward"])}
    assert renamed == words.BY_ROUTE["ward"]["figures"].keys() == {
        "fit_to_move_min", "ward_nurse_points", "nonvent_packaging_points", "patients_per.nurse_not_ventilated"}
    assert words.figure("fit_to_move_min", 60, (), ["", "ward"]) == words.figure("fit_to_move_min", 60, (), ["ward", ""])
    assert words.figure("fit_to_move_min", 60, (), ["another"]) == words.figure("fit_to_move_min", 60)


def test_a_route_there_are_no_words_for_is_named_and_said_to_be_one_that_the_settings_may_not_tell():
    policy = holding("theatre", "critical_care")
    first, *rest = words.settings(policy | {"route": "straight on"}, "")
    assert first.startswith("a run of this laydown goes by the route straight on, and this app has no words for")
    assert rest == words.settings(policy, "") and words.settings(policy | {"route": SENT_ON}, "")[0] == words.OWN_ROUTE


@pytest.mark.parametrize("case, told", [
    (ONE_BED, "ward, none beyond its 1 bed."), (SURGE, "ward, 135 unit-minutes beyond its 1 bed."),
    ("01_110", ".")])
def test_surge_is_told_of_a_ward_in_unit_minutes_beyond_its_beds(case, told):
    assert surged(reading(case), teller(case).names) == told


def test_surge_that_begins_in_the_last_minute_a_run_is_read_to_is_not_told_as_none():
    record, have = cut(SURGE, 300)
    assert surged(read(record, have, run.measured(), {"ward": 1}), teller(SURGE).names) == (
        "ward, from the last minute read beyond its 1 bed.")


def test_of_a_laydown_that_has_no_staff_none_is_said_to_be_drawn_waited_for_or_short():
    """A theatre alone, by a route that its file writes out."""
    raw = run.load(SURGE) | {"facility": holding("theatre") | {"route": SENT_ON}}
    t = played_and_read(raw)
    assert staffed(t.reading, t.names) == facts(t.reading, t.names)[3] == words.UNSTAFFED
    assert len(numerals(t.reading, t.names)) == 3 and "nurse" not in " ".join(facts(t.reading, t.names))
    told = assumptions(t.reading, t.names, raw["facility"], {}, "")
    assert [x for x in told if x.startswith("admission after surgery")] == [
        words.setting("admission", "coverage", "a nurse or a doctor")]


def test_a_place_and_a_platform_go_by_the_planner_s_own_names():
    facility = {"module": [{"kind": "theatre"}, {"kind": "critical_care", "name": "Pod 3"}],
                "platform": [{"name": "Merlin"}]}
    names = words.names(run.pools(), facility)
    assert (names.of("bay"), names.of("vehicle"), names.of("table")) == ("Pod 3", "Merlin", "table")
    ward = words.names(run.pools(), facility | {"module": [{"kind": "ward", "name": "Level 1"}]})
    assert ward.of("ward") == "Level 1" and [*ward.resources] == ["ward", "vehicle"]  # and of no kind that it lacks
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


# what the app may not say: a verdict, a word of advice, or a word about how a patient fares. Ruling R26 gives two of
# these words back, exceeded and outran, each in its own phrase, for a run whose capacity was exceeded and for no other
NEVER = re.compile(r"\b(should|ought|must|only|enough|too (few|many|much)|better|worse|best|worst|optimal|ideal|"
                   r"recommend\w*|suggest\w*|improv\w*|surviv\w*|deteriorat\w*|mortality|die[sd]?|harm\w*|target\w*|"
                   r"breach\w*|exceeded|outran)\b", re.I)


def never(text: str, *of: Reading) -> re.Match | None:
    """The first word in a text that the app may not say, once the ruling's phrases are taken out, whole and with the
    minute, for each of these runs whose capacity was exceeded."""
    for r in of:
        if r.exceeded is not None:
            since = f"from minute {number(r.exceeded)}"
            text = re.sub(f"[Cc]apacity exceeded {since}(: arrivals outran the facility)?[.]", "", text)
            text = re.sub(f"[Aa]rrivals outran the facility {since}[.]", "", text)
    return NEVER.search(text)


def test_the_ruling_s_phrases_are_allowed_whole_and_of_an_exceeded_run_alone():
    r = reading("r_w02")
    for said in ("Capacity exceeded from minute 22: arrivals outran the facility.", "capacity exceeded from minute 22.",
                 "Arrivals outran the facility from minute 22.", "x: arrivals outran the facility from minute 22."):
        assert not never(said, r) and never(said) and never(said, reading("01_110")) and never(said, reading("r_w22"))
        assert never(said.replace("22", "23"), r) and never(said[:-1], r) and never(f"{said} The queue only grows.", r)
    assert never("Capacity was exceeded.", r) and never("Arrivals outran the facility.", r)


@pytest.mark.parametrize("case", PLAYED)
def test_no_sentence_of_any_case_gives_advice_a_verdict_or_an_outcome(case):
    r, t, facility = reading(case), teller(case), played(case)[0]["facility"]
    head, lines = status(r, t)
    links = [link for s in stretches(case).values() for link in t.chain(s)[0]]
    everything = [head, *lines, growing(r), lined(r), *facts(r, t.names), surged(r, t.names),
                  *assumptions(r, t.names, facility, {}, run.ENGINE),
                  *map(t.label, stretches(case).values()), *(x for link in links for x in (link.head, *link.lines))]
    assert not [x for x in everything if never(x, r)]


def test_a_list_gives_the_first_names_of_more_than_twelve_and_how_many_more_there_are():
    assert words.listed(map(str, range(12))) == "0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 and 11"
    assert words.listed(map(str, range(200))) == "0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 and 189 more"


# ---- the head of the Read page


@pytest.mark.usefixtures("staff_limit")
def test_the_opening_case_in_one_sentence_and_four_numerals():
    r, names = reading("01_110"), teller("01_110").names
    assert headline(r, names) == (
        "Surgical team stood free but wanted for 630 unit-minutes, for want of itu bay (630) and table (60).",
        "Counted for every waiting casualty together, each free unit once.")
    assert numerals(r, names) == [
        ("3", "casualties played; the run ended at minute 1,440"),
        ("1,290", "of 1,440 unit-minutes held: itu bay, the most held"),
        ("1,320", "casualty-minutes waited, 1,320 of them short of itu bay"),
        ("1", "nurse drawn at the most, of 1 present")]


@pytest.mark.parametrize("case", PLAYED)
def test_the_headline_is_the_largest_there_is_and_the_numerals_are_the_count_by_hand(case):
    r, names, hand = reading(case), teller(case).names, by_hand(case)
    sentence, whose = headline(r, names)
    stood = {("blocked", q): row.states["blocked"] / names.scale[q] for q, row in r.rows.items()} | {
        (words.WANTED, q): n / names.scale[q] for q, n in hand["wanted"].items()}
    top = max(stood.values())
    if top:
        for (how, q), n in stood.items():
            told = f"{names.of(q)} stood {how} for {names.minutes(q, round(n * names.scale[q]))}, for want of"
            assert (told.lower() in sentence.lower()) == (n == top), (how, q)
        assert bool(whose) == any(n == top for (how, _), n in stood.items() if how == words.WANTED)
    played_, held, waited, *staff = numerals(r, names)
    assert played_[0] == number(len(r.priority)) and number(r.end) in played_[1]
    share = {q: hand["held"][q] / (r.have[q] * r.end) for q in r.have if r.have[q] and not names.staff(q)}
    assert held[0] in {number(hand["held"][q]) for q, n in share.items() if n == max(share.values())}
    assert waited[0] == number(sum(w.end - w.start for w in r.waits))
    if waited[0] != "0":
        assert f"{number(max(hand['waited'].values()))} of them short of" in waited[1]
    assert not staff or staff[0][0] in {number(hand["peak"][q] / names.scale[q]) for q in r.have if names.staff(q)}
    assert not never(" ".join([sentence, whose, *(line for _, line in numerals(r, names))]), r)


def test_a_run_in_which_nothing_stood_so_and_one_that_locks_at_once_are_told_as_they_are():
    assert headline(reading("r_alone"), teller("r_alone").names) == ("Nothing stood blocked or free but wanted.", "")
    assert numerals(reading("r_alone"), teller("r_alone").names)[2] == ("0", "casualty-minutes waited")


@pytest.mark.usefixtures("staff_limit")
def test_waits_that_begin_in_the_last_minute_are_not_told_as_no_wait():
    t = locked_at_once(1)
    assert "from the run's last minute" in headline(t.reading, t.names)[0]
    assert numerals(t.reading, t.names)[2] == ("0", "casualty-minutes waited; 2 casualties began to wait in the run's last minute")
    assert "locked at minute 300" in numerals(t.reading, t.names)[0][1]
