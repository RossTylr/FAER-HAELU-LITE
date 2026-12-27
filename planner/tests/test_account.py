"""The account: that it adds up in every case, that it says what the record says, and what it refuses."""

from copy import deepcopy

from engine.contract import digest
from engine.readback import inspect
import pytest

from planner import run
from planner.account import STATES, Holding, Reading, Unbalanced, account, read, runs, shares
from planner.tests.support import (LOCKED, ONE_BED, PINNED, PLAYED, SURGE, arriving, by_hand, counted, cut, drawn, facing,
                                   overdrawn, played, queued, reading, staff_limit, told, warded)

# Ruling R26. For each case of ten casualties or more: the minute halfway from the first arrival to the last and how
# many were waiting then, the minute of the last and how many were waiting just before it, and the minute from which
# capacity was exceeded, if the run drained and it was. Counted from the events alone, by a script that uses nothing of
# planner/account.py.
QUEUES = {
    "r_l01": (370, 3, 734, 9, None), "r_l02": (410, 7, 799, 10, None), "r_w02": (180, 8, 360, 9, 22),
    "r_w07": (277, 6, 554, 8, 0), "r_w09": (291, 2, 477, 9, 106), "r_w10": (274, 1, 455, 9, 259),
    "r_w11": (82, 5, 152, 8, 33), "r_w12": (78, 2, 123, 3, 34), "r_w13": (468, 0, 813, 7, 643),
    "r_w14": (156, 2, 312, 9, 24), "r_w15": (31, 4, 62, 6, 13), "r_w17": (116, 1, 217, 7, 97),
    "r_w18": (242, 7, 454, 10, 63), "r_w19": (181, 8, 362, 10, 42), "r_w20": (283, 4, 488, 5, 78),
    "r_w21": (396, 1, 656, 9, 322), "r_w22": (24, 7, 48, 7, None), "r_w24": (55, 1, 110, 7, 22)}


def test_every_pinned_case_is_read_and_so_is_each_of_the_two_with_a_ward():
    assert len(PINNED) >= 41 and set(LOCKED) <= set(PINNED) and {*PINNED, ONE_BED, SURGE} <= set(PLAYED)


@pytest.mark.parametrize("case", PLAYED)
def test_the_states_sum_to_what_the_facility_has_times_the_run(case):
    """The identity, for every resource, by the pool table as it stands; and the same figures as the engine's own reader
    finds in the same record. Only of what is measured may more be drawn than there is, and none is free then."""
    _, record, have = played(case)
    r, theirs = reading(case), inspect(record, digest(record))
    assert list(r.rows) == list(have)
    for name, row in r.rows.items():
        assert tuple(row.states) == STATES and row.have == have[name]
        assert sum(row.states.values()) - row.short == have[name] * record["until"], name
        assert row.short >= 0 and (name in run.measured() or not row.short), name
        assert min(row.states.values()) >= 0 and 0 <= row.wanted <= row.states["free"], name
        assert 0 <= row.surge <= row.states["working"] + row.states["blocked"], name  # a part of them, and no other state
    assert {name: row.states for name, row in r.rows.items()} == theirs["totals"]
    assert sum(w.end - w.start for w in r.waits) == theirs["wait_total"]
    assert sorted([h.resource, h.who, h.start, h.end, h.state, h.units] for h in r.holdings if h.end > h.start) \
        == sorted(theirs["intervals"])


COUNTED = ("wanted", "waited", "held", "wants", "short", "peak", "surge")


@pytest.mark.parametrize("case", PLAYED)
def test_free_but_wanted_waited_and_surge_are_the_same_counted_a_minute_at_a_time(case):
    count = by_hand(case)
    for figure in COUNTED:
        assert {r: getattr(row, figure) for r, row in reading(case).rows.items()} == count[figure], figure


@pytest.mark.parametrize("beds, surge_places, ready, most", [(1, 0, 0, 0), (1, 1, 0, 1), (2, 1, 0, 0), (1, 3, 4000, 3)])
def test_so_they_are_of_twelve_casualties_over_three_days_and_a_ward(beds, surge_places, ready, most):
    """Whatever the ward has, and whether the ambulances are there or open so late that it fills with those who are fit to
    move: then up to three more lie in it than it has beds, some of them blocked, while a place of it is reserved for
    another still in surgery or is being turned round."""
    raw = warded(drawn(18, 4, 3), beds, surge_places, ready)
    r = told(raw).reading
    count = counted(raw, r.record, r.have)
    for figure in COUNTED:
        assert {q: getattr(row, figure) for q, row in r.rows.items()} == count[figure], figure
    over = [i for i in r.intervals if i.surge("ward", beds)]
    assert max((i.surge("ward", beds) for i in over), default=0) == most and bool(r.rows["ward"].surge) == bool(most)
    states = {state for i in over for state, _ in i.held["ward"].values()}
    assert not ready or states == {"working", "blocked", "reserved", "turnaround"}


# ---- a ward


@pytest.mark.parametrize("case, have, surge, over", [(ONE_BED, 1, 0, range(0)), (SURGE, 2, 135, range(300, 435))])
def test_surge_is_what_the_two_hand_cases_sign_of_it(case, have, surge, over):
    """Ruling R25, and the head of 13_ward_surge: two casualties are in a ward of one bed from 300 to 435. Until 465 both
    of its places are still held, but one of them is being turned round after W, and nobody lies in it."""
    r = reading(case)
    assert (r.have["ward"], r.rows["ward"].surge) == (have, surge) and r.beds == {"ward": 1}
    assert [minute for i in r.intervals if i.surge("ward", 1) for minute in range(i.start, i.end)] == [*over]
    assert r.surge_places == ({"ward": 1} if have > 1 else {})
    after = [sorted(state for state, _ in i.held["ward"].values()) for i in r.over(435, 465)]
    assert all(states == ["turnaround", "working"] for states in after) == (case == SURGE)


def test_a_bed_reserved_for_a_casualty_still_in_surgery_holds_nobody_and_is_no_surge():
    """W and X need ward care only and come together. X's surgery is from 90 to 150, with W in the one bed from 60 and a
    surge place reserved for X (ruling R38): the ward is in surge from the minute X comes into it."""
    one = next(c for c in run.load(SURGE)["casualty"] if c["id"] == "W")
    r = told(warded([one | {"id": who, "arrives_min": 0} for who in "WX"], 1, 1)).reading
    held = [(i.start, i.end, {who: state for who, (state, _) in i.held["ward"].items()}) for i in r.intervals]
    assert (90, 150, {"W": "working", "X": "reserved"}) in held
    assert min(i.start for i in r.intervals if i.surge("ward", 1)) == 150


def test_a_run_cut_short_as_a_ward_comes_to_be_in_surge_has_none_of_its_minutes_and_ends_in_it():
    """Case 13 cut at 300, the minute in which B steps down beside W."""
    record, have = cut(SURGE, 300)
    r = read(record, have, run.measured(), {"ward": 1})
    assert (r.rows["ward"].surge, r.last["ward"].surge) == (0, 1) and "surge" in r.stood
    assert "surge" not in reading(ONE_BED).stood and "surge" in reading(SURGE).stood


def test_a_run_read_with_no_beds_counted_has_no_surge():
    _, record, have = played(SURGE)
    assert not any(row.surge for row in read(record, have, run.measured()).rows.values())


@pytest.mark.parametrize("case, end, wanted, waits, short", [
    ("01_110", 1440, {"table": 570, "team": 630}, 1320, {"bay": 1320, "table": 450, "team": 360}),
    ("s0_110_two_bays", 990, {"table": 120, "team": 180, "bay": 150}, 570, {"bay": 300, "table": 450, "team": 360})])
def test_the_figures_the_papers_read_from_two_runs(case, end, wanted, waits, short):
    r = reading(case)
    assert r.end == end and sum(w.end - w.start for w in r.waits) == waits
    assert {name: row.wanted for name, row in r.rows.items() if row.wanted} == wanted
    assert {name: row.waited for name, row in r.rows.items() if row.waited} == short


def test_who_waited_and_what_an_idle_table_was_waiting_for():
    r = reading("01_110")
    assert [(w.who, w.start, w.end, w.open) for w in r.waits] == [("B", 30, 930, False), ("C", 60, 480, False)]
    assert r.rows["table"].wants == {"bay": 570} and r.rows["team"].wants == {"bay": 630, "table": 60}
    assert r.rows["nurse"].peak == 60 and r.rows["doctor"].peak == 30  # points, 60 to a person


@pytest.mark.parametrize("case", PLAYED)
def test_a_platform_is_off_until_it_opens_and_nothing_else_is(case):
    raw, record, have = played(case)
    platform = raw["facility"]["platform"][0]
    shut = platform["count"] * min(platform.get("ready_min", 0), record["until"])
    off = {r: row.states["off"] for r, row in reading(case).rows.items()}
    assert off == {**dict.fromkeys(have, 0), "vehicle": shut}


@pytest.mark.parametrize("limits, wanted", [(dict(nurse=False, doctor=False), {}), ({}, {"doctor": 15 * 60})])
def test_a_bay_is_blocked_from_fit_to_move_until_the_ambulances_open(limits, wanted, monkeypatch):
    """r_delay: the one casualty is fit to move at 390, and the two ambulances open at 450."""
    staff_limit(monkeypatch, **limits)
    rows = reading("r_delay").rows
    assert rows["vehicle"].states["off"] == 900 and rows["bay"].states["blocked"] == 60
    assert rows["vehicle"].held == 240 and rows["vehicle"].peak == 1  # neither of them held while they were shut
    assert rows["bay"].blocks == {"vehicle": 60}
    # packaging asks for a quarter of a doctor, 15 points, along with the ambulance: free, and no use without it; but
    # nobody waits for a doctor who is measured
    assert {r: row.wanted for r, row in rows.items() if row.wanted} == wanted


@pytest.mark.parametrize("until", [100, 480, 500])
def test_a_run_cut_short_is_read_to_the_minute_it_is_cut_at_and_no_further(until):
    record, have = cut("01_110", until)
    r = read(record, have)
    assert r.status == "pending" and r.end == until and r.exceeded is None
    assert all(sum(row.states.values()) == have[q] * until for q, row in r.rows.items())
    assert max(x.end for x in (*r.waits, *r.holdings)) == until


@pytest.mark.usefixtures("staff_limit")
@pytest.mark.parametrize("case", PINNED)
def test_capacity_was_exceeded_where_more_waited_just_before_the_last_arrival_than_halfway_to_it(case):
    """Of the sixteen cases with ten casualties or more that drained, all but r_w22."""
    r = reading(case)
    assert (len(r.priority) >= 10) == (case in QUEUES) and (r.status == "locked") == (case in LOCKED)
    if case in QUEUES:
        half, before, last, then, since = QUEUES[case]
        assert r.queue == [(half, before), (last, then)] and r.exceeded == since
    else:
        assert r.exceeded is None


@pytest.mark.parametrize("seed", range(1, 13))
def test_a_drawn_list_is_judged_as_a_count_a_minute_at_a_time_judges_it(seed):
    """Twelve lists of some twelve casualties, on which one bay keeps up for some and not for others. queued() counts
    who waits all through each minute, so the last of its counts here is of the minute before the last arrival."""
    people = drawn(seed, 4, 3)
    r, minutes = facing(*people).reading, [c["arrives_min"] for c in people]
    count, half, last = queued(r.record), (min(minutes) + max(minutes)) // 2, max(minutes)
    assert r.queue == [(half, count[half]), (last, count[last - 1])]
    idle = [minute + 1 for minute in range(last) if not count[minute]]  # the end of each minute in which nobody waited
    grew = len(people) >= 10 and count[last - 1] > count[half]
    assert r.exceeded == (max(idle, default=0) if grew else None)


def test_twelve_drawn_lists_hold_runs_that_were_exceeded_and_runs_of_ten_or_more_that_were_not():
    found = [(r.exceeded is None, len(r.priority) >= 10)
             for r in (facing(*drawn(seed, 4, 3)).reading for seed in range(1, 13))]
    assert {*found} >= {(True, True), (False, True)}


@pytest.mark.parametrize("minutes, queue, since", [
    (range(10), [(4, 4), (9, 8)], 1), (range(9), [(4, 4), (8, 7)], None),  # ten, and nine, which are too few
    ([*[0] * 9, 300, 400, 400], [(200, 8), (400, 8)], None),  # as many, until two more come in the last one's minute
    ([*[0] * 9, 1100], [(550, 7), (1100, 5)], None),  # fewer
    ([30] * 10, [(30, 9), (30, 0)], None),  # all in one minute, which is the first, the last and the one halfway
    ([*range(0, 9000, 1000), 8010], [(4005, 0), (8010, 0)], None)])  # none ever waits but the last to arrive
def test_the_edges_of_what_is_judged(minutes, queue, since):
    r = arriving(*minutes).reading
    assert r.status == "drained" and r.queue == queue and r.exceeded == since


def test_a_queue_that_clears_in_the_minute_of_the_last_arrival_is_counted_and_marked_from_before_it():
    """Of three who come at 14,000 one waits, and in the minute that one is served the last comes and is served too."""
    r = arriving(*range(0, 14000, 2000), 14000, 14000, 14546, case="r_w02").reading
    count = queued(r.record)
    assert count[14247:14249] == [0, 1] and count[14545:14547] == [1, 0] and r.end > 14546
    assert r.queue == [(7273, 0), (14546, 1)] and r.exceeded == 14248


def event(record: dict, name: str, who: str = "") -> dict:
    return next(e for e in record["events"] if e["event"] == name and who in ("", e.get("who")))


def late(record: dict, name: str) -> None:
    """Move an event to the end of the record, its minute unchanged."""
    record["events"].append(record["events"].pop(record["events"].index(event(record, name))))


# What is changed, in which run (one in which nobody waits, where no barrier would speak of it), and what is said of it.
ALTERED = {
    "more held than there is": ("r_alone", "2 units held, and the facility has 1",
                                lambda r: event(r, "operate")["changes"][0].__setitem__(2, 2)),
    "nothing held, and written as held": ("r_alone", "0 units held",
                                          lambda r: event(r, "operate")["changes"][0].__setitem__(2, 0)),
    "a state there is no word for": ("r_alone", "no known state",
                                     lambda r: event(r, "operate")["changes"][0].__setitem__(1, "resting")),
    "a resource the facility lacks": ("r_alone", "gives no such thing",
                                      lambda r: event(r, "operate")["changes"][0].__setitem__(0, "pump")),
    "a minute out of order": ("r_alone", "out of order", lambda r: late(r, "table_ready")),
    "an event after the end": ("r_alone", "after the run's end", lambda r: r["events"][-1].update(t=r["until"] + 1)),
    "a unit never given back": ("r_alone", "the holdings the record says it ends with",
                                lambda r: event(r, "bay_ready")["changes"].clear()),
    "a unit given back twice": ("r_alone", "given back, not held",
                                lambda r: event(r, "bay_ready")["changes"].append(["bay", "free", 0])),
    "an ending with one more waiting": ("r_alone", "the casualties waiting whom the record says it ends with",
                                        lambda r: r["state"]["waiting"].append([0, "operate", "A"])),
    "a wait left out": ("01_110", "is given what it never asked for",
                        lambda r: event(r, "entry", "B").update(join="")),
    "a wait for what is not in the facility": ("01_110", "is not in the facility",
                                               lambda r: event(r, "entry", "B").update(join="operate/pump=1")),
    "a barrier left out": ("01_110", "does not say truly", lambda r: r["events"].remove(event(r, "barrier"))),
    "a barrier with one more free": ("01_110", "does not say truly",
                                     lambda r: event(r, "barrier")["missing"][0].__setitem__(2, 1)),
    "a barrier that leaves a want out": ("01_110", "does not say truly",
                                         lambda r: event(r, "barrier")["missing"].pop()),
    "a barrier that names another holder": ("01_110", "names holders who do not hold it",
                                            lambda r: event(r, "barrier")["missing"][0][3][0].__setitem__(0, "C")),
}


@pytest.mark.parametrize("what", ALTERED)
def test_an_altered_record_gives_no_account(what):
    case, words, change = ALTERED[what]
    _, record, have = played(case)
    record = deepcopy(record)
    change(record)
    with pytest.raises(Unbalanced, match=words):
        read(record, have)


def test_a_wait_for_what_is_free_is_refused():
    """The engine gives what can be given. A record in which a casualty waits short of nothing is not one of its own."""
    asked = "operate/table=1"
    events = [dict(t=0, event="entry", who="A", changes=[], join=asked, take=""),
              dict(t=0, event="barrier", line=asked, missing=[]),
              dict(t=10, event="operate", who="A", changes=[["table", "working", 1]], join="", take=asked),
              dict(t=20, event="table_ready", who="A", changes=[["table", "free", 0]], join="", take="")]
    record = dict(input=played("01_110")[0], until=20, events=events,
                  state=dict(status="drained", held={"table": {}}, waiting=[]))
    with pytest.raises(Unbalanced, match="does not say truly"):
        read(record, {"table": 1})
    events[1]["missing"], events[2]["t"] = [["table", 1, 0, []]], 0  # asked for and given in one minute: nothing waits
    assert read(record, {"table": 1}).rows["table"].states["working"] == 20


NURSE = frozenset({"nurse"})


def test_what_is_measured_is_counted_beyond_what_there_is_and_is_never_free_below_nought_nor_waited_for():
    """Of the nurse's 60 points: 60 drawn from 0, 90 from 10, 105 from 40, 45 from 50, and 60 from 60 to 70."""
    r = read(*overdrawn(), NURSE)
    nurse, vehicle = r.rows["nurse"], r.rows["vehicle"]
    assert nurse.states == dict.fromkeys(STATES, 0) | {"working": 600 + 2700 + 1050 + 450 + 600, "free": 150}
    assert (nurse.short, nurse.peak) == (30 * 30 + 45 * 10, 105)
    assert sum(nurse.states.values()) - nurse.short == 60 * 70 and sum(vehicle.states.values()) == 70
    assert [(i.free["nurse"], i.short["nurse"]) for i in r.intervals] == [
        (0, 0), (0, 30), (0, 30), (0, 45), (15, 0), (0, 0), (60, 0)]
    # 15 points stand free for ten minutes as D, who asked for 30, waits for the ambulance. Nobody waits for the nurse,
    # so they are not free but wanted
    assert (nurse.wanted, nurse.wants, nurse.waited, vehicle.waited, vehicle.short) == (0, {}, 0, 20 + 40, 0)
    assert all(lacks == {"vehicle": (1, 0)} for i in r.intervals for lacks in map(i.lacks, i.asks))
    cut_up(r, 15, 0, 70)


@pytest.mark.parametrize("measured", [frozenset(), frozenset({"vehicle"})])
def test_a_resource_that_limits_is_refused_where_more_of_it_is_drawn_than_there_is(measured):
    with pytest.raises(Unbalanced, match="nurse, minute 10: 90 units held, and the facility has 60"):
        read(*overdrawn(), measured)


def test_a_thing_is_refused_beyond_what_there_is_though_staff_are_measured_and_so_is_a_wait_for_staff():
    record, have = overdrawn()
    record["events"][2]["changes"].append(["vehicle", "working", 1])
    with pytest.raises(Unbalanced, match="vehicle, minute 10: 2 units held, and the facility has 1"):
        read(record, have, NURSE)
    record, have = overdrawn()
    held = [[who, "working", units] for who, units in (("A", 60), ("B", 30))]
    record["events"][5]["missing"].append(["nurse", 15, 0, held])  # which the engine says of nothing that is measured
    with pytest.raises(Unbalanced, match="minute 20: the record does not say truly"):
        read(record, have, NURSE)


def test_a_facility_that_is_not_the_run_s_own_gives_no_account():
    _, record, have = played("01_110")
    for other in ({**have, "bay": 2}, {**have, "table": 0}):
        with pytest.raises(Unbalanced):
            read(record, other)


def test_states_that_do_not_sum_are_refused():
    r = reading("01_110")
    with pytest.raises(Unbalanced, match="its states sum to"):
        account(r.intervals[:3] + r.intervals[4:], r.have)


def test_a_hold_goes_on_through_every_state_and_ends_where_the_resource_is_given_back():
    """A casualty that takes a table again later has held it twice, as one that returns to theatre would."""
    changes = [("working", 0, 10), ("turnaround", 10, 15), ("working", 20, 30)]
    twice = [Holding("table", "A", state, 1, start, end, False) for state, start, end in changes]
    holds = Reading({}, {"table": 1, "bay": 1}, [], {}, [], twice).holds
    assert [[h.end for h in hold] for hold in holds["table"]] == [[10, 15], [30]] and holds["bay"] == []


def test_runs_join_what_does_not_change_and_keep_nothing_empty_but_the_last():
    steps = [(0, 10, {"a": 1}), (10, 20, {"a": 1, "b": 1}), (20, 20, {"a": 2, "b": 1})]
    assert runs(steps) == [("a", 1, 0, 20, False), ("b", 1, 10, 20, True), ("a", 2, 20, 20, True)]
    assert runs([(0, 5, {"a": 1}), (5, 5, {"a": 2}), (5, 9, {"a": 1})]) == [
        ("a", 1, 0, 5, False), ("a", 1, 5, 9, True)]


def cut_up(r: Reading, length: int, start: int, end: int) -> None:
    """The shares of some minutes of a run, held to its waits, its intervals and what the facility has."""
    found = shares(r, length, start, end)
    assert [one.start for one in found] == [*range(start, end, length)] and [one.end for one in found] == [
        *(one.start for one in found[1:]), end]
    for one in found:
        minutes = range(one.start, one.end)
        for q, have in r.have.items():
            beyond = sum(i.short[q] * (min(i.end, one.end) - max(i.start, one.start))
                         for i in r.over(one.start, one.end))
            assert sum(one.rows[q].states[state] for state in STATES) == have * len(minutes) + beyond
            assert 0 <= one.rows[q].wanted <= one.rows[q].states["free"]
            assert 0 <= one.rows[q].surge <= one.rows[q].states["working"] + one.rows[q].states["blocked"]
        for p in {*r.priority.values()}:
            theirs = [w for w in r.waits if r.priority[w.who] == p]
            assert one.waited[p] == sum(max(0, min(w.end, one.end) - max(w.start, one.start)) for w in theirs)
            at = [one.start, *(w.start for w in theirs if w.start in minutes or w.start == one.end == r.end)]
            assert one.most[p] == max(sum(w.start <= t < w.end or w.open and t == w.end for w in theirs) for t in at)


@pytest.mark.parametrize("case", PLAYED)
def test_a_run_cut_into_intervals_loses_nothing(case):
    """However long they are: over them the states of each resource sum to the account's own row, and in each to what the
    facility has times its length; and the waits are the waits. The same holds of some minutes of the run alone."""
    r = reading(case)
    for length in (50, 60, r.end):
        found = shares(r, length)
        cut_up(r, length, 0, r.end)
        for q, row in r.rows.items():
            assert {state: sum(one.rows[q].states[state] for one in found) for state in STATES} == row.states
            assert [sum(getattr(one.rows[q], part) for one in found) for part in ("wanted", "surge")] == [
                row.wanted, row.surge]
    cut_up(r, 35, r.end // 3, 2 * r.end // 3)


@pytest.mark.usefixtures("staff_limit")
def test_a_day_s_stream_cut_into_intervals_loses_nothing_and_counts_those_who_begin_to_wait_as_it_locks():
    raw = facing(*drawn(1, 25, 2), case="l1_two_bays_one_nurse")
    r = raw.reading
    assert r.status == "locked" and len(r.waits) > 40
    cut_up(r, 30, 0, r.end)
    cut_up(r, r.end, 0, r.end)
    assert shares(r, 30)[-1].most.total() >= len(r.record["state"]["waiting"])
