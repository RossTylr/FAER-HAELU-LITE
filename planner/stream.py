"""Casualties drawn from a specification and its seed. Pure: a table in, rows out, as a case file writes them.

A specification says how many casualties a day, for how many days, in what mix by priority, and the kinds of casualty
there are, each with a weight and its figures. A figure is fixed, or is drawn: {"least", "greatest"}, each whole number
as likely, or {"least", "likeliest", "greatest"}, a triangle. The fields are those the kinds carry: none is named here
but those a draw makes itself (id, arrives_min, priority), the type, by which a kind goes, and the weight.

The order of a draw, for casualty n in order of arrival: the gap since the one before, from an exponential; its kind;
its priority; then each figure of its kind. Each of these has a sequence of its own, seeded by the seed and its name,
and takes one number from it for every casualty, drawn or fixed. So a change to one figure of what is asked leaves the
rest of the draw as it was. Only Random.random() is used, the one sequence Python promises to keep between versions.

Priority and kind are drawn apart (AGENTS.md): priority says who goes first, and the kind, by its needs, which level of
care. A T2 may need critical care and a T1 only the ward.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterator
from math import log, sqrt
from random import Random
import re

from planner.catalogue import BIGGEST
from planner.words import count, number, written as wrote

DAY = 24 * 60
MOST = 300  # the most casualties a draw may ask for: the pages are read, and quick, for so many and no more tried
PRIORITIES = ("T1", "T2", "T3")
SELF = ("id", "arrives_min", "priority")  # what a draw makes of each casualty, and so no part of its kind
# The numbers a draw is asked for, beside its kinds: what each is called, and the least it may be
NUMBERS = {"seed": ("Seed", 0), "per_day": ("Casualties a day", 1), "days": ("Days", 1),
           **{p: (f"Weight of {p}", 0) for p in PRIORITIES}}


def draw(spec: dict) -> list[dict]:
    """The casualties of a specification that has no faults, in order of arrival."""
    minutes = list(arrivals(spec))
    kinds, priorities = spec["kind"], spec["priority"]
    fields = list(dict.fromkeys(k for kind in kinds for k in kind if k != "weight"))
    turn = {what: Random(f"{spec['seed']}/{what}") for what in ("kind", "priority", *fields)}
    rows = []
    for n, minute in enumerate(minutes, 1):
        kind = kinds[pick(turn["kind"].random(), [k["weight"] for k in kinds])]
        priority = [*priorities][pick(turn["priority"].random(), [*priorities.values()])]
        chance = {f: turn[f].random() for f in fields}
        figures = {f: figure(kind[f], chance[f]) for f in fields if f in kind}
        rows.append({"id": str(n).zfill(len(str(len(minutes)))), "type": figures.pop("type"), "arrives_min": minute,
                     "priority": priority, **figures})
    return rows


def arrivals(spec: dict) -> Iterator[int]:
    """The minute each casualty arrives, until the days asked for are over."""
    gap, at = Random(f"{spec['seed']}/arrivals"), 0.0
    while (at := at - log(1 - gap.random()) * DAY / spec["per_day"]) < spec["days"] * DAY:
        yield int(at)


def pick(chance: float, weights: list[int]) -> int:
    """Which of several, each as likely as its weight."""
    left = chance * sum(weights)
    for n, weight in enumerate(weights):
        left -= weight
        if left < 0:
            return n
    return max(n for n, weight in enumerate(weights) if weight)


def figure(spec: object, chance: float) -> object:
    """One figure of a casualty: as it is fixed, or drawn from what is asked."""
    if not isinstance(spec, dict):
        return spec
    least, greatest = spec["least"], spec["greatest"]
    if "likeliest" not in spec:
        return min(greatest, least + int(chance * (greatest - least + 1)))
    wide, peak = greatest - least, spec["likeliest"]
    if chance * wide < peak - least:
        return int(least + sqrt(chance * wide * (peak - least)) + 0.5)
    return int(greatest - sqrt((1 - chance) * wide * (greatest - peak)) + 0.5)


# ---- what may be asked

ASKED = re.compile(r"(\d{1,15})(?: +to +(\d{1,15})(?:, *likeliest +(\d{1,15}))?)?", re.ASCII)
WAYS = "45 for one figure, 30 to 60 for each whole number between as likely, or 30 to 60, likeliest 45"


def asked(text: str) -> object:
    """A figure as a planner writes it: 45, or 30 to 60, or 30 to 60, likeliest 45. None if it is none of these."""
    found = ASKED.fullmatch(" ".join(text.split()))
    if not found:
        return None
    least, greatest, likeliest = (int(n) if n else None for n in found.groups())
    if greatest is None:
        return least
    return {"least": least, "greatest": greatest} | ({} if likeliest is None else {"likeliest": likeliest})


def written(figure: object) -> str:
    """The same, the other way: what asked() reads."""
    if not isinstance(figure, dict):
        return str(figure)
    return f"{figure['least']} to {figure['greatest']}" + (
        f", likeliest {figure['likeliest']}" if "likeliest" in figure else "")


def begun(rows: list[dict]) -> dict:
    """A specification to begin from, made of a list: its kinds and its mix, and as many casualties in one day."""
    rows = [row for row in rows if "type" in row]
    return {"seed": 1, "per_day": len(rows), "days": 1, "priority": mix(rows), "kind": kinds(rows)}


def kinds(rows: list[dict]) -> list[dict]:
    """The different casualties of a list as kinds to draw: every figure fixed as it is, weighted by how often it
    occurs. Who a casualty is, when it arrives and its priority are not part of its kind."""
    found = []
    for row in rows:
        kind = {k: v for k, v in row.items() if k not in SELF}
        same = next((k for k in found if {f: v for f, v in k.items() if f != "weight"} == kind), None)
        if same:
            same["weight"] += 1
        else:
            found.append({"weight": 1, **kind})
    return found


def ends(kind: dict) -> list[dict]:
    """What a kind gives a casualty with every drawn figure at its least, and with every one at its greatest."""
    return [{f: v[end] if isinstance(v, dict) else v for f, v in kind.items() if f != "weight"}
            for end in ("least", "greatest")]


def mix(rows: list[dict]) -> dict[str, int]:
    """How many of a list there are of each priority."""
    counted = Counter(row.get("priority") for row in rows)
    return {p: counted[p] for p in PRIORITIES}


def sound(spec: object) -> bool:
    """Whether a table read from a file is a specification a draw was once made from: whole, of the right shape, and with
    no figure that the form's boxes do not take."""
    if not isinstance(spec, dict) or not {"seed", "per_day", "days", "priority", "kind"} <= spec.keys():
        return False
    mix, kinds = spec["priority"], spec["kind"]
    if not (isinstance(mix, dict) and isinstance(kinds, list) and all(isinstance(k, dict) for k in kinds)):
        return False
    drawn = [v for k in kinds for v in k.values() if isinstance(v, dict)]
    return (all({"least", "greatest"} <= v.keys() <= {"least", "likeliest", "greatest"}
                and all(type(n) is int for n in v.values()) for v in drawn)
            and all(isinstance(k.get("type"), str) and "weight" in k and not k.keys() & {*SELF} for k in kinds)
            and mix.keys() <= {*PRIORITIES} and not faults(spec))


def faults(spec: dict, called: Callable[[str], str] = str) -> list[str]:
    """Why a specification cannot be drawn from, a sentence to each reason. called gives a field its name."""
    asked = [(*NUMBERS[f], v) for f, v in (spec | spec["priority"]).items() if f in NUMBERS]
    for n, kind in enumerate(spec["kind"], 1):
        asked += [(f"Kind {n}, {called(f)}", 0, v) for f, figure in kind.items()
                  for v in (figure.values() if isinstance(figure, dict) else [figure])
                  if f == "weight" or type(v) is int]
    out = [f"{what}: {why}" for what, least, n in asked if (why := amiss(n, least))]
    if not out and spec["per_day"] * spec["days"] > MOST:
        out.append(f"You wrote {wrote(spec['per_day'])} casualties a day and {wrote(spec['days'])} for the days. That is "
                   f"{number(spec['per_day'] * spec['days'])} casualties, and a draw asks for {MOST} at the most: "
                   "for more than that the pages have not been tried.")
    if not any(spec["priority"].values()):
        out.append("The mix by priority: every weight is 0, so no priority can be drawn.")
    if not spec["kind"]:
        out.append("The kinds of casualty are those of the list in hand, and there is none in it to draw.")
    elif not any(kind["weight"] for kind in spec["kind"]):
        out.append("The kinds of casualty: every weight is 0, so no kind can be drawn.")
    for n, kind in enumerate(spec["kind"], 1):
        out += [f"Kind {n}, {called(field)}: {why}" for field, figure in kind.items()
                if isinstance(figure, dict) and (why := unordered(figure))]
    return out


def amiss(n: object, least: int) -> str:
    """Why a number that a draw is asked for is none it can go by, in a sentence; "" if it is one."""
    if type(n) is not int:
        return f"a whole number is asked for. You wrote {wrote(n)}."
    if n < least:
        return f"{least} or more is asked for. You wrote {wrote(n)}."
    return f"no figure over {number(BIGGEST)} is taken. You wrote {number(n)}." if n > BIGGEST else ""


def unordered(figure: dict) -> str:
    """Why a drawn figure cannot be drawn, in a sentence; "" if it can."""
    least, peak, greatest = figure["least"], figure.get("likeliest"), figure["greatest"]
    if least > greatest:
        return f"the least, {wrote(least)}, is more than the greatest, {wrote(greatest)}."
    if peak is not None and not least <= peak <= greatest:
        return f"the likeliest, {wrote(peak)}, is not between the least, {wrote(least)}, and the greatest, " \
               f"{wrote(greatest)}."
    return ""


# ---- asked against drawn


def against(spec: dict, rows: list[dict], cared: dict[str, int]) -> list[tuple[str, str, str]]:
    """What was asked for beside the list as it is, whatever was asked: the casualties, then each priority and each type
    with its share. Two kinds may share a type, and a row does not say which kind it is of, so their weights are told
    together. Last, how many need each level of care, which is asked for by nothing but the needs of the kinds."""
    days, wanted = spec["days"], spec["per_day"] * spec["days"]
    out = [("casualties", f"{number(wanted)} ({number(spec['per_day'])} a day for {count(days, 'day')})",
            number(len(rows)))]
    types = Counter()
    for kind in spec["kind"]:
        types[kind["type"]] += kind["weight"]
    for weights, field in ((spec["priority"], "priority"), (types, "type")):
        there = Counter(row.get(field) for row in rows)
        out += [(f"{field} {name}" if name else f"no {field} yet", share(weights.get(name, 0), sum(weights.values())),
                 f"{number(there[name])}, {share(there[name], len(rows))}")
                for name in dict.fromkeys([*weights, *there]) if weights.get(name) or there[name]]
    return out + [(f"level of care: {name}", "as the kinds need", f"{number(n)}, {share(n, len(rows))}")
                  for name, n in cared.items()]


def share(part: int, whole: int) -> str:
    return f"{100 * part / whole:.0f}%" if whole else "none"
