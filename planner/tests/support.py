"""What the tests share: the cases, each played once, and each counted again by hand; and the app, driven as a planner
drives it."""

from collections import Counter, defaultdict
from copy import deepcopy
from functools import cache
from itertools import combinations
import json

from engine import contract
from engine.contract import resolve
from engine.engine import execute, prepare
from streamlit.proto.WidgetStates_pb2 import WidgetState
from streamlit.testing.v1 import AppTest

from planner import account, chain, run, store, stream, words


def by_table(call):
    """Keep what this gives, as cache does, for the pool table the engine plays by as it is asked: see staff_limit."""
    kept = cache(lambda table, *given: call(*given))
    return lambda *given: kept((run.measured(), run.ENGINE), *given)


def staff_limit(patch, **limits: bool) -> None:
    """Have data/pools.toml say of these resources whether they limit, and nothing of any other, until the patch is
    undone. Given none, every resource limits: staff then hold casualties back, and runs lock. It changes nothing while no
    row there says limits = false (ruling R18). The plan's key covers what the engine plays by, so no run is taken for
    one played otherwise."""
    rows, scale = contract.pool_rows()
    rows = [{k: v for k, v in row.items() if k != "limits"} for row in rows]
    rows = [row | {"limits": limits[row["name"]]} if row["name"] in limits else row for row in rows]
    patch.setattr(contract, "pool_rows", lambda *given: (deepcopy(rows), scale))


def plays(case: str) -> bool:
    try:
        return bool(run.key(run.load(case)))
    except run.Refused:
        return False


def staff_measured(patch, **limits: bool) -> None:
    """Have the table say this of staff, whether or not the engine reads it yet, and l1, the facility with one nurse, be
    played as it is where she is measured: its run is then that of s0_110_two_bays, which differs from it in a second
    nurse alone. No other run may be asked for in which a casualty waits for a nurse. What the app keeps meanwhile is
    kept under another engine."""
    staff_limit(patch, **limits)
    play, two = run.play, run.load("s0_110_two_bays")["facility"]["module"][1]["staff"]

    def played_so(raw: dict) -> dict:
        as_with_two = deepcopy(raw)
        as_with_two["facility"]["module"][1]["staff"] = two
        return play(as_with_two) | {"input": raw}

    patch.setattr(run, "ENGINE", f"played with {limits}")
    patch.setattr(run, "play", played_so)


def overdrawn() -> tuple[dict, dict[str, int]]:
    """A record written by hand, and what there is: one nurse, who is 60 points, and one ambulance, for four casualties.
    From 10 to 50 more of the nurse is drawn than there is. C and D wait for the ambulance and nothing else, each in a
    line of its own, because they draw the nurse unlike; and as C's line empties its barrier, the last written, says
    that it lacks nothing."""
    c, d, admit = "package/nurse=15,vehicle=1", "package/nurse=30,vehicle=1", "admit/nurse=30"

    def step(t: int, who: str, changes: list, join: str = "", take: str = "") -> dict:
        return dict(t=t, event="step", who=who, changes=changes, join=join, take=take)

    def barrier(t: int, line: str, *holder: str) -> dict:
        lacks = [["vehicle", 1, 0, [[who, "working", 1]]] for who in holder]
        return dict(t=t, event="barrier", line=line, missing=lacks)

    events = [
        step(0, "A", [["nurse", "working", 60], ["vehicle", "working", 1]]),
        step(10, "B", [], join=admit), step(10, "B", [["nurse", "working", 30]], take=admit),
        step(20, "C", [], join=c), step(20, "D", [], join=d), barrier(20, c, "A"), barrier(20, d, "A"),
        step(40, "A", [["vehicle", "free", 0]]),
        step(40, "C", [["nurse", "working", 15], ["vehicle", "working", 1]], take=c),
        barrier(40, d, "C"), barrier(40, c),
        step(50, "A", [["nurse", "free", 0]]),
        step(60, "C", [["nurse", "free", 0], ["vehicle", "free", 0]]),
        step(60, "D", [["nurse", "working", 30], ["vehicle", "working", 1]], take=d), barrier(60, d),
        step(70, "B", [["nurse", "free", 0]]), step(70, "D", [["nurse", "free", 0], ["vehicle", "free", 0]])]
    raw = run.load("01_110") | {"casualty": [dict(id=who, priority="T1", arrives_min=0) for who in "ABCD"]}
    return dict(input=raw, until=70, events=events, state=dict(
        status="drained", held={"nurse": {}, "vehicle": {}}, waiting=[], world="")), {"nurse": 60, "vehicle": 1}


PINNED = sorted(p.name.removesuffix(".pin.json") for p in run.CASES.glob("*.pin.json"))
PLAYED = [case for case in run.cases() if plays(case)]  # each of those, and the hand cases that no pin was made of
ONE_BED, SURGE = "12_ward_one_bed", "13_ward_surge"  # the two that have a ward: one bed, and one bed and one surge place
KINDS = ("theatre", "critical_care", "ward")  # the kinds of place there are, as data/facility.toml lists them
WAYS = [way for n in range(4) for way in combinations(KINDS, n)]  # the eight ways to hold or lack each of them
DESIGNS = store.DESIGNS  # where the app keeps a design; each test has another folder in its place
# for pytest.mark.parametrize, data/pools.toml each way it may be of staff: what staff_limit is given, and in words the
# staff a casualty can wait for and those nobody waits for
EACH_TABLE = dict(argnames="limits, can, cannot", argvalues=[
    ({}, "a nurse or a doctor", ""), (dict(nurse=False), "a doctor", "a nurse"),
    (dict(nurse=False, doctor=False), "", "a nurse or a doctor")], ids=["staff limit", "one kind limits", "measured"])
LOCKED = ["l1_two_bays_one_nurse", "l2_c_at_539", "l3_c_at_540", "r_l01", "r_l02", "r_l03", "r_l04"]
SENT_ON = {  # from surgery straight to a platform: a route that a theatre alone can be played by
    "step": [{"name": "entry", "start": ["casualty", "entry"], "ask": "operate"},
             {"name": "operate", "hold": [["table", "working", 1], ["team", "working", 1]],
              "timer": [{"after": ["casualty", "surgery"], "then": "done"}]},
             {"name": "done", "ask": "package", "hold": [["table", "blocked", 1], ["team", "free", 0]]},
             {"name": "package", "hold": [["table", "free", 0], ["vehicle", "working", 1]],
              "timer": [{"after": ["casualty", "pack"], "then": "exit"}]},
             {"name": "exit", "leave": True, "timer": [{"after": ["facility", "trip"], "then": "returned"}]},
             {"name": "returned", "hold": [["vehicle", "free", 0]]}],
    "level": [{"when": {}, "draw": {}}],
    "bill": [{"request": "operate", "units": {"table": 1, "team": 1}}, {"request": "package", "units": {"vehicle": 1}}],
    "leave": [{"when": {}, "owed": {"class": "stretcher"}}]}
# what the engine says, with a list of them, of a facility that holds kinds of place its route takes nobody to
NOBODY_TO = "The route takes nobody to these kinds of place the facility holds: {}"


@by_table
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
    return chain.Teller(account.read(run.play(raw), run.capacities(raw), run.measured(), run.beds(raw)),
                        words.names(run.pools(), raw["facility"]))


def holding(*kinds: str) -> dict:
    """The facility of hand case 13 as a planner's own that has these kinds of place and no other: no route is named in it,
    and its bay gives ward care too, so that a facility without a ward has a place for every one of the casualties."""
    facility = run.load(SURGE)["facility"]
    places = [row | ({"stands_in_for": ["ward"]} if "stands_in_for" in row else {}) for row in facility["module"]]
    return {k: v for k, v in facility.items() if k != "route"} | {
        "name": "mine", "module": [row for row in places if row["kind"] in kinds]}


def warded(people: list[dict], beds: int, surge_places: int, ready: int = 0) -> dict:
    """The facility of hand case 13 with a ward of so many beds and surge places, and ambulances that open at a minute,
    against these casualties: an input that the engine plays by the ward's route."""
    raw = run.load(SURGE) | {"casualty": people}
    raw["facility"]["module"][KINDS.index("ward")].update(beds=beds, surge_places=surge_places)
    raw["facility"]["platform"][0]["ready_min"] = ready
    return raw


@by_table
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


def limiting() -> set[str]:
    """The resources a request waits for: every one but those of which data/pools.toml says that they do not limit."""
    return {row["name"] for row in contract.pool_rows()[0] if row.get("limits", True)}


@by_table
def by_hand(case: str) -> dict[str, dict]:
    return counted(*played(case))


def counted(raw: dict, record: dict, have: dict[str, int]) -> dict[str, dict]:
    """By resource, the minutes free but wanted, waited short of it, held by a casualty, and held beyond what there is,
    counted one minute at a time from the events alone; the most held at once; and, for those free but wanted, what the
    casualty each unit would go to is short of: the free units go round those who ask for them in the order they are
    served. What is off is held by nobody, and what does not limit is wanted by nobody (ruling R18)."""
    first = {c["id"]: c["priority"] if raw["facility"]["policy"]["queue"] == "priority_age" else ""
             for c in raw["casualty"]}
    at, holders, asks, short = defaultdict(list), {r: {} for r in have}, {}, {}
    for e in record["events"]:
        at[e["t"]].append(e)
    count = {figure: Counter() for figure in ("wanted", "waited", "held", "short", "peak")}
    wants, limits = {r: Counter() for r in have}, limiting()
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
            count["short"][r] += max(0, -left)
            left = max(0, left)
            for who in sorted(asks, key=lambda who: (first[who], asks[who][2], who)):
                line, asked, _ = asks[who]
                given = min(left, asked.get(r, 0)) if r in limits and r not in short[line] else 0
                left -= given
                count["wanted"][r] += given
                wants[r].update({q: given for q in short[line] if given})
            count["waited"][r] += sum(r in short[line] for line, *_ in asks.values())
            now = sum(n for state, n in holders[r].values() if state != "off")
            count["held"][r] += now
            count["peak"][r] = max(count["peak"][r], now)
    return {figure: {r: found[r] for r in have} for figure, found in count.items()} | {
        "wants": wants, "surge": over_beds(raw, record, have)}


def over_beds(raw: dict, record: dict, have: dict[str, int]) -> dict[str, int]:
    """By resource, the casualties who lay in it beyond its beds, in each minute (ruling R25), counted as counted does:
    nought but for a ward, whose pool is named as its kind is. One for whom a place is reserved is not in it yet, and one
    after whom it is being turned round is in it no longer."""
    beds = {row["kind"]: row["beds"] for row in raw["facility"]["module"] if "beds" in row}
    at, there, count = defaultdict(list), defaultdict(set), dict.fromkeys(have, 0)
    for e in record["events"]:
        at[e["t"]] += [(r, e["who"], state) for r, state, _ in e.get("changes", ())]
    for minute in range(record["until"]):
        for r, who, state in at[minute]:
            there[r] = there[r] | {who} if state in ("working", "blocked") else there[r] - {who}
        for r, n in beds.items():
            count[r] += max(0, len(there[r]) - n)
    return count


@by_table
def reading(case: str) -> account.Reading:
    raw, record, have = played(case)
    return account.read(record, have, run.measured(), run.beds(raw))


@by_table
def teller(case: str) -> chain.Teller:
    return chain.Teller(reading(case), words.names(run.pools(), played(case)[0]["facility"]))


@by_table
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


def step(at: AppTest, *keys: str) -> AppTest:
    """One step in which a browser sends these widgets last and in this order, which is the order their callbacks run
    in, together with whatever else the test has set or pressed since the last."""
    last = [next(one.proto.id for one in at.main if getattr(one, "key", None) == key) for key in keys]
    states = at._tree.get_widget_states()
    states.widgets.sort(key=lambda widget: last.index(widget.id) if widget.id in last else -1)
    return quiet(at._run(states, 30))


def quiet(at: AppTest) -> AppTest:
    """The app after a step in which nothing went wrong."""
    assert not at.exception, [e.value for e in at.exception]
    return at


def text(at: AppTest) -> str:
    """Everything the page says, but for its tables and charts."""
    kinds = ("title", "subheader", "markdown", "caption", "info", "error", "warning", "code")
    return "\n".join(e.value for kind in kinds for e in getattr(at, kind))
