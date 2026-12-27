"""What one run says in plain sentences: how it ended, whether capacity was exceeded, four facts, and what was assumed.

Pure. Every sentence is put together from the figures of the reading, so that its wording follows them in any run: one
with no waits, with nothing blocked, with nobody drawing a resource, or with none of a resource in the facility. No
sentence says what a figure ought to be, and none is a finding about patients. No text here is escaped; the page does
that.
"""

from __future__ import annotations

from planner.account import JUDGED, Reading, Row
from planner.chain import Teller
from planner.words import TOGETHER, UNSTAFFED, WANTED, Names, capital, count, listed, number, settings, staffing


# How long a resource stood so, from its row: the unit-minutes, and those of them for want of each other resource.
STOOD = {"blocked": lambda row: (row.states["blocked"], row.blocks), WANTED: lambda row: (row.wanted, row.wants)}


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


def brief(reading: Reading) -> str:
    """How the run ended, in a few words, for the line at the head of every page."""
    at, waiting = number(reading.end), len(reading.intervals[-1].asks)
    if reading.status == "locked":
        return f"Locked at minute {at}, {number(waiting)} waiting"
    if reading.status == "pending":
        return f"Read to minute {at}, still going"
    return f"Run complete at minute {at}" if reading.exceeded is None else (
        f"Capacity exceeded from minute {number(reading.exceeded)}")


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


def most(figures: dict) -> list:
    """Whatever has the largest of these figures, more than one if they tie; none if they are all nought."""
    top = max(figures.values(), default=0)
    return [one for one, n in figures.items() if top and n == top]


def because(names: Names, r: str, parts: dict[str, int]) -> str:
    """itu bay (630) and table (60): what was lacking while a resource stood so, the largest figure first."""
    order = sorted(names.sort(parts), key=lambda q: -parts[q])
    return listed(f"{names.of(q)} ({names.amount(r, parts[q])})" for q in order)


def extent(reading: Reading, names: Names) -> str:
    """How many casualties the run played, and what its last minute was."""
    at, waiting = number(reading.end), number(len(reading.intervals[-1].asks))
    left = number(len(reading.left)) if reading.left else "none"
    ends = names.all({h.resource for h in reading.holdings if h.end == reading.end and not h.open})
    return f"The run played {count(len(reading.priority), 'casualty')}" + {
        "locked": f" and stopped at minute {at}, when {left} had left and {waiting} waited.",
        "pending": f", and is read to minute {at} with the run still going.",
        "drained": f" and ended at minute {at}, when the last of what was in use came free: {ends}."}[reading.status]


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


def stood(reading: Reading, names: Names, how: str) -> dict[str, tuple[float, str, str]]:
    """Every resource that stood blocked, or free but wanted, staff among them where a casualty can wait for them: its
    unit-minutes, one person's counting as one unit's; these in words; and in words what was lacking. One that came to stand
    so in the run's last minute, and stands so still, has none, and is told so."""
    found, stood_so = {}, STOOD[how]
    for r, row in reading.rows.items():
        (minutes, lacked), (_, late) = stood_so(row), stood_so(reading.last[r])
        told = names.minutes(r, minutes) if minutes else f"from {last_minute(reading)}"
        lacking = because(names, r, lacked) if minutes else names.all(late)
        if minutes or late:
            found[r] = minutes / names.scale[r], told, lacking
    return found


def stopped(reading: Reading, names: Names) -> str:
    """The most unit-minutes blocked and the most free but wanted, each with what was lacking. Two units side by side
    count twice, so it does not say which resource stood so for the longest time. Nothing is said to have stood so if no
    resource did, whether or not it has a lane."""
    told = []
    for how, whose, none in (("blocked", "", "Nothing stood blocked."),
                             (WANTED, f", {TOGETHER}", f"Nothing stood {WANTED}.")):
        found = stood(reading, names, how)
        largest = most({r: minutes for r, (minutes, *_) in found.items()}) or found
        each = "; ".join(f"{names.of(r)}, {found[r][1]}, for want of {found[r][2]}" for r in largest)
        told.append(f"{capital(how)} most{whose}: {each}." if found else none)
    return " ".join(told)


def idle(reading: Reading, names: Names) -> str:
    """Every resource that stood free but wanted, for how many unit-minutes and for want of what."""
    found = "; ".join(f"{names.of(r)}, {told}, for want of {lacking}"
                      for r, (_, told, lacking) in stood(reading, names, WANTED).items())
    return f"{found}. {capital(TOGETHER)}." if found else "none in this run."


def surged(reading: Reading, names: Names) -> str:
    """Of each place that has beds, for how many unit-minutes it had more casualties in it than those (ruling R25)."""
    told = []
    for r, beds in reading.beds.items():
        minutes, late = reading.rows[r].surge, reading.last[r].surge
        long = names.minutes(r, minutes) if minutes else f"from {last_minute(reading)}" if late else "none"
        told.append(f"{names.of(r)}, {long} beyond its {count(beds, 'bed')}")
    return f"{'; '.join(told)}."


def headline(reading: Reading, names: Names) -> tuple[str, str]:
    """The largest thing the run shows, in one sentence: what stood blocked, or free but wanted, for the most
    unit-minutes, and what was lacking; both if two tie. And whom a figure of free but wanted is counted for (R28)."""
    found = {(r, how): one for how in STOOD for r, one in stood(reading, names, how).items()}
    if not found:
        return f"Nothing stood blocked or {WANTED}.", ""
    top = most({which: minutes for which, (minutes, *_) in found.items()}) or [*found]
    each = [f"{names.of(r)} stood {how} {'for ' if found[r, how][0] else ''}{found[r, how][1]}, for want of "
            f"{found[r, how][2]}" for r, how in top]
    return f"{capital('; '.join(each))}.", f"{capital(TOGETHER)}." if any(how == WANTED for _, how in top) else ""


def kinds(reading: Reading, names: Names) -> tuple[str, str]:
    """Of the resources of a run, the staff a casualty can wait for, and those nobody waits for: see words.staffing."""
    return staffing({r: names.scale[r] for r in reading.rows}, reading.measured)


def staffed(reading: Reading, names: Names) -> str:
    """The most staff drawn at once; whether any casualty waited for want of those who limit, those among it who began to
    wait in the run's last minute; and that nobody waits for those who are measured. Each kind goes by its own name."""
    staff, last = {r: row for r, row in reading.rows.items() if names.staff(r)}, reading.intervals[-1]
    if not staff:
        return UNSTAFFED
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
        limits and (f"{held_back}: as the engine stands, a casualty can wait for {limits}." if waited or still
                    else f"No casualty waited for {limits}."),
        measured and f"As the engine stands, no casualty waits for {measured}: what is drawn beyond those present is "
                     "counted as short."]))


def facts(reading: Reading, names: Names) -> list[str]:
    """Four facts, in one order: how far the run went, what was held and waited for, what stood idle, and the staff."""
    things = {r: row for r, row in reading.rows.items() if not names.staff(r)}
    return [extent(reading, names), fullest(reading, names, things), stopped(reading, names), staffed(reading, names)]


def numerals(reading: Reading, names: Names) -> list[tuple[str, str]]:
    """Four figures, each with one line: the casualties played, the most held place or thing, what was waited, and the
    staff drawn furthest towards or beyond those present. facts() says the same in full."""
    at, last = number(reading.end), len(reading.intervals[-1].asks)
    ended = {"locked": f"the run locked at minute {at}", "drained": f"the run ended at minute {at}",
             "pending": f"read to minute {at}, still going"}[reading.status]
    things = {r: row for r, row in reading.rows.items() if not names.staff(r)}
    held = most({r: row.held / max(1, sum(row.states.values())) for r, row in things.items()})
    most_held = "0", "unit-minutes held of any place or thing"
    if held:
        row, others = things[held[0]], f", and as much of its time {names.all(held[1:])}" if held[1:] else ""
        most_held = number(row.held), (f"of {number(sum(row.states.values()))} unit-minutes held: "
                                       f"{names.of(held[0])}, the most held{others}")
    waited, short = sum(w.end - w.start for w in reading.waits), {r: row.waited for r, row in reading.rows.items()}
    lacked = f", {number(max(short.values()))} of them short of {names.all(most(short))}" if waited else (
        f"; {count(last, 'casualty')} began to wait in {last_minute(reading)}" if reading.waits else "")
    staff = {r: row for r, row in reading.rows.items() if names.staff(r)}
    drawn = [(number(row.peak / names.scale[r]), f"{names.of(r)} drawn at the most, of {names.amount(r, row.have)} present")
             for r, row in sorted(staff.items(), key=lambda one: -one[1].peak / max(1, one[1].have))]
    return [(number(len(reading.priority)), f"{count(len(reading.priority), 'casualty').partition(' ')[2]} played; {ended}"),
            most_held, (number(waited), f"casualty-minutes waited{lacked}"), *drawn[:1]]


def assumptions(reading: Reading, names: Names, facility: dict, filled: dict[str, object], engine: str) -> list[str]:
    """What the run was played by: the facility's own route, if it carries one, and settings, those nobody stated, and
    which engine and plan. The facility is the one in hand: another that writes the standard route out, or leaves it
    out, has the same plan, and the run kept for that may be of either. Its settings speak of staff whether or not it
    has any."""
    _, unwaited = staffing(names.scale, reading.measured)
    given = listed(f"{name} = {value}" for name, value in filled.items())
    unstated = [f"the hand case this laydown is from does not state {given}: taken from data/assumptions.toml, working "
                "assumptions and not the owner's rulings"] if filled else []
    return [*settings(facility, unwaited), *unstated,
            "care times, shares and staff ratios are planner placeholders, except where the case file marks a source",
            f"engine {engine[:12]} (the start of the SHA-256 of its source); plan "
            f"{reading.record['state']['world'][:12]}; {number(len(reading.record['events']))} events in the record"]
