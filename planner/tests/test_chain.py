"""The chain behind a stretch: what was full, what stood idle because of it, who waited, and how a lock closes."""

from collections import defaultdict
from copy import deepcopy
import re

import pytest

from planner import chain, charts, run
from planner.account import Interval, Reading, read
from planner.chain import Teller, opening, picked
from planner.charts import blocks
from planner.facts import facts, idle
from planner.tests.support import (LOCKED, ONE_BED, PLAYED, SURGE, cut, drawn, facing, limiting, overdrawn, played,
                                   reading, staff_limit, stretches, teller, warded)
from planner.tests.support import told as played_and_read
from planner.words import Names, number


def told(case: str, stretch: str) -> tuple[list[tuple[str, list[str]]], str]:
    links, closing = teller(case).chain(stretches(case)[stretch])
    return [(link.head, link.lines) for link in links], closing


def test_the_stretches_of_the_opening_case():
    assert [*stretches("01_110")] == [
        "waiting/B//30", "waiting/C//60", "wanted/team//150", "wanted/table//180", "wanted/team//630",
        "wanted/table//660"]
    assert teller("01_110").label(stretches("01_110")["wanted/table//180"]) == \
        "table free but wanted, minutes 180 to 480"


def test_a_chain_says_what_was_full_and_whose_then_what_stood_idle_then_who_waited():
    """01_110: with A in the one bay, table and team stand free and neither C nor B can start."""
    links, closing = told("01_110", "wanted/table//180")
    assert links == [
        ("itu bay: none free", ["itu bay: held by A (working to 450, turnaround to 480)"]),
        ("table and surgical team: free, unusable", [
            "table: free and unusable for 300 unit-minutes",
            "surgical team: free and unusable for 300 unit-minutes",
            "free and unusable: counted for C and B together, each free unit once",
            "surgery asks for table, surgical team and itu bay together, and takes none until all are free"]),
        ("C (T1) and B (T2) waited", [
            "C (T1): asked for surgery at 60, given it at 480",
            "B (T2): asked for surgery at 30, waited on, to 930"])]
    assert closing == ""


def test_a_chain_from_a_bay_that_a_full_ward_blocks_names_the_ward_and_who_waited_behind_the_bay():
    """12_ward_one_bed: B is fit to step down at 300, and W has the ward's one bed until it is turned round at 465. C, who
    needs a bay, waits for the one that B is in. With a surge place beside the bed, in 13_ward_surge, none of it is so."""
    ward = "ward: held by W (working to 435, turnaround to 465)"
    assert teller(ONE_BED).label(stretches(ONE_BED)["blocked/bay/B/300"]) == (
        "itu bay blocked, held by B, minutes 300 to 465")
    assert told(ONE_BED, "blocked/bay/B/300") == ([
        ("ward: none free", [ward]),
        ("itu bay: blocked", ["itu bay: held by B, who could not move on", "step-down from critical care asks for ward"]),
        ("B (T1) and C (T2) waited", [
            "B (T1): asked for step-down from critical care at 300, given it at 465",
            "C (T2): asked for surgery at 60, waited on, to 495"])], "")
    links, _ = told(ONE_BED, "waiting/C//60")
    assert links[0] == ("ward: none free", [
        ward, "this held up B, who held itu bay and waited for step-down from critical care"])
    assert links[1][1][-1] == "itu bay: held by B (working to 300, blocked to 465, turnaround to 495)"
    assert links[-1] == ("C (T2) waited", ["C (T2): asked for surgery at 60, given it at 495"])
    assert "blocked" not in {s.kind for s in stretches(SURGE).values()}
    assert told(SURGE, "waiting/C//60")[0][-1][1] == ["C (T2): asked for surgery at 60, given it at 330"]
    assert not any(head.startswith("ward: none free") for s in stretches(SURGE) for head, _ in told(SURGE, s)[0])


def waited_for_surgery(raw: dict, who: str) -> list[tuple[str, list[str]]]:
    """The chain of one casualty's wait for surgery in the run of an input."""
    t = played_and_read(raw)
    s, = (s for s in t.found if (s.kind, s.of) == ("waiting", who) and "waiting for surgery" in t.label(s))
    return [(link.head, link.lines) for link in t.chain(s)[0]]


def test_a_casualty_who_has_left_what_is_being_reset_is_no_cause_of_the_wait_for_it():
    """Hand case 12 with room in the ward, and a bay that takes 90 minutes to reset. B has stepped down out of it, and is
    fit to leave before that is done. With one ambulance B then waits for it, and with three it does not; and C, who waits
    for the bay, has it at the same minute all the same."""
    chains = []
    for ambulances in (1, 3):
        raw = run.load(ONE_BED)
        _, bay, ward = raw["facility"]["module"]
        (b, w, c), bay["turnaround_min"] = raw["casualty"], 90
        ward.update(beds=2, step_down_after_min=60)
        raw["facility"]["policy"]["fit_to_move_min"], raw["facility"]["platform"][0]["count"] = 60, ambulances
        raw["casualty"] = [b | {"arrives_min": 10}, w | {"arrives_min": 0, "priority": "T1"}, c]
        left = [x for x in played_and_read(raw).reading.waits if x.who == "B" and x.line.startswith("package")]
        assert bool(left) == (ambulances == 1)
        chains.append(waited_for_surgery(raw, "C"))
    assert chains[0] == chains[1] and [head for head, _ in chains[0]] == [
        "table, surgical team and itu bay: none free", "table, surgical team and itu bay: free, unusable", "C (T2) waited"]
    assert chains[0][0][1][-1] == "itu bay: held by B (reserved to 150, working to 210, turnaround to 300)"
    assert chains[0][-1][1] == ["C (T2): asked for surgery at 60, given it at 300"]


def test_a_holder_who_was_held_up_is_told_by_what_it_kept_and_not_by_what_was_being_reset_after_it():
    """01_110 with a table that takes ten hours to reset, and ambulances that open at 1,000. A, in the bay and fit to leave
    from 390, waits for one; and the table that it left at 150 is free at 750, whatever A waits for."""
    raw = run.load("01_110")
    raw["facility"]["module"][0]["turnaround_min"], raw["facility"]["platform"][0]["ready_min"] = 600, 1000
    raw["casualty"] = raw["casualty"][:2]
    first, nearer, *_ = waited_for_surgery(raw, "B")
    assert first == ("ambulance: none free", [
        "ambulance: not open until minute 1,000", "this held up A, who held itu bay and waited for packaging to leave"])
    assert nearer[1][0] == "table: held by A (working to 150, turnaround to 750)"


@pytest.mark.parametrize("bays", [1, 2])
def test_a_chain_goes_on_to_why_a_ward_was_blocked_though_what_was_lacking_has_been_named_for_other_minutes(bays):
    """Y has the one ambulance to 715, and W stands in the ward's one bed until then, fit to leave; so A cannot step down
    to it, and C waits for the bay that A is in. Where there is a second bay, V is in that one, and waits for the ambulance
    as well: only later, when W has it."""
    b, w, c = run.load(ONE_BED)["casualty"]
    y, w = (w | {"id": who, "arrives_min": at, "surgery_min": 10, "priority": "T1"} for who, at in (("Y", 0), ("W", 5)))
    a = b | {"id": "A", "arrives_min": 150, "surgery_min": 10}
    v = b | {"id": "V", "arrives_min": 560, "surgery_min": 180, "ventilated_after_surgery": True}
    c |= {"arrives_min": 570 if bays == 2 else 600, "surgery_min": 10}
    raw = warded([y, w, a, *[v] * (bays - 1), c], beds=1, surge_places=0)
    theatre, bay, ward = raw["facility"]["module"]
    theatre.update(places=2, staff={"surgical_team": 2})
    bay["places"], ward["step_down_after_min"], raw["facility"]["policy"]["fit_to_move_min"] = bays, 60, 60
    raw["facility"]["platform"][0].update(count=1, round_trip_min=600)
    first, nearer, *_ = waited_for_surgery(raw, "C")
    assert first == ("ambulance: none free", [
        "ambulance: held by Y (working to 715)", "this held up W, who held ward and waited for packaging to leave"])
    assert "ward: held by W (blocked to 715, working to 760, turnaround to 790)" in nearer[1]
    assert ("ambulance: held by W (working to 1,360)" in nearer[1]) == (bays == 2)


@pytest.mark.usefixtures("staff_limit")
def test_a_wait_that_ends_is_said_to_be_given_and_one_that_never_does_is_not():
    """C asks for surgery at 60 and has it at 480 in 01_110; in l2 its request to leave is open when the run locks."""
    assert told("01_110", "waiting/C//60")[0][-1][1] == ["C (T1): asked for surgery at 60, given it at 480"]
    assert told("l2_c_at_539", "waiting/C//929")[0][-1][1] == [
        "C (T1): asked for packaging to leave at 929, never given it"]


def test_units_that_stand_free_side_by_side_are_each_counted_as_far_as_those_shown_asked_for_them():
    """r_o01, while D waits from 168 to 328: one table and two bays free for its 160 minutes. D asks for one bay, so 160
    of the bays' minutes are D's; and where E, who asks for the other, is shown with it, the minutes of both."""
    assert told("r_o01", "waiting/D//168")[0][1][1][:3] == [
        "table: free and unusable for 160 unit-minutes", "itu bay: free and unusable for 160 unit-minutes",
        "free and unusable: counted for D alone"]
    assert told("r_o01", "wanted/bay//168")[0][1][1][:3] == [
        "table: free and unusable for 210 unit-minutes", "itu bay: free and unusable for 416 unit-minutes",
        "free and unusable: counted for D, E and B together, each free unit once"]


@pytest.mark.usefixtures("staff_limit")
def test_what_a_chain_says_stood_free_is_the_shown_casualty_s_own_and_says_so():
    """Ruling R28. r_l03: A waits from 623 to 1,102 with one ambulance free of the 710 unit-minutes that all who wait
    leave unused in that time. A asked for one, for 479 minutes."""
    assert told("r_l03", "waiting/A//623")[0][1][1][-3:-1] == [
        "ambulance: free and unusable for 479 unit-minutes", "free and unusable: counted for A alone"]


@pytest.mark.parametrize("case", PLAYED)
def test_what_a_chain_says_stood_free_is_what_a_count_a_minute_at_a_time_finds_for_those_it_shows(case):
    """In every stretch of every case: in each minute, of each thing, as many units as those held up there asked for and
    were not short of, and no more than stood free; and none of what nobody waits for."""
    r, teller_, limits = reading(case), teller(case), limiting()
    at = {minute: i for i in r.intervals for minute in range(i.start, i.end)}
    for s in stretches(case).values():
        found, whose = defaultdict(int), set()
        for minute in range(s.start, s.end):
            i, asked = at[minute], defaultdict(int)
            for who, line in i.asks.items():
                bill = {q: int(n) for q, n in (part.split("=") for part in line.split("/")[1].split(","))}
                spare = {q: n for q, n in bill.items() if q in limits and q not in i.missing[line] and i.free[q]}
                if who in (s.of, s.who) if s.kind != "wanted" else s.of in spare:
                    for q, n in spare.items():
                        asked[q] += n
                        whose.add(who)
            for q, n in asked.items():
                found[q] += min(n, i.free[q])
        lines = teller_.chain(s)[0][-2].lines
        assert {x for x in lines if "free and unusable for" in x} >= {
            f"{teller_.names.of(q)}: free and unusable for {teller_.names.minutes(q, n)}" for q, n in found.items()}, s
        told_ = [x for x in lines if "free and unusable: counted for" in x]
        assert not whose or told_ == [f"free and unusable: counted for {min(whose)} alone"] or len(whose) > 1 and \
            told_[0].endswith(" together, each free unit once") and ("casualties" in told_[0] or all(
                who in told_[0] for who in whose)), s


def test_no_sentence_of_any_run_says_that_what_is_measured_stood_free_but_wanted_or_unusable(monkeypatch):
    """Nobody waits for it, so none of it is wanted: not in the account, nor in the chain behind any stretch, nor in the
    line under the account, nor in the facts. Where staff limit, each of these four does say so of some of them."""
    def said(case: str) -> list[bool]:
        t, staff = teller(case), re.compile("nurse|doctor")
        chains = [x for s in t.found for link in t.chain(s)[0] for x in (link.head, *link.lines) if "unusable" in x]
        return [any(t.reading.rows[r].wanted for r in ("nurse", "doctor")), any(map(staff.search, chains)), bool(
            staff.search(idle(t.reading, t.names))), bool(staff.search(facts(t.reading, t.names)[2]))]

    for limits, found in (({}, True), (dict(nurse=False, doctor=False), False)):
        staff_limit(monkeypatch, **limits)
        assert [any(one) for one in zip(*map(said, PLAYED))] == [found] * 4


def test_a_request_is_not_said_to_wait_for_what_is_measured_nor_that_to_stand_free_whether_or_not_any_of_it_does():
    """Ruling R18, in the record written by hand: C and D ask for the ambulance and some of the nurse's time at 20, when
    none of it is left. C is given both at 40; D waits on to 60, and from 50 there are 15 points of the nurse free."""
    t = Teller(read(*overdrawn(), frozenset({"nurse"})), teller("01_110").names)
    c, d = (t.chain(s)[0] for s in t.found if s.kind == "waiting")
    rule = "packaging to leave asks for nurse and ambulance together, and takes none until ambulance is free"
    for links, held in ((c, "held by A (working to 40)"), (d, "held by A (working to 40) and C (working to 60)")):
        assert [(link.head, link.lines) for link in links[:-1]] == [
            ("ambulance: none free", [f"ambulance: {held}"]),
            ("nothing else stood blocked, or free but wanted", [rule])]


@pytest.mark.usefixtures("staff_limit")
def test_a_run_that_was_cut_short_is_said_to_be_known_to_the_last_minute_read_and_no_further(monkeypatch):
    """Nothing is said to be so to the end of a run that went on: what is said stops at the last minute read. A run that
    drained or locked keeps its words. 01_110 is cut at 100, while B and C wait for the bay A holds; and the third is
    01_110 with ambulances that open after the last minute the engine plays to, which is cut at 390 with A fit to go."""
    record, have = cut("01_110", 100)
    r, names = read(record, have), teller("01_110").names
    t = Teller(r, names)
    waits = {s.of: s for s in chain.stretches(r, names) if s.kind == "waiting"}
    assert t.label(waits["B"]).endswith("minutes 30 to 100, still so at the last minute read")
    links, _ = t.chain(waits["B"])
    assert links[0].lines == [f"{what}: held by A ({state} to minute 100, the last minute read)" for what, state in (
        ("table", "working"), ("surgical team", "working"), ("itu bay", "reserved"))]
    assert links[-1].lines == ["B (T2): asked for surgery at 30, not given it by minute 100"]
    hovered = [row[4] for trace in charts.lanes(r, names, "").data if trace.name == "waiting" for row in zip(
        trace.x, trace.base, trace.y, trace.text, (c[5] for c in trace.customdata))]
    assert hovered and all(words_.endswith(", still so at the last minute read") for words_ in hovered)
    raw = deepcopy(run.load("01_110"))
    raw["facility"]["platform"][0]["ready_min"] = 10**9 + 1
    late = played_and_read(raw)
    assert late.reading.cut and late.reading.end == 390
    said = " ".join(line for s in chain.stretches(late.reading, late.names) for link in late.chain(s)[0]
                    for line in link.lines)
    assert "ambulance: not open by minute 390, the last minute read" in said and "not open until" not in said
    assert not re.search("end of the run|never given|at the end", said)
    assert "from the last minute read, for want of ambulance" in facts(late.reading, late.names)[2]
    locked = teller("l2_c_at_539")
    ends = " ".join([locked.label(stretches("l2_c_at_539")["waiting/C//929"]),
                     *(line for link in locked.chain(stretches("l2_c_at_539")["waiting/C//929"])[0] for line in link.lines)])
    assert "still so at the end" in ends and "to the end of the run" in ends and "never given it" in ends
    assert "not open until minute 450" in " ".join(
        line for s in stretches("r_delay").values() for link in teller("r_delay").chain(s)[0] for line in link.lines)


@pytest.mark.usefixtures("staff_limit")
def test_a_chain_from_a_blocked_table_names_who_waited_behind_it():
    """r_half: C has finished surgery and waits for a nurse, whom A holds; B waits for the table C cannot leave."""
    links, _ = told("r_half", "blocked/table/C/330")
    assert [head for head, _ in links] == [
        "nurse: none free", "table and surgical team: blocked", "C (T1) and B (T2) waited"]
    assert "table: held by C, who could not move on" in links[1][1]


@pytest.mark.usefixtures("staff_limit")
def test_a_chain_goes_further_left_where_a_holder_was_held_up_itself():
    """r_half: B waited for the table while C held it; C was done with it and waited for the nurse whom A held."""
    links, _ = told("r_half", "waiting/B//30")
    assert links[0] == ("nurse: none free", [
        "nurse: held by A (1 to 450)",
        "this held up C, who held table, surgical team and itu bay and waited for admission after surgery"])
    assert [head for head, _ in links[1:]] == [
        "table, surgical team and itu bay: none free", "surgical team and itu bay: free, unusable", "B (T2) waited"]


@pytest.mark.usefixtures("staff_limit")
def test_what_a_holder_held_is_told_request_by_request():
    """r_l04: D is held up twice, first in theatre and then in a bay alone. The second is not said of the table."""
    head, lines = told("r_l04", "waiting/B//0")[0][0]
    assert head == "nurse: fewer free than asked for" and lines[1:] == [  # half a nurse is free, and more is asked for
        "this held up D, who held table, surgical team and itu bay and waited for admission after surgery",
        "this held up C, D and F, who held itu bay and waited for packaging to leave"]


@pytest.mark.usefixtures("staff_limit")
def test_a_box_is_not_told_twice_where_a_lock_leads_round():
    """l1: C waits for a nurse whom B and C hold, and B, held up in its turn, waits for the same."""
    assert [head for head, _ in told("l1_two_bays_one_nurse", "waiting/C//690")[0]] == [
        "nurse: none free", "itu bay: blocked; ambulance: free, unusable", "C (T1) waited"]


@pytest.mark.usefixtures("staff_limit")
def test_a_stretch_still_stands_at_the_end_if_the_run_ends_with_it_and_not_if_it_ends_that_minute():
    idle = stretches("l1_two_bays_one_nurse")["wanted/vehicle//690"]
    assert idle.open and teller("l1_two_bays_one_nurse").label(idle).endswith(", still so at the end")
    record, have = cut("01_110", 480)  # the minute in which C is given the table that has stood free
    found = {s.id: s for s in chain.stretches(read(record, have), teller("01_110").names)}
    assert found["wanted/table//180"].end == 480 and not found["wanted/table//180"].open
    assert not found["waiting/C//60"].open and found["waiting/B//30"].open


def test_a_platform_that_is_not_open_is_said_to_be_so():
    links, _ = told("r_delay", "blocked/bay/A/390")
    assert links[0] == ("ambulance: none free", ["ambulance: not open until minute 450"])


@pytest.mark.parametrize("case", PLAYED)
def test_every_chain_of_every_case_is_true_of_the_minutes_it_is_about(case):
    r, t = reading(case), teller(case)
    for s in stretches(case).values():
        links, closing = t.chain(s)
        inside = r.over(s.start, s.end, s.open)
        # the full box next to the idle one: each thing named was short to somebody waiting in those minutes
        short = {t.names.of(q) for i in inside for who in i.asks for q in i.lacks(who)}
        assert {line.partition(":")[0] for line in links[-3].lines if not line.startswith("this held up")} <= short
        waited = {f"{who} ({r.priority[who]})" for i in inside for who in i.asks}
        assert links[-1].lines and {line.partition(":")[0] for line in links[-1].lines} <= waited, s.id
        if s.kind == "wanted":
            assert f"{t.names.of(s.of)}: free and unusable" in " ".join(links[-2].lines), s.id
            assert all(i.free[s.of] > 0 for i in inside)
        elif s.kind == "blocked":
            assert "blocked" in links[-2].head and all(i.held[s.of][s.who][0] == "blocked" for i in inside), s.id
        assert bool(closing) == (s.open and r.status == "locked"), s.id


def said_to_hold(line: str) -> list[tuple[str, str]]:
    """Each holder a line names, and the last minute it gives for it: "held by A (working to 450) and C (...)", or,
    where there are more than three, "held by A to 450, B to 500, ..."."""
    told = line.partition("held by ")[2]
    if "(" in told:
        return [(who, how.rpartition(" to ")[2]) for who, how in re.findall(r"([\w.-]+) \(([^)]*)\)", told)]
    return re.findall(r"([\w.-]+) to (the end of the run|\d+(?:,\d{3})*)", told)


@pytest.mark.parametrize("case", PLAYED)
def test_a_holder_is_said_to_hold_until_the_minute_the_record_gives_the_resource_back(case):
    """Read out of every chain's own sentences. A state or an amount that ends sooner is not the end of the hold."""
    record, t, back, lines = played(case)[1], teller(case), defaultdict(set), 0
    for e in record["events"]:
        for r, state, _ in e.get("changes", ()):
            if state == "free":
                back[t.names.of(r), e["who"]].add(number(e["t"]))
    back |= {(t.names.of(r), who): {"the end of the run"} for r, by in record["state"]["held"].items() for who in by}
    for s in stretches(case).values():
        for line in (line for link in t.chain(s)[0][:-2] for line in link.lines if "held by " in line):
            lines += 1
            holders = said_to_hold(line)
            assert holders and all(until in back[line.partition(":")[0], who] for who, until in holders), (s.id, line)
    assert lines or not stretches(case) or case == "r_delay"  # where what was short was an ambulance not yet open


@pytest.mark.usefixtures("staff_limit")
@pytest.mark.parametrize("case", LOCKED)
def test_a_lock_closes_on_casualties_who_wait_and_hold_all_of_what_they_wait_for(case):
    """Checked against the engine's own last word on each request: what it is short of, and who holds that."""
    _, record, _ = played(case)
    last = {e["line"]: e["missing"] for e in record["events"] if e["event"] == "barrier"}
    asks = {who: line for line, who in ((e["join"], e["who"]) for e in record["events"] if e.get("join"))}
    waiting = {who for _, _, who in record["state"]["waiting"]}
    closing = teller(case).loop(waiting)
    them, _, rest = closing.removeprefix("The chain closes on itself: ").partition(" wait")
    ring = set(them.replace(" and ", ", ").split(", "))
    assert ring and ring <= waiting and rest
    held = {holder for who in ring for _, _, _, holders in last[asks[who]] for holder, _, _ in holders}
    assert held == ring


@pytest.mark.usefixtures("staff_limit")
def test_a_lock_says_who_is_in_it_and_not_who_waits_behind_it():
    assert told("r_l01", "waiting/D//231")[1] == (
        "The chain closes on itself: A and B wait for nurse, and A and B hold all of it that is in use. Nothing "
        "further is due, so nothing is given back.")


@pytest.mark.usefixtures("staff_limit")
def test_a_stretch_still_open_at_a_lock_is_told_though_some_who_asked_in_it_were_served_before_the_end():
    """r_w02 with one table and three bays: D asks while the team stands free from 0, is served, and the run locks with
    it so. Every stretch can be told, and one that is part of the lock closes as the lock does, on those who wait."""
    raw = deepcopy(run.load("r_w02"))
    raw["facility"]["module"][0]["places"], raw["facility"]["module"][1]["places"] = 1, 3
    t = played_and_read(raw)
    last, found = t.reading.intervals[-1], {s.id: s for s in chain.stretches(t.reading, t.names)}
    s = found["wanted/team//0"]
    assert t.reading.status == "locked" and s.open
    assert {who for i in t.reading.over(s.start, s.end, s.open) for who in i.asks} - last.asks.keys()
    closing = {s.id: t.chain(s)[1] for s in found.values()}
    assert closing[s.id] == t.loop({*last.asks}) != "" and {closing[s.id] for s in found.values() if not s.open} == {""}


def by_hand(asks: dict, held: dict, status: str = "locked") -> Teller:
    """A run at its end: who asks for one of what, and who holds what."""
    lines = {who: f"operate/{r}=1" for who, r in asks.items()}
    last = Interval(0, 0, {r: {who: ("working", 1)} for r, who in held.items()}, dict.fromkeys(held, 0), {}, lines,
                    {line: {line[8:-2]: (1, 0)} for line in lines.values()})
    return Teller(Reading({"state": {"status": status}}, dict.fromkeys(held, 1), [last], {}, [], []), Names({}, {}))


def test_only_a_ring_of_waiting_holders_in_a_locked_run_is_a_lock():
    ring = dict(asks={"A": "bay", "B": "table", "C": "bay"}, held={"bay": "B", "table": "A"})
    assert "A and B wait for bay and table" in by_hand(**ring).loop({"C"})
    assert by_hand(**ring, status="drained").loop({"C"}) == ""
    assert by_hand({"C": "bay"}, {"bay": "B"}).loop({"C"}) == ""  # B waits for nothing, and will give it back


@pytest.mark.usefixtures("staff_limit")
def test_the_page_opens_on_the_longest_stretch_or_on_the_lock():
    found = [*stretches("01_110").values()]
    assert opening(reading("01_110"), found).id == "wanted/team//150"
    assert opening(reading("01_110"), [s for s in found if s.kind == "waiting"]).id == "waiting/B//30"
    assert opening(reading("r_alone"), [*stretches("r_alone").values()]) is None
    for case in LOCKED:
        s = opening(reading(case), [*stretches(case).values()])
        assert s.kind == "waiting" and s.open


def test_a_mark_on_the_chart_leads_to_its_own_stretch_or_to_what_it_held_up():
    r, found = reading("01_110"), [*stretches("01_110").values()]
    for mark, stretch in ((["wanted", "table", "", 180, 480], "wanted/table//180"),
                          (["waiting", "C", "", 60, 480], "waiting/C//60"),
                          (["working", "bay", "A", 150, 390], "waiting/B//30")):
        assert picked(r, found, mark).id == stretch
    assert picked(r, found, ["working", "bay", "B", 930, 1170]) is None  # nobody was waiting any more
    assert picked(r, found, ["working", "vent", "A", 150, 450]) is None  # two were, and neither for a ventilator


@pytest.mark.parametrize("case", PLAYED)
def test_every_idle_or_blocked_block_drawn_leads_to_a_stretch_of_its_own(case):
    r, found = reading(case), [*stretches(case).values()]
    for b in (b for q in r.have if not teller(case).names.staff(q) for b in blocks(r, q)):
        s = picked(r, found, [b.state, b.resource, b.who, b.start, b.end])
        if b.state in ("wanted", "blocked"):
            assert (s.kind, s.of, s.who) == (b.state, b.resource, b.who) and s.start <= b.start and b.end <= s.end


@pytest.mark.parametrize("case, until", [*((case, None) for case in PLAYED), ("01_110", 30), ("01_110", 60), ("r_w02", 400)])
def test_a_mark_that_leads_to_no_stretch_held_nobody_up(case, until):
    """Which is what the page says of it. In no minute of it, nor in the last one read if it lasts to that, was anybody
    short of what it was holding; and a unit that stood free holds nobody up, whoever else was short of its like."""
    r = reading(case) if until is None else read(*cut(case, until), run.measured())
    found, seen = Teller(r, teller(case).names).found, 0
    for b in (b for q in r.have if not teller(case).names.staff(q) for b in blocks(r, q)):
        if not picked(r, found, [b.state, b.resource, b.who, b.start, b.end]):
            seen += 1
            assert b.state == "free" or not any(b.resource in i.lacks(who) for i in r.intervals for who in i.asks if (
                i.start < b.end and b.start < i.end or i.start == i.end == b.end)), b
    assert seen


def test_a_mark_that_lasts_to_the_minute_a_run_is_cut_at_leads_to_the_wait_that_begins_in_that_minute():
    """B comes at 30 and is short of the one table, which A holds. Read to 30, the wait has no length, and stands."""
    r = read(*cut("01_110", 30))
    assert picked(r, Teller(r, teller("01_110").names).found, ["working", "table", "A", 0, 30]).id == "waiting/B//30"


@pytest.mark.usefixtures("staff_limit")
def test_a_day_s_stream_is_told_in_a_few_names_and_a_few_lines_and_how_many_more_there_are():
    """A hundred and more wait behind a lock: the first in the order they go by, and the rest counted and not lost."""
    t = facing(*drawn(1, 100, 2), case="l1_two_bays_one_nurse")
    waiting = [w for w in t.reading.waits if w.open]
    lines = t.locked()
    assert t.reading.status == "locked" and len(waiting) > 150 and len(lines) == 12
    assert lines[-1] == f"{len(waiting) - 11} more" and lines[0].startswith(min(waiting, key=lambda w: (
        t.reading.priority[w.who], w.start, w.who)).who)
    for s in [*t.found[::40], *(s for s in t.found if s.open)]:
        links, closing = t.chain(s)
        assert all(len(link.lines) <= 12 and len(line) < 900 for link in links for line in link.lines), s
        assert len(closing) < 600
    s = next(s for s in t.found if s.open and s.kind == "blocked")
    *_, last = t.chain(s)[0]
    many = int(re.fullmatch(r"([\d,]+) casualties waited", last.head)[1].replace(",", ""))
    assert many > 12 and last.lines[-1] == f"{many - 11} more"


def test_what_a_run_is_told_by_is_worked_out_once():
    t = played_and_read(run.load("r_l03"))
    s = t.found[0]
    assert t.found is t.found and t.chain(s) is t.chain(s)
