"""The drawing: that it draws the account and nothing else, and that no state is told by colour alone."""

from collections import defaultdict
from copy import deepcopy
from itertools import combinations, pairwise

import pytest

from planner import charts, run, words
from planner.account import STATES, read
from planner.facts import lined
from planner.tests.support import PINNED, locked_at_once, played, reading, stretches, teller, told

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


def test_a_casualty_whose_wait_begins_as_the_run_ends_has_a_row_of_its_own():
    """It has no length to draw, so the row says in words since when. The heading and the alternative text count it."""
    t = locked_at_once()
    fig = charts.lanes(t.reading, t.names, "")
    said = [a.text for a in fig.layout.annotations]
    assert "<b>Casualties waiting</b>" in said and not [text for text in said if "Nobody" in text]
    assert {*fig.layout.yaxis.ticktext} >= {"B · T2", "C · T2"}
    assert sum("still waiting, from minute 300" in text for text in said) == 2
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
    found = charts.blocks(t.reading, ["table", "vehicle"])
    for r in ("table", "vehicle"):
        mine = [b for b in found if b.resource == r]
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
    rest = [b for b in charts.blocks(t.reading, ["vehicle"]) if b.units > 1]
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
    traces = [trace for case in PINNED for trace in drawn(case).values()]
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
