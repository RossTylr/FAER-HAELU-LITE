"""One run drawn: the lanes of its places and things under the casualties who waited, and the staff drawn.

Pure: a reading in, Plotly figures out, no Streamlit. Each state is told by a fill and a pattern together, never by
colour alone, and is one trace however many blocks it has. A lane is a pool. Its rows keep two holders of one pool from
being drawn over each other, and which row a block sits on is a drawing convention: the record counts units held and
never says which one. Whatever comes from a case file is escaped before it goes into a figure, which reads it as HTML.
"""

from __future__ import annotations

from base64 import b64encode
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from html import escape
from itertools import count as counted
from textwrap import wrap

import plotly.graph_objects as go

from planner.account import Reading, runs
from planner.chain import Stretch
from planner.facts import lined
from planner.stream import PRIORITIES
from planner.words import WANTED, Names, count, number, request, still

INK, MUTED, RULE, PAPER = "#153438", "#476266", "#d4dedb", "#ffffff"
FONT = dict(family="system-ui, -apple-system, 'Segoe UI', sans-serif", size=12, color=INK)
LABEL = "Synthetic model output, not a forecast"
GIVEN = "Synthetic input to a model, not a forecast"  # for what the planner asks for, which no model has yet played
ROW = 29  # pixels to a row
FEW = 8  # a pool of this many units or fewer is drawn whole; of a larger one, the rows ever held or wanted and one more
# The letters of a label many times over in the colour of the paper, a little to each side, so that they stand on a
# plate that hides the pattern of the block behind them
PLATE = ", ".join(f"{x}px {y}px 0 {PAPER}" for x in (-4, -2, 0, 2, 4) for y in (-5, -2.5, 0, 2.5, 5))


@dataclass(frozen=True)
class Look:
    """How one state is drawn: the ground, the pattern on it (Plotly's name for the shape), and the ink of both."""

    fill: str
    shape: str
    ink: str
    size: int = 6  # pixels from one mark of the pattern to the next
    weight: float = 0.3  # how much of the ground the marks cover


LOOKS = {
    "working": Look("#0b5f5a", "", "#0b5f5a"),
    "blocked": Look("#e58a69", "/", "#7a2a10", 8, 0.45),
    "reserved": Look("#e6e8f6", "-", "#4a4f9a", 8, 0.13),
    "turnaround": Look("#f1e3bd", "|", "#8a6a1c", 6, 0.25),
    "off": Look("#dfe4e6", "x", "#5c6b72", 8, 0.2),
    "free": Look(PAPER, "", RULE),
    "wanted": Look(PAPER, ".", "#973519", 6, 0.25),
}


@dataclass(frozen=True)
class Block:
    """One unit of a resource in one state from start to end, on one row of the resource's lane. The last row of a large
    pool may stand for many units: all those that no casualty ever held and none wanted, which stand alike."""

    resource: str
    row: int
    state: str  # one of LOOKS
    who: str  # the casualty it is held for, or ""
    lacks: frozenset[str]  # for one free but wanted, what those who asked for it were short of
    start: int
    end: int
    units: int = 1


def seated(reading: Reading, r: str) -> list[dict[int, tuple[str, str, frozenset[str]]]]:
    """For each interval, which row of a resource's lane each unit held or wanted is on, with its state, its holder and
    what it lacks: a holder keeps its row while it holds, a new one takes the first row nobody has, and what is free but
    wanted goes on the first rows free, in the order the queue serves. What is not yet open is held by nobody."""
    out, taken = [], {}
    for i in reading.intervals:
        held = {who: v for who, v in i.held[r].items() if v[0] != "off"}
        taken, now = {row: who for row, who in taken.items() if who in held}, {}
        for who, (state, units) in held.items():
            mine = [row for row, holder in taken.items() if holder == who]
            spare = (row for row in counted() if row not in taken)
            for row in [*mine[:units], *(next(spare) for _ in range(units - len(mine)))]:
                taken[row] = who
                now[row] = state, who, frozenset()
            for row in mine[units:]:
                del taken[row]
        spare = (row for row in counted() if row not in now)
        idle = [lacks for lacks, units in i.wanted.get(r, {}).items() for _ in range(units)]
        out.append(now | {row: ("wanted", "", lacks) for row, lacks in zip([next(spare) for _ in idle], idle)})
    return out


def blocks(reading: Reading, resources: list[str]) -> list[Block]:
    """Every unit of these resources over the whole run, on the rows of their lanes. A pool of more than FEW units is
    drawn on the rows that are ever held or wanted, and one more row that stands for all the rest."""
    out = []
    for r in resources:
        seats, steps, have = seated(reading, r), [], reading.have[r]
        size = have if have <= FEW else min(have, max((row for now in seats for row in now), default=-1) + 2)
        for i, now in zip(reading.intervals, seats):
            free = i.free[r] - sum(state == "wanted" for state, *_ in now.values())
            rest = [row for row in range(size) if row not in now]
            now |= {row: ("free" if n < free else "off", "", frozenset()) for n, row in enumerate(rest)}
            steps.append((i.start, i.end, now))
        out += [Block(r, row, *what, a, b, have - size + 1 if row == size - 1 else 1)
                for row, what, a, b in runs(steps) if b > a]
    return out


def ticks(until: int) -> int:
    """The minutes between marks on the time axis: a round number of hours, for six marks or fewer after nought."""
    return next((step for step in (30, 60, 120, 180, 240, 360, 480, 720) if until <= 6 * step),
                1440 * -(-until // (6 * 1440)))


def laid_out(fig: go.Figure, reading: Reading, names: Names, rows: float, places: dict[float, str],
             title: str) -> go.Figure:
    """A figure of one run, with the same width kept for the names at its side whatever it draws, so that one minute
    falls at one place in every figure of the run; and the line for capacity exceeded, if it was."""
    upright(fig, reading.exceeded, 0, rows, "exceeded", "dash")
    return framed(fig, reading.end, margin([(reading, names)]), rows, places, title, note=lined(reading))


def upright(fig: go.Figure, minute: int | None, top: float, foot: float, name: str, dash: str) -> None:
    """A line down some rows at one minute, if there is one. What it is stands at the head, for a word beside it would
    lie over what is drawn."""
    if minute is not None:
        fig.add_shape(type="line", x0=minute, x1=minute, y0=top, y1=foot, name=name,
                      line=dict(color=INK, width=2, dash=dash))


def margin(of: list[tuple[Reading, Names]]) -> int:
    """The pixels kept at the side of a figure for the names of all that these runs' facilities have."""
    return 14 + 7 * max(len(row) for reading, names in of for r, n in reading.have.items() for row in side(names, r, n))


def framed(fig: go.Figure, end: int, left: int, rows: float, places: dict[float, str], title: str,
           label: str = LABEL, note: str = "") -> go.Figure:
    """The frame every figure has: minutes along, a place to each row with room for the letters of its name, and at the
    head the label that every figure carries and what is to be known of this one, in a saved picture too."""
    # short lines, for a window as small as a phone's
    head = [label, *wrap(title, 58, max_lines=2, placeholder=" ..."), *wrap(note, 58)]
    top = 18 + 14 * len(head)
    fig.update_layout(
        barmode="overlay", bargap=0, height=int(ROW * rows) + top + 60,
        margin=dict(l=left, r=22, t=top, b=60),
        font=FONT, plot_bgcolor=PAPER, paper_bgcolor=PAPER, showlegend=False, hovermode="closest", dragmode=False,
        title=dict(text="<br>".join(map(escape, head)), font=dict(size=11, color=MUTED), x=0, xref="container",
                   y=1, yref="container", yanchor="top", pad=dict(t=18, l=8)),  # Plotly sets lines a line high
        uniformtext=dict(minsize=11, mode="hide"),  # one size for all: a label with no room for it is left to the hover
        hoverlabel=dict(bgcolor=PAPER, font=FONT, align="left"),
        xaxis=dict(title=dict(text="minutes from the start of the run", font=dict(size=11, color=MUTED)),
                   range=[-end / 250, end * 251 / 250], tick0=0, dtick=ticks(end),
                   tickformat=",d", gridcolor=RULE, zeroline=False),
        yaxis=dict(tickvals=list(places), ticktext=list(places.values()), range=[rows, 0], showgrid=False,
                   zeroline=False, fixedrange=True, ticks="outside", ticklen=5, tickcolor=PAPER))
    return fig


def folded(name: str) -> list[str]:
    """A name in lines short enough for the side of a chart, three at the most."""
    return wrap(name, 15, max_lines=3, placeholder=" ...") or [name]


def side(names: Names, r: str, have: int) -> list[str]:
    """What stands at the side of a lane, line by line: its name, and how many there are where that is not one."""
    *lines, last = folded(names.of(r))
    if names.staff(r):
        return [*lines, last, f"{names.amount(r, have)} present"]
    return [*lines, f"{last} ({number(have)})" if have > 1 else last]


def lane(names: Names, r: str, have: int) -> str:
    return "<br>".join(escape(line) for line in side(names, r, have))


def bars(state: str, rows: list[tuple], text: list[str], width: float) -> go.Bar:
    """One trace for all the blocks of one state. A row is (place, start, end, mark, words): the mark is what a click
    gives back, and the words are what a pointer held over the block shows."""
    look, letters = LOOKS[state], dict(color=PAPER if state == "working" else INK)
    return go.Bar(
        orientation="h", name=state, y=[r[0] for r in rows], base=[r[1] for r in rows], x=[r[2] - r[1] for r in rows],
        customdata=[[*r[3], r[4]] for r in rows], width=width, text=text, textposition="inside", textangle=0,
        insidetextanchor="middle", hovertemplate="%{customdata[5]}<extra></extra>", cliponaxis=True,
        textfont=letters | dict(size=12) | (dict(shadow=PLATE) if look.shape else {}),
        marker=dict(color=look.fill, line=dict(color=look.ink, width=1), pattern=dict(
            shape=look.shape, bgcolor=look.fill, fgcolor=look.ink, size=look.size, solidity=look.weight)),
        # a click fades every block and label it is not on, unless each is told to stay as it is
        **{how: dict(marker=dict(opacity=1), textfont=letters) for how in ("selected", "unselected")})


def waiting(reading: Reading, places: dict[str, float], end: int) -> list[tuple]:
    """The waits as rows for bars() on an axis to this end, each with the words written in it last."""
    rows = []
    for w in reading.waits:
        if w.end > w.start:
            what = f"{w.who} ({reading.priority[w.who]}) waiting for {escape(request(w.line))}"
            rows.append((places[w.who], w.start, w.end, ["waiting", w.who, "", w.start, w.end],
                         f"{what}<br>{span(w.start, w.end, still(reading.cut) if w.open else '')}",
                         f"{escape(request(w.line)) + ': ' if 4 * (w.end - w.start) > end else ''}"
                         f"{number(w.end - w.start)} min"))
    return rows


def span(start: int, end: int, ending: str = "") -> str:
    return ", ".join(filter(None, [f"minutes {number(start)} to {number(end)}", f"{number(end - start)} min", ending]))


def told(b: Block, names: Names) -> str:
    """What a pointer held over a block shows."""
    how = {"off": "not open yet", "wanted": f"{WANTED}, for want of {names.all(b.lacks)}"}.get(
        b.state, f"{b.state}, for {b.who}" if b.who else b.state)
    many = f" ({number(b.units)} of them)" if b.units > 1 else ""
    return f"{escape(names.of(b.resource))}{many}: {escape(how)}<br>{span(b.start, b.end)}"


def marked(b: Block, names: Names, until: int) -> str:
    """What is written in a block, where there is room: whom it is held for, what it wants to be used, or, on the row
    that stands for the rest of a large pool, how many more there are."""
    if b.units > 1:
        how = "not open" if b.state == "off" else "free throughout" if b.end - b.start == until else "free"
        return f"{number(b.units)} more, {how}"
    text = {"off": "not open", "wanted": f"wants {names.all(b.lacks)}", "reserved": f"for {b.who}"}
    return escape(text.get(b.state, b.who))


def waited(reading: Reading) -> list[str]:
    """The casualties who waited, most needed first, one whose wait began in the run's last minute among them."""
    return sorted({w.who for w in reading.waits}, key=lambda w: (reading.priority[w], w))


@dataclass
class Rows:
    """The rows of one run, laid out from a height down: who waited, over a lane to each place or thing."""

    places: dict[float, str]  # what is written at the side, by height
    heads: list[tuple[float, str]]
    spots: dict[str, float]  # the height of each casualty who waited
    first: dict[str, float]  # where the lane of each resource begins, and how many rows it has
    tall: dict[str, int]
    drawn: dict[str, list[tuple]]  # by state, the blocks, as bars() takes them, each with its words at the end
    end: float


def stacked(reading: Reading, names: Names, things: list[str], end: int, at: float = 0.0) -> Rows:
    """The rows of one run from a height down, for these of its places and things, on an axis to this end."""
    who, found, drawn = waited(reading), blocks(reading, things), defaultdict(list)
    spots = {w: at + k + 1.4 for k, w in enumerate(who)}
    places = {spot: f"{w} · {reading.priority[w]}" for w, spot in spots.items()}
    heads = [(at + 0.45, "Casualties waiting" if who else "Nobody waited")]
    at += len(who) + 1.8
    heads += [(at - 0.45, "Places and things")] if things else []
    first, tall = {}, {r: max((b.row + 1 for b in found if b.resource == r), default=0) for r in things}
    for r in things:
        first[r], places[at + tall[r] / 2] = at, lane(names, r, reading.have[r])
        at += tall[r] + 0.35
    for b in found:
        drawn[b.state].append((first[b.resource] + b.row + 0.5, b.start, b.end, [
            b.state, b.resource, b.who, b.start, b.end], told(b, names), marked(b, names, reading.end)))
    drawn["waiting"] = waiting(reading, spots, end)
    return Rows(places, heads, spots, first, tall, drawn, at)


def filled(fig: go.Figure, laid: list[Rows]) -> None:
    """One trace to a state for all these rows, whatever run they are of; and one to the waits, an outline and no fill,
    so that they are read beside the states and not as one."""
    for state in LOOKS:
        if rows := [row for one in laid for row in one.drawn.get(state, ())]:
            fig.add_trace(bars(state, [r[:5] for r in rows], [r[5] for r in rows], 0.86))
    if any(one.spots for one in laid):
        rows = [row for one in laid for row in one.drawn["waiting"]]
        fig.add_trace(bars("free", [r[:5] for r in rows], [r[5] for r in rows], 0.8).update(
            name="waiting", marker=dict(line=dict(color=INK, width=1.3))))


def headed(fig: go.Figure, heads: list[tuple[float, str]], size: int = 12, back: int = 0) -> None:
    """Headings over the rows, begun a number of pixels back from where minute 0 is. No line shows through them."""
    for y, head in heads:
        fig.add_annotation(text=f"<b>{head}</b>", x=0, xref="paper", xshift=-back, y=y, showarrow=False,
                           xanchor="left", bgcolor=PAPER, font=dict(size=size, color="#006c67"))


def noted(fig: go.Figure, reading: Reading, laid: Rows, end: int) -> None:
    """The headings of one run's rows; and beside a casualty whose wait has no length to draw, since when it waits: up
    to the run's last minute, or on from it where that comes so early on the axis that the words would hide the name."""
    headed(fig, laid.heads)
    for w in reading.waits:
        if w.end == w.start:
            fig.add_annotation(text=f"still waiting, from minute {number(w.start)}", x=reading.end, showarrow=False,
                               y=laid.spots[w.who], xanchor="right" if 4 * reading.end > end else "left", bgcolor=PAPER)


def lanes(reading: Reading, names: Names, title: str, shown: Stretch | None = None) -> go.Figure:
    """The casualties who waited, most needed first, over a lane for each place or thing the facility has, on one time
    axis. The stretch shown below the chart is ringed."""
    laid = stacked(reading, names, [r for r, n in reading.have.items() if n and not names.staff(r)], reading.end)
    fig = go.Figure()
    filled(fig, [laid])
    noted(fig, reading, laid, reading.end)
    if shown and shown.end > shown.start:
        top, high = (laid.spots[shown.of] - 0.46, 0.92) if shown.kind == "waiting" else (
            laid.first[shown.of], laid.tall[shown.of])
        fig.add_shape(type="rect", x0=shown.start, x1=shown.end, y0=top, y1=top + high, line=dict(color=INK, width=3))
    return laid_out(fig, reading, names, laid.end, laid.places, title)


def beside(sides: list[tuple[str, str, Reading, Names]], things: list[str], title: str) -> go.Figure:
    """Several runs on one time axis, one under another, in the looks and the rows of lanes(): each under what it goes
    by, to its own last minute, with a line there and nothing after it, and the words for its lines at its head."""
    left, end = margin([side[2:] for side in sides]), max(reading.end for _, _, reading, _ in sides)
    fig, laid, at = go.Figure(), [], 0.0
    for name, stop, reading, names in sides:
        head = wrap(". ".join(filter(None, [f"{name}: {stop}", lined(reading)])), 40)  # as short as in framed()
        headed(fig, [(at + 0.5 + 0.7 * n, escape(line)) for n, line in enumerate(head)], 14, left - 8)
        top = at + 0.2 + 0.7 * len(head)
        one = stacked(reading, names, [r for r in things if reading.have[r]], end, top)
        noted(fig, reading, one, end)
        upright(fig, reading.exceeded, top + 0.1, one.end - 0.2, "exceeded", "dash")
        upright(fig, reading.end, top + 0.1, one.end - 0.2, name, "dot")
        laid.append(one)
        at = one.end + 0.7
    filled(fig, laid)
    places = {y: words for one in laid for y, words in one.places.items()}
    return framed(fig, end, left, at, places, title)


def staff(reading: Reading, names: Names, title: str) -> go.Figure:
    """The staff drawn, stepped, each kind on its own row up to a line for those present. Never lanes: their time is
    shared out in points, so no block of it is one person."""
    kinds = [r for r in reading.have if names.staff(r)]
    fig, places, drawn, present = go.Figure(), {}, [], []
    for k, r in enumerate(kinds):
        floor, tall = 1.5 * (k + 1), 1.1
        places[floor - tall / 2] = lane(names, r, reading.have[r])
        most = max(reading.have[r], reading.rows[r].peak, 1)
        for _, units, a, b in runs((i.start, i.end, {r: reading.have[r] - i.free[r]}) for i in reading.intervals):
            if units and b > a:
                share = f"{names.amount(r, units)} of {names.amount(r, reading.have[r])}"
                drawn.append(((a + b) / 2, b - a, floor, tall * units / most,
                              f"{escape(names.of(r))}: {share} drawn<br>{span(a, b)}"))
        present += [(0, floor - tall * reading.have[r] / most), (reading.end, floor - tall * reading.have[r] / most),
                    (None, None)]
    fig.add_trace(go.Bar(name="drawn", x=[d[0] for d in drawn], width=[d[1] for d in drawn], base=[d[2] for d in drawn],
                         y=[-d[3] for d in drawn], customdata=[d[4] for d in drawn],
                         hovertemplate="%{customdata}<extra></extra>",
                         marker=dict(color=LOOKS["working"].fill, line_width=0)))
    fig.add_trace(go.Scatter(name="present", x=[p[0] for p in present], y=[p[1] for p in present], mode="lines",
                             line=dict(color=INK, width=1.5, dash="dash"), hoverinfo="skip"))
    return laid_out(fig, reading, names, 1.5 * len(kinds) + 0.2, places, title)


def placed(rows: list[dict]) -> list[dict]:
    """The casualties of a list that have a minute and a priority, and so a mark among the arrivals."""
    return [row for row in rows if type(row.get("arrives_min")) is int and row.get("priority")]


def arrivals(rows: list[dict], level: Callable[[dict], str], shapes: dict[str, str], title: str) -> go.Figure:
    """When each casualty of a list arrives: a row to each priority, a mark to each casualty that has a place on it, and
    the mark's shape the level of care. Those of one priority in one minute stand one over another, each showing."""
    there = placed(rows)
    end, seen, found = max([row["arrives_min"] for row in there], default=0), Counter(), defaultdict(list)
    place = {p: 1.4 * n + 0.9 for n, p in enumerate(PRIORITIES)}
    many = Counter((row["priority"], row["arrives_min"]) for row in there)
    for row in there:
        at = row["priority"], row["arrives_min"]
        up = min(0.2, 0.9 / many[at]) * seen[at]
        found[level(row)].append((at[1], place[at[0]] - up, "<br>".join(map(escape, (
            f"{row.get('id', 'no id yet')} ({at[0]}), {row.get('type', 'no type yet')}",
            f"arrives at minute {number(at[1])}; {level(row)}")))))
        seen[at] += 1
    fig = go.Figure([go.Scatter(
        mode="markers", name=name, x=[f[0] for f in marks], y=[f[1] for f in marks], customdata=[f[2] for f in marks],
        hovertemplate="%{customdata}<extra></extra>", cliponaxis=False, marker=dict(
            symbol=shapes[name], size=11, color="rgba(11, 95, 90, 0.45)", line=dict(color=INK, width=1.2)))
        for name, marks in found.items()])
    return framed(fig, max(end, 60), 28, 1.4 * len(place), {y: p for p, y in place.items()}, title, GIVEN)


def described(reading: Reading, names: Names) -> str:
    """The lanes in words, for a reader who cannot see them. The tables below the chart hold every figure it draws."""
    things = [r for r, n in reading.have.items() if n and not names.staff(r)]
    return (f"{LABEL}. {count(len(waited(reading)), 'casualty')} waiting, over one lane each for {names.all(things)}, "
            f"from minute 0 to {number(reading.end)}.")


def swatch(state: str) -> str:
    """One state of the key as an image tag, drawn from the same look as its trace."""
    look, half, full = LOOKS[state], LOOKS[state].size / 2, LOOKS[state].size
    marks = {"/": f"M-{half} {half}L{half} -{half}M0 {full}L{full} 0M{half} {full + half}L{full + half} {half}",
             "|": f"M{half} 0V{full}", "-": f"M0 {half}H{full}", "x": f"M0 0L{full} {full}M{full} 0L0 {full}",
             ".": f"M{half} {half}h.01"}
    ink = f'<path d="{marks[look.shape]}" stroke="{look.ink}" stroke-width="{2 if look.shape in "/." else 1.2}" ' \
          'stroke-linecap="round"/>' if look.shape else ""
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="30" height="16"><defs><pattern id="p" width="{0}" '
           'height="{0}" patternUnits="userSpaceOnUse"><rect width="{0}" height="{0}" fill="{1}"/>{2}</pattern></defs>'
           '<rect x=".5" y=".5" width="29" height="15" fill="url(#p)" stroke="{3}"/></svg>').format(
               full, look.fill, ink, look.ink)
    return f'<img alt="" width="30" height="16" src="data:image/svg+xml;base64,{b64encode(svg.encode()).decode()}">'
