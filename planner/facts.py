"""What one run says in plain sentences: how it ended, four facts, and what was assumed.

Pure. Every sentence is put together from the figures of the reading, so that its wording follows them in any run: one
with no waits, with nothing blocked, with nobody drawing a resource, or with none of a resource in the facility. No
sentence says what a figure ought to be, and none is a finding about patients. No text here is escaped; the page does
that.
"""

from __future__ import annotations

from collections.abc import Callable

from planner.account import Reading, Row
from planner.chain import Teller
from planner.words import Names, count, listed, number, setting


def status(reading: Reading, teller: Teller) -> tuple[str, list[str]]:
    """How the run ended; and for a locked one who still waits, on what, held by whom, and how the lock closes."""
    everyone, left = len(reading.priority), len(reading.left)
    waiting, at = reading.intervals[-1].asks, number(reading.record["until"])
    if reading.status == "locked":
        return (f"Locked at minute {at}. Nothing further is due, and {count(len(waiting), 'casualty')} "
                f"{'is' if len(waiting) == 1 else 'are'} still waiting.",
                [*teller.locked(), *filter(None, [teller.loop(set(waiting))])])
    if reading.status == "drained":
        gone = "The one casualty has" if everyone == 1 else f"{number(left)} of {number(everyone)} casualties have"
        return f"Run complete at minute {at}. {gone} left, and nobody was waiting at the end.", []
    return (f"Read to minute {at} with the run still going, and {count(len(waiting), 'casualty')} waiting then. What "
            "is held then is measured to that minute.", [])


def most(figures: dict[str, float]) -> list[str]:
    """Every resource that has the largest of these figures; none if they are all nought."""
    top = max(figures.values(), default=0)
    return [r for r, n in figures.items() if top and n == top]


def because(names: Names, r: str, parts: dict[str, int]) -> str:
    """itu bay (630) and table (60): what was lacking while a resource stood so, the largest figure first."""
    order = sorted(names.sort(parts), key=lambda q: -parts[q])
    return listed(f"{names.of(q)} ({names.amount(r, parts[q])})" for q in order)


def extent(reading: Reading, names: Names) -> str:
    """How many casualties the run played, and what its last minute was."""
    played, at = f"The run played {count(len(reading.priority), 'casualty')}", number(reading.record["until"])
    if reading.status == "locked":
        left, waiting = len(reading.left), len(reading.intervals[-1].asks)
        return (f"{played} and stopped at minute {at}, when {number(left) if left else 'none'} had left and "
                f"{number(waiting)} waited.")
    if reading.status == "pending":
        return f"{played}, and is read to minute {at} with the run still going."
    ends = names.all({h.resource for h in reading.holdings if h.end == reading.record["until"] and not h.open})
    return f"{played} and ended at minute {at}, when the last of what was in use came free: {ends}."


def fullest(reading: Reading, names: Names, things: dict[str, Row]) -> str:
    """The place or thing held for the largest part of its time, and what the waits were short of."""
    top = most({r: row.held / max(1, sum(row.states.values())) for r, row in things.items()})
    parts = [f"{names.of(r)}, {number(things[r].held)} of {number(sum(things[r].states.values()))} unit-minutes"
             for r in top]
    told = f"Place or thing whose units were held for the largest part of the run: {listed(parts)}"
    waited = sum(w.end - w.start for w in reading.waits)
    short, last = {r: row.waited for r, row in reading.rows.items() if row.waited}, reading.intervals[-1]
    if not reading.waits:
        return f"{told}. Nobody waited for anything."
    if not waited:
        return (f"{told}. {count(len(last.asks), 'casualty')} began to wait in the run's last minute, short of "
                f"{names.all({r for who in last.asks for r in last.lacks(who)})}, and "
                f"{'waits' if len(last.asks) == 1 else 'wait'} still.")
    parts = [f"{'all ' if short[r] == waited else ''}{number(short[r])} short of {names.of(r)}"
             for r in sorted(names.sort(short), key=lambda r: -short[r])]
    return f"{told}. Casualties waited {number(waited)} casualty-minutes in all, {listed(parts)}."


def largest(names: Names, rows: dict[str, Row], figure: Callable[[Row], int],
            parts: Callable[[Row], dict[str, int]]) -> list[tuple[str, str]]:
    """The largest of a figure over every resource, one person's minute counting as one unit's, and what was lacking: a
    pair for each set of resources that share both. It is a count of unit-minutes, so two units side by side count
    twice: it does not say which resource stood so for the longest time."""
    found = {}
    for r in most({r: figure(row) / names.scale[r] for r, row in rows.items()}):
        minutes = names.minutes(r, figure(rows[r]))
        found.setdefault((minutes, because(names, r, parts(rows[r]))), []).append(r)
    return [(f"{names.all(rs)}, {minutes}{' each' if len(rs) > 1 else ''}", lacking)
            for (minutes, lacking), rs in found.items()]


def ending(reading: Reading, names: Names) -> tuple[dict[str, str], dict[str, str]]:
    """What stands blocked as the run ends, and what stands free but wanted: each resource with what is lacking."""
    last, blocked = reading.intervals[-1], {}
    for r in reading.have:
        for who in [who for who, (state, _) in last.held[r].items() if state == "blocked" and who in last.asks]:
            blocked.setdefault(r, set()).update(last.lacks(who))
    wanted = {r: set().union(*last.wanted[r]) for r in reading.have if r in last.wanted}
    return tuple({r: names.all(lacks) for r, lacks in found.items()} for found in (blocked, wanted))


def stopped(reading: Reading, names: Names) -> str:
    """The most unit-minutes blocked and the most free but wanted, staff among them, each with what was lacking. Nothing
    is said to have stood so if no resource did, whether or not it has a lane; and one that came to stand so in the
    run's last minute, and stands so still, is named though it has no minutes."""
    blocked, wanted = ending(reading, names)
    told = [f"Blocked most: {what}, the casualty there being short of {lacking}." for what, lacking in
            largest(names, reading.rows, lambda row: row.states["blocked"], lambda row: row.blocks)]
    late = [f"{names.of(r)}, the casualty there being short of {lacking}" for r, lacking in blocked.items()]
    told += [f"Blocked from the run's last minute: {'; '.join(late)}."] if late and not told else []
    idle = [f"Free but wanted most: {what}, for want of {lacking}." for what, lacking in
            largest(names, reading.rows, lambda row: row.wanted, lambda row: row.wants)]
    late = [f"{names.of(r)}, for want of {lacking}" for r, lacking in wanted.items()]
    idle += [f"Free but wanted from the run's last minute: {'; '.join(late)}."] if late and not idle else []
    return " ".join((told or ["Nothing stood blocked."])
                    + (idle or ["Nothing stood free while a waiting casualty asked for it."]))


def idle(reading: Reading, names: Names) -> str:
    """Every resource that stood free but wanted, staff among them, for how many unit-minutes and for want of what."""
    told = [f"{names.of(r)}, {names.minutes(r, row.wanted)}, for want of {because(names, r, row.wants)}"
            for r, row in reading.rows.items() if row.wanted]
    told += [f"{names.of(r)}, from the run's last minute, for want of {lacking}"
             for r, lacking in ending(reading, names)[1].items() if not reading.rows[r].wanted]
    return "; ".join(told) or "none in this run"


def staffed(reading: Reading, names: Names) -> str:
    """The most staff drawn at once, and whether any casualty waited for want of them, those among it who began to wait
    in the run's last minute."""
    staff, last = {r: row for r, row in reading.rows.items() if names.staff(r)}, reading.intervals[-1]
    drawn = [f"{names.of(r)} {names.amount(r, row.peak)} of {names.amount(r, row.have)} present" if row.have
             else f"{names.of(r)} none, there being none here" for r, row in staff.items()]
    waited = [f"{number(row.waited)} casualty-minutes short of {names.of(r)}" for r, row in staff.items() if row.waited]
    still = {who: last.lacks(who).keys() & staff.keys() for who in last.asks if last.lacks(who).keys() & staff.keys()}
    held_back = f"Casualties waited {listed(waited)}" if waited else (
        f"{count(len(still), 'casualty')} {'waits' if len(still) == 1 else 'wait'} for "
        f"{names.all(set().union(*still.values()))} from the run's last minute")
    return (f"Most staff drawn at once: {listed(drawn)}. "
            + (f"{held_back}: as the engine stands, staff can still hold a casualty back." if waited or still
               else "No casualty waited for staff."))


def facts(reading: Reading, names: Names) -> list[str]:
    """Four facts, in one order: how far the run went, what was held and waited for, what stood idle, and the staff."""
    things = {r: row for r, row in reading.rows.items() if not names.staff(r)}
    return [extent(reading, names), fullest(reading, names, things), stopped(reading, names), staffed(reading, names)]


def assumptions(reading: Reading, names: Names, filled: dict[str, object], engine: str) -> list[str]:
    """What the run was played by: the facility's own settings, those nobody stated, and which engine and plan."""
    facility = reading.record["input"]["facility"]
    told = [setting(k, v) for k, v in facility["policy"].items()]
    if filled:
        given = listed(f"{name} = {value}" for name, value in filled.items())
        told.append(f"the hand case this laydown is from does not state {given}: taken from data/assumptions.toml, "
                    "working assumptions and not the owner's rulings")
    told.append("care times, shares and staff ratios are planner placeholders, except where the case file marks a "
                "source")
    told.append(f"engine {engine[:12]} (the start of the SHA-256 of its source); plan "
                f"{reading.record['state']['world'][:12]}; {number(len(reading.record['events']))} events in the "
                "record")
    return told
