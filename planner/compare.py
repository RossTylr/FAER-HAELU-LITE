"""Two or three designs, each played against the one list of casualties: what differs between their runs, in minutes.

Pure: readings in, figures and sentences out. Every run is read to its own last minute and no further (ruling R29), so
that what is said of a design here is what Read says of it, whatever stands beside it. One run may be read for longer
than another, and for how long is told with the figures. A difference is the later design's figure less the first's. No
sentence here prefers a design, and none says what a difference is worth.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace

from planner import charts
from planner.account import STATES, Reading, Row
from planner.design import digest
from planner.facts import most
from planner.words import (MOOT, RESOURCES, SURGE, TOGETHER, WANTED, Names, capital, count, listed, number, route,
                           together)


LACKED = Row(0, dict.fromkeys(STATES, 0), 0, 0, {}, {}, 0, 0, 0)  # of a resource that a design has not got


class Unlike(ValueError):
    """These runs cannot be put side by side. str() is a sentence that says why."""


@dataclass(frozen=True)
class Side:
    """One design as it was played: what it goes by, and its run."""

    name: str
    reading: Reading
    names: Names

    @property
    def stop(self) -> str:
        """How its run stopped, and when; for one that was cut short, how far it is read."""
        return {"drained": "ended at minute {}", "locked": "locked at minute {}",
                "pending": "read to minute {}, still going"}[self.reading.status].format(number(self.reading.end))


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


def beside(sides: list[Side]) -> list[Side]:
    """These designs side by side. Refused if their casualties are not the same, for no difference would then be the
    design's."""
    lists = {digest(side.reading.record["input"]["casualty"]): side.name for side in sides}
    if len(lists) > 1:
        raise Unlike(f"{listed(lists.values())} were not played against the same casualties, so a difference between "
                     "them could be the casualties' and not the design's. They are not compared.")
    return sides


def had(sides: list[Side]) -> list[str]:
    """Every resource that any of these designs has, in the order every design lists its own in: one may have a kind of
    place, and what that gives, which another lacks."""
    found = dict.fromkeys(r for side in sides for r in side.reading.rows)
    order = [*sides[0].names.scale]
    return sorted(found, key=lambda r: order.index(r) if r in order else len(order))


def called(sides: list[Side], r: str) -> str:
    """What a resource is called in the designs that have it, by the rule of words.together. No two are called alike."""
    names = {q: [side.names.of(q) for side in sides if q in side.reading.rows] for q in had(sides)}
    return together(names, RESOURCES)[r]


def resources(sides: list[Side], staff: bool) -> list[str]:
    """The staff, or the places and things, of all the designs."""
    return [r for r in had(sides) if sides[0].names.staff(r) is staff]


def taken(sides: list[Side], of: Iterable[str], figures: Callable[[str, Row], dict[str, int | float]]) -> list[Line]:
    """For each of these resources, the figures taken from its row, each as every design has it: all nought in one that
    has not got it."""
    found = {r: [figures(r, side.reading.rows.get(r, LACKED)) for side in sides] for r in of}
    return [Line(r, what, tuple(one[what] for one in each)) for r, each in found.items() for what in each[0]]


def things(sides: list[Side]) -> list[Line]:
    """How long each run is read for, which is its length only if it stopped; then each place and thing: how many there
    are, and its unit-minutes in each state, free but wanted beside free, and surge, of a place that has beds."""
    beds = set().union(*(side.reading.beds for side in sides))
    return [Line("", "minutes the run is read for", tuple(side.reading.end for side in sides)),
            *taken(sides, resources(sides, staff=False), lambda r, row: {
                "how many": row.have, **row.states, WANTED: row.wanted, **({SURGE: row.surge} if r in beds else {})})]


def waited(sides: list[Side]) -> list[Line]:
    """The casualty-minutes waited in all, and short of each resource."""
    whole = Line("", "waited in all", tuple(sum(w.end - w.start for w in side.reading.waits) for side in sides))
    return [whole, *taken(sides, had(sides), lambda r, row: {"short of it": row.waited})]


def still(sides: list[Side]) -> list[Side]:
    """The designs as each stands in the last minute its run is read to, counted as if for one minute."""
    return [replace(side, reading=replace(side.reading, rows=side.reading.last)) for side in sides]


def lacking(sides: list[Side]) -> list[Line]:
    """How many casualties are waiting still in the last minute each run is read to, short of each resource, if any."""
    return [Line(x.of, "casualties still short of it in the last minute read", x.figures)
            for x in waited(still(sides))[1:] if any(x.figures)]


def staffed(sides: list[Side]) -> list[Line]:
    """The staff: those present, the person-minutes drawn, and the most drawn at once."""
    scale = sides[0].names.scale
    return taken(sides, resources(sides, staff=True), lambda r, row: {
        "present": row.have / scale[r], "person-minutes drawn": row.held / scale[r],
        "most drawn at once": row.peak / scale[r]})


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


def idle(sides: list[Side]) -> list[Line]:
    """How long each place and thing stood blocked, and then how long free but wanted."""
    return sorted((x for x in things(sides) if x.what in ("blocked", WANTED)), key=lambda x: x.what == WANTED)


def split(lines: list[Line]) -> tuple[list[Line], list[Line]]:
    """The lines that differ between the designs, and those that do not."""
    return [x for x in lines if x.spread], [x for x in lines if not x.spread]


def alike(sides: list[Side]) -> list[str]:
    """The places and things of which each design has as many, and which did the same in each, minute by minute and as
    each run ends, apart from standing free: one run may stand free for longer than another, and what comes to stand
    blocked in a run's last minute has no block to draw. They have no lane to compare. One that a design has not got is
    none of them."""
    def did(side: Side, r: str) -> tuple:
        last = side.reading.intervals[-1]
        return (side.reading.have[r], side.reading.beds.get(r), last.held[r], last.wanted.get(r),
                [b for b in charts.blocks(side.reading, r) if b.state != "free"])

    return [r for r in resources(sides, staff=False) if all(side.reading.have.get(r) for side in sides)
            and all(did(side, r) == did(sides[0], r) for side in sides[1:])]


# ---- what is said


def routed(names: list[str], facilities: list[dict]) -> str:
    """Which route each laydown goes by, where they do not all go by one."""
    by = [facility.get("route", "") for facility in facilities]
    if all(one == by[0] for one in by):
        return ""
    ways = ("a route of its own" if isinstance(one, dict) else route(one) for one in by)
    return f"The laydowns do not all go by one route: {listed(f'{name} by {way}' for name, way in zip(names, ways))}."


def apart(names: list[str], found: list[tuple[str, list[str]]], same: int) -> str:
    """How many figures differ between the laydowns, each given with what it is in every one; and in how many each later
    one differs from the first, leaving out one that changes nothing in the run of either. Where that is more than one,
    no difference between the two runs can be put down to one figure alone; where it is one, it can."""
    told = [f"{count(len(found), 'figure')} differ{'s' if len(found) == 1 else ''}, and {number(same)} are the same."]
    for n, name in enumerate(names[1:], 1):
        many = sum(values[n] != values[0] and MOOT not in (values[0], values[n]) for _, values in found)
        told.append(f"{name} differs from {names[0]} in {number(many) if many else 'none'} of them" + (
            ", so a difference between those two cannot be put down to one alone." if many > 1 else "."))
    return " ".join(told)


def each(sides: list[Side], figures: tuple[int | float, ...], unit: str = "") -> str:
    """A figure in every design: 570 unit-minutes in one and 120 in the other, or 450 in each."""
    if len(set(figures)) == 1:
        return f"{number(figures[0])}{unit} in {'both' if len(sides) == 2 else 'each'}"
    return listed(f"{number(n)}{unit if side is sides[0] else ''} in {side.name}" for n, side in zip(figures, sides))


def facts(sides: list[Side]) -> list[str]:
    """Three facts, each a figure from every design. They are always these three: of the minutes blocked or free but
    wanted, those that differ most (if none do, what stands so still); of what the waits were short of, what differs
    most, with the largest of the others and what those still waiting lack; and when each run stopped."""
    return [stood(sides), short(sides), stopped(sides)]


def numerals(sides: list[Side]) -> list[tuple[str, str]]:
    """The first of what each of the three facts tells, as figures: one from every design, in their order."""
    def told(found: list[Line], words: Callable[[Line], str], none: str) -> tuple[str, str]:
        more = f", and {number(len(found) - 1)} more by as much" if found[1:] else ""
        return (" / ".join(map(number, found[0].figures)), words(found[0]) + more) if found else ("0", none)

    lines = [x for x in waited(sides)[1:] if any(x.figures)]
    return [told(most({x: x.spread for x in idle(sides)}),
                 lambda x: f"unit-minutes {called(sides, x.of)} stood {x.what}",
                 f"difference in the unit-minutes anything stood blocked or {WANTED}"),
            told(most({x: x.spread for x in lines}) or most({x: max(x.figures) for x in lines}),
                 lambda x: f"casualty-minutes waited short of {called(sides, x.of)}", "casualty-minutes waited"),
            (" / ".join(number(side.reading.end) for side in sides), "the last minute each run is read to")]


def stood(sides: list[Side]) -> str:
    for read, so, unit in ((sides, "{}", " unit-minutes"),
                           (still(sides), "units still {} in the last minute each run is read to", "")):
        if found := most({x: x.spread for x in idle(read)}):
            told = [f"{capital(called(sides, x.of))}, {so.format(x.what)}: {each(sides, x.figures, unit)}." for x in found]
            return " ".join(told + [f"{capital(WANTED)} is {TOGETHER}."] * any(x.what == WANTED for x in found))
    return "No place or thing differs between the designs in the unit-minutes it stood blocked or free but wanted."


def short(sides: list[Side]) -> str:
    lines = [x for x in waited(sides)[1:] if any(x.figures)]
    found = most({x: x.spread for x in lines})
    told = [f"Casualty-minutes waited short of {called(sides, x.of)}: {each(sides, x.figures)}." for x in found]
    if lines and not found:
        told = ["The casualty-minutes waited short of each resource are the same in every design."]
    told += [f"{'Largest of the others, s' if found else 'S'}hort of {called(sides, x.of)}: {each(sides, x.figures)}."
             for x in most({x: max(x.figures) for x in lines if x not in found})]
    if late := "; ".join(f"short of {called(sides, x.of)}, {each(sides, x.figures)}" for x in lacking(sides)):
        told.append(f"Casualties still waiting in the last minute each run is read to: {late}.")
    return " ".join(told) or f"Nobody waited in {'either' if len(sides) == 2 else 'any'} of the designs."


def stopped(sides: list[Side]) -> str:
    left = tuple(len(side.reading.left) for side in sides)
    everyone = count(len(sides[0].reading.priority), "casualty")
    told = [f"{side.name} {'is ' if side.reading.status == 'pending' else ''}{side.stop}" for side in sides]
    return f"{listed(told)}. Of {everyone}, had left: {each(sides, left)}."


def window(sides: list[Side]) -> str:
    """To which minute each run is read."""
    return ("Each run is read to its own last minute and no further: "
            f"{listed(f'{side.name} to minute {number(side.reading.end)}' for side in sides)}. What is told of a "
            "design is told of those minutes alone, whatever stands beside it.")
