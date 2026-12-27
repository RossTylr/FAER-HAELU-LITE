"""The drawing: that it draws the account and nothing else, and that no state is told by colour alone."""

from collections import Counter, defaultdict
from copy import deepcopy
from itertools import combinations, pairwise

import plotly.graph_objects as go
import pytest

from planner import chain, charts, run, words
from planner.account import STATES, read, shares
from planner.facts import lined
from planner.tests.support import (ONE_BED, PINNED, PLAYED, SURGE, arriving, by_table, drawn as listed, facing,
                                   locked_at_once, overdrawn, played, reading, stretches, teller, told, warded)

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


@pytest.mark.parametrize("case", PLAYED)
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
            assert minutes[q, "surge"] == row.surge  # one casualty over the beds, in every case that has any
    assert not {q for q, _ in minutes if names.staff(q)}


@pytest.mark.parametrize("case", PLAYED)
def test_a_holder_stays_on_its_row_while_it_holds(case):
    at, things = defaultdict(list), charts.lanes_of(reading(case), teller(case).names)
    assert ("ward" in things) == (case in (ONE_BED, SURGE)) and {"table", "team", "bay", "vehicle"} <= {*things}
    for b in (b for q in things for b in charts.blocks(reading(case), q)):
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
    assert set(charts.LOOKS) == {*STATES, "wanted", "surge"}
    for (a, one), (b, other) in combinations(charts.LOOKS.items(), 2):
        assert one.shape != other.shape or contrast(one.fill, other.fill) > 4.5, (a, b)
    for state, look in charts.LOOKS.items():
        trace = charts.bars(state, [(0, 0, 1, ["", "", "", 0, 1], "", "", 1)])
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


@pytest.mark.usefixtures("staff_limit")
def test_a_casualty_whose_wait_begins_as_the_run_ends_has_a_row_of_its_own():
    """It has no length to draw, so the row says in words since when. The heading and the alternative text count it."""
    t = locked_at_once()
    fig = charts.lanes(t.reading, t.names, "")
    said = [a.text for a in fig.layout.annotations]
    assert "<b>Casualties waiting</b>" in said and not [text for text in said if "Nobody" in text]
    assert {*fig.layout.yaxis.ticktext} >= {"B · T2", "C · T2"}
    assert sum("still waiting,<br>from minute 300" in text for text in said) == 2
    assert "2 casualties waiting" in charts.described(t.reading, t.names)


def test_each_idle_unit_says_what_the_casualty_it_would_go_to_lacks():
    """r_o01, 168 to 328: of two bays, one would go to D, short of the team, and one to E, short of a ventilator too."""
    idle = drawn("r_o01")["wanted"]
    at = [text for text, c in zip(idle.text, idle.customdata) if c[1] == "bay" and c[3] <= 168 and c[4] >= 328]
    assert at == ["wants surgical team", "wants surgical team and ventilator"]


def pooled(**have: int):
    """The opening case with more of some of its places and things: tables, bays, vehicles; and when they open."""
    raw = deepcopy(run.load("01_110"))
    (theatre, care), (platform,) = raw["facility"]["module"], raw["facility"]["platform"]
    theatre["places"], care["places"] = have.get("table", 1), have.get("bay", 1)
    platform.update(count=have.get("vehicle", 2), ready_min=have.get("ready", 0))
    return told(raw)


@pytest.mark.parametrize("units", [2, 8, 9, 400])
def test_a_pool_of_many_units_is_drawn_on_the_rows_ever_used_and_one_row_for_the_rest(units):
    """Eight units or fewer are each on a row. Of more, those that no casualty ever held or wanted share one, which
    says how many they are. Every unit is somewhere at every minute either way."""
    t = pooled(table=units, vehicle=units)
    for r in ("table", "vehicle"):
        mine = charts.blocks(t.reading, r)
        used = {b.row for b in mine if b.who or b.state == "wanted"}
        rows = max(b.row for b in mine) + 1
        assert rows == (units if units <= 8 else max(used) + 2) and used
        for minute in range(0, t.reading.end, 30):
            assert sum(b.units for b in mine if b.start <= minute < b.end) == units
        rest = [b for b in mine if b.units > 1]
        assert [(b.start, b.end, b.state, b.units) for b in rest] == (
            [(0, t.reading.end, "free", units - rows + 1)] if units - rows + 1 > 1 else [])
    fig = charts.lanes(t.reading, t.names, "")
    said = [text for trace in fig.data for text in trace.text or ()]
    assert sum("more, free throughout" in text for text in said) == 2 * (units == 400) + 2 * (units == 9)
    assert fig.layout.height < 900


def test_a_large_platform_that_opens_late_is_drawn_not_open_and_then_free():
    t = pooled(vehicle=50, ready=600)
    rest = [b for b in charts.blocks(t.reading, "vehicle") if b.units > 1]
    assert [(b.state, b.start, b.end) for b in rest] == [("off", 0, 600), ("free", 600, t.reading.end)]
    assert {b.units for b in rest} == {50 - max(b.row for b in rest)}
    assert charts.marked(rest[0], t.names, t.reading.end) == f"{rest[0].units} more, not open"
    assert charts.marked(rest[1], t.names, t.reading.end) == f"{rest[1].units} more, free"


def test_a_figure_s_title_is_short_lines_the_first_of_them_that_it_is_model_output():
    r, names = reading("01_110"), teller("01_110").names
    for title in ("a against b", "a laydown whose name goes on " * 9 + "against b"):
        for fig in (charts.lanes(r, names, title), charts.staff(r, names, title)):
            first, *rest = fig.layout.title.text.split("<br>")
            assert first == charts.LABEL and 1 <= len(rest) <= 2 and max(map(len, rest)) <= 58
            assert fig.layout.margin.t >= 14 * (1 + len(rest))


def test_the_two_figures_put_one_minute_in_one_place_and_both_say_they_are_model_output():
    r, names = reading("s0_110_two_bays"), teller("s0_110_two_bays").names
    lanes, staff = charts.lanes(r, names, "x"), charts.staff(r, names, "x")
    assert lanes.layout.margin.l == staff.layout.margin.l and lanes.layout.margin.r == staff.layout.margin.r
    assert lanes.layout.xaxis.range == staff.layout.xaxis.range
    for fig in (lanes, staff):
        assert "Synthetic model output" in fig.layout.title.text
    assert charts.LABEL in charts.described(r, names)


@pytest.mark.usefixtures("staff_limit")
@pytest.mark.parametrize("case, since", [("r_w02", 22), ("r_w07", 0), ("01_110", None), ("r_l01", None)])
def test_both_figures_of_an_exceeded_run_have_a_line_from_when_and_say_at_the_head_what_it_is(case, since):
    """In the head, which a saved picture has; in the plot they would lie over "Casualties waiting" where it is
    early."""
    r, names = reading(case), teller(case).names
    for fig in (charts.lanes(r, names, "x"), charts.staff(r, names, "x")):
        label, title, *said = fig.layout.title.text.split("<br>")
        assert (label, title, " ".join(said)) == (charts.LABEL, "x", lined(r)) and bool(said) == (since is not None)
        assert max(map(len, said), default=0) <= 58 and fig.layout.margin.t >= 14 * (2 + len(said))
        foot = fig.layout.yaxis.range[0]
        assert [(x.x0, x.x1, x.y0, x.y1, x.line.dash) for x in fig.layout.shapes] == (
            [(since, since, 0, foot, "dash")] if said else [])
        assert not [a.text for a in fig.layout.annotations if "exceeded" in a.text]
        assert all(a.bgcolor == charts.PAPER for a in fig.layout.annotations)  # so that no line strikes a heading out


@pytest.mark.parametrize("case", ["01_110", "s0_110_two_bays", "r_w04", "by hand"])
def test_staff_are_a_load_against_those_present(case):
    """The area drawn, over the height of the line for those present, is the person-minutes drawn: those beyond them
    too, in a record written by hand in which more are drawn."""
    r = read(*overdrawn(), frozenset({"nurse"})) if case == "by hand" else reading(case)
    names = teller("01_110" if case == "by hand" else case).names
    load, present = charts.staff(r, names, "").data
    for k, q in enumerate(q for q in r.have if names.staff(q)):
        floor = 1.5 * (k + 1)
        area = sum(-y * w for y, w, base in zip(load.y, load.width, load.base) if base == floor)
        line = {floor - y for x, y in zip(present.x, present.y) if x == 0 and floor - 1.2 < y <= floor}
        held = sum(r.rows[q].states.values()) - r.rows[q].states["free"]
        assert len(line) == 1 and area * r.have[q] == pytest.approx(held * line.pop())
    assert any("1.75 of 1 drawn" in said for said in load.customdata) == (case == "by hand")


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
    r, names = read(run.play(raw), run.capacities(raw), run.measured()), words.names(run.pools(), raw["facility"])
    lanes, staff = charts.lanes(r, names, bad), charts.staff(r, names, bad)
    wanted = next(trace for trace in lanes.data if trace.name == "wanted")
    for written in (lanes.layout.title.text, staff.layout.title.text, lanes.layout.yaxis.ticktext[-1], wanted.text[0],
                    wanted.customdata[0][5], next(t for t in lanes.data if t.name == "reserved").customdata[0][5]):
        assert bad not in written and "&lt;b&gt;x&lt;/b&gt;" in written, written


def test_the_marks_on_the_time_axis_are_whole_hours_and_few():
    for until in (1, 30, 630, 990, 1440, 6533, 53551):
        every = charts.framed(go.Figure(), (0, until), 0, 1, {}, "").layout.xaxis.dtick
        assert every % 30 == 0 and until / every <= 6


def test_the_arrivals_are_a_mark_to_each_casualty_by_its_priority_its_minute_and_its_level_of_care():
    rows = [dict(id=i, type="x", arrives_min=m, priority=p, need=n) for i, m, p, n in (
        ("A", 0, "T1", "a"), ("B", 0, "T1", "b"), ("C", 90, "T3", "a"), ("D", 700, "T2", "a"))]
    unsaid = [dict(id="E", type="x", priority="T1", need="a"), dict(id="F", arrives_min=5, need="a"), {"need": "b"}]
    fig = charts.arrivals([*rows, *unsaid], lambda row: row["need"], {"a": "circle", "b": "square"}, "list")
    drawn = {trace.name: trace for trace in fig.data}
    assert {name: (trace.marker.symbol, [*trace.x]) for name, trace in drawn.items()} == {
        "a": ("circle", [0, 90, 700]), "b": ("square", [0])}
    place = {name: y for y, name in zip(fig.layout.yaxis.tickvals, fig.layout.yaxis.ticktext)}
    assert [*drawn["a"].y] == [place["T1"], place["T3"], place["T2"]] and [*place] == ["T1", "T2", "T3"]
    assert drawn["b"].y[0] < place["T1"]  # beside another of its minute and priority, and not under it
    assert drawn["b"].customdata[0] == "B (T1), x<br>arrives at minute 0; b"
    assert "Synthetic input" in fig.layout.title.text and "output" not in fig.layout.title.text


@pytest.mark.parametrize("many", [2, 5, 12, 60])
def test_however_many_arrive_in_one_minute_each_has_a_mark_of_its_own_within_its_row(many):
    rows = [dict(id=str(n), type="x", arrives_min=30, priority=p) for p in ("T1", "T2") for n in range(many)]
    fig = charts.arrivals(rows, lambda row: "a", {"a": "circle"}, "list")
    first, second = sorted(fig.data[0].y)[:many], sorted(fig.data[0].y)[many:]
    assert len({*first}) == len({*second}) == many and 0 <= first[0] and first[-1] < second[0]


def test_a_list_with_nobody_in_it_is_still_drawn():
    assert not charts.arrivals([], str, {}, "none").data


def test_a_label_on_a_pattern_stands_on_a_plate_and_no_label_or_block_changes_after_a_click():
    """The letters again in the colour of the paper, so close together that no mark of the pattern shows between them:
    no step sideways is wider than two pixels, and none up or down wider than two and a half, out past the letters."""
    traces = [trace for case in [*PINNED, SURGE] for trace in drawn(case).values()]
    assert {trace.name for trace in traces} >= {*charts.LOOKS, "waiting"} - {"off"}
    for trace in traces:
        ink = charts.PAPER if trace.name == "working" else charts.INK
        assert trace.textfont.color == trace.selected.textfont.color == trace.unselected.textfont.color == ink
        assert trace.selected.marker.opacity == trace.unselected.marker.opacity == 1
        assert bool(trace.textfont.shadow) == bool(trace.marker.pattern.shape), trace.name
        if trace.marker.pattern.shape:
            plate = [layer.split() for layer in trace.textfont.shadow.split(", ")]
            assert {(blur, colour) for _, _, blur, colour in plate} == {("0", charts.PAPER)}
            across, down = ({float(layer[n].removesuffix("px")) for layer in plate} for n in (0, 1))
            assert len(plate) == len(across) * len(down) and (min(across), max(across), min(down), max(down)) == (
                -4, 4, -5, 5)
            assert max(b - a for a, b in pairwise(sorted(across))) <= 2
            assert max(b - a for a, b in pairwise(sorted(down))) <= 2.5


# ---- a ward


def sides(fig: go.Figure) -> dict[str, float]:
    """What stands at the side of a figure, each with the height it stands at."""
    return dict(zip(fig.layout.yaxis.ticktext, fig.layout.yaxis.tickvals))


def test_a_ward_is_a_lane_of_its_places_and_a_strip_under_it_marks_when_more_are_in_it_than_it_has_beds():
    """Case 13: B and W are in a ward of one bed from 300 to 435. Until 465 both places are held and one of them is being
    turned round, which is no surge. The strip is no row of the lane, for the record says which of them lay in which of
    no one; and it is told by its pattern, its words and its heading as well as by its colour."""
    fig, strip = charts.lanes(reading(SURGE), teller(SURGE).names, ""), drawn(SURGE)["surge"]
    assert ([*strip.base], [*strip.x], [*strip.text]) == ([300], [135], ["1 over"])
    assert strip.customdata[0][:5] == ["surge", "ward", "", 300, 435]
    assert strip.customdata[0][5] == "ward, surge: 1 casualty more in it than its 1 bed<br>minutes 300 to 435, 135 min"
    at = sides(fig)
    assert strip.y[0] == at["surge"] and at["ward<br>1 bed, 1 surge"] < at["surge"] < at["ventilator"]
    held = {(b.row, b.who, b.state, b.start, b.end) for b in charts.blocks(reading(SURGE), "ward") if b.who}
    assert {(0, "W", "turnaround", 435, 465), (1, "B", "working", 300, 585), (0, "W", "reserved", 90, 150)} <= held


def test_a_ward_without_surge_places_and_any_other_place_has_no_strip():
    for case in PLAYED:
        at = sides(charts.lanes(reading(case), teller(case).names, ""))
        assert ("surge" in at, "surge" in drawn(case)) == (case == SURGE,) * 2, case
    assert "ward" in sides(charts.lanes(reading(ONE_BED), teller(ONE_BED).names, ""))


def test_a_ward_with_surge_places_that_were_never_used_has_a_strip_with_nothing_on_it():
    t = told(warded(run.load(SURGE)["casualty"], 2, 1))
    fig = charts.lanes(t.reading, t.names, "")
    assert "surge" in sides(fig) and "ward<br>2 beds, 1 surge" in sides(fig)
    assert "surge" not in {trace.name for trace in fig.data} and not t.reading.rows["ward"].surge


def test_a_strip_says_how_many_are_over_the_beds_and_changes_where_that_does():
    """One bed and three surge places, and ambulances that open at 4,000, when one casualty after another is fit to move."""
    t = told(warded(listed(18, 4, 3), 1, 3, 4000))
    r, many = t.reading, {number_: f"{number_} over" for number_ in (1, 2, 3)}
    strip = next(trace for trace in charts.lanes(r, t.names, "").data if trace.name == "surge")
    assert {*strip.text} == {*many.values()}
    for start, long, said in zip(strip.base, strip.x, strip.text):
        assert {many.get(i.surge("ward", 1)) for i in r.over(start, start + long)} == {said}
    assert sum(long * int(said.split()[0]) for long, said in zip(strip.x, strip.text)) == r.rows["ward"].surge > 1000


# ---- a run too long to be drawn as it is


def viewed(t: chain.Teller) -> charts.View:
    return charts.whole(t.reading, charts.lanes_of(t.reading, t.names))


@by_table
def day(case: str = "01_110") -> chain.Teller:
    """Two days of some 25 casualties each, against one case's facility."""
    return facing(*listed(1, 25, 2), case=case)


def test_every_case_is_drawn_wait_by_wait_and_block_by_block():
    for case in PLAYED:
        r = reading(case)
        assert viewed(teller(case)) == charts.View(0, r.end, charts.waited(r)), case


def test_a_run_of_more_than_fifteen_waits_or_of_more_blocks_on_a_row_than_sixty_is_drawn_by_its_shares():
    few, many = arriving(*[0] * 16), arriving(*[0] * 17)
    assert len(charts.waited(few.reading)) == 15 and viewed(few).who and not viewed(few).step
    assert len(charts.waited(many.reading)) == 16 and viewed(many).who is None and viewed(many).step
    ends = []
    for people in range(10, 40):  # each alone: nobody waits, and the rows of the lanes fill with blocks
        t = arriving(*range(0, 1500 * people, 1500))
        rows = Counter((q, b.row) for q in charts.lanes_of(t.reading, t.names) for b in charts.blocks(t.reading, q))
        assert not t.reading.waits and bool(viewed(t).step) == (max(rows.values()) > 60)
        ends.append(bool(viewed(t).step))
    assert {*ends} == {True, False}


@pytest.mark.parametrize("minutes, length", [(1, 15), (1500, 15), (1501, 30), (3000, 30), (12_001, 240), (72_000, 720),
                                             (72_001, 1440), (144_001, 2880), (10**9, 1440 * 6945)])
def test_a_long_run_is_cut_into_a_hundred_intervals_or_fewer_of_a_round_length(minutes, length):
    assert charts.cut(minutes) == length and minutes <= 100 * length


@pytest.mark.parametrize("case", ["01_110", "l1_two_bays_one_nurse"])
def test_the_whole_of_a_long_run_draws_the_account_by_the_height_of_its_bars(case):
    """Each lane is full in every interval, from working at its foot to free at its top, and over the run a state fills
    of it what the account gives; no bar is written on, and each says its figures when a pointer is held over it."""
    t = day(case)
    r, fig, by = t.reading, charts.lanes(t.reading, t.names, "x"), viewed(t).step
    assert by and len({trace.name for trace in fig.data}) == len(fig.data)
    assert not any("".join(trace.text) for trace in fig.data) and not [x for x in fig.data if x.name == "waiting"]
    found, area = defaultdict(list), defaultdict(float)
    for trace in fig.data:
        for y, start, long, high, mark in zip(trace.y, trace.base, trace.x, trace.width, trace.customdata):
            if trace.name != "queue":
                found[mark[1], start].append((y + high / 2, y - high / 2, trace.name))
                area[mark[1], trace.name] += long * high
                how = {"wanted": "free but wanted", "free": "free and not wanted"}.get(mark[0], mark[0])
                full = r.have[mark[1]] * long
                assert f", {how}: {full * high / 1.5:,.0f} of {full:,} unit-minutes<br>minutes {start:,} to " in mark[5]
    frames = [(x.x0, x.x1, x.y1 - x.y0) for x in fig.layout.shapes if x.name == "lane"]  # what is free is white
    assert frames == [(0, r.end, pytest.approx(1.5))] * len(charts.lanes_of(r, t.names))
    order = [*STATES[:-1], "wanted", "free"]
    assert not any(trace.name == "surge" for trace in fig.data)  # neither facility has a ward
    for (q, start), bars in found.items():
        bars.sort(reverse=True)
        assert bars[0][0] - bars[-1][1] == pytest.approx(1.5) and all(
            a[1] == pytest.approx(b[0]) for a, b in pairwise(bars))
        assert [order.index(state) for *_, state in bars] == sorted(order.index(state) for *_, state in bars)
    for q in charts.lanes_of(r, t.names):
        row, full = r.rows[q], 1.5 / r.have[q]
        assert len({start for one, start in found if one == q}) == len(range(0, r.end, by))
        for state in order:
            units = {"wanted": row.wanted, "free": row.states["free"] - row.wanted}.get(state) or row.states.get(state, 0)
            assert area[q, state] == pytest.approx(units * full), (q, state)


def test_the_strip_of_a_long_run_is_as_high_in_each_interval_as_the_share_of_its_surge_places_taken_up():
    """Two days of casualties and a ward of one bed and two surge places. Over the run the strip's area is the account's
    figure; and in each interval its height is that of the interval's own account, as a pointer held over it says."""
    t = told(warded(listed(1, 25, 2), 1, 2))
    r, fig, by = t.reading, charts.lanes(t.reading, t.names, "x"), viewed(t).step
    strip = next(trace for trace in fig.data if trace.name == "surge")
    assert by and not any(strip.text) and "ward<br>1 bed, 2 surge" in sides(fig)
    found, area = {one.start: one for one in shares(r, by)}, 0
    for y, start, long, high, mark in zip(strip.y, strip.base, strip.x, strip.width, strip.customdata):
        surge = found[start].rows["ward"].surge
        assert high == pytest.approx(0.8 * surge / (2 * long)) and y + high / 2 == pytest.approx(sides(fig)["surge"] + 0.4)
        assert mark[5].startswith(f"ward, surge: {surge:,} of the {2 * long:,} unit-minutes of its surge places<br>minutes")
        area += long * high
    assert area * 2 / 0.8 == pytest.approx(r.rows["ward"].surge) and r.rows["ward"].surge > 1000


@pytest.mark.usefixtures("staff_limit")
def test_above_the_lanes_of_a_long_run_stands_how_many_of_each_priority_waited():
    """On one scale, the average in each interval as a height; and at the side the most at once, the run's end counted."""
    t = day("l1_two_bays_one_nurse")
    r, fig = t.reading, charts.lanes(t.reading, t.names, "x")
    queue = next(trace for trace in fig.data if trace.name == "queue")
    found, area = {one.start: one for one in shares(r, viewed(t).step)}, Counter()
    for start, long, high, mark in zip(queue.base, queue.x, queue.width, queue.customdata):
        p, one = r.priority[mark[1]], found[start]
        assert mark[0] == "waiting" and mark[5].startswith(
            f"{p}: {one.waited[p] / long:.1f} waiting on average, {one.most[p]:,} at most<br>minutes {start:,} to ")
        area[p] += long * high
    waits = Counter()
    for w in r.waits:
        waits[r.priority[w.who]] += w.end - w.start
    assert len({round(area[p] / waits[p], 9) for p in waits}) == 1
    side = [text for text in fig.layout.yaxis.ticktext if "at most" in text]
    assert [text.partition("<br>")[0] for text in side] == sorted({*r.priority.values()})
    still = Counter(r.priority[who] for _, _, who in r.record["state"]["waiting"])
    assert side == [f"{p}<br>{still[p]} at most" for p in sorted(still)]


def test_an_average_too_small_to_print_is_not_told_as_nought():
    t = facing(*listed(2, 8, 6), case="s0_110_two_bays")
    queue = next(trace for trace in charts.lanes(t.reading, t.names, "x").data if trace.name == "queue")
    told = [mark[5] for mark in queue.customdata]
    assert any("under 0.1 waiting on average, 1 at most" in words for words in told)
    assert not any(" 0.0 waiting" in words for words in told)


def test_the_stretch_chosen_of_a_long_run_is_drawn_by_itself_with_those_it_is_about_and_no_others_and_says_so():
    t = day()
    r, things = t.reading, charts.lanes_of(t.reading, t.names)
    for s in t.found:
        part, whose = charts.near(r, things, s), chain.those(chain.held_up(r, s))
        assert part.start <= max(0, s.start - 60) and part.end >= min(r.end, s.end + 60)
        assert {*part.who} <= {*whose} and len(part.who) == min(15, len(whose)) and s.of in {*part.who, *things}
        assert part.who == sorted(whose, key=lambda who: (r.priority[who], who))[:15]
        assert part.about.startswith(f"Minutes {part.start:,} to {part.end:,}, for one stretch of the run") and (
            f"the waits of 15 of the {len(whose)} casualties" in part.about) == (len(whose) > 15)
    s, part = next((s, part) for s in t.found if s.kind == "waiting" and (part := charts.near(r, things, s)).start
                   and part.end < r.end and not part.step)  # in the midst of the run, and block by block
    fig = charts.lanes(r, t.names, "x", s, part)
    assert part.about in fig.layout.title.text.replace("<br>", " ") and "<b>Casualties waiting</b>" not in [
        x.text for x in fig.layout.annotations]
    for trace in fig.data:
        assert all(part.start <= start and start + long <= part.end for start, long in zip(trace.base, trace.x))
    rows = [(start, long, mark) for trace in fig.data for start, long, mark in zip(trace.base, trace.x, trace.customdata)]
    past = [(start, long, mark) for start, long, mark in rows if mark[3] < part.start or mark[4] > part.end]
    assert past and all(f"minutes {mark[3]:,} to {mark[4]:,}" in mark[5] for *_, mark in past)
    ring, = (shape for shape in fig.layout.shapes if shape.type == "rect")
    assert (ring.x0, ring.x1) == (s.start, s.end)


def test_a_wait_that_goes_on_past_the_minutes_drawn_gives_its_whole_length_and_says_that_it_does():
    t, seen = day(), set()
    r, things = t.reading, charts.lanes_of(t.reading, t.names)
    for s, part in [(s, charts.near(r, things, s)) for s in t.found if s.kind == "wanted"][:12]:
        waits, = (trace for trace in charts.lanes(r, t.names, "x", s, part).data if trace.name == "waiting")
        for words, mark in zip(waits.text, waits.customdata):
            past = mark[3] < part.start or mark[4] > part.end
            assert words.endswith(f"{mark[4] - mark[3]:,} min" + " in all" * past)
            seen.add(past)
    assert seen == {True, False}


def test_a_stretch_with_too_many_blocks_of_its_own_is_drawn_by_shares_cut_from_its_own_minutes():
    t = facing(*listed(1, 100, 2))
    r, things = t.reading, charts.lanes_of(t.reading, t.names)
    parts = {s: charts.near(r, things, s) for s in sorted(t.found, key=lambda s: s.end - s.start)[::25]}
    long, part = next((s, part) for s, part in parts.items() if part.step)
    assert part.step == charts.cut(part.end - part.start) < viewed(t).step and part.who
    fig = charts.lanes(r, t.names, "x", long, part)
    assert {round(sum(high for trace in fig.data if trace.name not in ("waiting", "queue") for start, high, mark in zip(
        trace.base, trace.width, trace.customdata) if (mark[1], start) == ("table", part.start)), 6)} == {1.5}


def test_the_stretch_chosen_is_ringed_on_the_whole_run_too_a_wait_on_the_row_of_its_priority():
    t = day()
    for kind in ("waiting", "wanted"):
        s = next(s for s in t.found if s.kind == kind)
        fig = charts.lanes(t.reading, t.names, "x", s)
        ring, = (shape for shape in fig.layout.shapes if shape.type == "rect" and shape.name != "lane")
        side = {words.partition("<br>")[0]: y for y, words in zip(fig.layout.yaxis.tickvals, fig.layout.yaxis.ticktext)}
        row = side[t.reading.priority[s.of] if kind == "waiting" else charts.lane(t.names, s.of, t.reading.have[s.of])]
        assert (ring.x0, ring.x1) == (s.start, s.end) and ring.y0 < row < ring.y1


def test_the_line_from_which_capacity_was_exceeded_stands_on_the_long_run_s_figures_as_on_a_short_one_s():
    t = day()
    since = t.reading.exceeded
    assert since is not None
    for fig in (charts.lanes(t.reading, t.names, "x"), charts.staff(t.reading, t.names, "x")):
        assert [(x.x0, x.line.dash) for x in fig.layout.shapes if x.name == "exceeded"] == [(since, "dash")]
        assert lined(t.reading) in " ".join(fig.layout.title.text.split("<br>"))


@pytest.mark.parametrize("case", ["01_110", "l1_two_bays_one_nurse"])
def test_a_click_on_the_whole_of_a_long_run_leads_to_what_stood_so_in_that_interval(case):
    t = day(case)
    for trace in charts.lanes(t.reading, t.names, "x").data:
        for *mark, _ in trace.customdata if trace.name in ("blocked", "wanted", "queue") else ():
            s = chain.picked(t.reading, t.found, mark)
            assert (s.kind, s.of) == (mark[0], mark[1]) and s.start < mark[4] and mark[3] < s.end, mark


def test_a_click_on_a_share_that_was_free_and_not_wanted_leads_nowhere_though_somebody_was_short_of_it_in_that_interval():
    t = day()
    free = [mark for trace in charts.lanes(t.reading, t.names, "x").data if trace.name == "free" for *mark, _ in trace.customdata]
    assert any(i.start < end and start < i.end and of in i.missing.get(line, ()) for _, of, _, start, end in free
               for i in t.reading.intervals for line in i.lines)
    assert not any(chain.picked(t.reading, t.found, mark) for mark in free)
