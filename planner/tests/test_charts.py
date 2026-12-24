"""The drawing: that it draws the account and nothing else, and that no state is told by colour alone."""

from collections import defaultdict
from copy import deepcopy
from itertools import combinations, pairwise

import pytest

from planner import charts, run, words
from planner.account import STATES, read
from planner.tests.support import PINNED, played, reading, stretches, teller

LARGEST = max(PINNED, key=lambda case: len(played(case)[1]["events"]))


def drawn(case: str, **given) -> dict[str, object]:
    """The lanes of one case, by the name of each trace."""
    fig = charts.lanes(reading(case), teller(case).names, case, **given)
    assert len({trace.name for trace in fig.data}) == len(fig.data)
    return {trace.name: trace for trace in fig.data}


def test_there_is_one_trace_to_a_state_whatever_the_number_of_blocks():
    traces = drawn(LARGEST)
    assert sum(len(trace.y) for trace in traces.values()) > 200
    assert set(traces) <= {*STATES, "wanted", "waiting"}


@pytest.mark.parametrize("case", PINNED)
def test_the_lanes_draw_the_account_and_no_two_holders_overlap(case):
    r, names = reading(case), teller(case).names
    minutes, rows = defaultdict(int), defaultdict(list)
    for state, trace in drawn(case).items():
        for y, start, length, (_, of, who, *_) in zip(trace.y, trace.base, trace.x, trace.customdata):
            rows[y].append((start, start + length))
            if state != "waiting":
                minutes[of, state] += length
    assert all(b - a >= 0.86 for a, b in pairwise(sorted(rows)))  # the height of a block: no row lies over another
    for spans in rows.values():
        assert all(a[1] <= b[0] for a, b in pairwise(sorted(spans)))
    for q, row in r.rows.items():
        if not names.staff(q):
            free = {"free": row.states["free"] - row.wanted, "wanted": row.wanted}
            assert {s: minutes[q, s] for s in [*STATES, "wanted"]} == row.states | free, q
    assert not {q for q, _ in minutes if names.staff(q)}


@pytest.mark.parametrize("case", PINNED)
def test_a_holder_stays_on_its_row_while_it_holds(case):
    at = defaultdict(list)
    for b in charts.blocks(reading(case), ["table", "team", "bay", "vehicle"]):
        if b.who:
            at[b.resource, b.who].append((b.start, b.end, b.row))
    for found in at.values():
        assert all(a[2] == b[2] for a, b in pairwise(sorted(found)) if a[1] == b[0])


def contrast(one: str, other: str) -> float:
    """How far apart two colours are in lightness, by the Web Content Accessibility Guidelines: from 1 to 21."""
    def light(colour: str) -> float:
        parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        return sum(k * (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
                   for k, c in zip((0.2126, 0.7152, 0.0722), parts))

    low, high = sorted((light(one), light(other)))
    return (high + 0.05) / (low + 0.05)


def test_every_state_is_told_by_its_pattern_and_the_two_plain_ones_by_dark_and_light():
    assert set(charts.LOOKS) == {*STATES, "wanted"}
    for (a, one), (b, other) in combinations(charts.LOOKS.items(), 2):
        assert one.shape != other.shape or contrast(one.fill, other.fill) > 4.5, (a, b)
    for state, look in charts.LOOKS.items():
        trace = charts.bars(state, [(0, 0, 1, ["", "", "", 0, 1], "")], [""], 1)
        drawn_as = trace.marker.color, trace.marker.pattern.shape, trace.marker.pattern.fgcolor
        assert drawn_as == (look.fill, look.shape, look.ink)
        assert contrast(trace.textfont.color, look.fill) > 4.5, state  # the letters in a block can be read


def test_a_block_says_whose_it_is_and_an_idle_one_what_it_wants():
    traces = drawn("01_110")
    assert dict(zip([tuple(c[1:5]) for c in traces["wanted"].customdata], traces["wanted"].text)) == {
        ("table", "", 180, 480): "wants itu bay", ("table", "", 660, 930): "wants itu bay",
        ("team", "", 150, 180): "wants table and itu bay", ("team", "", 180, 480): "wants itu bay",
        ("team", "", 630, 660): "wants table and itu bay", ("team", "", 660, 930): "wants itu bay"}
    assert set(traces["reserved"].text) == {"for A", "for B", "for C"} and set(traces["working"].text) == {*"ABC"}


def test_the_casualties_who_waited_stand_above_the_lanes_most_needed_first():
    fig = charts.lanes(reading("01_110"), teller("01_110").names, "")
    names = dict(zip(fig.layout.yaxis.tickvals, fig.layout.yaxis.ticktext))
    assert [names[y] for y in sorted(names)] == [
        "C · T1", "B · T2", "table", "surgical team", "itu bay", "ventilator", "ambulance (2)"]
    assert fig.layout.yaxis.range[0] > fig.layout.yaxis.range[1]  # drawn from the top down


def test_the_two_figures_put_one_minute_in_one_place_and_both_say_they_are_model_output():
    r, names = reading("s0_110_two_bays"), teller("s0_110_two_bays").names
    lanes, staff = charts.lanes(r, names, "x"), charts.staff(r, names, "x")
    assert lanes.layout.margin.l == staff.layout.margin.l and lanes.layout.margin.r == staff.layout.margin.r
    assert lanes.layout.xaxis.range == staff.layout.xaxis.range
    for fig in (lanes, staff):
        assert "Synthetic model output" in fig.layout.title.text
    assert charts.LABEL in charts.described(r, names)


@pytest.mark.parametrize("case", ["01_110", "s0_110_two_bays", "r_w04"])
def test_staff_are_a_load_against_those_present(case):
    """The area drawn, over the height of the line for those present, is the person-minutes drawn."""
    r, names = reading(case), teller(case).names
    load, present = charts.staff(r, names, "").data
    for k, q in enumerate(q for q in r.have if names.staff(q)):
        floor = 1.5 * (k + 1)
        area = sum(-y * w for y, w, base in zip(load.y, load.width, load.base) if base == floor)
        line = {floor - y for x, y in zip(present.x, present.y) if x == 0 and floor - 1.2 < y <= floor}
        held = sum(r.rows[q].states.values()) - r.rows[q].states["free"]
        assert len(line) == 1 and area * r.have[q] == pytest.approx(held * line.pop())


def test_the_stretch_shown_is_ringed_on_its_own_lane():
    s = stretches("01_110")["wanted/table//180"]
    ring, = charts.lanes(reading("01_110"), teller("01_110").names, "", shown=s).layout.shapes
    trace = drawn("01_110")["wanted"]
    y = next(y for y, c in zip(trace.y, trace.customdata) if c[1] == "table")
    assert (ring.x0, ring.x1) == (180, 480) and ring.y0 < y < ring.y1
    assert not charts.lanes(reading("01_110"), teller("01_110").names, "").layout.shapes


def test_names_from_a_case_file_are_text_in_a_figure_and_not_markup():
    """Plotly reads what is written in a figure as HTML: titles, lane names, the words in a block, those over it."""
    raw, bad = deepcopy(run.load("01_110")), "<b>x</b>"
    raw["facility"]["platform"][0]["name"] = bad
    next(m for m in raw["facility"]["module"] if m["kind"] == "critical_care")["name"] = bad
    r, names = read(run.play(raw), run.capacities(raw)), words.names(run.pools(), raw["facility"])
    lanes, staff = charts.lanes(r, names, bad), charts.staff(r, names, bad)
    wanted = next(trace for trace in lanes.data if trace.name == "wanted")
    for written in (lanes.layout.title.text, staff.layout.title.text, lanes.layout.yaxis.ticktext[-1], wanted.text[0],
                    wanted.customdata[0][5], next(t for t in lanes.data if t.name == "reserved").customdata[0][5]):
        assert bad not in written and "&lt;b&gt;x&lt;/b&gt;" in written, written


def test_the_marks_on_the_time_axis_are_whole_hours_and_few():
    for until in (1, 30, 630, 990, 1440, 6533, 53551):
        assert charts.ticks(until) % 30 == 0 and until / charts.ticks(until) <= 6
