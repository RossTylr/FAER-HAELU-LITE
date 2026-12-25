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

from bisect import bisect
from collections import Counter
from collections.abc import Iterator
from itertools import accumulate
from math import log, sqrt
from random import Random
import re

from planner.catalogue import BIGGEST
from planner.words import CASUALTY, count, number, written as wrote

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
    """Which of several, each as likely as its weight. A chance is under 1, so there is one, and it has some weight."""
    return bisect([*accumulate(weights)], chance * sum(weights))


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
    figures = {k: int(n) for k, n in zip(("least", "greatest", "likeliest"), found.groups()) if n} if found else {}
    return figures if len(figures) > 1 else figures.get("least")


def written(figure: object) -> str:
    """The same, the other way: what asked() reads."""
    if not isinstance(figure, dict):
        return str(figure)
    return f"{figure['least']} to {figure['greatest']}" + (
        f", likeliest {figure['likeliest']}" if "likeliest" in figure else "")


def begun(rows: list[dict]) -> dict:
    """A specification to begin from, made of a list: its kinds and its mix, and as many casualties in one day."""
    rows = [row for row in rows if "type" in row]
    mix = {p: sum(row.get("priority") == p for row in rows) for p in PRIORITIES}
    return {"seed": 1, "per_day": len(rows), "days": 1, "priority": mix, "kind": kinds(rows)}


def kinds(rows: list[dict]) -> list[dict]:
    """The different casualties of a list as kinds to draw: every figure fixed as it is, weighted by how often it
    occurs. Who a casualty is, when it arrives and its priority are not part of its kind."""
    each = [{f: v for f, v in row.items() if f not in SELF} for row in rows]
    return [{"weight": each.count(kind), **kind} for n, kind in enumerate(each) if kind not in each[:n]]


def faults(spec: dict) -> list[str]:
    """Why a specification cannot be drawn from, a sentence to each reason."""
    asked = [(*NUMBERS[f], v) for f, v in (spec | spec["priority"]).items() if f in NUMBERS]
    kinds = [(f, f"Kind {n}, {CASUALTY[f]}", v) for n, kind in enumerate(spec["kind"], 1) for f, v in kind.items()]
    asked += [(what, 0, v) for f, what, figure in kinds
              for v in (figure.values() if isinstance(figure, dict) else [figure]) if f == "weight" or type(v) is int]
    out = [f"{what}: {why}" for what, least, n in asked if (why := amiss(n, least))]
    if not out and spec["per_day"] * spec["days"] > MOST:
        out.append(f"You wrote {spec['per_day']} casualties a day and {spec['days']} for the days. That is "
                   f"{number(spec['per_day'] * spec['days'])} casualties, and a draw asks for {MOST} at the most: "
                   "for more than that the pages have not been tried.")
    if not any(spec["priority"].values()):
        out.append("The mix by priority: every weight is 0, so no priority can be drawn.")
    if not spec["kind"]:
        out.append("The kinds of casualty are those of the list in hand, and there is none in it to draw.")
    elif not any(kind["weight"] for kind in spec["kind"]):
        out.append("The kinds of casualty: every weight is 0, so no kind can be drawn.")
    return out + [f"{what}: {why}" for _, what, figure in kinds
                  if isinstance(figure, dict) and (why := unordered(figure))]


def amiss(n: object, least: int) -> str:
    """Why a number that a draw is asked for is none it can go by, in a sentence; "" if it is one."""
    if type(n) is not int:
        return f"a whole number is asked for. You wrote {wrote(n)}."
    if n < least:
        return f"{least} or more is asked for. You wrote {wrote(n)}."
    return f"no figure over {number(BIGGEST)} is taken. You wrote {number(n)}." if n > BIGGEST else ""


def unordered(figure: dict) -> str:
    """Why a drawn figure cannot be drawn, in a sentence; "" if it can."""
    least, peak, greatest = figure["least"], figure.get("likeliest", figure["least"]), figure["greatest"]
    if least > greatest:
        return f"the least, {least}, is more than the greatest, {greatest}."
    if not least <= peak <= greatest:
        return f"the likeliest, {peak}, is not between the least, {least}, and the greatest, {greatest}."
    return ""


# ---- asked against drawn


def against(spec: dict, rows: list[dict], cared: dict[str, int]) -> list[tuple[str, str, str]]:
    """What was asked for beside the list as it is, whatever was asked: the casualties, then each priority and each type
    with its share. Two kinds may share a type, and a row does not say which kind it is of, so their weights are told
    together. Last, how many need each level of care, which is asked for by nothing but the needs of the kinds."""
    each, days = spec["per_day"], spec["days"]
    out = [("casualties", f"{number(each * days)} ({number(each)} a day for {count(days, 'day')})", number(len(rows)))]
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
