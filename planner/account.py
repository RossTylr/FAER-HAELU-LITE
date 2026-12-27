"""One run's record, read as a sweep over time: who held what, who waited, and where every unit-minute went.

Pure. The record and what the facility has go in, figures come out: no engine, no Streamlit, no file. Every figure is
counted from the events the record writes. A step's `changes` say who holds how much of a resource and in what state;
its `join` and `take` say who waits in which request; a `barrier` says what a request is short of and who holds it.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from functools import cache, cached_property
from itertools import chain, groupby

STATES = ("working", "blocked", "reserved", "turnaround", "off", "free")
JUDGED = 10  # a list of fewer casualties than this is too short to judge capacity by (ruling R26)


class Unbalanced(ValueError):
    """The record does not add up, so no figure is given from it. str() says what is wrong, and where."""


def require(ok: bool, message: str) -> None:
    if not ok:
        raise Unbalanced(message)


@cache
def bill(line: str) -> dict[str, int]:
    """What a request asks for, by resource, as the record writes its line: "operate/bay=1,table=1"."""
    return {r: int(n) for r, n in (part.split("=") for part in line.partition("/")[2].split(",") if part)}


@dataclass(frozen=True, eq=False)
class Interval:
    """The minutes from start to end, in which the record writes nothing: every holding, wait and want stands."""

    start: int
    end: int
    held: dict[str, dict[str, tuple[str, int]]]  # by resource and holder: the state it is held in, and the units
    free: dict[str, int]  # by resource: the units nobody holds
    short: dict[str, int]  # by resource: the units drawn beyond what the facility has, of what is measured (R18)
    asks: dict[str, str]  # by waiting casualty, in the order the queue serves them: the line of the request it waits in
    missing: dict[str, dict[str, tuple[int, int]]]  # by line, each resource it is short of: units asked for, units free
    measured: frozenset[str] = frozenset()  # the resources no request waits for (R18), so that none is ever wanted

    @property
    def length(self) -> int:
        return self.end - self.start

    def within(self, start: int, end: int) -> int:
        """How many of its minutes fall from start to end."""
        return min(self.end, end) - max(self.start, start)

    def lacks(self, who: str) -> dict[str, tuple[int, int]]:
        """What a waiting casualty's request is short of now. Never empty: a sweep refuses a wait for nothing."""
        return self.missing[self.asks[who]]

    def surge(self, r: str, beds: int) -> int:
        """How many more casualties are in a place than it has beds (ruling R25). One that is reserved for a casualty
        not yet there, or is being reset after one, has nobody in it."""
        there = sum(units for state, units in self.held[r].values() if state in ("working", "blocked"))
        return max(0, there - beds)

    @cached_property
    def spare(self) -> dict[str, set[str]]:
        """By request, what it asks for that is free, and that it is not short of. It is short of something else, so
        whoever waits in it cannot use them. What is measured is none of it: nobody waits for that."""
        return {line: {r for r in bill(line) if self.free[r] and r not in self.missing[line] and r not in self.measured}
                for line in self.lines}

    @cached_property
    def wanted(self) -> dict[str, dict[frozenset[str], int]]:
        """Free but wanted (ruling R23), by resource: its free units, handed out in the order the queue serves to the
        waiting casualties whose request asks for it, is not short of it and is short of something else. They are
        counted by what the casualty each unit would go to is short of."""
        found, left = defaultdict(Counter), dict(self.free)
        spare = {line: [(r, bill(line)[r]) for r in sorted(rs)] for line, rs in self.spare.items()}
        lacks = {line: frozenset(self.missing[line]) for line in self.lines}
        for line in self.asks.values():
            for r, n in spare[line]:
                if units := min(n, left[r]):
                    found[r][lacks[line]] += units
                    left[r] -= units
        return {r: dict(shares) for r, shares in found.items()}

    @cached_property
    def lines(self) -> Counter:
        """How many casualties wait in each request."""
        return Counter(self.asks.values())


@dataclass
class Standing:
    """What stands at one minute of the sweep, as the events so far leave it."""

    held: dict[str, dict[str, tuple[str, int]]]
    asks: dict[str, tuple[int, str]]  # by waiting casualty: the minute it asked, and the line
    missing: dict[str, dict[str, tuple[int, int]]]
    rank: dict[str, str]  # by casualty: what goes before the minute it asked in the queue's order, if anything does

    def write(self, e: dict) -> None:
        """One event of the record: what it says each request is short of, or what it changes hands and who asks."""
        if e["event"] == "barrier":
            for r, _, _, holders in e["missing"]:
                now = {who: (state, units) for who, state, units in holders}
                require(now == self.held.get(r), f"{r}, minute {e['t']}: a barrier names holders who do not hold it")
            self.missing[e["line"]] = {r: (need, free) for r, need, free, _ in e["missing"]}
            return
        for r, state, units in e["changes"]:
            require(r in self.held, f"{r}, minute {e['t']}: held, and the facility gives no such thing")
            require(state in STATES, f"{r}, minute {e['t']}: held in no known state ({state})")
            if state == "free":
                require(self.held[r].pop(e["who"], None) is not None, f"{r}, minute {e['t']}: given back, not held")
            else:
                require(type(units) is int and units > 0, f"{r}, minute {e['t']}: {units} units held")
                self.held[r][e["who"]] = (state, units)
        if e["take"]:
            require(self.asks.pop(e["who"], (0, ""))[1] == e["take"],
                    f"minute {e['t']}: {e['who']} is given what it never asked for")
        if e["join"]:
            require(bill(e["join"]).keys() <= self.held.keys(), f"minute {e['t']}: {e['join']} is not in the facility")
            self.asks[e["who"]] = e["t"], e["join"]

    def until(self, start: int, end: int, have: dict[str, int], measured: frozenset[str]) -> Interval:
        """These things as they stand from start to end. What each waiting request is short of, as the barriers say it,
        is held to what the holdings leave free. A resource held beyond what the facility has is refused, unless it is
        measured (ruling R18): then none of it is free, the units beyond are short, and no request is short of it."""
        left = {r: n - sum(units for _, units in self.held[r].values()) for r, n in have.items()}
        for r, n in left.items():
            require(n >= 0 or r in measured,
                    f"{r}, minute {start}: {have[r] - n} units held, and the facility has {have[r]}")
        free, short = {r: max(0, n) for r, n in left.items()}, {r: max(0, -n) for r, n in left.items()}
        asks = {who: self.asks[who][1] for who in sorted(self.asks, key=self.turn)}
        for line in set(asks.values()):
            lacks = {r: (n, free[r]) for r, n in bill(line).items() if n > free[r] and r not in measured}
            require(bool(lacks) and lacks == self.missing.get(line),
                    f"minute {start}: the record does not say truly what {line} waits for")
        return Interval(start, end, {r: dict(v) for r, v in self.held.items()}, free, short, asks, dict(self.missing),
                        measured)

    def turn(self, who: str) -> tuple[str, int, str]:
        """Where a waiting casualty comes in the order the engine serves: its rank, the minute it asked, its id."""
        return self.rank.get(who, ""), self.asks[who][0], who


def ranks(record: dict) -> dict[str, str]:
    """Each casualty's priority, if the facility's queue goes by it before the minute of asking; otherwise nothing."""
    by = record["input"]["facility"]["policy"]["queue"] == "priority_age"
    return {c["id"]: c["priority"] for c in record["input"]["casualty"] if by}


def sweep(record: dict, have: dict[str, int], measured: frozenset[str]) -> list[Interval]:
    """The run from minute 0 to its last minute and no further (ruling R29), cut wherever the record writes. The last
    interval is how the run ends, and has no length."""
    until = record["until"]
    now, out, standing = 0, [], Standing({r: {} for r in have}, {}, {}, ranks(record))
    for t, events in chain(groupby(record["events"], key=lambda e: e["t"]), [(until, ())]):
        require(now <= t <= until, f"minute {t} is written out of order, or after the run's end")
        if t > now:
            out.append(standing.until(now, t, have, measured))
            now = t
        for e in events:
            standing.write(e)
    out.append(standing.until(until, until, have, measured))
    ending = {r: {who: (state, units) for who, (state, units) in v.items()} for r, v in record["state"]["held"].items()}
    require(ending == out[-1].held, "the events do not leave the holdings the record says it ends with")
    require({who for _, _, who in record["state"]["waiting"]} == out[-1].asks.keys(),
            "the events do not leave the casualties waiting whom the record says it ends with")
    return out


@dataclass(frozen=True)
class Row:
    """Where one resource's unit-minutes went."""

    have: int  # units the facility has
    states: dict[str, int]  # unit-minutes in each of STATES; less short, they sum to have x the length of the run
    short: int  # the unit-minutes drawn beyond what the facility has: nought, unless it is measured (ruling R18)
    wanted: int  # the part of free that a waiting casualty short of something else asked for (R23): nought, if measured
    wants: dict[str, int]  # of those, the unit-minutes that would go to a casualty short of each other resource
    blocks: dict[str, int]  # of the blocked, the unit-minutes in which the casualty holding it was short of each other
    peak: int  # the most units held at any one minute
    waited: int  # the casualty-minutes waited short of it
    surge: int  # the part of working and blocked beyond the beds of a place (R25): nought, if no beds are counted in it

    @property
    def held(self) -> int:
        """The unit-minutes it was held: neither free nor off, for what is not yet open is held by nobody."""
        return sum(n for state, n in self.states.items() if state not in ("off", "free"))


def account(intervals: list[Interval], have: dict[str, int], start: int = 0, end: int | None = None,
            beds: dict[str, int] | None = None) -> dict[str, Row]:
    """Every resource's unit-minutes by state, over a run or the minutes of it from start to end; and, of a place that
    has beds, those beyond them. Refused unless each resource's states, less what was drawn of it beyond what the
    facility has, sum to what the facility has of it times the length of those minutes."""
    end = intervals[-1].end if end is None else end
    minutes = {r: dict.fromkeys(STATES, 0) for r in have}
    short, wanted, waited, surge = Counter(), Counter(), Counter(), Counter()
    wants, blocks = {r: Counter() for r in have}, {r: Counter() for r in have}
    for i in intervals:
        length = i.within(start, end)
        for r in have:
            minutes[r]["free"] += i.free[r] * length
            short[r] += i.short[r] * length
            for who, (state, units) in i.held[r].items():
                minutes[r][state] += units * length
                if state == "blocked" and who in i.asks:
                    blocks[r].update(dict.fromkeys(i.lacks(who), units * length))
        for r, shares in i.wanted.items():
            for lacks, units in shares.items():
                wanted[r] += units * length
                wants[r].update(dict.fromkeys(lacks, units * length))
        for line, many in i.lines.items():
            waited.update(dict.fromkeys(i.missing[line], many * length))
        surge.update({r: i.surge(r, many) * length for r, many in (beds or {}).items()})
    for r, n in have.items():
        total = sum(minutes[r].values()) - short[r]
        require(total == n * (end - start), f"{r}: its states sum to {total} unit-minutes, not {n} x {end - start}")
    peak = {r: max(sum(n for state, n in i.held[r].values() if state != "off") for i in intervals) for r in have}
    return {r: Row(n, minutes[r], short[r], wanted[r], dict(+wants[r]), dict(+blocks[r]), peak[r], waited[r], surge[r])
            for r, n in have.items()}


def runs(steps: Iterable[tuple[int, int, dict]]) -> list[tuple[object, object, int, int, bool]]:
    """(key, value, start, end, open) for each unbroken stretch over which a key keeps one value, from (start, end,
    values by key) in order of time; open if it still stands at the end. One of no length is kept only then."""
    live, out, end = {}, [], 0
    for start, end, values in steps:
        for key in [k for k in live if values.get(k) != live[k][0]]:
            value, since = live.pop(key)
            if since < start:
                out.append((key, value, since, start, False))
        for key, value in values.items():
            live.setdefault(key, (value, start))
    return sorted(out + [(key, *kept, end, True) for key, kept in live.items()], key=lambda r: r[2:4])


@dataclass(frozen=True)
class Wait:
    """One casualty's wait in one request, from asking to being given it, or to the run's end if it never was."""

    who: str
    line: str
    start: int
    end: int
    open: bool


def waits(intervals: list[Interval]) -> list[Wait]:
    """Every wait of any length, and every casualty still waiting at the end, in the order they asked."""
    found = [Wait(who, line, *span) for who, line, *span in runs((i.start, i.end, i.asks) for i in intervals)]
    return sorted(found, key=lambda w: (w.start, w.end, w.who))


@dataclass(frozen=True)
class Holding:
    """What one holder held of one resource, unchanged from start to end."""

    resource: str
    who: str
    state: str
    units: int
    start: int
    end: int
    open: bool  # still held as the run ends


def holdings(intervals: list[Interval]) -> list[Holding]:
    """Every holding of the run, in order of time."""
    found = runs((i.start, i.end, {(r, who): v for r, by in i.held.items() for who, v in by.items()})
                 for i in intervals)
    return [Holding(r, who, *v, *span) for (r, who), v, *span in found]


@dataclass(frozen=True, eq=False)
class Reading:
    """One run, read whole. Everything the pages say of a run is taken from here."""

    record: dict
    have: dict[str, int]  # by resource, in the order it was given: the units the facility has
    intervals: list[Interval]
    rows: dict[str, Row]
    waits: list[Wait]
    holdings: list[Holding]
    measured: frozenset[str] = frozenset()  # the resources no request waits for (ruling R18)
    # by resource, of a place that has beds and surge places, which the engine counts together: its beds (ruling R25)
    beds: dict[str, int] = field(default_factory=dict)

    @property
    def status(self) -> str:
        """"drained", "locked" or, for a run cut short, "pending", as the record says."""
        return self.record["state"]["status"]

    @property
    def cut(self) -> bool:
        """Whether the run was cut short, and went on past the last minute it is read to."""
        return self.status == "pending"

    @property
    def end(self) -> int:
        """The run's last minute: when it drained or locked, or, for one cut short, when it was cut."""
        return self.record["until"]

    @cached_property
    def surge_places(self) -> dict[str, int]:
        """By resource, of a place that has any: its surge places, the units that are there beside its beds."""
        return {r: self.have[r] - beds for r, beds in self.beds.items() if self.have[r] > beds}

    @cached_property
    def queue(self) -> list[tuple[int, int]]:
        """Two minutes, each with how many casualties were waiting: the one halfway from the first arrival to the last,
        once all that the record writes in it was done; and the last arrival's, just before it, so that nobody who
        arrives in that minute is counted against the run they join (ruling R26)."""
        minutes = [c["arrives_min"] for c in self.record["input"]["casualty"]]
        half, last = (min(minutes) + max(minutes)) // 2, max(minutes)
        return [(t, next((len(i.asks) for i in reversed(self.intervals) if i.start < before), 0))
                for t, before in ((half, half + 1), (last, last))]

    @cached_property
    def exceeded(self) -> int | None:
        """The minute from which capacity was exceeded, or None if it was not (ruling R26). It was, if the run drained,
        the list is long enough to judge by, and more casualties were waiting just before the last arrival than halfway
        to it: from the last minute before that arrival at which nobody was waiting. Of a list that arrives all in one
        minute nobody was waiting before it, so it never was."""
        (_, before), (last, then) = self.queue
        if self.status != "drained" or len(self.priority) < JUDGED or then <= before:
            return None
        return max((i.end for i in self.intervals if i.start < last and not i.asks), default=0)

    @cached_property
    def holds(self) -> dict[str, list[list[Holding]]]:
        """By resource, in the order they were taken: each hold of it from taking to giving back, as the holdings it is
        made of. A hold goes on while its state or its units change; what ends then is not the hold."""
        found, last = {r: [] for r in self.have}, {}
        for h in self.holdings:
            hold = last.get((h.resource, h.who))
            if not hold or hold[-1].end < h.start:
                hold = last[h.resource, h.who] = []
                found[h.resource].append(hold)
            hold.append(h)
        return found

    @cached_property
    def last(self) -> dict[str, Row]:
        """The account of how the run ends, as if it stood so for one minute: unit-minutes are units then, and
        casualty-minutes casualties. What begins in the run's last minute has no minutes of its own to be told by, and a
        run may lock in the minute its first waits begin."""
        return account([replace(self.intervals[-1], start=0, end=1)], self.have, beds=self.beds)

    @cached_property
    def stood(self) -> set[str]:
        """Each state that any unit stood in at any time, how the run ends among it; "wanted" if one stood free but
        wanted, and "surge" if a place had more casualties in it than beds. What begins in the run's last minute has no
        unit-minutes, and stood so all the same."""
        rows = [*self.rows.values(), *self.last.values()]
        every = (row.states | {"wanted": row.wanted, "surge": row.surge} for row in rows)
        return {how for one in every for how, n in one.items() if n}

    @cached_property
    def priority(self) -> dict[str, str]:
        return {c["id"]: c["priority"] for c in self.record["input"]["casualty"]}

    @cached_property
    def left(self) -> dict[str, int]:
        """The minute each casualty left, by the event that carries its leaving record."""
        return {e["who"]: e["t"] for e in self.record["events"] if "onward" in e}

    def over(self, start: int, end: int, still: bool = False) -> list[Interval]:
        """The intervals that fall in the minutes from start to end, and, for what still stands, how the run ends."""
        return [i for i in self.intervals if i.start < end and i.end > start] + self.intervals[-1:] * still


def read(record: dict, have: dict[str, int], measured: frozenset[str] = frozenset(),
         beds: dict[str, int] | None = None) -> Reading:
    """Read a record against what the facility has, which of it is measured and never limits, and, of what has surge
    places, how much is beds. Raises Unbalanced, and gives no figure, if it does not add up."""
    intervals = sweep(record, have, measured)
    return Reading(record, have, intervals, account(intervals, have, beds=beds), waits(intervals), holdings(intervals),
                   measured, beds or {})


@dataclass(frozen=True)
class Share:
    """The minutes from start to end taken together."""

    start: int
    end: int
    rows: dict[str, Row]  # the account of these minutes alone
    waited: Counter  # by priority: the casualty-minutes waited
    most: Counter  # by priority: the most casualties waiting at once


def shares(reading: Reading, length: int, start: int = 0, end: int | None = None) -> list[Share]:
    """A run, or some minutes of it, cut into stretches of one length, the last as long as what is left. Each has an
    account of its own, as if it were a run. How the run ends is part of the last."""
    out = []
    end = reading.end if end is None else end
    for a in range(start, end, length):
        b = min(a + length, end)
        during, waited, most = reading.over(a, b, b == reading.end), Counter(), Counter()
        for i in during:
            queue = Counter(reading.priority[who] for who in i.asks)
            waited.update({p: n * i.within(a, b) for p, n in queue.items()})
            most |= queue
        out.append(Share(a, b, account(during, reading.have, a, b, reading.beds), waited, most))
    return out
