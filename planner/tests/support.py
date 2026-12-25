"""What the tests share: the cases, each played once, and each counted again by hand; and the app, driven as a planner
drives it."""

from collections import Counter, defaultdict
from copy import deepcopy
from functools import cache
import json

from engine.contract import resolve
from engine.engine import execute, prepare
from streamlit.proto.WidgetStates_pb2 import WidgetState
from streamlit.testing.v1 import AppTest

from planner import account, chain, run, store, stream, words


def plays(case: str) -> bool:
    try:
        return bool(run.key(run.load(case)))
    except run.Refused:
        return False


PINNED = sorted(p.name.removesuffix(".pin.json") for p in run.CASES.glob("*.pin.json"))
PLAYED = [case for case in run.cases() if plays(case)]
DESIGNS = store.DESIGNS  # where the app keeps a design; each test has another folder in its place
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


def told(raw: dict) -> chain.Teller:
    """Any input, played and read as the pages read one."""
    return chain.Teller(account.read(run.play(raw), run.capacities(raw)), words.names(run.pools(), raw["facility"]))


@cache
def locked_at_once(nurses: int = 1) -> chain.Teller:
    """Two casualties treated side by side and fit to move in one minute, 300, with one nurse between them. The run
    locks in the minute in which they begin to wait, so no wait in it has any length. With two nurses nobody waits."""
    raw = deepcopy(run.load("l1_two_bays_one_nurse"))
    raw["facility"]["module"][0].update(places=2, staff={"surgical_team": 2})
    raw["facility"]["module"][1]["staff"]["nurse"] = nurses
    one = next(c for c in raw["casualty"] if c["id"] == "B")
    raw["casualty"] = [one | {"id": who, "arrives_min": 0} for who in "BC"]
    return told(raw)


def facing(*casualties: dict, case: str = "01_110") -> chain.Teller:
    """A case's facility played against these casualties."""
    return told(run.load(case) | {"casualty": [*casualties]})


def arriving(*minutes: int, case: str = "01_110") -> chain.Teller:
    """The opening case's facility, or another's, against its casualty B, once at each of these minutes: each holds the
    one bay for some hours, so of those who come together one is served and the others wait."""
    one = next(c for c in run.load("01_110")["casualty"] if c["id"] == "B")
    return facing(*(one | {"id": f"{n:02}", "arrives_min": minute} for n, minute in enumerate(minutes)), case=case)


def drawn(seed: int, per_day: int, days: int) -> list[dict]:
    """A list drawn from the opening case's kinds of casualty and its mix."""
    return stream.draw(stream.begun(run.load("01_110")["casualty"]) | dict(seed=seed, per_day=per_day, days=days))


def queued(record: dict) -> list[int]:
    """How many casualties were waiting in each minute of a run, counted one minute at a time from the events alone."""
    at, waiting, count = defaultdict(list), set(), []
    for e in record["events"]:
        at[e["t"]].append(e)
    for minute in range(record["until"] + 1):
        for e in at[minute]:
            waiting = waiting - {e.get("who")} if e.get("take") else waiting
            waiting = waiting | {e.get("who")} if e.get("join") else waiting
        count.append(len(waiting))
    return count


@cache
def by_hand(case: str) -> dict[str, dict]:
    """By resource, the minutes free but wanted, waited short of it, and held by a casualty, counted one minute at a
    time from the events alone; and, for those free but wanted, what the casualty each unit would go to is short of: the
    free units go round those who ask for them in the order they are served. What is off is held by nobody."""
    raw, record, have = played(case)
    first = {c["id"]: c["priority"] if raw["facility"]["policy"]["queue"] == "priority_age" else ""
             for c in raw["casualty"]}
    at, holders, asks, short = defaultdict(list), {r: {} for r in have}, {}, {}
    for e in record["events"]:
        at[e["t"]].append(e)
    count = {"wanted": Counter(), "waited": Counter(), "held": Counter()}
    wants = {r: Counter() for r in have}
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
                asks[e["who"]] = e["join"], {r: int(n) for r, n in asked.items()}, minute
        for r in have:
            left = have[r] - sum(n for _, n in holders[r].values())
            for who in sorted(asks, key=lambda who: (first[who], asks[who][2], who)):
                line, asked, _ = asks[who]
                given = 0 if r in short[line] else min(left, asked.get(r, 0))
                left -= given
                count["wanted"][r] += given
                wants[r].update({q: given for q in short[line] if given})
            count["waited"][r] += sum(r in short[line] for line, *_ in asks.values())
            count["held"][r] += sum(n for state, n in holders[r].values() if state != "off")
    return {figure: {r: found[r] for r in have} for figure, found in count.items()} | {"wants": wants}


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


def app(page: str = "", **state: object) -> AppTest:
    """The app as it opens, or gone on to another of its pages."""
    at = AppTest.from_file(str(run.ROOT / "planner" / "app.py"), default_timeout=30)
    for key, value in state.items():
        at.session_state[key] = value
    return go(at, page) if page else quiet(at.run())


def go(at: AppTest, page: str) -> AppTest:
    return quiet(at.switch_page(f"pages/{page}.py").run())


def sent(at: AppTest, grid: int, **written: object) -> AppTest:
    """One step that carries what is written in a grid of the page as a browser sends it, together with whatever else
    the test has set, pressed or gone to since the last."""
    states = at._tree.get_widget_states()
    states.widgets.append(WidgetState(id=at.dataframe[grid].proto.id, string_value=json.dumps(
        {"edited_rows": {}, "added_rows": [], "deleted_rows": []} | written)))
    return quiet(at._run(states, 30))


def quiet(at: AppTest) -> AppTest:
    """The app after a step in which nothing went wrong."""
    assert not at.exception, [e.value for e in at.exception]
    return at


def text(at: AppTest) -> str:
    """Everything the page says, but for its tables and charts."""
    kinds = ("title", "subheader", "markdown", "caption", "info", "error", "warning", "code")
    return "\n".join(e.value for kind in kinds for e in getattr(at, kind))
