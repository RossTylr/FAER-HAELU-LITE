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

from planner.account import STATES, Reading, Share, runs, shares
from planner.chain import Stretch, held_up, those
from planner.facts import growing, lined
from planner.stream import PRIORITIES
from planner.words import WANTED, Names, count, number, request, still

INK, MUTED, RULE, PAPER = "#153438", "#476266", "#d4dedb", "#ffffff"
FONT = dict(family="system-ui, -apple-system, 'Segoe UI', sans-serif", size=12, color=INK)
LABEL = "Synthetic model output, not a forecast"
GIVEN = "Synthetic input to a model, not a forecast"  # for what the planner asks for, which no model has yet played
ROW = 29  # pixels to a row
WAITS, BLOCKS = 15, 60  # a run is drawn wait by wait and block by block up to so many waits, and blocks on one row
CUTS = 100  # and one with more, by its shares in this many intervals or fewer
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
# Who waits stands over the lanes, on the ground of free: a wait as an outline, and how many waited as a plain solid.
OVER = {"waiting": dict(line=dict(color=INK, width=1.3)), "queue": dict(color="#7d8f92", pattern=dict(shape=""))}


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


@dataclass(frozen=True)
class View:
    """What of a run a figure draws: some minutes of it, block by block or, if step is a length, by the shares of its
    intervals; the casualties whose waits are drawn, or None for how many waited of each priority; if it is not the
    whole, what it is; and how many waiting the tallest bar of the figure stands for, if other runs are in it too."""

    start: int
    end: int
    who: list[str] | None
    step: int = 0
    about: str = ""
    top: float = 0


def lanes_of(reading: Reading, names: Names) -> list[str]:
    """The places and things a facility has: each has a lane, and staff have none."""
    return [r for r, n in reading.have.items() if n and not names.staff(r)]


def step(reading: Reading, things: list[str], start: int, end: int) -> int:
    """How long the intervals are that these minutes are cut into, a round length: 0 if no row of the lanes has too many
    blocks in them to be drawn one by one."""
    rows = Counter((b.resource, b.row) for b in blocks(reading, things) if b.start < end and b.end > start)
    if max(rows.values(), default=0) <= BLOCKS:
        return 0
    return cut(end - start)


def cut(minutes: int) -> int:
    return next((n for n in (15, 30, 60, 120, 240, 480, 720) if minutes <= CUTS * n),
                1440 * -(-minutes // (CUTS * 1440)))


def whole(reading: Reading, things: list[str]) -> View:
    """The whole of a run: as it is, or by priority and by shares if it has too many waits or blocks to be read so."""
    who, by = waited(reading), step(reading, things, 0, reading.end)
    return View(0, reading.end, who) if len(who) <= WAITS and not by else View(0, reading.end, None, cut(reading.end))


def near(reading: Reading, things: list[str], s: Stretch) -> View:
    """The minutes of one stretch and some on either side of it, with the waits of those it is about."""
    room = max(60, (s.end - s.start) // 4)
    start, end = max(0, s.start - room), min(reading.end, s.end + room)
    who = sorted(those(held_up(reading, s)), key=lambda w: (reading.priority[w], w))
    whose = f"{WAITS} of the {number(len(who))}" if len(who) > WAITS else "the"
    first = ", those most needed first" if len(who) > WAITS else ""
    return View(start, end, who[:WAITS], step(reading, things, start, end),
                f"Minutes {number(start)} to {number(end)}, for one stretch of the run, with the waits of {whose} casualties "
                f"it is about{first}. No other wait is drawn.")


def ticks(until: int) -> int:
    """The minutes between marks on the time axis: a round number of hours, for six marks or fewer after nought."""
    return next((step for step in (30, 60, 120, 180, 240, 360, 480, 720) if until <= 6 * step),
                1440 * -(-until // (6 * 1440)))


def laid_out(fig: go.Figure, reading: Reading, names: Names, rows: float, places: dict[float, str],
             title: str, view: View) -> go.Figure:
    """A figure of one run, with the same width kept for the names at its side whatever it draws, so that one minute
    falls at one place in every figure of the run; and the line for capacity exceeded, if it was."""
    there = reading.exceeded is not None and view.start <= reading.exceeded <= view.end
    upright(fig, reading.exceeded if there else None, 0, rows, "exceeded", "dash")
    return framed(fig, (view.start, view.end), margin([(reading, names)]), rows, places, title,
                  note=" ".join(filter(None, [view.about, lined(reading) if there else growing(reading)])))


def upright(fig: go.Figure, minute: int | None, top: float, foot: float, name: str, dash: str) -> None:
    """A line down some rows at one minute, if there is one. What it is stands at the head, for a word beside it would
    lie over what is drawn."""
    if minute is not None:
        fig.add_shape(type="line", x0=minute, x1=minute, y0=top, y1=foot, name=name,
                      line=dict(color=INK, width=2, dash=dash))


def margin(of: list[tuple[Reading, Names]]) -> int:
    """The pixels kept at the side of a figure for the names of all that these runs' facilities have."""
    return 14 + 7 * max(len(row) for reading, names in of for r, n in reading.have.items() for row in side(names, r, n))


def framed(fig: go.Figure, over: tuple[int, int], left: int, rows: float, places: dict[float, str], title: str,
           label: str = LABEL, note: str = "") -> go.Figure:
    """The frame every figure has: minutes along, a place to each row with room for the letters of its name, and at the
    head the label that every figure carries and what is to be known of this one, in a saved picture too."""
    # short lines, for a window as small as a phone's
    head = [label, *wrap(title, 58, max_lines=2, placeholder=" ..."), *wrap(note, 58)]
    top, room = 18 + 14 * len(head), (over[1] - over[0]) / 250
    fig.update_layout(
        barmode="overlay", bargap=0, height=int(ROW * rows) + top + 60,
        margin=dict(l=left, r=22, t=top, b=60),
        font=FONT, plot_bgcolor=PAPER, paper_bgcolor=PAPER, showlegend=False, hovermode="closest", dragmode=False,
        title=dict(text="<br>".join(map(escape, head)), font=dict(size=11, color=MUTED), x=0, xref="container",
                   y=1, yref="container", yanchor="top", pad=dict(t=18, l=8)),  # Plotly sets lines a line high
        uniformtext=dict(minsize=11, mode="hide"),  # one size for all: a label with no room for it is left to the hover
        hoverlabel=dict(bgcolor=PAPER, font=FONT, align="left"),
        xaxis=dict(title=dict(text="minutes from the start of the run", font=dict(size=11, color=MUTED)),
                   range=[over[0] - room, over[1] + room], tick0=0, dtick=ticks(over[1] - over[0]),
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


def bars(state: str, rows: list[tuple], text: list[str], width: float | list[float], edge: float = 1) -> go.Bar:
    """One trace for all the blocks of one state. A row is (place, start, end, mark, words): the mark is what a click
    gives back, and the words are what a pointer held over the block shows."""
    look, letters = LOOKS[state], dict(color=PAPER if state == "working" else INK)
    return go.Bar(
        orientation="h", name=state, y=[r[0] for r in rows], base=[r[1] for r in rows], x=[r[2] - r[1] for r in rows],
        customdata=[[*r[3], r[4]] for r in rows], width=width, text=text, textposition="inside", textangle=0,
        insidetextanchor="middle", hovertemplate="%{customdata[5]}<extra></extra>", cliponaxis=True,
        textfont=letters | dict(size=12) | (dict(shadow=PLATE) if look.shape else {}),
        marker=dict(color=look.fill, line=dict(color=look.ink, width=edge), pattern=dict(
            shape=look.shape, bgcolor=look.fill, fgcolor=look.ink, size=look.size, solidity=look.weight)),
        # a click fades every block and label it is not on, unless each is told to stay as it is
        **{how: dict(marker=dict(opacity=1), textfont=letters) for how in ("selected", "unselected")})


def waiting(reading: Reading, places: dict[str, float], view: View, end: int) -> list[tuple]:
    """The waits as rows for bars() on an axis to this end, each with the words written in it last."""
    rows = []
    for w in reading.waits:
        if w.end > w.start and w.who in places and w.start < view.end and w.end > view.start:
            what = f"{w.who} ({reading.priority[w.who]}) waiting for {escape(request(w.line))}"
            start, stop = max(w.start, view.start), min(w.end, view.end)
            rows.append((places[w.who], start, stop, ["waiting", w.who, "", w.start, w.end],
                         f"{what}<br>{span(w.start, w.end, still(reading.cut) if w.open else '')}",
                         f"{escape(request(w.line)) + ': ' if 4 * (stop - start) > end - view.start else ''}"
                         f"{number(w.end - w.start)} min{' in all' if (start, stop) != (w.start, w.end) else ''}", 0.8))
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
    spots: dict[str, float]  # the height of each casualty who waited, or of each priority
    first: dict[str, float]  # where the lane of each resource begins, and how many rows it has
    tall: dict[str, float]
    drawn: dict[str, list[tuple]]  # by state or place over the lanes: rows for bars(), each with its letters and height
    end: float


def stacked(reading: Reading, names: Names, things: list[str], view: View, end: int, at: float = 0.0) -> Rows:
    """The rows of one run from a height down, for these of its places and things, on an axis to this end."""
    laid = Rows({}, [], {}, {}, {}, defaultdict(list), at)
    if view.who is None:
        queued(laid, reading, view)
    else:
        laid.spots = {w: at + k + 1.4 for k, w in enumerate(view.who)}
        laid.places = {spot: f"{w} · {reading.priority[w]}" for w, spot in laid.spots.items()}
        laid.heads = [(at + 0.45, "The casualties it is about" if view.about else
                       "Casualties waiting" if view.who else "Nobody waited")]
        laid.drawn["waiting"] = waiting(reading, laid.spots, view, end)
        laid.end += len(view.who) + 1.8
    laid.heads += [(laid.end - 0.45, "Places and things")] if things else []
    (divided if view.step else blocked)(laid, reading, names, things, view)
    return laid


def blocked(laid: Rows, reading: Reading, names: Names, things: list[str], view: View) -> None:
    """A lane to each place or thing, a row to each unit, a block to each stretch in one state. One that goes on past
    the minutes viewed is drawn as far as they go, and says its own when a pointer is held over it."""
    found = [b for b in blocks(reading, things) if b.start < view.end and b.end > view.start]
    for r in things:
        tall = laid.tall[r] = max((b.row + 1 for b in found if b.resource == r), default=0)
        laid.first[r], laid.places[laid.end + tall / 2] = laid.end, lane(names, r, reading.have[r])
        laid.end += tall + 0.35
    for b in found:
        laid.drawn[b.state].append((
            laid.first[b.resource] + b.row + 0.5, max(b.start, view.start), min(b.end, view.end),
            [b.state, b.resource, b.who, b.start, b.end], told(b, names), marked(b, names, reading.end), 0.86))


def tallest(found: list[Share]) -> float:
    """The most casualties of one priority that waited in any of these intervals, on average over it."""
    return max((n / (one.end - one.start) for one in found for n in one.waited.values()), default=0)


def queued(laid: Rows, reading: Reading, view: View) -> None:
    """How many casualties waited, a row to each priority, on one scale: the average in each interval. A click on one
    chooses the longest wait of its priority in it."""
    found = shares(reading, view.step, view.start, view.end)
    top = view.top or tallest(found)
    laid.heads = [(laid.end + 0.45, "Casualties waiting" if reading.waits else "Nobody waited")]
    laid.end += 1
    for p in sorted(set(reading.priority.values())):
        most, floor = max(one.most[p] for one in found), laid.end + 1.4
        laid.spots[p], laid.places[floor - 0.7] = floor - 0.7, f"{p}<br>{number(most)} at most"
        theirs = [w for w in reading.waits if reading.priority[w.who] == p]
        for one in found:
            if n := one.waited[p] / (one.end - one.start):
                w = max((w for w in theirs if w.start < one.end and w.end > one.start), key=lambda w: w.end - w.start)
                laid.drawn["queue"].append((
                    floor - 0.7 * n / top, one.start, one.end, ["waiting", w.who, "", w.start, w.end],
                    f"{p}: {f'{n:.1f}' if n >= 0.05 else 'under 0.1'} waiting on average, {number(one.most[p])} at most"
                    f"<br>{span(one.start, one.end)}",
                    "", 1.4 * n / top))
        laid.end = floor + 0.2
    laid.end += 1


def divided(laid: Rows, reading: Reading, names: Names, things: list[str], view: View) -> None:
    """A lane of one height to each place or thing, filled in each interval with the shares of its unit-minutes in each
    state: working at the foot, and free at the top."""
    found = shares(reading, view.step, view.start, view.end)
    for r in things:
        laid.first[r], laid.tall[r], floor = laid.end, 1.5, laid.end + 1.5
        laid.places[laid.end + 0.75] = lane(names, r, reading.have[r])
        for one in found:
            have, foot = reading.have[r] * (one.end - one.start), floor
            for state in (*STATES[:-1], "wanted", "free"):
                units = one.minutes[r][state] - (one.minutes[r]["wanted"] if state == "free" else 0)
                if units:
                    high = 1.5 * units / have
                    how = {"wanted": WANTED, "free": "free and not wanted"}.get(state, state)
                    laid.drawn[state].append((
                        foot - high / 2, one.start, one.end, [state, r, "", one.start, one.end],
                        f"{escape(names.of(r))}, {how}: {number(units)} of {number(have)} unit-minutes<br>"
                        f"{span(one.start, one.end)}", "", high))
                    foot -= high
        laid.end = floor + 0.35


def filled(fig: go.Figure, laid: list[Rows], shared: bool) -> None:
    """One trace to a state for all these rows, whatever run they are of; and one to the waits, so that they are read
    beside the states and not as one. The shares of an interval have heights of their own, and no outline."""
    for state in (*LOOKS, *OVER):
        if rows := [row for one in laid for row in one.drawn.get(state, ())]:
            high = [row[6] for row in rows]
            trace = bars(state if state in LOOKS else "free", [row[:5] for row in rows], [row[5] for row in rows],
                         high if shared else high[0], 0 if shared else 1)
            fig.add_trace(trace.update(name=state, marker=OVER[state]) if state in OVER else trace)


def headed(fig: go.Figure, heads: list[tuple[float, str]], size: int = 12, back: int = 0) -> None:
    """Headings over the rows, begun a number of pixels back from where minute 0 is. No line shows through them."""
    for y, head in heads:
        fig.add_annotation(text=f"<b>{head}</b>", x=0, xref="paper", xshift=-back, y=y, showarrow=False,
                           xanchor="left", bgcolor=PAPER, font=dict(size=size, color="#006c67"))


def noted(fig: go.Figure, reading: Reading, laid: Rows, end: int, view: View) -> None:
    """The headings of one run's rows; a frame round each lane drawn by shares, for what is free at its top is white; and
    beside a casualty whose wait has no length to draw, since when it waits: on whichever side of the run's last minute
    has more of the axis, in lines short enough for it on a phone's window."""
    headed(fig, laid.heads)
    for r, top in laid.first.items() if view.step else ():
        fig.add_shape(type="rect", x0=view.start, x1=view.end, y0=top, y1=top + laid.tall[r], name="lane",
                      line=dict(color=MUTED, width=1))
    for w in reading.waits:
        if w.end == w.start and w.who in laid.spots:
            fig.add_annotation(text=f"still waiting,<br>from minute {number(w.start)}", x=reading.end, showarrow=False,
                               y=laid.spots[w.who], xanchor="right" if 2 * reading.end > end else "left",
                               font=dict(size=10), bgcolor=PAPER)


def lanes(reading: Reading, names: Names, title: str, shown: Stretch | None = None,
          view: View | None = None) -> go.Figure:
    """The casualties who waited, most needed first, over a lane for each place or thing the facility has, on one time
    axis. The stretch shown below the chart is ringed."""
    things = lanes_of(reading, names)
    view = view or whole(reading, things)
    laid = stacked(reading, names, things, view, view.end)
    fig = go.Figure()
    filled(fig, [laid], bool(view.step))
    noted(fig, reading, laid, reading.end, view)
    if shown and shown.end > shown.start:
        spot = laid.spots.get(shown.of if view.who is not None else reading.priority.get(shown.of), 0)
        half = 0.46 if view.who is not None else 0.7
        top, high = (spot - half, 2 * half) if shown.kind == "waiting" else (laid.first[shown.of], laid.tall[shown.of])
        fig.add_shape(type="rect", x0=shown.start, x1=shown.end, y0=top, y1=top + high, line=dict(color=INK, width=3))
    return laid_out(fig, reading, names, laid.end, laid.places, title, view)


def together(readings: list[Reading], things: list[str]) -> list[View]:
    """What several runs are drawn by on one time axis: if any has too much in it to be drawn as it is, all of them by
    their shares, in intervals of one length, and with how many waited on one scale."""
    views = [whole(reading, [r for r in things if reading.have[r]]) for reading in readings]
    if not any(view.step for view in views):
        return views
    long = cut(max(view.end for view in views))
    top = max(tallest(shares(reading, long)) for reading in readings)
    return [View(0, view.end, None, long, top=top) for view in views]


def beside(sides: list[tuple[str, str, Reading, Names]], things: list[str], title: str) -> go.Figure:
    """Several runs on one time axis, one under another, in the looks and the rows of lanes(): each under what it goes
    by, to its own last minute, with a line there and nothing after it, and the words for its lines at its head."""
    left, end = margin([side[2:] for side in sides]), max(reading.end for _, _, reading, _ in sides)
    views = together([reading for _, _, reading, _ in sides], things)
    fig, laid, at = go.Figure(), [], 0.0
    for (name, stop, reading, names), view in zip(sides, views):
        head = wrap(". ".join(filter(None, [f"{name}: {stop}", lined(reading)])), 40)  # as short as in framed()
        headed(fig, [(at + 0.5 + 0.7 * n, escape(line)) for n, line in enumerate(head)], 14, left - 8)
        top = at + 0.2 + 0.7 * len(head)
        one = stacked(reading, names, [r for r in things if reading.have[r]], view, end, top)
        noted(fig, reading, one, end, view)
        upright(fig, reading.exceeded, top + 0.1, one.end - 0.2, "exceeded", "dash")
        upright(fig, reading.end, top + 0.1, one.end - 0.2, name, "dot")
        laid.append(one)
        at = one.end + 0.7
    filled(fig, laid, bool(views[0].step))
    places = {y: words for one in laid for y, words in one.places.items()}
    return framed(fig, (0, end), left, at, places, title)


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
    return laid_out(fig, reading, names, 1.5 * len(kinds) + 0.2, places, title, View(0, reading.end, None))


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
    return framed(fig, (0, max(end, 60)), 28, 1.4 * len(place), {y: p for p, y in place.items()}, title, GIVEN)


def described(reading: Reading, names: Names) -> str:
    """The lanes in words, for a reader who cannot see them. The tables below the chart hold every figure it draws."""
    return (f"{LABEL}. {count(len(waited(reading)), 'casualty')} waiting, over one lane each for "
            f"{names.all(lanes_of(reading, names))}, from minute 0 to {number(reading.end)}.")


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
