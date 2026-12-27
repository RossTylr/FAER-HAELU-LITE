"""One run drawn: the lanes of its places and things under the casualties who waited, and the staff drawn.

Pure: a reading in, Plotly figures out, no Streamlit. Each state is told by a fill and a pattern together, never by
colour alone, and is one trace however many blocks it has. A lane is a pool. Its rows keep two holders of one pool from
being drawn over each other, and which row a block sits on is a drawing convention: the record counts units held and
never says which one. Whatever comes from a case file is escaped before it goes into a figure, which reads it as HTML.
"""

from __future__ import annotations

from base64 import b64encode
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from html import escape
from itertools import count as counted, islice
from textwrap import wrap

import plotly.graph_objects as go

from planner.account import STATES, Reading, runs, shares
from planner.chain import Stretch, held_up, those
from planner.facts import growing, lined
from planner.stream import PRIORITIES
from planner.ui import tokens
from planner.words import SURGE, WANTED, Names, count, number, request, still

INK, MUTED, RULE, PAPER = tokens.INK, tokens.MUTED, tokens.RULE, tokens.PANEL
FONT = dict(family=tokens.SANS, size=tokens.CAPTION, color=INK)
LABEL = "Synthetic model output, not a forecast"
GIVEN = "Synthetic input to a model, not a forecast"  # for what the planner asks for, which no model has yet played
ROW = 29  # pixels to a row
WAITS, BLOCKS = 15, 60  # a run is drawn wait by wait and block by block up to so many waits, and blocks on one row
CUTS = 100  # and one with more, by its shares in this many intervals or fewer
HOURS, MARKS = (30, 60, 120, 180, 240, 360, 480, 720), 6  # between marks on the time axis; and how many after nought
FEW = 8  # a pool of this many units or fewer is drawn whole; of a larger one, the rows ever held or wanted and one more
# The letters of a label many times over in the colour of the paper, a little to each side, so that they stand on a
# plate that hides the pattern of the block behind them
PLATE = ", ".join(f"{x}px {y}px 0 {PAPER}" for x in (-4, -2, 0, 2, 4) for y in (-5, -2.5, 0, 2.5, 5))


@dataclass(frozen=True)
class Look:
    """How one state is drawn: the ground, the pattern on it (Plotly's name for the shape), and the ink of both."""

    fill: str
    ink: str
    shape: str
    size: int = 6  # pixels from one mark of the pattern to the next
    weight: float = 0.3  # how much of the ground the marks cover


PATTERNS = {"working": ("",), "blocked": ("/", 8, 0.45), "reserved": ("-", 8, 0.13), "turnaround": ("|", 6, 0.25),
            "off": ("x", 8, 0.2), "free": ("",), "wanted": (".", 6, 0.25),
            "surge": ("+", 8, 0.2)}  # each with its size and weight, if not the usual
LOOKS = {state: Look(*tokens.STATES[state], *how) for state, how in PATTERNS.items()}
# Who waits stands over the lanes, on the ground of free: a wait as an outline, and how many waited as a plain solid.
OVER = {"waiting": dict(line=dict(color=INK, width=1.3)), "queue": dict(color=tokens.QUEUE, pattern=dict(shape=""))}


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


def seated(reading: Reading, r: str) -> Iterator[dict[int, tuple[str, str, frozenset[str]]]]:
    """For each interval, which row of a resource's lane each unit held or wanted is on, with its state, its holder and
    what it lacks: a holder keeps its row while it holds, a new one takes the first row nobody has, and what is free but
    wanted goes on the first rows free, in the order the queue serves. What is not yet open is held by nobody."""
    rows = {}
    for i in reading.intervals:
        held = {who: v for who, v in i.held[r].items() if v[0] != "off"}
        rows = {who: rows.get(who, [])[:units] for who, (_, units) in held.items()}
        taken, now = {row for kept in rows.values() for row in kept}, {}
        spare = (row for row in counted() if row not in taken)
        for who, (state, units) in held.items():
            rows[who] += islice(spare, units - len(rows[who]))
            now |= dict.fromkeys(rows[who], (state, who, frozenset()))
        for lacks, units in i.wanted.get(r, {}).items():
            now |= dict.fromkeys(islice(spare, units), ("wanted", "", lacks))
        yield now


def blocks(reading: Reading, r: str) -> list[Block]:
    """Every unit of a resource over the whole run, on the rows of its lane. A pool of more than FEW units is drawn on
    the rows that are ever held or wanted, and one more row that stands for all the rest."""
    seats, steps, have = [*seated(reading, r)], [], reading.have[r]
    size = have if have <= FEW else min(have, max((row for now in seats for row in now), default=-1) + 2)
    for i, now in zip(reading.intervals, seats):
        rest = ("free" if i.free[r] else "off"), "", frozenset()  # a pool that is not open yet is off as a whole
        steps.append((i.start, i.end, now | {row: rest for row in range(size) if row not in now}))
    return [Block(r, row, *what, a, b, have - size + 1 if row == size - 1 else 1)
            for row, what, a, b, _ in runs(steps) if b > a]


@dataclass(frozen=True)
class View:
    """What of a run a figure draws: some minutes of it, block by block or, if step is a length, by the shares of its
    intervals; the casualties whose waits are drawn, or None for how many waited of each priority; if it is not the
    whole, what it is; and how many waiting the tallest bar of the figure stands for, if there are such bars."""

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
    rows = Counter((r, b.row) for r in things if r in reading.have
                   for b in blocks(reading, r) if b.start < end and b.end > start)
    return cut(end - start) if max(rows.values(), default=0) > BLOCKS else 0


def cut(minutes: int, into: int = CUTS, lengths: tuple[int, ...] = (15, 30, 60, 120, 240, 480, 720)) -> int:
    """The shortest round length, one of these or whole days, that covers these minutes in so many or fewer."""
    return next((n for n in lengths if minutes <= into * n), 1440 * -(-minutes // (into * 1440)))


def whole(reading: Reading, things: list[str]) -> View:
    """The whole of a run that is drawn by itself."""
    return together([reading], things)[0]


def together(readings: list[Reading], things: list[str]) -> list[View]:
    """The whole of each of several runs drawn on one time axis: as it is; or, if any has too many waits or blocks to be
    read so, all by priority and by shares, in intervals of one length and with how many waited on one scale."""
    if not any(len(waited(reading)) > WAITS or step(reading, things, 0, reading.end) for reading in readings):
        return [View(0, reading.end, waited(reading)) for reading in readings]
    long = cut(max(reading.end for reading in readings))
    top = max((n / (one.end - one.start) for reading in readings for one in shares(reading, long)
               for n in one.waited.values()), default=0)
    return [View(0, reading.end, None, long, top=top) for reading in readings]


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
    return 14 + 7 * max(len(row) for reading, names in of for r, n in reading.have.items()
                        for row in side(names, r, n, reading.surge_places.get(r, 0)))


def framed(fig: go.Figure, over: tuple[int, int], left: int, rows: float, places: dict[float, str], title: str,
           label: str = LABEL, note: str = "") -> go.Figure:
    """The frame every figure has: minutes along, a place to each row with room for the letters of its name, and at the
    head the label that every figure carries and what is to be known of this one, in a saved picture too."""
    # short lines, for a window as small as a phone's
    head = [label, *wrap(title, 58, max_lines=2, placeholder=" ..."), *wrap(note, 58)]
    top, long = 18 + 14 * len(head), over[1] - over[0]
    return fig.update_layout(
        barmode="overlay", bargap=0, height=int(ROW * rows) + top + 60,
        margin=dict(l=left, r=22, t=top, b=60),
        font=FONT, plot_bgcolor=PAPER, paper_bgcolor=PAPER, showlegend=False, hovermode="closest", dragmode=False,
        title=dict(text="<br>".join(map(escape, head)), font=dict(size=tokens.CAPTION, color=MUTED), x=0, xref="container",
                   y=1, yref="container", yanchor="top", pad=dict(t=18, l=8)),  # Plotly sets lines a line high
        uniformtext=dict(minsize=tokens.CAPTION, mode="hide"),  # one size for all: a label with no room for it is left to the hover
        hoverlabel=dict(bgcolor=PAPER, font=FONT, align="left"),
        xaxis=dict(title=dict(text="minutes from the start of the run", font=dict(size=tokens.CAPTION, color=MUTED)),
                   range=[over[0] - long / 250, over[1] + long / 250], tick0=0, dtick=cut(long, MARKS, HOURS),
                   tickformat=",d", gridcolor=RULE, zeroline=False),
        yaxis=dict(tickvals=list(places), ticktext=list(places.values()), range=[rows, 0], showgrid=False,
                   zeroline=False, fixedrange=True, ticks="outside", ticklen=5, tickcolor=PAPER))


def side(names: Names, r: str, have: int, spare: int = 0) -> list[str]:
    """What stands at the side of a lane, line by line: its name, in lines short enough for there and three at the most,
    and how many there are where that is not one; of a place with surge places, how many beds and how many of those."""
    *lines, last = wrap(names.of(r), 15, max_lines=3, placeholder=" ...") or [names.of(r)]
    if names.staff(r):
        return [*lines, last, f"{names.amount(r, have)} present"]
    if spare:
        return [*lines, last, f"{count(have - spare, 'bed')}, {number(spare)} {SURGE}"]
    return [*lines, f"{last} ({number(have)})" if have > 1 else last]


def lane(names: Names, r: str, have: int, spare: int = 0) -> str:
    return "<br>".join(escape(line) for line in side(names, r, have, spare))


def bars(state: str, rows: list[tuple], shared: bool = False) -> go.Bar:
    """One trace for all the blocks of one state, or for all that stands over the lanes in one look. A row is (place,
    start, end, mark, words, text, height): the mark is what a click gives back, the words are what a pointer held over
    the block shows, and the text is what is written in it. The shares of an interval have heights of their own, and no
    outline."""
    look, letters = LOOKS.get(state, LOOKS["free"]), dict(color=PAPER if state == "working" else INK)
    return go.Bar(
        orientation="h", name=state, y=[r[0] for r in rows], base=[r[1] for r in rows], x=[r[2] - r[1] for r in rows],
        customdata=[[*r[3], r[4]] for r in rows], width=[r[6] for r in rows] if shared else rows[0][6],
        text=[r[5] for r in rows], textposition="inside", textangle=0, insidetextanchor="middle",
        hovertemplate="%{customdata[5]}<extra></extra>", cliponaxis=True,
        textfont=letters | dict(size=tokens.CAPTION) | (dict(shadow=PLATE) if look.shape else {}),
        marker=dict(color=look.fill, line=dict(color=look.ink, width=0 if shared else 1), pattern=dict(
            shape=look.shape, bgcolor=look.fill, fgcolor=look.ink, size=look.size, solidity=look.weight)),
        # a click fades every block and label it is not on, unless each is told to stay as it is
        **{how: dict(marker=dict(opacity=1), textfont=letters) for how in ("selected", "unselected")}
    ).update(marker=OVER.get(state, {}))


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


class Rows:
    """The rows of one run, laid out in a figure from a height down on an axis to some minute: who waited, over a lane
    to each of these places and things."""

    def __init__(self, fig: go.Figure, reading: Reading, names: Names, things: list[str], view: View, axis: int,
                 at: float = 0.0) -> None:
        self.fig, self.reading, self.names, self.view, self.axis, self.end = fig, reading, names, view, axis, at
        self.places: dict[float, str] = {}  # what is written at the side, by height
        self.spots: dict[str, float] = {}  # the height of each casualty who waited, or of each priority
        self.lanes: dict[str, tuple[float, float]] = {}  # where the lane of each resource begins, and how high it is
        self.drawn = defaultdict(list)  # by state, or by what stands over the lanes: rows for bars()
        self.shares = shares(reading, view.step, view.start, view.end) if view.step else []
        headed(fig, at + 0.45, "The casualties it is about" if view.about else
               "Casualties waiting" if reading.waits else "Nobody waited")
        (self.queued if view.who is None else self.waiting)()
        if things:
            headed(fig, self.end - 0.45, "Places and things")
        for r in things:
            (self.divided if view.step else self.blocked)(r)
            self.surged(r)
        # beside a casualty whose wait has no length to draw stands since when it waits: on whichever side of the run's
        # last minute has more of the axis, in lines short enough for it on a phone's window
        for w in reading.waits:
            if w.end == w.start and w.who in self.spots:
                fig.add_annotation(text=f"still waiting,<br>from minute {number(w.start)}", x=reading.end,
                                   y=self.spots[w.who], xanchor="right" if 2 * reading.end > axis else "left",
                                   showarrow=False, font=dict(size=tokens.CAPTION), bgcolor=PAPER)

    def waiting(self) -> None:
        """A row to each casualty, with its waits in the minutes viewed."""
        who, view = self.view.who, self.view
        self.spots = {w: self.end + k + 1.4 for k, w in enumerate(who)}
        self.places = {spot: f"{w} · {self.reading.priority[w]}" for w, spot in self.spots.items()}
        self.end += len(who) + 1.8
        for w in self.reading.waits:
            if w.end > w.start and w.who in self.spots and w.start < view.end and w.end > view.start:
                start, stop, what = max(w.start, view.start), min(w.end, view.end), escape(request(w.line))
                self.drawn["waiting"].append((
                    self.spots[w.who], start, stop, ["waiting", w.who, "", w.start, w.end],
                    f"{w.who} ({self.reading.priority[w.who]}) waiting for {what}<br>"
                    f"{span(w.start, w.end, still(self.reading.cut) if w.open else '')}",
                    f"{what + ': ' if 4 * (stop - start) > self.axis - view.start else ''}{number(w.end - w.start)} min"
                    f"{' in all' if (start, stop) != (w.start, w.end) else ''}", 0.8))

    def queued(self) -> None:
        """How many casualties waited, a row to each priority, on one scale: the average in each interval. A click on
        one chooses the longest wait of its priority in it."""
        self.end += 1
        for p in sorted(set(self.reading.priority.values())):
            most, floor = max(one.most[p] for one in self.shares), self.end + 1.4
            self.spots[p], self.places[floor - 0.7] = floor - 0.7, f"{p}<br>{number(most)} at most"
            theirs = [w for w in self.reading.waits if self.reading.priority[w.who] == p]
            for one in self.shares:
                if n := one.waited[p] / (one.end - one.start):
                    w = max((w for w in theirs if w.start < one.end and w.end > one.start),
                            key=lambda w: w.end - w.start)
                    self.drawn["queue"].append((
                        floor - 0.7 * n / self.view.top, one.start, one.end, ["waiting", w.who, "", w.start, w.end],
                        f"{p}: {f'{n:.1f}' if n >= 0.05 else 'under 0.1'} waiting on average, "
                        f"{number(one.most[p])} at most<br>{span(one.start, one.end)}", "", 1.4 * n / self.view.top))
            self.end = floor + 0.2
        self.end += 1

    def lane(self, r: str, high: float) -> None:
        """A lane so high goes to a resource, from the next row down, with its name at the side."""
        self.lanes[r] = self.end, high
        self.places[self.end + high / 2] = lane(self.names, r, self.reading.have[r],
                                                self.reading.surge_places.get(r, 0))

    def blocked(self, r: str) -> None:
        """A lane to a place or thing, a row to each unit, a block to each stretch in one state. One that goes on past
        the minutes viewed is drawn as far as they go, and says its own when a pointer is held over it."""
        view, names = self.view, self.names
        found = [b for b in blocks(self.reading, r) if b.start < view.end and b.end > view.start]
        top, high = self.end, max((b.row + 1 for b in found), default=0)
        self.lane(r, high)
        self.end += high + 0.35
        for b in found:
            self.drawn[b.state].append((
                top + b.row + 0.5, max(b.start, view.start), min(b.end, view.end),
                [b.state, r, b.who, b.start, b.end], told(b, names), marked(b, names, self.reading.end), 0.86))

    def divided(self, r: str) -> None:
        """A lane of one height to a place or thing, filled in each interval with the shares of its unit-minutes in each
        state: working at the foot, and free at the top; and a frame round it, for what is free is white."""
        top, floor = self.end, self.end + 1.5
        self.lane(r, 1.5)
        self.end = floor + 0.35
        self.fig.add_shape(type="rect", x0=self.view.start, x1=self.view.end, y0=top, y1=floor, name="lane",
                           line=dict(color=MUTED, width=1))
        for one in self.shares:
            row, have, foot = one.rows[r], self.reading.have[r] * (one.end - one.start), floor
            stood = row.states | {"wanted": row.wanted, "free": row.states["free"] - row.wanted}
            for state in (*STATES[:-1], "wanted", "free"):
                if units := stood[state]:
                    high = 1.5 * units / have
                    how = {"wanted": WANTED, "free": "free and not wanted"}.get(state, state)
                    self.drawn[state].append((
                        foot - high / 2, one.start, one.end, [state, r, "", one.start, one.end],
                        f"{escape(self.names.of(r))}, {how}: {number(units)} of {number(have)} unit-minutes<br>"
                        f"{span(one.start, one.end)}", "", high))
                    foot -= high

    def surged(self, r: str) -> None:
        """Under the lane of a place that has surge places, when it had more casualties in it than beds (ruling R25):
        each stretch of that or, of a run drawn by shares, how much of its surge places' unit-minutes it took up in each
        interval. The record says how many are held and never which, so no row of the lane itself is called surge."""
        reading, view, name, high = self.reading, self.view, escape(self.names.of(r)), 0.8
        if r not in reading.surge_places:
            return
        beds, spare = reading.beds[r], reading.surge_places[r]
        floor = self.end + high - 0.25
        self.places[floor - high / 2] = SURGE
        self.end = floor + 0.35
        for one in self.shares:
            if n := one.rows[r].surge:
                whole = spare * (one.end - one.start)
                self.drawn["surge"].append((
                    floor - high * n / whole / 2, one.start, one.end, ["surge", r, "", one.start, one.end],
                    f"{name}, {SURGE}: {number(n)} of the {number(whole)} unit-minutes of its surge places<br>"
                    f"{span(one.start, one.end)}", "", high * n / whole))
        found = runs((i.start, i.end, {r: i.surge(r, beds)}) for i in reading.intervals if not view.step)
        for _, n, start, end, _ in found:
            if n and start < view.end and end > view.start:
                self.drawn["surge"].append((
                    floor - high / 2, max(start, view.start), min(end, view.end), ["surge", r, "", start, end],
                    f"{name}, {SURGE}: {count(n, 'casualty')} more in it than its {count(beds, 'bed')}<br>"
                    f"{span(start, end)}", f"{number(n)} over", high))


def filled(fig: go.Figure, laid: list[Rows]) -> None:
    """One trace to a state for all these rows, whatever run they are of; and one to the waits, so that they are read
    beside the states and not as one."""
    for state in (*LOOKS, *OVER):
        if rows := [row for one in laid for row in one.drawn.get(state, ())]:
            fig.add_trace(bars(state, rows, bool(laid[0].view.step)))


def headed(fig: go.Figure, y: float, head: str, size: int = tokens.CAPTION, back: int = 0) -> None:
    """A heading over some rows, begun a number of pixels back from where minute 0 is. No line shows through it."""
    fig.add_annotation(text=f"<b>{head}</b>", x=0, xref="paper", xshift=-back, y=y, showarrow=False, xanchor="left",
                       bgcolor=PAPER, font=dict(size=size, color=tokens.SEA))


def lanes(reading: Reading, names: Names, title: str, shown: Stretch | None = None,
          view: View | None = None) -> go.Figure:
    """The casualties who waited, most needed first, over a lane for each place or thing the facility has, on one time
    axis. The stretch shown below the chart is ringed."""
    things = lanes_of(reading, names)
    fig, view = go.Figure(), view or whole(reading, things)
    laid = Rows(fig, reading, names, things, view, view.end)
    filled(fig, [laid])
    if shown and shown.end > shown.start:
        spot = laid.spots.get(shown.of if view.who is not None else reading.priority.get(shown.of), 0)
        half = 0.46 if view.who is not None else 0.7
        top, high = (spot - half, 2 * half) if shown.kind == "waiting" else laid.lanes[shown.of]
        fig.add_shape(type="rect", x0=shown.start, x1=shown.end, y0=top, y1=top + high, line=dict(color=INK, width=3))
    return laid_out(fig, reading, names, laid.end, laid.places, title, view)


def beside(sides: list[tuple[str, str, Reading, Names]], things: list[str], title: str) -> go.Figure:
    """Several runs on one time axis, one under another, in the looks and the rows of lanes(): each under what it goes
    by, to its own last minute, with a line there and nothing after it, and the words for its lines at its head."""
    left, end = margin([side[2:] for side in sides]), max(reading.end for _, _, reading, _ in sides)
    views = together([reading for _, _, reading, _ in sides], things)
    fig, laid, at = go.Figure(), [], 0.0
    for (name, stop, reading, names), view in zip(sides, views):
        head = wrap(". ".join(filter(None, [f"{name}: {stop}", lined(reading)])), 40)  # as short as in framed()
        for n, line in enumerate(head):
            headed(fig, at + 0.5 + 0.7 * n, escape(line), tokens.BODY, left - 8)
        top = at + 0.2 + 0.7 * len(head)
        one = Rows(fig, reading, names, [r for r in things if reading.have.get(r)], view, end, top)
        upright(fig, reading.exceeded, top + 0.1, one.end - 0.2, "exceeded", "dash")
        upright(fig, reading.end, top + 0.1, one.end - 0.2, name, "dot")
        laid.append(one)
        at = one.end + 0.7
    filled(fig, laid)
    places = {y: words for one in laid for y, words in one.places.items()}
    return framed(fig, (0, end), left, at, places, title)


def staff(reading: Reading, names: Names, title: str) -> go.Figure:
    """The staff drawn, stepped, each kind on its own row against a line for those present, and above it where more were
    drawn. Never lanes: their time is shared out in points, so no block of it is one person."""
    kinds = [r for r in reading.have if names.staff(r)]
    fig, places, drawn, present = go.Figure(), {}, [], []
    for k, r in enumerate(kinds):
        have, floor, tall = reading.have[r], 1.5 * (k + 1), 1.1
        places[floor - tall / 2] = lane(names, r, have)
        most = max(have, reading.rows[r].peak, 1)
        for _, units, a, b, _ in runs((i.start, i.end, {r: have - i.free[r] + i.short[r]}) for i in reading.intervals):
            if units and b > a:
                share = f"{names.amount(r, units)} of {names.amount(r, have)}"
                drawn.append(((a + b) / 2, b - a, floor, tall * units / most,
                              f"{escape(names.of(r))}: {share} drawn<br>{span(a, b)}"))
        present += [(0, floor - tall * have / most), (reading.end, floor - tall * have / most), (None, None)]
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
            symbol=shapes[name], size=11, color=tokens.ARRIVAL, line=dict(color=INK, width=1.2)))
        for name, marks in found.items()])
    return framed(fig, (0, max(end, 60)), 28, 1.4 * len(place), {y: p for p, y in place.items()}, title, GIVEN)


def described(reading: Reading, names: Names) -> str:
    """The lanes in words, for a reader who cannot see them. The tables below the chart hold every figure it draws."""
    return (f"{LABEL}. {count(len(waited(reading)), 'casualty')} waiting, over one lane each for "
            f"{names.all(lanes_of(reading, names))}, from minute 0 to {number(reading.end)}.")


def called(state: str) -> str:
    """What a state is called on a page."""
    return WANTED if state == "wanted" else state


def marks(state: str) -> str:
    """One tile of a state's ground and pattern, in SVG."""
    look, half, full = LOOKS[state], LOOKS[state].size / 2, LOOKS[state].size
    lines = {"/": f"M-{half} {half}L{half} -{half}M0 {full}L{full} 0M{half} {full + half}L{full + half} {half}",
             "|": f"M{half} 0V{full}", "-": f"M0 {half}H{full}", "x": f"M0 0L{full} {full}M{full} 0L0 {full}",
             ".": f"M{half} {half}h.01", "+": f"M{half} 0V{full}M0 {half}H{full}"}
    return f'<rect width="{full}" height="{full}" fill="{look.fill}"/>' + (
        f'<path d="{lines[look.shape]}" stroke="{look.ink}" stroke-width="{2 if look.shape in "/." else 1.2}" '
        'stroke-linecap="round"/>' if look.shape else "")


def drawn(width: int, height: int, inside: str) -> str:
    """A small picture as the address of an image."""
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">{inside}</svg>'
    return f"data:image/svg+xml;base64,{b64encode(svg.encode()).decode()}"


def tile(state: str) -> str:
    """The address of one tile of a state, which laid over and over fills a bar as the state fills its trace."""
    return drawn(LOOKS[state].size, LOOKS[state].size, marks(state))


def swatch(state: str) -> str:
    """One state of the key as an image tag, drawn from the same look as its trace."""
    size = LOOKS[state].size
    return '<img alt="" width="30" height="16" src="' + drawn(30, 16, (
        f'<defs><pattern id="p" width="{size}" height="{size}" patternUnits="userSpaceOnUse">{marks(state)}</pattern>'
        f'</defs><rect x=".5" y=".5" width="29" height="15" fill="url(#p)" stroke="{LOOKS[state].ink}"/>')) + '">'
