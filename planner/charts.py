"""One run drawn: the lanes of its places and things under the casualties who waited, and the staff drawn.

Pure: a reading in, Plotly figures out, no Streamlit. Each state is told by a fill and a pattern together, never by
colour alone, and is one trace however many blocks it has. A lane is a pool. Its rows keep two holders of one pool from
being drawn over each other, and which row a block sits on is a drawing convention: the record counts units held and
never says which one. Whatever comes from a case file is escaped before it goes into a figure, which reads it as HTML.
"""

from __future__ import annotations

from base64 import b64encode
from collections import defaultdict
from dataclasses import dataclass
from html import escape
from textwrap import wrap

import plotly.graph_objects as go

from planner.account import Reading, runs
from planner.chain import Stretch
from planner.words import WANTED, Names, count, number, request

INK, MUTED, RULE, PAPER = "#153438", "#476266", "#d4dedb", "#ffffff"
FONT = dict(family="system-ui, -apple-system, 'Segoe UI', sans-serif", size=12, color=INK)
LABEL = "Synthetic model output, not a forecast"
ROW = 29  # pixels to a row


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
    """One unit of a resource in one state from start to end, on one row of the resource's lane."""

    resource: str
    row: int
    state: str  # one of LOOKS
    who: str  # the casualty it is held for, or ""
    lacks: frozenset[str]  # for one free but wanted, what those who asked for it were short of
    start: int
    end: int


def blocks(reading: Reading, resources: list[str]) -> list[Block]:
    """Every unit of these resources over the whole run, on rows: a holder keeps its row while it holds, a new one takes
    the first row nobody has, and what is free but wanted goes on the first rows free."""
    rows, steps = defaultdict(dict), []
    for i in reading.intervals:
        now = {}
        for r in resources:
            taken = rows[r] = {row: who for row, who in rows[r].items() if who in i.held[r]}
            for who, (state, units) in i.held[r].items():
                mine = [row for row, holder in taken.items() if holder == who]
                spare = (row for row in range(reading.have[r]) if row not in taken)
                for row in [*mine[:units], *(next(spare) for _ in range(units - len(mine)))]:
                    taken[row] = who
                    now[r, row] = state, who, frozenset()
                for row in mine[units:]:
                    del taken[row]
            free = [row for row in range(reading.have[r]) if (r, row) not in now]
            wanted, lacks = i.wanted.get(r, (0, frozenset()))
            now |= {(r, row): ("wanted", "", lacks) if n < wanted else ("free", "", frozenset())
                    for n, row in enumerate(free)}
        steps.append((i.start, i.end, now))
    return [Block(r, row, *what, a, b) for (r, row), what, a, b in runs(steps) if b > a]


def ticks(until: int) -> int:
    """The minutes between marks on the time axis: a round number of hours, for six marks or fewer after nought."""
    return next((step for step in (30, 60, 120, 180, 240, 360, 480, 720) if until <= 6 * step),
                1440 * -(-until // (6 * 1440)))


def laid_out(fig: go.Figure, reading: Reading, names: Names, rows: float, places: dict[float, str],
             title: str) -> go.Figure:
    """The frame both figures share: the same width kept for the names at the side, so that one minute falls at one
    place in both of them, and the label that every figure carries, in a saved picture too."""
    widest = max(len(line) for name in names.resources.values() for line in [*folded(name), "1 present"])
    fig.update_layout(
        barmode="overlay", bargap=0, height=int(ROW * rows) + 92, margin=dict(l=7 * widest + 14, r=22, t=32, b=60),
        font=FONT, plot_bgcolor=PAPER, paper_bgcolor=PAPER, showlegend=False, hovermode="closest", dragmode=False,
        title=dict(text=f"{LABEL} · {escape(title)}", font=dict(size=11, color=MUTED), x=0, xref="container",
                   y=1, yref="container", yanchor="top", pad=dict(t=8, l=8)),
        uniformtext=dict(minsize=11, mode="hide"),  # one size for all: a label with no room for it is left to the hover
        hoverlabel=dict(bgcolor=PAPER, font=FONT, align="left"),
        xaxis=dict(title=dict(text="minutes from the start of the run", font=dict(size=11, color=MUTED)),
                   range=[-reading.end / 250, reading.end * 251 / 250], tick0=0, dtick=ticks(reading.end),
                   tickformat=",d", gridcolor=RULE, zeroline=False),
        yaxis=dict(tickvals=list(places), ticktext=list(places.values()), range=[rows, 0], showgrid=False,
                   zeroline=False, fixedrange=True, ticks="outside", ticklen=5, tickcolor=PAPER))
    return fig


def folded(name: str) -> list[str]:
    """A name in lines short enough for the side of a chart, three at the most."""
    return wrap(name, 15, max_lines=3, placeholder=" ...") or [name]


def lane(name: str, size: int = 1) -> str:
    """A lane's name at its side, with how many units the pool has where that is more than one."""
    return "<br>".join(escape(line) for line in folded(name)) + (f" ({size})" if size > 1 else "")


def bars(state: str, rows: list[tuple], text: list[str], width: float) -> go.Bar:
    """One trace for all the blocks of one state. A row is (place, start, end, mark, words): the mark is what a click
    gives back, and the words are what a pointer held over the block shows."""
    look = LOOKS[state]
    return go.Bar(
        orientation="h", name=state, y=[r[0] for r in rows], base=[r[1] for r in rows], x=[r[2] - r[1] for r in rows],
        customdata=[[*r[3], r[4]] for r in rows], width=width, text=text, textposition="inside", textangle=0,
        insidetextanchor="middle", hovertemplate="%{customdata[5]}<extra></extra>", cliponaxis=True,
        textfont=dict(size=12, color=PAPER) if state == "working" else dict(
            size=12, color=INK, shadow=", ".join([f"0 0 3px {PAPER}"] * 4)),
        marker=dict(color=look.fill, line=dict(color=look.ink, width=1), pattern=dict(
            shape=look.shape, bgcolor=look.fill, fgcolor=look.ink, size=look.size, solidity=look.weight)),
        selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1)))


def waiting(reading: Reading, places: dict[str, float]) -> go.Bar:
    """The waits, one trace: an outline and no fill, so that they are read beside the states and not as one."""
    rows, words = [], []
    for w in reading.waits:
        if w.end > w.start:
            what = f"{w.who} ({reading.priority[w.who]}) waiting for {escape(request(w.line))}"
            rows.append((places[w.who], w.start, w.end, ["waiting", w.who, "", w.start, w.end],
                         f"{what}<br>{span(w.start, w.end, w.open)}"))
            words.append(f"{escape(request(w.line)) + ': ' if 4 * (w.end - w.start) > reading.end else ''}"
                         f"{number(w.end - w.start)} min")
    trace = bars("free", rows, words, 0.8)
    return trace.update(name="waiting", marker=dict(line=dict(color=INK, width=1.3)))


def span(start: int, end: int, still: bool = False) -> str:
    ending = ", still so at the end" if still else ""
    return f"minutes {number(start)} to {number(end)}, {number(end - start)} min{ending}"


def told(b: Block, names: Names) -> str:
    """What a pointer held over a block shows."""
    how = {"off": "not open yet", "wanted": f"{WANTED}, for want of {names.all(b.lacks)}"}.get(
        b.state, f"{b.state}, for {b.who}" if b.who else b.state)
    return f"{escape(names.of(b.resource))}: {escape(how)}<br>{span(b.start, b.end)}"


def marked(b: Block, names: Names) -> str:
    """What is written in a block, where there is room: whom it is held for, or what it wants to be used."""
    text = {"off": "not open", "wanted": f"wants {names.all(b.lacks)}", "reserved": f"for {b.who}"}
    return escape(text.get(b.state, b.who))


def lanes(reading: Reading, names: Names, title: str, shown: Stretch | None = None) -> go.Figure:
    """The casualties who waited, most needed first, over a lane for each place or thing the facility has, on one time
    axis. The stretch shown below the chart is ringed."""
    who = sorted({w.who for w in reading.waits if w.end > w.start}, key=lambda w: (reading.priority[w], w))
    things = [r for r, n in reading.have.items() if n and not names.staff(r)]
    fig, places, at = go.Figure(), {}, 0.9
    spots = {w: at + k + 0.5 for k, w in enumerate(who)}
    heads = [(0.45, "Casualties waiting" if who else "Nobody waited")]
    places |= {spot: f"{w} · {reading.priority[w]}" for w, spot in spots.items()}
    at += len(who)
    heads.append((at + 0.45, "Places and things"))
    at += 0.9
    first = {}
    for r in things:
        first[r], places[at + reading.have[r] / 2] = at, lane(names.of(r), reading.have[r])
        at += reading.have[r] + 0.35
    drawn = defaultdict(list)
    for b in blocks(reading, things):
        drawn[b.state].append((first[b.resource] + b.row + 0.5, b.start, b.end,
                               [b.state, b.resource, b.who, b.start, b.end], told(b, names), marked(b, names)))
    for state in [s for s in LOOKS if drawn[s]]:
        fig.add_trace(bars(state, [r[:5] for r in drawn[state]], [r[5] for r in drawn[state]], 0.86))
    if who:
        fig.add_trace(waiting(reading, spots))
    for y, head in heads:
        fig.add_annotation(text=f"<b>{head}</b>", x=0, xref="paper", y=y, showarrow=False, xanchor="left",
                           font=dict(size=12, color="#006c67"))
    if shown and shown.end > shown.start:
        waited = shown.kind == "waiting"
        top, tall = (spots[shown.of] - 0.46, 0.92) if waited else (first[shown.of], reading.have[shown.of])
        fig.add_shape(type="rect", x0=shown.start, x1=shown.end, y0=top, y1=top + tall, line=dict(color=INK, width=3))
    return laid_out(fig, reading, names, at, places, title)


def staff(reading: Reading, names: Names, title: str) -> go.Figure:
    """The staff drawn, stepped, each kind on its own row up to a line for those present. Never lanes: their time is
    shared out in points, so no block of it is one person."""
    kinds = [r for r in reading.have if names.staff(r)]
    fig, places, drawn, present = go.Figure(), {}, [], []
    for k, r in enumerate(kinds):
        floor, tall = 1.5 * (k + 1), 1.1
        places[floor - tall / 2] = f"{lane(names.of(r))}<br>{names.amount(r, reading.have[r])} present"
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


def described(reading: Reading, names: Names) -> str:
    """The lanes in words, for a reader who cannot see them. The tables below the chart hold every figure it draws."""
    waited = {w.who for w in reading.waits if w.end > w.start}
    things = [r for r, n in reading.have.items() if n and not names.staff(r)]
    return (f"{LABEL}. {count(len(waited), 'casualty')} waiting, over one lane each for {names.all(things)}, "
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
