"""Why something was held up: the stretches of a run that can be chosen, and the chain of causes behind each.

Pure: a reading of one run in, plain words out. A chain is read from left to right: what was full and who held it, what
stood blocked or free but unusable because of it, and who waited. Where a holder was itself waiting, what that casualty
was short of goes further to the left. No text here is escaped; the page does that (words.plain).
"""

from __future__ import annotations

from bisect import bisect_left
from collections import Counter, defaultdict
from collections.abc import Collection
from dataclasses import dataclass
from functools import cache, cached_property

from planner.account import Holding, Interval, Reading, Wait, bill, runs
from planner.words import Names, brief, count, listed, number, request, still

Group = dict[Interval, dict[str, str]]  # casualties held up: by interval, those who were, and the request each waited in


@dataclass(frozen=True)
class Stretch:
    """One stretch of the run in which something was held up."""

    kind: str  # "wanted": free, asked for, unusable; "blocked": occupied, cannot hand on; "waiting": a casualty waits
    of: str  # the resource; for a wait, the casualty
    who: str  # the casualty a blocked resource is held by, or ""
    start: int
    end: int
    open: bool  # whether it still stood at the end

    @property
    def id(self) -> str:
        return f"{self.kind}/{self.of}/{self.who}/{self.start}"


def stretches(reading: Reading, names: Names) -> list[Stretch]:
    """Every stretch that can be chosen, in order of time: a place or thing free but wanted, one blocked, a wait."""
    wanted = runs((i.start, i.end, dict.fromkeys(i.wanted, True)) for i in reading.intervals)
    out = [Stretch("wanted", r, "", *span) for r, _, *span in wanted if not names.staff(r)]
    out += [Stretch("blocked", h.resource, h.who, h.start, h.end, h.open)
            for h in reading.holdings if h.state == "blocked" and not names.staff(h.resource)]
    out += [Stretch("waiting", w.who, "", w.start, w.end, w.open) for w in reading.waits]
    return sorted(out, key=lambda s: (s.start, s.end, s.kind, s.of))


def opening(reading: Reading, found: list[Stretch]) -> Stretch | None:
    """The stretch a page opens on: in a locked run, the first wait that never ended; otherwise the longest stretch
    blocked or free but wanted; if there is none, the longest wait."""
    stuck = [s for s in found if s.kind == "waiting" and s.open]
    held = [s for s in found if s.kind != "waiting"] or found
    return stuck[0] if stuck else max(held, key=lambda s: s.end - s.start, default=None)


def held_up(reading: Reading, s: Stretch) -> Group:
    """The casualties a stretch is about: those who asked for a free resource and could not use it, the one holding a
    blocked resource, or the one waiting."""
    return {i: {who: line for who, line in i.asks.items()
                if (s.of in i.spare[line] if s.kind == "wanted" else who == (s.who or s.of))}
            for i in reading.over(s.start, s.end, s.open)}


def those(group: Group) -> dict[str, None]:
    """The casualties of a group, each once."""
    return dict.fromkeys(who for them in group.values() for who in them)


def lacking(group: Group) -> dict[str, list[Interval]]:
    """What the casualties of a group were short of, and the intervals in which any of them was. All who wait in one
    request are short of the same, so this goes by request and not by casualty."""
    found = defaultdict(list)
    for i, them in group.items():
        for r in dict.fromkeys(r for line in dict.fromkeys(them.values()) for r in i.missing[line]):
            found[r].append(i)
    return found


def named(group: Group) -> set[tuple[str, Interval]]:
    """What the box of a group tells of: each resource it was short of, in each interval in which it was."""
    return {(r, i) for r, during in lacking(group).items() for i in during}


def keeping(i: Interval, r: str) -> list[str]:
    """Whoever has some of a resource and gives it up only as they move on. Not a casualty who has left it to be reset:
    it comes free once that is done, whatever the casualty waits for by then."""
    return [who for who, (state, _) in i.held[r].items() if state != "turnaround"]


def behind(group: Group, seen: Collection[str]) -> Group:
    """The casualties who kept what a group was short of and were waiting themselves, none of them seen before."""
    found = {i: {who: i.asks[who] for line in dict.fromkeys(them.values()) for r in i.missing[line]
                 for who in keeping(i, r) if who in i.asks and who not in seen} for i, them in group.items()}
    return {i: them for i, them in found.items() if them}


def stuck(group: Group) -> dict[str, dict[str, None]]:
    """What stood blocked in the hands of a group while it was held up, and in whose."""
    found = defaultdict(dict)
    for i, them in group.items():
        for r, by in i.held.items():
            found[r] |= {who: None for who, (state, _) in by.items() if state == "blocked" and who in them}
    return {r: them for r, them in found.items() if them}


def picked(reading: Reading, found: list[Stretch], mark: list) -> Stretch | None:
    """The stretch behind a mark on the chart, given as [state, resource or casualty, holder, start, end]: the mark's
    own, if it was held up, or, for an interval's share of such a state, the one that takes up most of the interval;
    otherwise the first one in which a casualty was short of what the mark was holding, and a free unit holds nothing.
    None if what is marked held nobody up."""
    state, of, who, start, end = mark

    def meets(one: Stretch | Interval) -> bool:  # what begins as the run ends has no length, and stands then all the same
        return one.start < end and start < one.end or one.start == one.end == end

    if theirs := [s for s in found if (s.kind, s.of) == (state, of) and meets(s)]:
        return max(theirs, key=lambda s: (s.who == who, min(s.end, end) - max(s.start, start)))
    return next((s for s in found if state != "free" and meets(s) and any(
        map(meets, lacking(held_up(reading, s)).get(of, ())))), None)


def several(who: Collection[str]) -> str:
    """Casualties by name, or, if there are more than three, how many."""
    return listed(who) if len(who) < 4 else count(len(who), "casualty")


@dataclass(frozen=True)
class Link:
    """One box of a chain: what it is about, and the lines that say so."""

    head: str
    lines: list[str]


class Teller:
    """Puts one run's chains into words, with what this facility's resources are called."""

    def __init__(self, reading: Reading, names: Names) -> None:
        self.reading, self.names, self.chain = reading, names, cache(self.chain)  # each chain is told once and kept

    @cached_property
    def found(self) -> list[Stretch]:
        return stretches(self.reading, self.names)

    def person(self, who: str) -> str:
        """A casualty with the priority that says when it goes."""
        return f"{who} ({self.reading.priority[who]})"

    def label(self, s: Stretch) -> str:
        """A stretch, as the list of them names it."""
        minutes = f"minutes {number(s.start)} to {number(s.end)}" + (f", {still(self.reading.cut)}" if s.open else "")
        if s.kind == "waiting":
            return f"{self.person(s.of)} waiting for {request(self.wait(s.of, s.start).line)}, {minutes}"
        what = f"blocked, held by {s.who}" if s.kind == "blocked" else "free but wanted"
        return f"{self.names.of(s.of)} {what}, {minutes}"

    def wait(self, who: str, minute: int) -> Wait:
        """The wait a casualty was in at a minute."""
        return next(w for w in self.reading.waits if w.who == who and w.start <= minute and (minute < w.end or w.open))

    def spell(self, h: Holding) -> str:
        """One holding: the state, or for staff how much was drawn, and until when."""
        what = self.names.amount(h.resource, h.units) if self.names.staff(h.resource) else h.state
        return f"{what} {self.to(h)}"

    def to(self, h: Holding) -> str:
        """Until when a holding is known to have stood: in a run cut short, no further than the last minute read."""
        if h.open and self.reading.cut:
            return f"to minute {number(h.end)}, the last minute read"
        return "to the end of the run" if h.open else f"to {number(h.end)}"

    def held(self, r: str, during: list[Interval]) -> str:
        """Who held a resource over some intervals, in the order they took it, and when each gave it back; and, if they
        are few, in what state from then on."""
        by, shut, starts = [], "", [i.start for i in during]
        for hold in self.reading.holds[r]:
            since = [bisect_left(starts, h.start) for h in hold]
            over = [n for n, k in enumerate(since) if k < len(starts) and (starts[k] < hold[n].end or hold[n].open)]
            if over and hold[0].state == "off":
                shut = f"not open by minute {number(hold[-1].end)}, the last minute read" if (
                    hold[-1].open and self.reading.cut) else f"not open until minute {number(hold[-1].end)}"
            elif over:
                by.append(hold[over[0]:])
        if len(by) > 3:
            told = [f"{hold[0].who} {self.to(hold[-1])}" for hold in by]
        else:
            told = [f"{hold[0].who} ({', '.join(map(self.spell, hold))})" for hold in by]
        return "; ".join(x for x in (shut, f"held by {listed(told)}" if told else "") if x)

    def full(self, group: Group, nearer: Group) -> Link:
        """What a group was short of, and who held it; and, where that held up a group nearer the stretch, what each
        casualty of the first was holding of what the nearer was short of, request by request."""
        short, kept, blamed = lacking(group), {}, {}
        none = all(i.free[r] == 0 for r, during in short.items() for i in during)
        lines = [f"{self.names.of(r)}: {self.held(r, short[r])}" for r in self.names.sort(short)]
        for r, during in lacking(nearer).items():
            for who, line in [(who, i.asks[who]) for i in during for who in keeping(i, r) if who in group.get(i, ())]:
                kept.setdefault((who, request(line)), set()).add(r)
        for (who, asked), what in kept.items():
            blamed.setdefault((asked, self.names.all(what)), []).append(who)
        lines += [f"this held up {listed(sorted(them))}, who held {what} and waited for {asked}"
                  for (asked, what), them in blamed.items()]
        return Link(f"{self.names.all(short)}: {'none free' if none else 'fewer free than asked for'}", lines)

    def stood(self, group: Group) -> Link:
        """What stood blocked in the hands of a group, and what stood free that they asked for and could not use: the
        units each of them asked for, no more than were free, and nobody else's (ruling R28)."""
        blocked, unusable, askers = stuck(group), Counter(), Counter()
        for i, them in group.items():
            wanted = Counter()
            for line, many in Counter(them.values()).items():
                wanted.update({r: many * bill(line)[r] for r in i.spare[line]})
            unusable.update({r: min(units, i.free[r]) * i.length for r, units in wanted.items()})
            askers.update({who: i.length for who, line in them.items() if i.spare[line]})
        free = self.names.sort(unusable)
        heads = [f"{self.names.all(blocked)}: blocked"] if blocked else []
        heads += [f"{self.names.all(free)}: free, unusable"] if free else []
        lines = [f"{self.names.of(r)}: held by {listed(blocked[r])}, who could not move on"
                 for r in self.names.sort(blocked)]
        lines += [f"{self.names.of(r)}: free and unusable for {self.names.minutes(r, unusable[r])}" for r in free]
        # not one who began to ask in the last minute, if others did before: none of the minutes are its own
        if whose := +askers or askers:
            lines.append(f"free and unusable: counted for {several(whose)} "
                         + ("alone" if len(whose) == 1 else "together, each free unit once"))
        asked = {}
        for line in dict.fromkeys(line for them in group.values() for line in them.values()):
            asked.setdefault(request(line), []).append(bill(line).keys())
        lines += [self.rule(what, bills) for what, bills in asked.items()]
        return Link("; ".join(heads) or "nothing else stood blocked, or free but wanted", lines)

    def rule(self, what: str, bills: list) -> str:
        """The rule that ties what was full to what stood idle: a request is given whole or not at all, and waits for all
        it asks for but what is measured (ruling R18)."""
        common, all_ = set.intersection(*map(set, bills)), set().union(*bills)
        some = f" (for some of them {self.names.all(all_ - common)} too)" if all_ > common else ""
        waits = all_ - self.reading.measured
        until = "all are" if waits == all_ else f"{self.names.all(waits)} {'is' if len(waits) == 1 else 'are'}"
        return (f"{what} asks for {self.names.all(common)}{some}"
                + (f" together, and takes none until {until} free" if len(all_) > 1 else ""))

    def waited(self, s: Stretch, group: Group) -> Link:
        """Who waited, most needed first: the group, and whoever was short of what it held blocked. When each asked, and
        whether it had been given what it asked for by the stretch's end."""
        blocked, lines = stuck(group).keys(), []
        # from the last interval to the first, so that of what is asked twice the first stands
        asked = {who: i.start for i, them in reversed(group.items()) for who, line in i.asks.items()
                 if who in them or i.missing[line].keys() & blocked}
        for who in sorted(asked, key=lambda w: (self.reading.priority[w], w)):
            w = self.wait(who, asked[who])
            never = f"not given it by minute {number(w.end)}" if self.reading.cut else "never given it"
            given = never if w.open else (
                f"given it at {number(w.end)}" if w.end <= s.end else f"waited on, to {number(w.end)}")
            lines.append(f"{self.person(who)}: asked for {request(w.line)} at {number(w.start)}, {given}")
        return Link(f"{several([line.partition(':')[0] for line in lines])} waited", brief(lines))

    def chain(self, s: Stretch) -> tuple[list[Link], str]:
        """The chain behind one stretch, and, if it is part of a lock, how the chain closes on itself. A box is passed
        over only if all that it would tell of has been told, for the same minutes, nearer the stretch."""
        first = held_up(self.reading, s)
        links = [self.full(first, {}), self.stood(first), self.waited(s, first)]
        nearer, seen, shown = first, those(first), named(first)
        while further := behind(nearer, seen):
            if not named(further) <= shown:
                links.insert(0, self.full(further, nearer))
            nearer, seen, shown = further, seen | those(further), shown | named(further)
        return links, self.loop({*those(first)}) if s.open else ""

    def loop(self, who: set[str]) -> str:
        """Where the holders of what these casualties are short of lead, at the end of a locked run: round to casualties
        who wait for what they hold themselves. Empty if the run did not lock, or a holder on the way is not waiting."""
        last, round_ = self.reading.intervals[-1], set()
        if self.reading.status != "locked":
            return ""
        who = who & last.asks.keys()  # one of them who has been served since is short of nothing now
        for step in range(2 * len(last.asks)):
            who = {h for w in who for r in last.lacks(w) for h in last.held[r]}
            if not who or not who <= last.asks.keys():
                return ""
            round_ |= who if step >= len(last.asks) else set()
        short = {r for w in round_ for r in last.lacks(w)}
        them = listed(sorted(round_))
        return (f"The chain closes on itself: {them} {'wait' if len(round_) > 1 else 'waits'} for "
                f"{self.names.all(short)}, and {them} {'hold' if len(round_) > 1 else 'holds'} all of it that is in "
                "use. Nothing further is due, so nothing is given back.")

    def locked(self) -> list[str]:
        """Each casualty still waiting at the end, most needed first: since when, for what, short of what, and who holds
        it."""
        last, waits = self.reading.intervals[-1], [w for w in self.reading.waits if w.open]
        out = []
        for w in sorted(waits, key=lambda w: (self.reading.priority[w.who], w.start, w.who)):
            short = [f"{self.names.of(r)} ({self.names.amount(r, need)} asked for, {self.names.amount(r, free)} free), "
                     f"held by {listed(sorted(last.held[r]))}" for r, (need, free) in last.lacks(w.who).items()]
            out.append(f"{self.person(w.who)} has waited since minute {number(w.start)} for {request(w.line)}, "
                       f"short of {'; and of '.join(short)}")
        return brief(out)
