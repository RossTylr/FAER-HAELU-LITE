"""Several designs side by side: the figures of the reference pair, a common length of time, and sentences that state a
difference and prefer nothing."""

from functools import cache
from itertools import combinations, pairwise
import re

import pytest

from planner import charts, compare, run, store, words
from planner.account import STATES
from planner.compare import Line, Side
from planner.tests.support import PLAYED, locked_at_once
from planner.tests.test_facts import NEVER
from planner.words import WANTED

ONE, TWO, LOCKS = "01_110", "s0_110_two_bays", "l1_two_bays_one_nurse"
NEVER_HERE = re.compile(r"\b(fix\w*|bottleneck\w*|efficien\w*|under-used|needed|sooner|sav(e|es|ed|ing)|prefer\w*|win\w*|"
                        r"faster|slower|gain\w*|lost|loses)\b", re.I)


@cache
def side(case: str, casualties: str = ONE) -> tuple[str, dict, dict[str, int], words.Names]:
    """One case's facility played against one case's casualties."""
    raw = run.world(case, run.load(case)["facility"], casualties, run.load(casualties)["casualty"])
    return case, run.play(raw), run.capacities(raw), words.names(run.pools(), raw["facility"])


def beside(*cases: str) -> list[Side]:
    return compare.beside([side(case) for case in cases])


def figures(lines: list[Line]) -> dict[tuple[str, str], tuple]:
    return {(x.of, x.what): x.figures for x in lines}


def test_the_reference_pair_differs_by_what_the_records_say():
    sides = beside(ONE, TWO)
    differ, same = compare.split(compare.things(sides))
    assert figures(differ) == {("table", WANTED): (570, 120), ("team", WANTED): (630, 180), ("bay", "how many"): (1, 2),
                               ("bay", "free"): (150, 1590), ("bay", WANTED): (0, 150)}
    assert [x.differences for x in differ] == [[-450], [-450], [1], [1440], [150]]
    assert {k: v[0] for k, v in figures(same).items() if k[0] == "bay" and v[0]} == {
        ("bay", "working"): 840, ("bay", "reserved"): 360, ("bay", "turnaround"): 90}
    waits = figures(compare.waited(sides))
    assert waits["", "waited in all"] == (1320, 570) and waits["bay", "short of it"] == (1320, 300)
    assert waits["table", "short of it"] == (450, 450) and waits["team", "short of it"] == (360, 360)


def test_a_design_that_locks_goes_on_being_counted_to_the_end_of_the_window():
    sides = beside(ONE, TWO, LOCKS)
    things, waits = figures(compare.things(sides)), figures(compare.waited(sides))
    assert waits["", "waited in all"][2] == 2100 and waits["nurse", "short of it"] == (0, 0, 1530)
    assert things["bay", "blocked"] == (0, 0, 1410) and things["table", "blocked"] == (0, 0, 120)
    assert things["vehicle", WANTED] == (0, 0, 1410)
    assert [s.stop for s in sides] == ["ended at minute 1,440", "ended at minute 990", "locked at minute 780"]
    told = [*compare.window(sides)]
    assert len(told) == 3 and "for the 450 minutes after" in told[1] and "660 minutes to minute 1,440" in told[2]


def test_nothing_is_said_of_the_time_after_a_run_that_stopped_last():
    assert len([*compare.window(beside(LOCKS, LOCKS))]) == 1 and len([*compare.window(beside(ONE, LOCKS))]) == 2


@pytest.mark.parametrize("cases", [(ONE, TWO, LOCKS), (TWO, ONE), (LOCKS, TWO)])
def test_every_design_s_account_sums_to_what_it_has_times_one_window(cases):
    sides = beside(*cases)
    assert {s.reading.end for s in sides} == {max(side(case)[1]["until"] for case in cases)}
    for s in sides:
        for r, row in s.reading.rows.items():
            assert sum(row.states[state] for state in STATES) == side(s.name)[2][r] * s.reading.end


def test_a_difference_is_the_later_design_s_figure_less_the_first_s():
    assert Line("", "", (5, 3, 9)).differences == [-2, 4] and Line("", "", (5, 3, 9)).spread == 6


def test_runs_of_different_casualties_are_not_put_side_by_side():
    with pytest.raises(compare.Unlike, match="same casualties"):
        compare.beside([side(ONE), side(TWO, "03_priority")])


def test_what_did_the_same_minute_by_minute_has_no_lane_and_nothing_else_is_left_out():
    assert compare.alike(beside(ONE, TWO)) == ["vent"]
    assert compare.alike(beside(ONE, ONE)) == compare.resources(beside(ONE, ONE), staff=False)
    early, late = side(ONE), side("r_delay")
    if early[1]["until"] != late[1]["until"]:
        assert "vehicle" not in compare.alike(beside(ONE, "r_delay"))


def test_what_did_as_much_for_other_casualties_or_differs_in_the_third_design_alone_is_not_left_out():
    """By priority or by age alone the table works the same minutes, but not for the same casualties."""
    sides = compare.beside([side(case, "03_priority") for case in (ONE, "r_age")])
    assert compare.alike(sides) == ["vent"]
    assert not {line.of for line in compare.split(compare.things(sides))[0]} & {"table", "team"}
    assert compare.alike(beside(ONE, ONE, LOCKS)) == ["vent"]


def test_what_no_design_has_is_not_named_as_doing_the_same():
    assert compare.alike(plenty(ventilators=0)[:1] * 2) == ["table", "team", "bay", "vehicle"]


def plenty(**bay) -> list[Side]:
    """01_110's casualties, none of them ventilated, in a facility with four of everything and then in 01_110's."""
    raw, people = run.load(ONE), [c | {"ventilated_after_surgery": False} for c in run.load(ONE)["casualty"]]
    theatre, unit = raw["facility"]["module"]
    ample = raw["facility"] | {"module": [theatre | {"places": 4, "staff": {"surgical_team": 4}},
                                          unit | {"places": 4, "staff": {"nurse": 4, "doctor": 4}} | bay],
                               "platform": [raw["facility"]["platform"][0] | {"count": 4}]}
    played = []
    for name, facility in (("ample", ample), (ONE, raw["facility"])):
        one = run.world(name, facility, ONE, people)
        played.append((name, run.play(one), run.capacities(one), words.names(run.pools(), facility)))
    return compare.beside(played)


def test_nobody_waited_is_said_only_if_it_is_so_of_every_design():
    ample, one = sides = plenty()
    assert not ample.reading.waits and one.reading.waits
    assert "Nobody" not in compare.short(sides) and " 0 in ample and " in compare.short(sides)
    assert compare.short([ample, ample]) == "Nobody waited in either of the designs."
    assert compare.short([ample] * 3) == "Nobody waited in any of the designs."


def test_staff_are_told_in_people_and_person_minutes():
    drawn = figures(compare.staffed(beside(ONE, TWO, LOCKS)))
    assert drawn["nurse", "present"] == (1, 2, 1) and drawn["doctor", "present"] == (1, 1, 1)
    assert drawn["nurse", "person-minutes drawn"] == (585, 585, 1245)
    assert drawn["doctor", "person-minutes drawn"] == (86.25, 86.25, 86.25)
    assert drawn["nurse", "most drawn at once"] == (1, 1.5, 1) and drawn["doctor", "most drawn at once"] == (0.5,) * 3


def test_the_largest_of_the_others_is_the_one_with_the_most_in_any_design():
    """Short of a nurse differs most. Of the others the bay has the most in one design, and the least in the other."""
    assert compare.short(beside(ONE, LOCKS)).endswith(
        "Largest of the others, short of itu bay: 1,320 in 01_110 and 300 in l1_two_bays_one_nurse.")


def test_the_three_facts_of_the_reference_pair():
    first, second, third = compare.facts(beside(ONE, TWO))
    assert first == ("Table, free but wanted: 570 unit-minutes in 01_110 and 120 in s0_110_two_bays. Surgical team, free "
                     "but wanted: 630 unit-minutes in 01_110 and 180 in s0_110_two_bays.")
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


def test_a_place_goes_by_the_planner_s_own_name_and_by_both_if_two_designs_name_it_apart():
    one, (_, record, have, _) = side(ONE), side(TWO)
    facility = run.load(TWO)["facility"]
    facility["module"][1]["name"] = "ICU Pod"
    sides = compare.beside([one, ("two", record, have, words.names(run.pools(), facility))])
    assert "short of itu bay or ICU Pod: 1,320 in 01_110 and 300 in two." in compare.facts(sides)[1]
    alone = compare.beside([("one", record, have, words.names(run.pools(), facility)), one])
    assert compare.called(alone, "bay") == "ICU Pod or itu bay"


def pairs() -> list[tuple[str, str]]:
    """Pairs of the cases' facilities that the engine plays against one list."""
    people, distinct = run.load(ONE)["casualty"], {}
    for case in PLAYED:
        facility = run.load(case)["facility"]
        if not run.refusal(run.world("x", facility, "y", people)):
            distinct.setdefault(repr(facility | {"name": ""}), case)
    return [*combinations(distinct.values(), 2)]


def test_there_are_pairs_enough_to_try():
    assert len(pairs()) > 20


@pytest.mark.parametrize("cases", pairs())
def test_no_sentence_prefers_a_design_and_every_figure_in_one_is_in_the_account(cases):
    sides = beside(*cases)
    said = " ".join([*compare.facts(sides), *compare.window(sides)])
    assert not NEVER.search(said) and not NEVER_HERE.search(said)
    counted = {n for x in [*compare.things(sides), *compare.waited(sides)] for n in x.figures}
    first = compare.facts(sides)[0]
    assert {int(n.replace(",", "")) for n in re.findall(r"(?<=[:d] )[\d,]+(?= (?:unit-minutes )?in )", first)} <= counted


def test_facilities_side_by_side_are_matched_by_kind_whatever_the_order_they_are_written_in():
    one, two, locks = (run.load(case)["facility"] for case in (ONE, TWO, LOCKS))
    turned = two | {"module": two["module"][::-1]}
    found, same = store.catalogue().beside([one, turned, locks])
    assert found == [("itu bay, bays", ["1", "2", "2"]), ("itu bay, nurses", ["1", "2", "1"])] and same == 20
    renamed = locks | {"module": [locks["module"][0], locks["module"][1] | {"name": "pod"}]}
    found, same = store.catalogue().beside([one, renamed])
    assert found == [("itu bay or pod, bays", ["1", "2"])] and same == 21


def test_what_a_facility_a_place_or_a_platform_is_called_is_no_figure_that_differs():
    one = run.load(ONE)["facility"]
    place = one | {"module": [one["module"][0], one["module"][1] | {"name": "High care"}]}
    platform = one | {"platform": [one["platform"][0] | {"name": "truck"}]}
    for other in (one | {"name": "other"}, place, platform):
        assert store.catalogue().beside([one, other]) == ([], 22)


def test_two_resources_that_would_go_by_the_same_names_are_told_apart():
    _, record, have, _ = side(ONE)
    called = [words.Names(dict(bay=bay, vehicle="a or b"), {}) for bay in ("a", "b")]
    sides = compare.beside([(name, record, have, names) for name, names in zip("xy", called)])
    assert [compare.called(sides, r) for r in ("bay", "vehicle", "vent")] == [
        "a or b (bay)", "a or b (vehicle)", "vent"]


@pytest.mark.parametrize("names", [["a", "b"], ["a", "b", "b less a"], ["a", "b less a", "b"],
                                   ["a", "b", "b less a", "difference: b less a"],
                                   ["a", "b", "difference: b", "b less a"]])
def test_no_difference_goes_by_the_name_of_a_design(names):
    heads = compare.less(names)
    assert len({*names, *heads}) == 2 * len(names) - 1 and heads[-1].endswith(f"{names[-1]} less a")


# ---- the figure


def figure(*cases: str):
    sides = beside(*cases)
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


def test_each_design_has_a_line_at_the_minute_its_own_run_stopped_across_its_own_rows_alone():
    sides, fig = figure(ONE, TWO, LOCKS)
    lines = [shape for shape in fig.layout.shapes if shape.type == "line"]
    assert [(x.name, x.x0, x.x1) for x in lines] == [(ONE, 1440, 1440), (TWO, 990, 990), (LOCKS, 780, 780)]
    assert all(a.y1 < b.y0 for a, b in pairwise(lines))
    heads = [a.text.removeprefix("<b>").removesuffix("</b>") for a in fig.layout.annotations if a.font.size == 14]
    assert " ".join(heads) == " ".join(f"{s.name}: {s.stop}" for s in sides)


def test_a_lock_in_the_minute_its_first_waits_begin_is_not_told_as_nobody_waiting():
    """Nothing has waited a minute when both designs stop, and two casualties wait still in each."""
    one = locked_at_once()
    sides = compare.beside([(name, one.reading.record, one.reading.have, one.names) for name in "xy"])
    assert not any(any(line.figures) for line in compare.waited(sides))
    assert compare.short(sides) == ("Casualties who began to wait in the last minute these runs are read to, and wait "
                                    "still: 2 in both.")


def test_the_figures_that_differ_are_counted_for_each_later_design_against_the_first():
    found = [("bays", ["1", "2", "1"]), ("nurses", ["1", "2", "2"]), ("tables", ["1", "1", "1 "])]
    assert compare.apart(["a", "b"], [("bays", ["1", "2"])], 4) == "1 figure differs, and 4 are the same."
    assert compare.apart(["a", "b"], found[:2], 4).endswith("cannot be put down to one of them alone.")
    assert compare.apart(["a", "b", "c"], found[:1], 4) == "1 figure differs, and 4 are the same."
    told = compare.apart(["a", "b", "c"], found[:2], 4)
    assert "b differs from a in 2 of them, so a difference between those two cannot be put down to one alone." in told
    assert told.endswith("c differs from a in 1 of them.")
    assert compare.apart(["a", "a too", "b"], [(f, [v[0], v[0], v[1]]) for f, v in found[:2]], 4).count(
        "a too differs from a in none of them.") == 1
