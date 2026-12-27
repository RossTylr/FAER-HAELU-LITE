"""Several designs side by side: the figures of the reference pair, each run read as it is read alone, and sentences
that state a difference and prefer nothing."""

from collections import Counter
from copy import deepcopy
from dataclasses import replace
from itertools import combinations, pairwise
import re

import pytest

from planner import account, charts, compare, design, run, store, words
from planner.account import STATES
from planner.compare import Line, Side
from planner.tests.support import (ONE_BED, PLAYED, SENT_ON, SURGE, by_table, drawn, facing, holding, locked_at_once,
                                   told)
from planner.tests.test_facts import never
from planner.words import WANTED

ONE, TWO, LOCKS = "01_110", "s0_110_two_bays", "l1_two_bays_one_nurse"
NEVER_HERE = re.compile(r"\b(fix\w*|bottleneck\w*|efficien\w*|under-used|needed|sooner|sav(e|es|ed|ing)|prefer\w*|win\w*|"
                        r"faster|slower|gain\w*|lost|loses)\b", re.I)


def named(name: str, raw: dict) -> Side:
    """A design that goes by this name, played and read."""
    t = told(raw)
    return Side(name, t.reading, t.names)


@by_table
def side(case: str, casualties: str = ONE) -> Side:
    """One case's facility played against one case's casualties."""
    return named(case, run.world(case, run.load(case)["facility"], casualties, run.load(casualties)["casualty"]))


def beside(*cases: str) -> list[Side]:
    return compare.beside([side(case) for case in cases])


def against(people: list[dict], *cases: str) -> list[Side]:
    """Some cases' facilities, each played against these casualties."""
    found = {case: facing(*people, case=case) for case in cases}
    return compare.beside([Side(case, t.reading, t.names) for case, t in found.items()])


def cut_short(ready: int) -> Side:
    """The opening case with ambulances that open at a minute the engine never plays to, or plays last of all."""
    raw = deepcopy(run.load(ONE))
    raw["facility"]["platform"][0]["ready_min"] = ready
    return named("mine", raw)


def figures(lines: list[Line]) -> dict[tuple[str, str], tuple]:
    return {(x.of, x.what): x.figures for x in lines}


def test_the_reference_pair_differs_by_what_the_records_say():
    sides = beside(ONE, TWO)
    differ, same = compare.split(compare.things(sides))
    assert figures(differ) == {
        ("", "minutes the run is read for"): (1440, 990), ("table", "free"): (990, 540), ("table", WANTED): (570, 120),
        ("team", "free"): (1080, 630), ("team", WANTED): (630, 180), ("bay", "how many"): (1, 2),
        ("bay", "free"): (150, 690), ("bay", WANTED): (0, 150), ("vent", "free"): (990, 540),
        ("vehicle", "free"): (2220, 1320)}
    assert differ[0].what == "minutes the run is read for" and differ[0].differences == [-450]
    assert [x.differences for x in differ if x.of == "bay"] == [[1], [540], [150]]
    assert {k: v[0] for k, v in figures(same).items() if k[0] == "bay" and v[0]} == {
        ("bay", "working"): 840, ("bay", "reserved"): 360, ("bay", "turnaround"): 90}
    waits = figures(compare.waited(sides))
    assert waits["", "waited in all"] == (1320, 570) and waits["bay", "short of it"] == (1320, 300)
    assert waits["table", "short of it"] == (450, 450) and waits["team", "short of it"] == (360, 360)


@pytest.mark.usefixtures("staff_limit")
def test_a_design_that_locks_is_counted_to_the_minute_it_locks_and_no_further():
    sides = beside(ONE, TWO, LOCKS)
    things, waits = figures(compare.things(sides)), figures(compare.waited(sides))
    assert waits["", "waited in all"][2] == 780 and waits["nurse", "short of it"] == (0, 0, 210)
    assert things["bay", "blocked"] == (0, 0, 90) and things["table", "blocked"] == (0, 0, 120)
    assert things["vehicle", WANTED] == (0, 0, 90)
    assert things["", "minutes the run is read for"] == (1440, 990, 780)
    assert [s.stop for s in sides] == ["ended at minute 1,440", "ended at minute 990", "locked at minute 780"]
    assert ("own last minute and no further: 01_110 to minute 1,440, s0_110_two_bays to minute 990 and "
            "l1_two_bays_one_nurse to minute 780.") in compare.window(sides)


@pytest.mark.usefixtures("staff_limit")
def test_what_is_told_of_a_design_is_what_its_own_record_says_whatever_stands_beside_it():
    """Ruling R29, over every pair of the cases' facilities, and over three: the end, the rows, the waits and the
    holdings are those of the record read alone. Each account sums to what the design has times its own length."""
    every = [*pairs(), (ONE, TWO, LOCKS), (LOCKS, ONE, TWO)]
    alone = {case: account.read(run.play(side(case).reading.record["input"]), side(case).reading.have,
                                beds=side(case).reading.beds) for case in {case for cases in every for case in cases}}
    assert len({r.end for r in alone.values()}) > 20 and {r.status for r in alone.values()} == {"drained", "locked"}
    for cases in every:
        for s in beside(*cases):
            r, own = s.reading, alone[s.name]
            assert (r.end, r.rows, r.waits, r.holdings) == (own.end, own.rows, own.waits, own.holdings), (cases, s.name)
            assert r.end == r.record["until"] and all(
                sum(row.states[state] for state in STATES) == r.have[q] * r.end for q, row in r.rows.items())


@pytest.mark.parametrize("ready, until", [(10**9, 10**9), (10**9 + 1, 390)])
def test_a_run_cut_short_is_compared_under_its_name_and_is_not_said_to_have_ended(ready, until):
    """Read to its own last minute, whether it is the longest of those compared or not."""
    sides = compare.beside([side(ONE), cut_short(ready)])
    assert sides[1].reading.status == "pending" and sides[1].stop == f"read to minute {until:,}, still going"
    assert compare.facts(sides)[2].startswith(
        f"01_110 ended at minute 1,440 and mine is read to minute {until:,}, still going. Of 3 casualties")
    assert "mine ended" not in " ".join([*compare.facts(sides), compare.window(sides)])
    assert compare.things(sides)[0] == Line("", "minutes the run is read for", (1440, until))  # and not its length
    assert f"01_110 to minute 1,440 and mine to minute {until:,}." in compare.window(sides)


def test_a_difference_is_the_later_design_s_figure_less_the_first_s():
    assert Line("", "", (5, 3, 9)).differences == [-2, 4] and Line("", "", (5, 3, 9)).spread == 6


def test_runs_of_different_casualties_are_not_put_side_by_side():
    with pytest.raises(compare.Unlike, match="same casualties"):
        compare.beside([side(ONE), side(TWO, "03_priority")])


# ---- a ward, beside another or beside none


def warded(*cases: str) -> list[Side]:
    """Some cases' facilities against the casualties of hand case 12, which are those of 13."""
    return compare.beside([side(case, ONE_BED) for case in cases])


def test_one_ward_bed_beside_one_bed_and_a_surge_place_differ_by_what_the_two_hand_cases_sign():
    """12_ward_one_bed: the bay is blocked for 165 minutes, and the run ends at 1,260. 13_ward_surge: never, and at 1,095;
    and for 135 minutes there are two in the ward of one bed."""
    sides = warded(ONE_BED, SURGE)
    went = figures(compare.things(sides))
    assert went["bay", "blocked"] == (165, 0) and went["", "minutes the run is read for"] == (1260, 1095)
    assert went["ward", "how many"] == (1, 2) and went["ward", "surge"] == (0, 135)
    assert went["ward", "working"] == (855, 855) and ("bay", "surge") not in went
    assert compare.numerals(sides) == [
        ("165 / 0", "unit-minutes itu bay stood blocked, and 2 more by as much"),
        ("435 / 270", "casualty-minutes waited short of itu bay, and 1 more by as much"),
        ("1,260 / 1,095", "the last minute each run is read to")]
    stood, short, stopped = compare.facts(sides)
    assert stood.startswith("Itu bay, blocked: 165 unit-minutes in 12_ward_one_bed and 0 in 13_ward_surge. ")
    assert "Casualty-minutes waited short of ward: 165 in 12_ward_one_bed and 0 in 13_ward_surge. " in short
    assert stopped.startswith("12_ward_one_bed ended at minute 1,260 and 13_ward_surge ended at minute 1,095. ")
    facilities = [run.load(case)["facility"] for case in (ONE_BED, SURGE)]
    assert store.catalogue().beside(facilities) == ([("ward, surge places", ["0", "1"])], 23)
    assert compare.routed([ONE_BED, SURGE], facilities) == ""  # both by the ward's


@pytest.mark.parametrize("cases", [(ONE, SURGE), (SURGE, ONE), (ONE_BED, ONE, SURGE)])
def test_a_ward_that_one_design_lacks_is_nought_there_and_stands_in_one_order_whichever_design_comes_first(cases):
    """And what the laydown without one has for each figure of it is that it has no ward."""
    sides, none = warded(*cases), cases.index(ONE)
    assert compare.resources(sides, staff=False) == ["table", "team", "bay", "ward", "vent", "vehicle"]
    of_it = {what: found for (of, what), found in figures(compare.things(sides)).items() if of == "ward"}
    assert len(of_it) == 9 and all(found[none] == 0 for found in of_it.values()) and compare.called(sides, "ward") == "ward"
    assert figures(compare.waited(sides))["ward", "short of it"][none] == 0 and "ward" not in compare.alike(sides)
    facilities = [run.load(case)["facility"] for case in cases]
    found, same = store.catalogue().beside(facilities)
    assert [figure for figure, _ in found] == [f"ward, {words.figure(field, routes=['ward'])}" for field in (
        "ward beds", "surge places", "turnaround_min", "step_down_after_min")] and same == 20
    assert all(values[none] == "no ward" and "no ward" not in values[:none] + values[none + 1:] for _, values in found)
    by = {ONE: "by the standard route"}
    assert compare.routed([*cases], facilities) == ("The laydowns do not all go by one route: " + words.listed(
        f"{case} {by.get(case, 'by the route ward')}" for case in cases) + ".")


def test_a_lane_is_drawn_of_a_ward_in_the_designs_that_have_one_and_its_surge_under_it_there():
    sides, fig = figure(ONE, ONE_BED, SURGE, casualties=ONE_BED)
    lanes = [label for label in fig.layout.yaxis.ticktext if label.startswith("ward") or label == "surge"]
    assert lanes == ["ward", "ward<br>1 bed, 1 surge", "surge"]
    strip, = (trace for trace in fig.data if trace.name == "surge")
    assert (strip.base, strip.x) == ((300,), (135,))
    assert heads(fig) == " ".join(f"{s.name}: {s.stop}" for s in sides)


def test_designs_without_staff_or_by_a_route_of_their_own_are_compared_by_what_they_have():
    """A theatre alone, with one table and with two, by a route that their files write out."""
    people, one = run.load(ONE_BED)["casualty"], holding("theatre") | {"route": SENT_ON}
    two = design.put(one, ("module", 0, "places"), 2)
    sides = compare.beside([named(name, run.world(name, facility, "x", people)) for name, facility in (
        ("one", one), ("two", two))])
    assert compare.staffed(sides) == [] and compare.resources(sides, staff=False) == ["table", "team", "vehicle"]
    assert compare.routed(["one", "two"], [one, two]) == "" and compare.numerals(sides)[1] == (
        "90 / 0", "casualty-minutes waited short of table")
    assert compare.routed(["one", "a ward"], [one, run.load(SURGE)["facility"]]) == (
        "The laydowns do not all go by one route: one by a route of its own and a ward by the route ward.")


# ---- what is left out, and the words


def test_what_did_the_same_minute_by_minute_has_no_lane_and_nothing_else_is_left_out():
    assert compare.alike(beside(ONE, TWO)) == ["vent"]
    assert compare.alike(beside(ONE, ONE)) == compare.resources(beside(ONE, ONE), staff=False)
    assert "vehicle" not in compare.alike(beside(ONE, "r_delay"))


def test_a_thing_that_did_the_same_is_left_out_only_where_each_design_has_as_many():
    """Three ambulances do what two did, and the third stands free throughout: how many there are is a difference."""
    raw = deepcopy(run.load(ONE))
    raw["facility"]["platform"][0]["count"] = 3
    assert compare.alike(compare.beside([side(ONE), named("more", raw)])) == ["table", "team", "bay", "vent"]


def test_what_did_as_much_for_other_casualties_or_differs_in_the_third_design_alone_is_not_left_out():
    """By priority or by age alone the table works the same minutes, but not for the same casualties."""
    sides = compare.beside([side(case, "03_priority") for case in (ONE, "r_age")])
    assert compare.alike(sides) == ["vent"]
    assert not {line.of for line in compare.split(compare.things(sides))[0]} & {"table", "team"}
    assert compare.alike(beside(ONE, ONE, LOCKS)) == ["vent"]


def variant(name: str, people: list[dict], changes: dict[tuple, object]) -> Side:
    """The opening case's facility with some of its figures changed, played against these casualties."""
    facility = run.load(ONE)["facility"]
    for path, value in changes.items():
        facility = design.put(facility, path, value)
    return named(name, run.world(name, facility, "x", people))


THEATRES = {("module", 0, "places"): 2, ("module", 0, "staff", "surgical_team"): 2}


@pytest.mark.usefixtures("staff_limit")
def test_what_ends_in_another_state_in_one_design_is_not_left_out_though_no_minute_differs():
    """B four times, two of them at 240, in two theatres. With one nurse the run locks at 300 as D and E come to be held
    in theatre: the teams stand blocked in that last minute, which draws no block. With three nurses they do not."""
    one = run.load(ONE)["casualty"][1]
    people = [one | {"id": who, "arrives_min": minute} for who, minute in zip("BCDE", (0, 0, 240, 240))]
    sides = compare.beside([variant(f"{n} nurses", people, THEATRES | {
        ("module", 1, "places"): 4, ("module", 1, "staff", "nurse"): n}) for n in (1, 3)])
    assert [ending(s.reading.record)[1].get("team", 0) for s in sides] == [2, 0]
    assert compare.alike(sides) == ["vent"]


@pytest.mark.usefixtures("staff_limit")
def test_what_stands_free_in_the_last_minute_of_both_and_is_asked_for_in_one_alone_is_not_alike():
    """The same run twice, two ambulances asked for as it locks and free; but in one of them, by hand, by nobody. No
    minute and no holding differs between the two, only what is asked for in a last minute that has no length."""
    t = locked_at_once()
    one, last = Side("one", t.reading, t.names), t.reading.intervals[-1]
    assert last.wanted["vehicle"] and last.length == 0 and "vehicle" in compare.alike([one, one])
    other = replace(t.reading, intervals=[*t.reading.intervals[:-1], replace(last, asks={})])
    assert other.intervals[-1].held == last.held and not other.intervals[-1].wanted.get("vehicle")
    assert "vehicle" not in compare.alike([one, Side("other", other, t.names)])


@pytest.mark.usefixtures("staff_limit")
def test_what_two_designs_held_alike_and_had_free_but_wanted_for_other_minutes_has_its_lanes_drawn():
    """With one theatre the ambulances do what they do with two. With two, C is fit to move beside another and waits an
    hour for a nurse, with an ambulance free: that hour is all that differs in the ambulances' lane."""
    bays = {("module", 1, "places"): 3, ("module", 1, "staff", "nurse"): 2, ("platform", 0, "count"): 1}
    sides = compare.beside([variant(name, run.load(ONE)["casualty"], bays | more)
                            for name, more in (("one", {}), ("two", THEATRES))])
    held = [[b for b in charts.blocks(s.reading, "vehicle") if b.state not in ("free", "wanted")] for s in sides]
    assert held[0] == held[1] and [s.reading.rows["vehicle"].wanted for s in sides] == [0, 60]
    assert "vehicle" not in compare.alike(sides)


def test_what_no_design_has_is_not_named_as_doing_the_same():
    assert compare.alike(plenty(ventilators=0)[:1] * 2) == ["table", "team", "bay", "vehicle"]


def plenty(**bay) -> list[Side]:
    """01_110's casualties, none of them ventilated, in a facility with four of everything and then in 01_110's."""
    raw, people = run.load(ONE), [c | {"ventilated_after_surgery": False} for c in run.load(ONE)["casualty"]]
    theatre, unit = raw["facility"]["module"]
    ample = raw["facility"] | {"module": [theatre | {"places": 4, "staff": {"surgical_team": 4}},
                                          unit | {"places": 4, "staff": {"nurse": 4, "doctor": 4}} | bay],
                               "platform": [raw["facility"]["platform"][0] | {"count": 4}]}
    return compare.beside([named(name, run.world(name, facility, ONE, people))
                           for name, facility in (("ample", ample), (ONE, raw["facility"]))])


def test_nobody_waited_is_said_only_if_it_is_so_of_every_design():
    ample, one = sides = plenty()
    assert not ample.reading.waits and one.reading.waits
    assert "Nobody" not in compare.short(sides) and " 0 in ample and " in compare.short(sides)
    assert compare.short([ample, ample]) == "Nobody waited in either of the designs."
    assert compare.short([ample] * 3) == "Nobody waited in any of the designs."


@pytest.mark.usefixtures("staff_limit")
def test_staff_are_told_in_people_and_person_minutes():
    drawn = figures(compare.staffed(beside(ONE, TWO, LOCKS)))
    assert drawn["nurse", "present"] == (1, 2, 1) and drawn["doctor", "present"] == (1, 1, 1)
    assert drawn["nurse", "person-minutes drawn"] == (585, 585, 585)
    assert drawn["doctor", "person-minutes drawn"] == (86.25, 86.25, 86.25)
    assert drawn["nurse", "most drawn at once"] == (1, 1.5, 1) and drawn["doctor", "most drawn at once"] == (0.5,) * 3


@pytest.mark.usefixtures("staff_limit")
def test_the_largest_of_the_others_is_the_one_with_the_most_in_any_design():
    """Short of the bay differs most. Of the others the team has the most in one design, and the table in the other."""
    assert ("Largest of the others, short of surgical team: 360 in 01_110 and 511 in r_l01. Casualties still waiting"
            in compare.short(beside(ONE, "r_l01")))


def test_the_three_facts_of_the_reference_pair():
    first, second, third = compare.facts(beside(ONE, TWO))
    assert first == ("Table, free but wanted: 570 unit-minutes in 01_110 and 120 in s0_110_two_bays. Surgical team, free "
                     "but wanted: 630 unit-minutes in 01_110 and 180 in s0_110_two_bays. Free but wanted is counted for "
                     "every waiting casualty together, each free unit once.")
    assert second == ("Casualty-minutes waited short of itu bay: 1,320 in 01_110 and 300 in s0_110_two_bays. Largest of "
                      "the others, short of table: 450 in both.")
    assert third == ("01_110 ended at minute 1,440 and s0_110_two_bays ended at minute 990. Of 3 casualties, had left: 3 "
                     "in both.")


def test_the_facts_of_a_design_beside_itself_say_that_nothing_differs():
    first, second, _ = compare.facts(beside(ONE, ONE))
    assert first == ("No place or thing differs between the designs in the unit-minutes it stood blocked or free but "
                     "wanted.")
    assert second == ("The casualty-minutes waited short of each resource are the same in every design. Short of itu "
                      "bay: 1,320 in both.")
    assert not compare.split(compare.things(beside(ONE, ONE)))[0]


def test_free_but_wanted_is_said_to_be_counted_for_all_who_wait_only_beside_a_figure_of_it():
    """r_w10's facility differs from 01_110's by most in the minutes a bay stood blocked, and s0_110_two_bays' in the
    minutes a table and a team stood free but wanted."""
    assert compare.stood(beside(ONE, "r_w10")) == "Itu bay, blocked: 0 unit-minutes in 01_110 and 565 in r_w10."
    said = compare.stood(beside(ONE, TWO))
    assert "free but wanted: 570" in said and said.endswith(f" Free but wanted is {words.TOGETHER}.")


def test_a_place_goes_by_the_planner_s_own_name_and_by_both_if_two_designs_name_it_apart():
    one, two = side(ONE), side(TWO).reading
    facility = run.load(TWO)["facility"]
    facility["module"][1]["name"] = "ICU Pod"
    sides = compare.beside([one, Side("two", two, words.names(run.pools(), facility))])
    assert "short of itu bay or ICU Pod (bay): 1,320 in 01_110 and 300 in two." in compare.facts(sides)[1]
    alone = compare.beside([Side("one", two, words.names(run.pools(), facility)), one])
    assert compare.called(alone, "bay") == "ICU Pod or itu bay (bay)"


def pairs() -> list[tuple[str, str]]:
    """Pairs of the cases' facilities that the engine plays against one list."""
    people, distinct = run.load(ONE)["casualty"], {}
    for case in PLAYED:
        facility = run.load(case)["facility"]
        if not run.refusal(run.world("x", facility, "y", people)):
            distinct.setdefault(repr(facility | {"name": ""}), case)
    return [*combinations(distinct.values(), 2)]


def test_no_sentence_prefers_a_design_and_every_figure_in_one_is_in_the_account():
    assert len(pairs()) > 20  # or there is little to hold the sentences to
    for cases in pairs():
        sides = beside(*cases)
        first, *rest = compare.facts(sides)
        said = " ".join([first, *rest, compare.window(sides)])
        assert not never(said) and not NEVER_HERE.search(said), (cases, said)
        counted = {n for x in [*compare.things(sides), *compare.waited(sides)] for n in x.figures}
        told_ = re.findall(r"(?<=[:d] )[\d,]+(?= (?:unit-minutes )?in )", first)
        assert {int(n.replace(",", "")) for n in told_} <= counted, (cases, first)


def test_facilities_side_by_side_are_matched_by_kind_whatever_the_order_they_are_written_in():
    one, two, locks = (run.load(case)["facility"] for case in (ONE, TWO, LOCKS))
    turned = two | {"module": two["module"][::-1]}
    found, same = store.catalogue().beside([one, turned, locks])
    assert found == [("itu bay, bays", ["1", "2", "2"]), ("itu bay, nurses", ["1", "2", "1"])] and same == 19
    renamed = locks | {"module": [locks["module"][0], locks["module"][1] | {"name": "pod"}]}
    found, same = store.catalogue().beside([one, renamed])
    assert found == [("itu bay or pod (critical care place), bays", ["1", "2"])] and same == 20


def test_two_designs_that_swap_the_names_of_two_things_have_them_told_apart_by_what_each_is():
    """One rule for both: every name a thing has, and then what it is."""
    one, two = ({("module", 1, "name"): bay, ("platform", 0, "name"): van}
                for bay, van in (("north", "south"), ("south", "north")))
    people = run.load(ONE)["casualty"]
    sides = compare.beside([variant("one", people, one), variant("two", people, two | {("module", 1, "places"): 2})])
    assert [compare.called(sides, r) for r in ("bay", "vehicle", "vent")] == [
        "north or south (bay)", "south or north (vehicle)", "ventilator"]
    assert "Casualty-minutes waited short of north or south (bay): 1,320 in one" in compare.facts(sides)[1]
    found, _ = store.catalogue().beside([s.reading.record["input"]["facility"] for s in sides])
    assert found == [("north or south (critical care place), bays", ["1", "2"])]
    apart = store.catalogue().beside([one_["facility"] | {"platform": [one_["facility"]["platform"][0] | {"count": n}]}
                                      for n, one_ in enumerate((s.reading.record["input"] for s in sides), 1)])[0]
    assert ("south or north (platform), vehicles", ["1", "2"]) in apart


def test_a_ward_is_told_apart_from_the_bay_that_a_design_without_one_calls_by_its_name():
    """Though no design has both, as in one that has."""
    bare = design.put(holding("theatre", "critical_care"), ("module", 1, "name"), "ward")
    ward = holding("theatre", "critical_care", "ward") | {"route": "ward"}
    both, people = design.put(ward, ("module", 1, "name"), "ward"), run.load(ONE_BED)["casualty"]
    for one, other, bay in ((bare, ward, "ward or itu bay"), (ward, bare, "itu bay or ward"), (both, both, "ward")):
        sides = compare.beside([named(name, run.world(name, facility, "x", people)) for name, facility in (
            ("one", one), ("other", other))])
        assert [compare.called(sides, r) for r in ("bay", "ward", "vent")] == [f"{bay} (bay)", "ward (ward)", "ventilator"]
        found, _ = store.catalogue().beside([one, design.put(other, ("module", 1, "places"), 3)])
        assert (f"{bay} (critical care place), bays", ["1", "3"]) in found
        assert one is both or "ward (ward), beds" in dict(found)
    told_apart = {"bay": ["x (bay)", "y"], "vehicle": ["x (vehicle)", "z"], "ward": ["x"]}  # the first design says so itself
    assert [*words.together(told_apart, {}).values()] == ["x or y (bay)", "x or z (vehicle)", "x (ward)"]


def test_what_each_of_two_things_is_is_said_once_where_one_design_calls_them_alike():
    """The bay is called Pod in both designs, and in the second the platform too."""
    people = run.load(ONE)["casualty"]
    sides = compare.beside([variant(name, people, {("module", 1, "name"): "Pod", ("platform", 0, "name"): van,
                                                   ("module", 1, "places"): n})
                            for n, (name, van) in enumerate((("first", "Truck"), ("second", "Pod")), 1)])
    assert [compare.called(sides, r) for r in ("bay", "vehicle")] == ["Pod (bay)", "Truck or Pod (vehicle)"]
    assert "Casualty-minutes waited short of Pod (bay): 1,320 in first" in compare.facts(sides)[1]
    assert words.together({"bay": ["Pod (bay)"] * 2, "vehicle": ["Truck"] * 2}, {}) == {
        "bay": "Pod (bay)", "vehicle": "Truck"}  # as the planner wrote it, where they agree


def test_what_a_facility_a_place_or_a_platform_is_called_is_no_figure_that_differs():
    one = run.load(ONE)["facility"]
    place = one | {"module": [one["module"][0], one["module"][1] | {"name": "High care"}]}
    platform = one | {"platform": [one["platform"][0] | {"name": "truck"}]}
    for other in (one | {"name": "other"}, place, platform):
        assert store.catalogue().beside([one, other]) == ([], 21)


def test_two_resources_that_would_go_by_the_same_names_are_told_apart():
    called = [words.Names(dict(bay=bay, vehicle="a or b"), {}) for bay in ("a", "b")]
    sides = compare.beside([Side(name, side(ONE).reading, names) for name, names in zip("xy", called)])
    assert [compare.called(sides, r) for r in ("bay", "vehicle", "vent")] == [
        "a or b (bay)", "a or b (vehicle)", "vent"]


@pytest.mark.parametrize("names", [["a", "b"], ["a", "b", "b less a"], ["a", "b less a", "b"],
                                   ["a", "b", "b less a", "difference: b less a"],
                                   ["a", "b", "difference: b", "b less a"]])
def test_no_difference_goes_by_the_name_of_a_design(names):
    heads = compare.less(names)
    assert len({*names, *heads}) == 2 * len(names) - 1 and heads[-1].endswith(f"{names[-1]} less a")


# ---- the figure


def figure(*cases: str, casualties: str = ONE):
    sides = compare.beside([side(case, casualties) for case in cases])
    things = [r for r in compare.resources(sides, staff=False) if r not in compare.alike(sides)]
    return sides, charts.beside([(s.name, s.stop, s.reading, s.names) for s in sides], things, "x")


def test_every_design_is_on_one_axis_with_one_trace_to_a_state_and_no_block_over_another():
    sides, fig = figure(ONE, TWO, LOCKS)
    assert len({trace.name for trace in fig.data}) == len(fig.data) and {t.name for t in fig.data} <= {
        *STATES, "wanted", "waiting"}
    rows, minutes = {}, 0
    for trace in fig.data:
        for y, start, length in zip(trace.y, trace.base, trace.x):
            rows.setdefault(y, []).append((start, start + length))
            minutes += length if trace.name == "blocked" else 0
    assert all(a[1] <= b[0] for spans in rows.values() for a, b in pairwise(sorted(spans)))
    assert all(b - a >= 0.86 for a, b in pairwise(sorted(rows)))
    assert minutes == sum(s.reading.rows[r].states["blocked"] for s in sides for r in ("table", "team", "bay", "vehicle"))
    assert min(s for spans in rows.values() for s, _ in spans) == 0 and max(e for v in rows.values() for _, e in v) == 1440


def heads(fig) -> str:
    """What stands over the rows of each design, one after another."""
    return " ".join(a.text.removeprefix("<b>").removesuffix("</b>")
                    for a in fig.layout.annotations if a.font.size == 14)


@pytest.mark.usefixtures("staff_limit")
@pytest.mark.parametrize("cases, ends", [((ONE, TWO, LOCKS), (1440, 990, 780)), ((LOCKS, ONE), (780, 1440))])
def test_each_design_is_drawn_to_its_own_last_minute_with_a_line_there_and_nothing_after_it(cases, ends):
    sides, fig = figure(*cases)
    lines = [shape for shape in fig.layout.shapes if shape.type == "line"]
    assert [(x.name, x.x0, x.x1, x.line.dash) for x in lines] == [(c, end, end, "dot") for c, end in zip(cases, ends)]
    assert all(a.y1 < b.y0 for a, b in pairwise(lines)) and fig.layout.xaxis.range[1] == pytest.approx(1440 * 251 / 250)
    for line in lines:
        drawn = [start + length for trace in fig.data for y, start, length in zip(trace.y, trace.base, trace.x)
                 if line.y0 < y < line.y1]
        assert max(drawn) == line.x0
    assert heads(fig) == " ".join(f"{s.name}: {s.stop}" for s in sides)


@pytest.mark.usefixtures("staff_limit")
@pytest.mark.parametrize("cases, people, anchor", [
    ((LOCKS, ONE), ONE, "right"), ((LOCKS, "r_w21"), ONE, "left"), (("r_l02", "r_w21"), "r_w14", "left")])
def test_the_words_for_a_wait_that_begins_as_the_run_locks_never_hide_whose_it_is(cases, people, anchor):
    """They end at the run's last minute; or begin there if that is in the first half of the axis, at 780 minutes of
    2,220 or 312 of 6,870: before it they would lie over the casualty's name at the side."""
    sides = against(run.load(people)["casualty"], *cases)
    fig = charts.beside([(s.name, s.stop, s.reading, s.names) for s in sides], ["bay"], "x")
    late = [a for a in fig.layout.annotations if a.text.startswith("still waiting,<br>from minute")]
    assert late and {(a.x, a.xanchor) for a in late} == {(sides[0].reading.end, anchor)}


def test_the_note_of_a_large_pool_goes_by_the_end_of_its_own_run_and_not_by_the_axis():
    """Twenty bays, one more than are ever held standing for the rest: free throughout the 990 minutes of their run, on
    an axis that runs on to 1,440."""
    people = run.load(ONE)["casualty"]
    sides = compare.beside([side(ONE), variant("many", people, {
        ("module", 1, "places"): 20, ("module", 1, "staff", "nurse"): 9, ("module", 1, "staff", "doctor"): 9})])
    fig = charts.beside([(s.name, s.stop, s.reading, s.names) for s in sides], ["bay"], "x")
    notes = [text for trace in fig.data if trace.name == "free" for text in trace.text if " more, " in text]
    assert sides[1].reading.end < sides[0].reading.end and len(notes) == 1 and notes[0].endswith(" more, free throughout")


def test_a_design_whose_capacity_was_exceeded_has_its_own_line_and_words_and_the_other_has_neither():
    """Twelve casualties over three days: one bay does not keep up with them, and two do."""
    sides = against(drawn(18, 4, 3), ONE, TWO)
    fig = charts.beside([(s.name, s.stop, s.reading, s.names) for s in sides], ["table", "bay"], "x")
    since, one, two = fig.layout.shapes
    assert (since.x0, since.x1, since.line.dash) == (2305, 2305, "dash") and (one.name, two.name) == (ONE, TWO)
    assert (since.y0, since.y1) == (one.y0, one.y1) and one.y1 < two.y0
    assert heads(fig) == ("01_110: ended at minute 5,752. Upright dashed line: capacity exceeded from minute 2,305. "
                          "s0_110_two_bays: ended at minute 4,549")
    assert "exceeded" not in fig.layout.title.text
    said = " ".join([*compare.facts(sides), compare.window(sides)])
    assert not never(said) and not NEVER_HERE.search(said)


def test_a_wait_is_labelled_by_the_room_it_has_on_the_axis_and_not_in_its_own_run():
    """C's 420 minutes are over a quarter of 01_110's run, and too few of the 5,593 beside it for the longer words."""
    long, (reading, names) = facing(*drawn(3, 4, 3)).reading, (side(ONE).reading, side(ONE).names)
    fig = charts.beside([(ONE, "", reading, names), ("long", "", long, names)], ["bay"], "x")
    waits = next(trace for trace in fig.data if trace.name == "waiting")
    assert {*waits.text[:2]} == {"900 min", "420 min"}
    assert {*next(t for t in charts.lanes(reading, names, "").data if t.name == "waiting").text} == {
        "surgery: 900 min", "surgery: 420 min"}


def test_if_one_run_is_too_full_to_be_drawn_as_it_is_all_are_drawn_by_shares_of_one_length_to_their_own_ends():
    """Two days of casualties: with eight of everything too few wait to matter, and with one of each many do."""
    raw, people = run.load(ONE), drawn(1, 12, 2)
    theatre, unit = raw["facility"]["module"]
    ample = raw["facility"] | {"module": [theatre | {"places": 8, "staff": {"surgical_team": 8}},
                                          unit | {"places": 8, "ventilators": 8, "staff": {"nurse": 8, "doctor": 8}}],
                               "platform": [raw["facility"]["platform"][0] | {"count": 8}]}
    sides = compare.beside([named("ample", run.world("ample", ample, "x", people)),
                            named(ONE, run.world(ONE, raw["facility"], "x", people))])
    things = compare.resources(sides, staff=False)
    assert [bool(charts.whole(s.reading, things).step) for s in sides] == [False, True]
    views = charts.together([s.reading for s in sides], things)
    assert [v.end for v in views] == [s.reading.end for s in sides] and {(v.step, v.who) for v in views} == {
        (charts.cut(max(s.reading.end for s in sides)), None)}
    fig = charts.beside([(s.name, s.stop, s.reading, s.names) for s in sides], things, "x")
    queue = next(trace for trace in fig.data if trace.name == "queue")  # one height to a casualty, whichever run it is of
    told_ = [(high, float(mark[5].split(": ")[1].split()[0])) for high, mark in zip(queue.width, queue.customdata)
             if "under" not in mark[5]]
    assert max(queue.width) == pytest.approx(1.4) and all(abs(high / 1.4 * views[0].top - n) < 0.051 for high, n in told_)
    assert views[0].top == views[1].top > 3 * max(high / 1.4 * views[0].top for high, y in zip(queue.width, queue.y)
                                                  if y < min(x.y0 for x in fig.layout.shapes if x.name == ONE))
    ends = [shape for shape in fig.layout.shapes if shape.line.dash == "dot"]
    assert [x.x0 for x in ends] == [s.reading.end for s in sides]
    for line in ends:
        drawn_to = [start + long for trace in fig.data for y, start, long in zip(trace.y, trace.base, trace.x)
                    if line.y0 < y < line.y1]
        assert max(drawn_to) == line.x0
    assert not any(v.step for v in charts.together([side(ONE).reading, side(TWO).reading], things))


LAST = "in the last minute each run is read to"


@pytest.mark.usefixtures("staff_limit")
@pytest.mark.parametrize("nurses, stood, still", [
    ((1, 2), f"Itu bay, units still blocked {LAST}: 2 in x and 0 in y. Ambulance, units still free but wanted {LAST}: "
             f"2 in x and 0 in y. Free but wanted is {words.TOGETHER}.", "2 in x and 0 in y"),
    ((1, 1), "No place or thing differs between the designs in the unit-minutes it stood blocked or free but wanted.",
     "2 in both")])
def test_a_lock_in_the_minute_its_first_waits_begin_is_told_by_what_still_stands_and_who_still_waits(
        nurses, stood, still):
    """Nothing has waited or stood blocked for a minute, so no minutes tell the lock: beside a design in which nobody
    ever waits, which is not said to be no different; and beside another such lock, which is not."""
    sides = compare.beside([Side(name, t.reading, t.names) for name, t in zip("xy", map(locked_at_once, nurses))])
    assert not any(any(x.figures) for x in compare.waited(sides)) and not any(
        any(x.figures) for x in compare.things(sides) if x.what in ("blocked", WANTED))
    assert compare.facts(sides)[:2] == [stood, f"Casualties still waiting {LAST}: short of nurse, {still}."]


def ending(record: dict) -> tuple[dict[str, int], dict[str, int]]:
    """How many casualties wait as a record ends, by what they are short of, and the units it leaves blocked, by
    resource: from its events and from what it says it ends with, and from nothing the app counts."""
    asked, short = {}, {}
    for e in record["events"]:
        if e["event"] == "barrier":
            short[e["line"]] = [r for r, *_ in e["missing"]]
        elif e["join"]:
            asked[e["who"]] = e["join"]
    held = Counter({r: sum(units for state, units in by.values() if state == "blocked")
                    for r, by in record["state"]["held"].items()})
    return dict(Counter(r for _, _, who in record["state"]["waiting"] for r in short[asked[who]])), dict(+held)


@pytest.mark.usefixtures("staff_limit")
def test_whoever_still_waits_as_a_run_stops_is_told_by_what_they_lack_in_every_lock_and_in_a_run_cut_short():
    """Beside 01_110 what differs most in casualty-minutes for l1 is the bay, and what its two wait for is the nurse."""
    stops = [one for one in map(side, dict.fromkeys(case for pair in pairs() for case in pair))
             if one.reading.status == "locked"] + [cut_short(10**9 + 1)]
    assert len(stops) > 4 and ending(side(LOCKS).reading.record) == ({"nurse": 2}, {"bay": 2})
    for one in stops:
        sides, (waiting, blocked) = compare.beside([side(ONE), one]), ending(one.reading.record)
        assert waiting and {x.of: x.figures for x in compare.lacking(sides)} == {r: (0, n) for r, n in waiting.items()}
        assert {x.of: x.figures for x in compare.things(compare.still(sides)) if x.what == "blocked" and any(
            x.figures)} == {r: (0, n) for r, n in blocked.items()}
        _, _, told = compare.short(sides).partition(f" Casualties still waiting {LAST}: ")
        for r, n in waiting.items():
            assert f"short of {compare.called(sides, r)}, 0 in 01_110 and {n} in {one.name}" in told, one.name
    assert not compare.lacking(beside(ONE, TWO)) and "still" not in " ".join(compare.facts(beside(ONE, TWO)))


def test_the_figures_that_differ_are_counted_for_each_later_design_against_the_first():
    found = [("bays", ["1", "2", "1"]), ("nurses", ["1", "2", "2"]), ("tables", ["1", "1", "1 "])]
    assert compare.apart(["a", "b"], [("bays", ["1", "2"])], 4) == (
        "1 figure differs, and 4 are the same. b differs from a in 1 of them.")
    assert compare.apart(["a", "b"], found[:2], 4) == (
        "2 figures differ, and 4 are the same. b differs from a in 2 of them, so a difference between those two cannot "
        "be put down to one alone.")
    assert "cannot be put down" not in compare.apart(["a", "b", "c"], found[:1], 4)
    told = compare.apart(["a", "b", "c"], found[:2], 4)
    assert "b differs from a in 2 of them, so a difference between those two cannot be put down to one alone." in told
    assert told.endswith("c differs from a in 1 of them.")
    assert compare.apart(["a", "a too", "b"], [(f, [v[0], v[0], v[1]]) for f, v in found[:2]], 4).count(
        "a too differs from a in none of them.") == 1


def test_the_numerals_are_the_first_figures_of_the_three_facts():
    sides = beside(ONE, TWO)
    found, told = compare.numerals(sides), compare.facts(sides)
    assert found == [("570 / 120", "unit-minutes table stood free but wanted, and 1 more by as much"),
                     ("1,320 / 300", "casualty-minutes waited short of itu bay"),
                     ("1,440 / 990", "the last minute each run is read to")]
    for (figures, _), sentence in zip(found, told):
        assert all(figure in sentence for figure in figures.split(" / "))
    same = compare.numerals(beside(ONE, ONE))
    assert same[0] == ("0", "difference in the unit-minutes anything stood blocked or free but wanted")
    assert same[1] == ("1,320 / 1,320", "casualty-minutes waited short of itu bay")
