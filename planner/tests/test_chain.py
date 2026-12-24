"""The chain behind a stretch: what was full, what stood idle because of it, who waited, and how a lock closes."""

from collections import defaultdict
from copy import deepcopy
import re

import pytest

from planner import chain, run
from planner.account import Interval, Reading, read
from planner.chain import Teller, opening, picked
from planner.charts import blocks
from planner.tests.support import LOCKED, PINNED, PLAYED, cut, played, reading, stretches, teller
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
            "surgery asks for table, surgical team and itu bay together, and takes none until all are free"]),
        ("C (T1) and B (T2) waited", [
            "C (T1): asked for surgery at 60, given it at 480",
            "B (T2): asked for surgery at 30, waited on, to 930"])]
    assert closing == ""


def test_a_wait_that_ends_is_said_to_be_given_and_one_that_never_does_is_not():
    """C asks for surgery at 60 and has it at 480 in 01_110; in l2 its request to leave is open when the run locks."""
    assert told("01_110", "waiting/C//60")[0][-1][1] == ["C (T1): asked for surgery at 60, given it at 480"]
    assert told("l2_c_at_539", "waiting/C//929")[0][-1][1] == [
        "C (T1): asked for packaging to leave at 929, never given it"]


def test_units_that_stand_free_side_by_side_are_each_counted():
    """r_o01, while D waits from 168 to 328: one table free for its 160 minutes, and two bays, so 320 of them."""
    lines = told("r_o01", "waiting/D//168")[0][1][1]
    assert lines[:2] == ["table: free and unusable for 160 unit-minutes",
                         "itu bay: free and unusable for 320 unit-minutes"]


def test_a_chain_from_a_blocked_table_names_who_waited_behind_it():
    """r_half: C has finished surgery and waits for a nurse, whom A holds; B waits for the table C cannot leave."""
    links, _ = told("r_half", "blocked/table/C/330")
    assert [head for head, _ in links] == [
        "nurse: none free", "table and surgical team: blocked", "C (T1) and B (T2) waited"]
    assert "table: held by C, who could not move on" in links[1][1]


def test_a_chain_goes_further_left_where_a_holder_was_held_up_itself():
    """r_half: B waited for the table while C held it; C was done with it and waited for the nurse whom A held."""
    links, _ = told("r_half", "waiting/B//30")
    assert links[0] == ("nurse: none free", [
        "nurse: held by A (1 to 450)",
        "this held up C, who held table, surgical team and itu bay and waited for admission after surgery"])
    assert [head for head, _ in links[1:]] == [
        "table, surgical team and itu bay: none free", "surgical team and itu bay: free, unusable", "B (T2) waited"]


def test_what_a_holder_held_is_told_request_by_request():
    """r_l04: D is held up twice, first in theatre and then in a bay alone. The second is not said of the table."""
    head, lines = told("r_l04", "waiting/B//0")[0][0]
    assert head == "nurse: fewer free than asked for" and lines[1:] == [  # half a nurse is free, and more is asked for
        "this held up D, who held table, surgical team and itu bay and waited for admission after surgery",
        "this held up C, D and F, who held itu bay and waited for packaging to leave"]


def test_a_box_is_not_told_twice_where_a_lock_leads_round():
    """l1: C waits for a nurse whom B and C hold, and B, held up in its turn, waits for the same."""
    assert [head for head, _ in told("l1_two_bays_one_nurse", "waiting/C//690")[0]] == [
        "nurse: none free", "itu bay: blocked; ambulance: free, unusable", "C (T1) waited"]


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


@pytest.mark.parametrize("case", PINNED)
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


def test_a_lock_says_who_is_in_it_and_not_who_waits_behind_it():
    assert told("r_l01", "waiting/D//231")[1] == (
        "The chain closes on itself: A and B wait for nurse, and A and B hold all of it that is in use. Nothing "
        "further is due, so nothing is given back.")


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
    last = Interval(0, 0, {r: {who: ("working", 1)} for r, who in held.items()}, dict.fromkeys(held, 0), lines,
                    {line: {line[8:-2]: (1, 0)} for line in lines.values()})
    return Teller(Reading({"state": {"status": status}}, dict.fromkeys(held, 1), [last], {}, [], []), Names({}, {}))


def test_only_a_ring_of_waiting_holders_in_a_locked_run_is_a_lock():
    ring = dict(asks={"A": "bay", "B": "table", "C": "bay"}, held={"bay": "B", "table": "A"})
    assert "A and B wait for bay and table" in by_hand(**ring).loop({"C"})
    assert by_hand(**ring, status="drained").loop({"C"}) == ""
    assert by_hand({"C": "bay"}, {"bay": "B"}).loop({"C"}) == ""  # B waits for nothing, and will give it back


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


@pytest.mark.parametrize("case", PINNED)
def test_every_idle_or_blocked_block_drawn_leads_to_a_stretch_of_its_own(case):
    r, found = reading(case), [*stretches(case).values()]
    for b in blocks(r, [q for q in r.have if not teller(case).names.staff(q)]):
        s = picked(r, found, [b.state, b.resource, b.who, b.start, b.end])
        if b.state in ("wanted", "blocked"):
            assert (s.kind, s.of, s.who) == (b.state, b.resource, b.who) and s.start <= b.start and b.end <= s.end
