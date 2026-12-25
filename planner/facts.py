"""What one run says in plain sentences: how it ended, whether capacity was exceeded, four facts, and what was assumed.

Pure. Every sentence is put together from the figures of the reading, so that its wording follows them in any run: one
with no waits, with nothing blocked, with nobody drawing a resource, or with none of a resource in the facility. No
sentence says what a figure ought to be, and none is a finding about patients. No text here is escaped; the page does
that.
"""

from __future__ import annotations

from planner.account import JUDGED, Reading, Row
from planner.chain import Teller
from planner.words import TOGETHER, WANTED, Names, capital, count, listed, number, setting


def status(reading: Reading, teller: Teller) -> tuple[str, list[str]]:
    """How the run ended: the first that fits of locked, cut short, capacity exceeded (ruling R26) and complete. For a
    locked one also who still waits, on what, held by whom, and how the lock closes; and for one that drained what tells
    whether capacity was exceeded."""
    everyone, left = len(reading.priority), len(reading.left)
    waiting, at = reading.intervals[-1].asks, number(reading.end)
    if reading.status == "locked":
        return (f"Locked at minute {at}. Nothing further is due, and {count(len(waiting), 'casualty')} "
                f"{'is' if len(waiting) == 1 else 'are'} still waiting.",
                [*teller.locked(), *filter(None, [teller.loop(set(waiting))])])
    if reading.status == "pending":
        return (f"Read to minute {at} with the run still going, and {count(len(waiting), 'casualty')} waiting then. "
                "What is held then is measured to that minute.", [])
    how = f"Run complete at minute {at}." if reading.exceeded is None else (
        f"Capacity exceeded from minute {number(reading.exceeded)}: arrivals outran the facility. The run went on to "
        f"minute {at}.")
    gone = "The one casualty has" if everyone == 1 else f"{number(left)} of {number(everyone)} casualties have"
    return f"{how} {gone} left, and nobody was waiting at the end.", [judged(reading)]


def judged(reading: Reading) -> str:
    """What tells whether capacity was exceeded, by ruling R26; or that the list is too short to judge it by."""
    (half, before), (last, then), few = *reading.queue, len(reading.priority) < JUDGED
    if few or half == last:
        which = f"of fewer than {JUDGED} casualties" if few else "whose casualties all arrive in one minute"
        return (f"The last casualty arrived at minute {number(last)}. A list {which} is too short to judge capacity by.")
    return (f"Casualties waiting: {number(then)} just before minute {number(last)}, when the last one arrived, and "
            f"{number(before)} at minute {number(half)}, halfway from the first arrival to the last.")


def growing(reading: Reading, of: str = "") -> str:
    """What is said beside the figures of a run whose capacity was exceeded, after its name if it is one of several, and
    is all that the test of ruling R26 shows; "" for any other run."""
    if reading.exceeded is None:
        return ""
    said = f"arrivals outran the facility from minute {number(reading.exceeded)}."
    return f"{of}: {said}" if of else capital(said)


def lined(reading: Reading) -> str:
    """What a chart's line at that minute is; "" for a run that has no such line."""
    return "" if reading.exceeded is None else (
        f"Upright dashed line: capacity exceeded from minute {number(reading.exceeded)}.")


def last_minute(reading: Reading) -> str:
    """What the minute a run is read to is called. A run that was cut short has later ones."""
    return "the last minute read" if reading.cut else "the run's last minute"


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
    played, at = f"The run played {count(len(reading.priority), 'casualty')}", number(reading.end)
    if reading.status == "locked":
        left, waiting = len(reading.left), len(reading.intervals[-1].asks)
        return (f"{played} and stopped at minute {at}, when {number(left) if left else 'none'} had left and "
                f"{number(waiting)} waited.")
    if reading.status == "pending":
        return f"{played}, and is read to minute {at} with the run still going."
    ends = names.all({h.resource for h in reading.holdings if h.end == reading.end and not h.open})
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
        return (f"{told}. {count(len(last.asks), 'casualty')} began to wait in {last_minute(reading)}, short of "
                f"{names.all({r for who in last.asks for r in last.lacks(who)})}, and "
                f"{'waits' if len(last.asks) == 1 else 'wait'} still.")
    parts = [f"{'all ' if short[r] == waited else ''}{number(short[r])} short of {names.of(r)}"
             for r in sorted(names.sort(short), key=lambda r: -short[r])]
    return f"{told}. Casualties waited {number(waited)} casualty-minutes in all, {listed(parts)}."


def stood(reading: Reading, names: Names, how: str) -> dict[str, tuple[float, str]]:
    """Every resource that stood blocked, or free but wanted, staff among them: its unit-minutes, one person's counting
    as one unit's, and in words these and what was lacking. One that came to stand so in the run's last minute, and
    stands so still, has none, and is told so."""
    last, found = reading.intervals[-1], {}
    for r, row in reading.rows.items():
        if how == WANTED:
            minutes, lacked, late = row.wanted, row.wants, set().union(*last.wanted.get(r, ()))
        else:
            minutes, lacked, late = row.states[how], row.blocks, {
                q for who, (state, _) in last.held[r].items() if state == how and who in last.asks
                for q in last.lacks(who)}
        told = names.minutes(r, minutes) if minutes else f"from {last_minute(reading)}"
        lacking = because(names, r, lacked) if minutes else names.all(late)
        if minutes or late:
            found[r] = minutes / names.scale[r], f"{names.of(r)}, {told}, for want of {lacking}"
    return found


def stopped(reading: Reading, names: Names) -> str:
    """The most unit-minutes blocked and the most free but wanted, each with what was lacking. Two units side by side
    count twice, so it does not say which resource stood so for the longest time. Nothing is said to have stood so if no
    resource did, whether or not it has a lane."""
    told = []
    for how, whose, none in (("blocked", "", "Nothing stood blocked."),
                             (WANTED, f", {TOGETHER}", "Nothing stood free while a waiting casualty asked for it.")):
        found = stood(reading, names, how)
        largest = most({r: minutes for r, (minutes, _) in found.items()}) or found
        told.append(f"{capital(how)} most{whose}: {'; '.join(found[r][1] for r in largest)}." if found else none)
    return " ".join(told)


def idle(reading: Reading, names: Names) -> str:
    """Every resource that stood free but wanted, for how many unit-minutes and for want of what."""
    found = "; ".join(told for _, told in stood(reading, names, WANTED).values())
    return f"{found}. {capital(TOGETHER)}." if found else "none in this run."


def kinds(reading: Reading, names: Names) -> tuple[str, str]:
    """What the staff who limit are called, and what those who are measured (ruling R18): staff, if that is all of them;
    otherwise by their own names, doctor staff; "" if there are none."""
    staff = {r for r in reading.rows if names.staff(r)}
    return tuple("" if not some else "staff" if some == staff else f"{names.all(some)} staff"
                 for some in (staff - reading.measured, staff & reading.measured))


def staffed(reading: Reading, names: Names) -> str:
    """The most staff drawn at once; whether any casualty waited for want of those who limit, those among it who began to
    wait in the run's last minute; and that those who are measured held nobody back."""
    staff, last = {r: row for r, row in reading.rows.items() if names.staff(r)}, reading.intervals[-1]
    drawn = [f"{names.of(r)} {names.amount(r, row.peak)} of {names.amount(r, row.have)} present" if row.have
             else f"{names.of(r)} none, there being none here" for r, row in staff.items()]
    waited = [f"{number(row.waited)} casualty-minutes short of {names.of(r)}" for r, row in staff.items() if row.waited]
    still = {who: last.lacks(who).keys() & staff.keys() for who in last.asks if last.lacks(who).keys() & staff.keys()}
    held_back = f"Casualties waited {listed(waited)}" if waited else (
        f"{count(len(still), 'casualty')} {'waits' if len(still) == 1 else 'wait'} for "
        f"{names.all(set().union(*still.values()))} from {last_minute(reading)}")
    limits, measured = kinds(reading, names)
    return " ".join(filter(None, [
        f"Most staff drawn at once: {listed(drawn)}.",
        limits and (f"{held_back}: as the engine stands, {limits} can still hold a casualty back." if waited or still
                    else f"No casualty waited for {limits}."),
        measured and f"{capital(measured)} never held a casualty back: as the engine stands, they are drawn whether "
                     "present or not."]))


def facts(reading: Reading, names: Names) -> list[str]:
    """Four facts, in one order: how far the run went, what was held and waited for, what stood idle, and the staff."""
    things = {r: row for r, row in reading.rows.items() if not names.staff(r)}
    return [extent(reading, names), fullest(reading, names, things), stopped(reading, names), staffed(reading, names)]


def assumptions(reading: Reading, names: Names, filled: dict[str, object], engine: str) -> list[str]:
    """What the run was played by: the facility's own settings, those nobody stated, and which engine and plan."""
    facility = reading.record["input"]["facility"]
    told = [setting(k, v, reading.measured) for k, v in facility["policy"].items()]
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
