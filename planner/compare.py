"""Two or three designs, each played against the one list of casualties: what differs between their runs, in minutes.

Pure: readings in, figures and sentences out. Every run is read to the latest end among them, so that each account sums
to what its facility has times one length. A run that drained stands free from its end; one that locked has nothing
further due, so whatever was held stays held and whoever waited waits on. A difference is the later design's figure less
the first's. No sentence here prefers a design, and none says what a difference is worth.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass

from planner import account, charts
from planner.account import STATES, Reading, Row
from planner.design import digest
from planner.words import RESOURCES, WANTED, Names, capital, count, listed, number, told_apart


class Unlike(ValueError):
    """These runs cannot be put side by side. str() is a sentence that says why."""


@dataclass(frozen=True)
class Side:
    """One design as it was played: what it goes by, and its run read to the window the designs share."""

    name: str
    reading: Reading
    names: Names

    @property
    def stop(self) -> str:
        """How and when its own run stopped, whatever the window."""
        at = number(self.reading.record["until"])
        return f"locked at minute {at}" if self.reading.status == "locked" else f"ended at minute {at}"


@dataclass(frozen=True)
class Line:
    """One figure, as each design has it."""

    of: str  # the resource it is of, or "" for one that is of the whole run
    what: str
    figures: tuple[int | float, ...]  # in the order of the designs

    @property
    def differences(self) -> list[int | float]:
        """Each later design's figure less the first's."""
        return [n - self.figures[0] for n in self.figures[1:]]

    @property
    def spread(self) -> int | float:
        return max(self.figures) - min(self.figures)


def beside(played: list[tuple[str, dict, dict[str, int], Names]]) -> list[Side]:
    """The designs side by side: each given by its name, the record of its run, what it has, and what its resources are
    called. Refused if their casualties are not the same, for no difference would then be the design's."""
    lists = {digest(record["input"]["casualty"]): name for name, record, _, _ in played}
    if len(lists) > 1:
        raise Unlike(f"{listed(lists.values())} were not played against the same casualties, so a difference between "
                     "them could be the casualties' and not the design's. They are not compared.")
    window = max(record["until"] for _, record, _, _ in played)
    return [Side(name, account.read(record, have, window), names) for name, record, have, names in played]


def called(sides: list[Side], r: str) -> str:
    """What a resource is called in these designs: by each name it has, if they do not agree. No two are called alike."""
    return told_apart({q: " or ".join(dict.fromkeys(side.names.of(q) for side in sides))
                       for q in sides[0].reading.rows}, RESOURCES)[r]


def resources(sides: list[Side], staff: bool) -> list[str]:
    """The staff, or the places and things, in the order the first design lists them."""
    return [r for r in sides[0].reading.rows if sides[0].names.staff(r) is staff]


def line(sides: list[Side], r: str, what: str, figure: Callable[[Row], int | float]) -> Line:
    return Line(r, what, tuple(figure(side.reading.rows[r]) for side in sides))


def things(sides: list[Side]) -> list[Line]:
    """Each place and thing: how many there are, and its unit-minutes in each state, free but wanted beside free."""
    out = []
    for r in resources(sides, staff=False):
        out.append(line(sides, r, "how many", lambda row: row.have))
        out += [line(sides, r, state, lambda row, state=state: row.states[state]) for state in STATES]
        out.append(line(sides, r, WANTED, lambda row: row.wanted))
    return out


def waited(sides: list[Side]) -> list[Line]:
    """The casualty-minutes waited in all, and short of each resource."""
    whole = Line("", "waited in all", tuple(sum(w.end - w.start for w in side.reading.waits) for side in sides))
    return [whole, *(line(sides, r, "short of it", lambda row: row.waited) for r in sides[0].reading.rows)]


def staffed(sides: list[Side]) -> list[Line]:
    """The staff: those present, the person-minutes drawn, and the most drawn at once."""
    out = []
    for r in resources(sides, staff=True):
        scale = sides[0].names.scale[r]
        out += [line(sides, r, "present", lambda row: row.have / scale),
                line(sides, r, "person-minutes drawn", lambda row: row.held / scale),
                line(sides, r, "most drawn at once", lambda row: row.peak / scale)]
    return out


def less(names: list[str]) -> list[str]:
    """What each later design's difference from the first is called. None goes by the name of a design: a planner may
    have called one just that."""
    out = []
    for name in names[1:]:
        head = f"{name} less {names[0]}"
        while head in (*names, *out):
            head = f"difference: {head}"
        out.append(head)
    return out


def split(lines: list[Line]) -> tuple[list[Line], list[Line]]:
    """The lines that differ between the designs, and those that do not."""
    return [x for x in lines if x.spread], [x for x in lines if not x.spread]


def alike(sides: list[Side]) -> list[str]:
    """The places and things that did the same in every design, minute by minute, and so have no lane to compare. One
    that no design has is none of them."""
    def did(side: Side, r: str) -> list[tuple]:
        return [(b.row, b.state, b.who, b.lacks, b.start, b.end, b.units) for b in charts.blocks(side.reading, [r])]

    return [r for r in resources(sides, staff=False)
            if sides[0].reading.have[r] and all(did(side, r) == did(sides[0], r) for side in sides[1:])]


# ---- what is said


def apart(names: list[str], found: list[tuple[str, list[str]]], same: int) -> str:
    """How many figures differ between the laydowns, each given with what it is in every one; and, of three, in how many
    each later one differs from the first. Where that is more than one, no difference between the two runs can be put
    down to one figure alone; where it is one, it can."""
    head = f"{count(len(found), 'figure')} differ{'s' if len(found) == 1 else ''}, and {number(same)} are the same."
    if len(found) == 1:
        return head
    if len(names) == 2:
        return f"{head} A difference below cannot be put down to one of them alone."
    told = []
    for n, name in enumerate(names[1:], 1):
        many = sum(values[n] != values[0] for _, values in found)
        told.append(f"{name} differs from {names[0]} in {number(many) if many else 'none'} of them" + (
            ", so a difference between those two cannot be put down to one alone." if many > 1 else "."))
    return " ".join([head, *told])


def each(sides: list[Side], figures: tuple[int | float, ...], unit: str = "") -> str:
    """A figure in every design: 570 unit-minutes in one and 120 in the other, or 450 in each."""
    if len(set(figures)) == 1:
        return f"{number(figures[0])}{unit} in {'both' if len(sides) == 2 else 'each'}"
    return listed(f"{number(n)}{unit if side is sides[0] else ''} in {side.name}" for n, side in zip(figures, sides))


def facts(sides: list[Side]) -> list[str]:
    """Three facts, each a figure from every design. They are always these three: of the minutes blocked or free but
    wanted, those that differ most; of what the waits were short of, what differs most, with the largest of the others;
    and when each run stopped."""
    return [stood(sides), short(sides), stopped(sides)]


def furthest(lines: list[Line]) -> list[Line]:
    """The lines whose figures lie furthest apart: more than one if they tie, and none if no line differs."""
    most = max((x.spread for x in lines), default=0)
    return [x for x in lines if most and x.spread == most]


def stood(sides: list[Side]) -> str:
    found = furthest([x for x in things(sides) if x.what in ("blocked", WANTED)])
    if not found:
        return "No place or thing differs between the designs in the unit-minutes it stood blocked or free but wanted."
    return " ".join(f"{capital(called(sides, x.of))}, {x.what}: {each(sides, x.figures, ' unit-minutes')}."
                    for x in found)


def short(sides: list[Side]) -> str:
    lines = waited(sides)[1:]
    if not any(side.reading.waits for side in sides):
        return f"Nobody waited in {'either' if len(sides) == 2 else 'any'} of the designs."
    if not any(any(x.figures) for x in lines):  # each wait there is began in the last minute, and is part of a lock
        return ("Casualties who began to wait in the last minute these runs are read to, and wait still: "
                f"{each(sides, tuple(len(side.reading.intervals[-1].asks) for side in sides))}.")
    found = furthest(lines)
    told = [f"Casualty-minutes waited short of {called(sides, x.of)}: {each(sides, x.figures)}." for x in found]
    rest = [x for x in lines if x not in found and any(x.figures)]
    most = max((max(x.figures) for x in rest), default=0)
    told += [f"{'Largest of the others, s' if found else 'S'}hort of {called(sides, x.of)}: {each(sides, x.figures)}."
             for x in rest if max(x.figures) == most]
    return " ".join(told if found else [
        "The casualty-minutes waited short of each resource are the same in every design.", *told])


def stopped(sides: list[Side]) -> str:
    left = tuple(len(side.reading.left) for side in sides)
    everyone = count(len(sides[0].reading.priority), "casualty")
    return f"{listed(f'{side.name} {side.stop}' for side in sides)}. Of {everyone}, had left: {each(sides, left)}."


def window(sides: list[Side]) -> Iterator[str]:
    """What it means that every run is read to one minute."""
    end = sides[0].reading.end
    yield (f"Every run is read to minute {number(end)}, the latest at which one of them stopped, so that their minutes "
           "are counted over one length of time.")
    for side in sides:
        until = side.reading.record["until"]
        if until < end and side.reading.status == "locked":
            yield (f"{side.name} {side.stop} with nothing further due: what was held then stays held, and those who "
                   f"waited wait on, for the {number(end - until)} minutes to minute {number(end)}, and those minutes "
                   "are counted.")
        elif until < end:
            yield (f"{side.name} {side.stop}, and everything in it stands free for the {number(end - until)} minutes "
                   f"after.")
