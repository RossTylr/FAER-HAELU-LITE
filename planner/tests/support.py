"""What the tests share: the cases, each played once, and each counted again by hand."""

from collections import Counter, defaultdict
from functools import cache

from engine.contract import resolve
from engine.engine import execute, prepare

from planner import account, chain, run, words


def plays(case: str) -> bool:
    try:
        return bool(run.key(run.load(case)))
    except run.Refused:
        return False


PINNED = sorted(p.name.removesuffix(".pin.json") for p in run.CASES.glob("*.pin.json"))
PLAYED = [case for case in run.cases() if plays(case)]
LOCKED = ["l1_two_bays_one_nurse", "l2_c_at_539", "l3_c_at_540", "r_l01", "r_l02", "r_l03", "r_l04"]


@cache
def played(case: str) -> tuple[dict, dict, dict[str, int]]:
    """A case's input, the record of its run, and what its facility has."""
    raw = run.load(case)
    return raw, run.play(raw), run.capacities(raw)


def cut(case: str, until: int) -> tuple[dict, dict[str, int]]:
    """The record of a run stopped at a minute, written as the engine's case runner writes one, and what there is."""
    raw = run.load(case)
    part = execute(prepare(resolve(raw)), until)
    return dict(input=raw, until=until, events=part.events, state=part.state), run.capacities(raw)


@cache
def by_hand(case: str) -> dict[str, dict[str, int]]:
    """By resource, the minutes free but wanted, waited short of it, and held by a casualty, counted one minute at a
    time from the events alone. What is off is held by nobody."""
    _, record, have = played(case)
    at, holders, asks, short = defaultdict(list), {r: {} for r in have}, {}, {}
    for e in record["events"]:
        at[e["t"]].append(e)
    count = {"wanted": Counter(), "waited": Counter(), "held": Counter()}
    for minute in range(record["until"]):
        for e in at[minute]:
            if e["event"] == "barrier":
                short[e["line"]] = {resource for resource, *_ in e["missing"]}
                continue
            for r, state, units in e["changes"]:
                holders[r][e["who"]] = (state, 0 if state == "free" else units)
            if e["take"]:
                del asks[e["who"]]
            if e["join"]:
                asked = dict(part.split("=") for part in e["join"].split("/")[1].split(","))
                asks[e["who"]] = e["join"], {r: int(n) for r, n in asked.items()}
        for r in have:
            could = sum(asked.get(r, 0) for line, asked in asks.values() if r not in short[line])
            count["wanted"][r] += min(could, have[r] - sum(n for _, n in holders[r].values()))
            count["waited"][r] += sum(r in short[line] for line, _ in asks.values())
            count["held"][r] += sum(n for state, n in holders[r].values() if state != "off")
    return {figure: {r: found[r] for r in have} for figure, found in count.items()}


@cache
def reading(case: str) -> account.Reading:
    _, record, have = played(case)
    return account.read(record, have)


@cache
def teller(case: str) -> chain.Teller:
    return chain.Teller(reading(case), words.names(run.pools(), played(case)[0]["facility"]))


@cache
def stretches(case: str) -> dict[str, chain.Stretch]:
    return {s.id: s for s in chain.stretches(reading(case), teller(case).names)}
