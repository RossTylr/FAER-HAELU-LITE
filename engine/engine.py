"""One event calendar. Compare the oldest eligible head of each identical request class."""

from __future__ import annotations
from dataclasses import dataclass
from heapq import heapify, heappop, heappush

from .allocation import Bank
from .contract import Plan, digest, number, require
from .flow import Action, Route, opening, read_route, route, unvisited


@dataclass(frozen=True)
class Prepared:
    key: str
    capacities: dict
    measured: tuple[str, ...]  # the pools no request waits for
    late: tuple[tuple[str, str], ...]  # (step, holder) of each pool that opens late, written before anything else
    tasks: dict[str, Route]  # by patient, and by holder of each pool that opens late
    ranks: dict[str, int]
    arrivals: tuple[tuple[int, str, str], ...]


def prepare(plan: Plan) -> Prepared:
    chart = read_route(plan.route)
    tasks = {j.id: route(plan, j, chart) for j in plan.people}
    held = opening(plan, chart)
    clash = sorted(held.keys() & tasks.keys())
    require(not clash, f"A late pool's holder has a patient's id: {clash}")
    idle = unvisited(plan, chart)
    require(not idle, f"The route takes nobody to these kinds of place the facility holds: {idle}")
    return Prepared(
        plan.key(),
        dict(plan.capacities),
        plan.measured,
        tuple(sorted((r.start[1], who) for who, r in held.items())),
        tasks | held,
        {j.id: j.priority if plan.queue == "priority_age" else 0 for j in plan.people},
        tuple((*tasks[j.id].start, j.id) for j in plan.people),
    )


@dataclass(frozen=True)
class Segment:
    events: list[dict]
    state: dict


class _Clock:
    def __init__(self, world: Prepared, state: dict | None) -> None:
        self.w = world
        self.events = []
        self.now = 0
        self.seq = 0
        self.lines = {}
        self.blocked = {}
        self.bills = {}
        self.bank = Bank(world.capacities, world.measured, None if state is None else state["held"])
        if state is None:
            self.due = list(world.arrivals)
            for what, who in world.late:
                self.apply(who, what, world.tasks[who].actions[what])
        else:
            self.now = state["time"]
            self.seq = state["seq"]
            self.due = [tuple(row) for row in state["due"]]
            self.blocked = dict(state["blocked"])
            for when, what, who in state["waiting"]:
                self.enqueue(when, what, who)
        heapify(self.due)

    def enqueue(self, when: int, what: str, who: str) -> str:
        bill = self.w.tasks[who].bills[what]
        key = what + "/" + ",".join(f"{k}={v}" for k, v in bill)
        self.bills[key] = tuple((k, v) for k, v in bill if k not in self.w.measured)  # what the request waits for
        heappush(self.lines.setdefault(key, []), (self.w.ranks[who], when, who, what))
        return key

    def emit(self, kind: str, **fields: object) -> None:
        self.seq += 1
        self.events.append(dict(seq=self.seq, t=self.now, event=kind, **fields))

    def apply(self, who: str, what: str, action: Action, line: str = "") -> None:
        self.bank.change(who, action.edits)
        for delay, next_action in action.later:
            heappush(self.due, (self.now + delay, next_action, who))
        ask = self.enqueue(self.now, action.ask, who) if action.ask else ""
        extra = {} if action.leaving is None else {"onward": dict(action.leaving)}
        self.emit(
            what, who=who, changes=[list(e) for e in action.edits], join=ask, take=line, **extra
        )

    def dispatch(self) -> None:
        while True:
            # what is due this minute, and what a grant has made due at once, comes before the next grant
            while self.due and self.due[0][0] == self.now:
                _, what, who = heappop(self.due)
                self.apply(who, what, self.w.tasks[who].actions[what])
            possible = []
            for key, q in self.lines.items():
                if q and all(self.bank.free[k] >= n for k, n in self.bills[key]):
                    possible.append((q[0], key))
            if not possible:
                break
            (_, _, who, what), key = min(possible)
            heappop(self.lines[key])
            self.apply(who, what, self.w.tasks[who].actions[what], key)
        # A shared observation applies to all outstanding requests for this exact bill.
        for key in sorted(self.lines.keys() | self.blocked.keys()):
            why = self.bank.reasons(self.bills[key]) if self.lines.get(key) else []
            if why != self.blocked.get(key, []):
                self.emit("barrier", line=key, missing=why)
                if why:
                    self.blocked[key] = why
                else:
                    self.blocked.pop(key)

    def run(self, until: int) -> Segment:
        while self.due and self.due[0][0] <= until:
            self.now = self.due[0][0]
            self.dispatch()
        waiting = sorted([at, what, p] for q in self.lines.values() for _, at, p, what in q)
        status = "pending" if self.due else "locked" if waiting else "drained"
        return Segment(
            self.events,
            dict(
                schema=1,
                world=self.w.key,
                time=until,
                seq=self.seq,
                held={
                    k: {p: list(v) for p, v in pool.items()} for k, pool in self.bank.held.items()
                },
                waiting=waiting,
                blocked={
                    k: [
                        [pool, n, free, [holder[:] for holder in holders]]
                        for pool, n, free, holders in v
                    ]
                    for k, v in self.blocked.items()
                },
                due=[list(d) for d in sorted(self.due)],
                status=status,
            ),
        )


def execute(
    world: Prepared, until: int, *, state: dict | None = None, pin: str | None = None
) -> Segment:
    """Continue a trusted boundary from its state and plan alone. No history is consulted."""
    number(until, "until", 0)
    if state is not None:
        require(pin is not None and digest(state) == pin, "State identity")
        require(state["schema"] == 1 and state["world"] == world.key, "Different plan or data tables")
        require(state["time"] <= until, "Earlier cutoff")
    else:
        require(pin is None, "Unexpected pin")
    return _Clock(world, state).run(until)
