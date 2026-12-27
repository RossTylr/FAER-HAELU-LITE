"""The figures a planner may set, read from the tables the engine checks a facility by, and the route that plays them.
Pure: tables in, forms out.

data/facility.toml says which kinds of place a facility may hold, which fields each carries and how each is written;
data/pools.toml says which of them counts what, and how many points of staff time one person gives. Neither a kind of
place nor a field of one is named here, so one added to those tables appears in the forms, under its own raw name if
words.py has no other for it. The first says how the policy is written too, but not which of its settings a planner may
change: those are listed below. No planner writes a route (ruling R36): one is chosen here, of those there are, by the
kinds of place that a facility holds and that each route uses.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from contextlib import suppress
from dataclasses import dataclass, field
from fractions import Fraction
from functools import cached_property
from math import isfinite
import re

from planner import words
from planner.design import Path, at, differs
from planner.tomlio import same, value as toml

# A number as a planner writes one: 1440, 1,440 or 1.5, and not 1_5, 1,5 or 0,500, each of which may be meant for another
NUMBER = re.compile(r"[+-]?(\d+|[1-9]\d{0,2}(,\d{3})+)(\.\d*)?(e[+-]?\d{1,3})?", re.ASCII | re.IGNORECASE)
BIGGEST = 10**9  # the greatest figure a box or a cell takes: the last minute the engine plays to (engine/case.py, FAR)
WHOLE = f"a whole number from {{}} to {words.number(BIGGEST)}"  # which it takes, in words, from the least it may be
# The settings of the policy a planner may change, as data/facility.toml writes the form of a place, and for a choice
# the values the engine plays. Every other setting is told in words: the engine plays one value of it, or, for who goes
# first, the owner has ruled (HC-12). So is one of these while it is moot.
POLICY = {"fields": "fit_to_move_min admission ward_nurse_points nonvent_packaging_points",
          "check": {"admission": {"among": ["coverage", "packaging_margin"]}}}


@dataclass(frozen=True)
class Box:
    """One figure a planner may set."""

    path: Path  # where it stands in the facility
    field: str  # its part's kind and its field in it, with dots between
    name: str  # what it is called, with its unit
    called: str  # what the engine calls it when it refuses it
    group: str = ""  # the table of figures it is in, within its part
    kind: str = "number"  # "number", "text" or "choice"
    choices: dict[str, object] = field(default_factory=dict)  # for a choice: each value it may be, by its words
    counts: str = ""  # for a count, the resource it counts
    scale: int = 1  # the points of one person, for a figure of staff time

    @property
    def under(self) -> str:
        """What it stands under within its part, in words; "" for one of the part's own."""
        return words.heading(self.group, self.counts, self.scale)

    def takes(self, value: object) -> str:
        """What a box holds, in words, if it cannot show this value as it is; "" if it can. It is said of what a file
        holds, so for a choice it gives what a file writes for each. Whether the engine plays the value is the engine's
        to say."""
        if self.kind == "number":
            return "" if type(value) is int and 0 <= value <= BIGGEST else WHOLE.format(0)
        if self.kind == "text":
            return "" if isinstance(value, str) and not {"\n", "\r"} & {*value} else "one line of text"
        shown = any(same(value, choice) for choice in self.choices.values())
        each = (f"{toml(choice, ())} ({name})" for name, choice in self.choices.items())
        return "" if shown else f"one of these: {'; '.join(each)}"

    def written(self, value: object) -> str:
        """What stands there: in the words of its choice, if it is one; otherwise as the planner wrote it."""
        return next((name for name, choice in self.choices.items() if same(value, choice)), words.written(value))


@dataclass(frozen=True)
class Part:
    """One part of a laydown: a place, a platform or the policy."""

    kind: str  # its kind as the facility file writes it
    name: str  # the planner's own name for it, or what its kind is called
    boxes: list[Box]
    path: Path  # where it stands in the facility


@dataclass(frozen=True)
class Catalogue:
    """The two tables and the routes, and what follows from them for any facility."""

    forms: dict  # data/facility.toml
    pools: list[dict]  # the rows of data/pools.toml
    routes: dict[str, dict]  # the standard route, under "", and each of data/routes/, under its name

    @property
    def measured(self) -> set[str]:
        """The resources no request waits for (ruling R18)."""
        return {row["name"] for row in self.pools if row.get("measured")}

    @property
    def staff(self) -> tuple[str, str]:
        """The staff a casualty can wait for, and those nobody waits for: see words.staffing."""
        return words.staffing({row["name"]: row["scale"] for row in self.pools}, self.measured)

    def moot(self, facility: dict) -> set[str]:
        """The figures of a facility, by field, that change nothing in a run, as the tables stand. Admission after
        surgery is one while no casualty waits for any staff, for it says how many of them are asked for and nothing
        else. Which other kinds of place a place gives care for is one where the facility holds each of those itself,
        for it says who is taken and not where they go; but not while nothing is written for it, for the engine asks for
        it all the same. Each is told in words: no box is offered for it, and no run differs from another by it."""
        held, found = kinds(facility), set() if self.staff[0] else {"policy.admission"}
        for row in facility["module"]:
            form = self.form(row["kind"])
            also = form.get("also", "")
            choices = form.get("check", {}).get(also, {}).get("among", [])
            if row.get(also) in choices and held >= set().union(*choices):
                found.add(f"{row['kind']}.{also}")
        return found

    def form(self, kind: str) -> dict:
        """How a part of this kind is written. A kind the tables do not have has no fields to show."""
        by = {row["kind"]: row for row in self.forms["module"]} | {"platform": self.forms["platform"], "policy": POLICY}
        return by.get(kind, {"fields": ""})

    def parts(self, facility: dict, others: Iterable[dict] = ()) -> list[Part]:
        """The parts of a facility in turn, each with its boxes, called by what they mean on the route it goes by and on
        those of any others it is told beside. None if it does not have the shape of one."""
        if self.misshapen(facility):
            return []
        routes = [one["route"] for one in (facility, *others) if isinstance(one.get("route"), str)]
        found = [(row["kind"], row, ("module", n)) for n, row in enumerate(facility["module"])]
        found += [("platform", row, ("platform", n)) for n, row in enumerate(facility["platform"])]
        found += [("policy", {}, ("policy",))]
        return [Part(kind, own(row) or words.KINDS[kind], self.boxes(kind, path, routes), path)
                for kind, row, path in found]

    def changes(self, before: dict, after: dict) -> list[tuple[str, list[str]]]:
        """What differs between two facilities, as unlike has it, in the forms' words: which figure, with what it was
        and what it is now. One that is nothing now goes by the place it stood in. A place that one of them lacks is
        told of as a whole, by what it is called. Two that read alike are no change: of what a laydown was copied from,
        a file keeps some figures in words (store.noted)."""
        def shown(parts: list[Part], others: list[Part]) -> dict[Path, tuple[str, Box | None]]:
            lacked = {part.kind for part in parts} - {part.kind for part in others}
            return {(*part.path, "kind"): (part.name, None) for part in parts if part.kind in lacked} | {
                box.path: (part.name, box) for part in parts for box in part.boxes}

        was_parts, now_parts = self.parts(before), self.parts(after)
        then, here = shown(was_parts, now_parts), shown(now_parts, was_parts)
        found = [told(then if now is None else here, path, [was, now]) for path, was, now in unlike(before, after)]
        return [(name, [was, now]) for name, (was, now) in found if was != now]

    def beside(self, facilities: list[dict]) -> tuple[list[tuple[str, list[str]]], int]:
        """Several facilities side by side: each figure that is not the same in all of them, in the forms' words, with
        what it is in each; and how many of the forms' figures are the same in all. What a facility, a place or a
        platform is called is no figure, and changes nothing in a run: one goes by each name it has. Nor is the route
        the app chose. Where a figure is moot, that is what is told of it, and only the others can differ in it: so what
        is said of two is the same whatever stands beside them. Places are matched by kind, in whatever order each file
        writes them, and two that are called alike are told apart by it. Where a facility lacks a place, that is what it
        has for each figure of it."""
        every = sorted({kind for one in facilities for kind in kinds(one)})
        alike = [unrouted(one) | {"name": "", "module": [next((row for row in one["module"] if row["kind"] == kind),
                                                              {"kind": kind}) for kind in every]} for one in facilities]
        parts = [part for one in facilities for part in self.parts(one)]
        names = {kind: [part.name for part in parts if part.kind == kind] for kind in {part.kind for part in parts}}
        called, moot = words.together(names, words.KINDS), [self.moot(one) for one in facilities]
        boxes = {box.path: (called[part.kind], box) for part in self.parts(alike[0], facilities) for box in part.boxes}
        none = {path for path in boxes if path[-1] == "name"} | {("name",)}
        paths = dict.fromkeys(path for one in alike[1:] for path, *_ in differs(alike[0], one) if path not in none)

        def stands(path: Path) -> tuple[str, list[str]]:
            kind = every[path[1]] if path[0] == "module" else ""
            name, values = told(boxes, path, [at(one, path) for one in alike])
            idle = [path in boxes and boxes[path][1].field in fields for fields in moot]
            return name, [f"no {words.KINDS[kind]}" if kind and kind not in kinds(one) else words.MOOT if off else value
                          for one, off, value in zip(facilities, idle, values)]

        found = [(name, values) for name, values in map(stands, paths) if len({*values} - {words.MOOT}) > 1]
        rest = [box for path, (_, box) in boxes.items() if path not in none and path not in paths]
        return found, sum(not any(box.field in fields for fields in moot) for box in rest)

    def boxes(self, kind: str, path: Path, routes: Iterable[str] = ()) -> list[Box]:
        """A box to each field of a part, or, where the field is a table, to each figure of the table, called by what it
        means on these routes."""
        form, out = self.form(kind), []
        counted = {".".join(row["field"]): row for row in self.pools if row["module"] == kind}
        counted |= {name: row | {"counts": counts} for row in self.pools if row["module"] == kind
                    for name, counts in row.get("plus", {}).items()}
        drawn = {name: row["scale"] for row in self.pools for name in row.get("drawn", ())}
        for name in form["fields"].split():
            check = form.get("check", {}).get(name, {})
            shape = "choice" if "among" in check else "text" if check.keys() == {"label"} else "number"
            for key in check["keys"].split() if "keys" in check else [""] if name != "kind" else []:
                dotted, last = f"{name}.{key}" if key else name, key or name
                pool = counted.get(dotted, {"counts": dotted, "name": "", "scale": drawn.get(last, 1)})
                called = pool["counts"] if dotted in counted else check["label"] if shape == "text" else last
                out.append(Box((*path, name, key) if key else (*path, name), f"{kind}.{dotted}",
                               words.figure(pool["counts"], pool["scale"], self.measured, routes), called,
                               name if key else "", shape, chosen(form, name, check), pool["name"], pool["scale"]))
        return out

    def facts(self, facility: dict) -> list[str]:
        """What a run of a facility is played by and no box is offered for: what is said of its route, if that is not
        the standard one, and the settings of the policy, each told as what it does, that are not the planner's to
        change or are moot. Of a route that there is not nothing is said, for no run goes by it."""
        moot, route = self.moot(facility), facility.get("route")
        ours = [box.path[-1] for part in self.parts(facility) for box in part.boxes if box.field not in moot]
        there = isinstance(route, dict) or route in [*filter(None, self.routes)]
        return words.settings({k: v for k, v in facility.items() if k != "route" or there}, self.staff[1], but=ours)

    # ---- the route, which no planner writes

    @cached_property
    def uses(self) -> dict[str, set[str]]:
        """By route, the kinds of place it uses: those that give what its steps hold and what its requests ask for."""
        gives = {row["name"]: row["module"] for row in self.pools}
        named = {name: [*(r for step in route["step"] for r, *_ in step.get("hold", ())),
                        *(r for bill in route["bill"] for r in bill["units"])] for name, route in self.routes.items()}
        return {name: {gives[r] for r in found} - {"platform"} for name, found in named.items()}

    def chooses(self, facility: dict) -> bool:
        """Whether the route of a facility is the app's to choose: not if its file writes one out, or names one that
        there is not; nor if it has not the shape of a facility, or has a kind of place that the tables do not list.
        Those are the engine's to play or to refuse, as they stand."""
        return facility.get("route") in [None, *filter(None, self.routes)] and not self.misshapen(facility) and (
            kinds(facility) <= {row["kind"] for row in self.forms["module"]})

    def route(self, facility: dict) -> str | None:
        """The route that plays a facility, by the kinds of place it holds: one that uses each of them, and no other. By
        a route that uses a kind it lacks a casualty would be refused; and by one that does not use a place, the engine
        plays on with that place empty and says nothing of it. Of several, the one that it names already comes first,
        and then the standard one. None if none plays it."""
        held = kinds(facility)
        return next((name for name in (facility.get("route", ""), *self.routes) if self.uses[name] == held), None)

    def composed(self, facility: dict) -> dict:
        """A facility with the route that plays it written in it, as a file names one: the standard one by naming none.
        It is given back as it is if there is no such route, or if its route is not the app's to choose."""
        name = self.route(facility) if self.chooses(facility) else None
        if name is None or name == facility.get("route", ""):
            return facility
        return {k: v for k, v in facility.items() if k != "route"} | ({"route": name} if name else {})

    def routed(self, facility: dict, own: bool) -> str:
        """Which route a facility goes by, and why, in one line; "" if none plays it, for that is refused. Of a hand
        case's own facility the route is the owner's to name, and not the app's to choose: one that goes by another than
        its places are played by is refused too, and told so there."""
        if isinstance(facility.get("route"), dict):
            return ("This laydown goes by a route of its own, which its file writes out and the app keeps, so no kind "
                    "of place is added to it or taken away here.")
        if not self.chooses(facility) or (name := self.route(facility)) != facility.get("route", ""):
            return ""
        held = [row["kind"] for row in self.forms["module"] if row["kind"] in kinds(facility)]
        by = words.route(name) + ("" if own else ", which the app chose")
        return f"This laydown goes by {by} because it has {words.listed(f'a {words.KINDS[kind]}' for kind in held)}."

    def addable(self, facility: dict) -> list[str]:
        """The kinds of place that may be added to a facility: each it lacks that a route uses beside all that it
        holds."""
        listed = [row["kind"] for row in self.forms["module"]] if self.chooses(facility) else []
        return [kind for kind in listed if kind not in kinds(facility)
                and any(kinds(facility) | {kind} <= used for used in self.uses.values())]

    def removable(self, facility: dict) -> list[str]:
        """The kinds of place that may be taken away from a facility: each it holds where a route plays what is left.
        Not one it holds two of, which only a file can write and the engine refuses: which is to go is not said."""
        held = [row["kind"] for row in facility["module"]] if self.chooses(facility) else []
        return [kind for kind in sorted({*held}) if held.count(kind) == 1 and {*held} - {kind} in self.uses.values()]

    def blank(self, kind: str) -> dict:
        """A place of a kind with nothing written in it but what it is called: every figure of it is the planner's."""
        row = {"kind": kind}
        for box in self.boxes(kind, ()):
            there = row.setdefault(box.group, {}) if box.group else row
            there[box.path[-1]] = words.KINDS[kind] if box.kind == "text" else None
        return row

    # ---- what a file may hold that no form shows

    def misshapen(self, facility: object) -> list[tuple[str, object, str]]:
        """Where a facility is not made of the tables the forms are drawn from: what of it, what is written there (None
        for nothing), and what the forms take."""
        shape = {"name": (str, "a name"), "module": (list, "a list of places"),
                 "platform": (list, "a list of platforms"), "policy": (dict, "a table of settings")}
        found = {k: at(facility, (k,)) for k in shape}
        bad = [(k, found[k], takes) for k, (kind, takes) in shape.items() if not isinstance(found[k], kind)]
        return bad or [
            *((f"module {n}", row, "a table with its kind") for n, row in enumerate(found["module"], 1)
              if not isinstance(at(row, ("kind",)), str)),
            *((f"platform {n}", row, "a table") for n, row in enumerate(found["platform"], 1)
              if not isinstance(row, dict))]

    def gaps(self, facility: object) -> Iterator[tuple[str, object, str]]:
        """What the forms show and a facility leaves out or writes as no box can show it, told as misshapen tells it."""
        yield from self.misshapen(facility)
        for part in self.parts(facility):
            for box in part.boxes:
                if takes := box.takes(at(facility, box.path)):
                    yield f"{part.name}, {box.name}", at(facility, box.path), takes

    def level(self, casualty: dict) -> dict | None:
        """The level of care a casualty is placed for after surgery, as data/facility.toml's [[need]] rows work it out
        from its needs; None if its needs fit none. Never from its priority, which is another thing."""
        needs = {row["figure"]: casualty.get(row["field"]) for row in self.forms["need"]}
        found = [row for row in self.forms["need"] if all(bool(needs[k]) == want for k, want in row["when"].items())]
        return found[0] if len(found) == 1 else None


def kinds(facility: dict) -> set[str]:
    """The kinds of place that a facility holds."""
    return {row["kind"] for row in facility["module"]}


def unrouted(facility: dict) -> dict:
    """A facility without the route it names, which follows from its places and is no figure of the planner's. One that
    its file writes out stays."""
    return {k: v for k, v in facility.items() if k != "route" or not isinstance(v, str)}


def unlike(before: dict, after: dict) -> list[tuple[Path, object, object]]:
    """What differs between two facilities, as design.differs tells it, but for what is no figure of the planner's: the
    route one of them names, and the name of a place that the other lacks. Such a place is told of as a whole, by its
    kind, and by each figure written in it."""
    return [(path, was, now) for path, was, now in differs(unrouted(before), unrouted(after))
            if not (path[0] == "module" and path[-1] == "name" and None in (was, now))]


def told(boxes: dict[Path, tuple[str, Box | None]], path: Path, values: list) -> tuple[str, list[str]]:
    """A figure in the forms' words, by what its part is called and the box it has there, with each of its values. One
    that no form shows goes by where it stands in the file. A place as a whole, which has no box, is one or none."""
    if path not in boxes:
        return ".".join(map(str, path)), [*map(words.filed, values)]
    part, box = boxes[path]
    if not box:
        return part, ["none" if value is None else "one" for value in values]
    return f"{part}, {box.name}", [*map(box.written, values)]


def typed(value: object) -> object:
    """What is written in a box or a cell, just as it is written: a whole number as one, whatever else is written as
    it is, and nothing rounded or cut to what the engine takes, which is the engine's to refuse."""
    return int(Fraction(str(value))) if isinstance(value, float) and value.is_integer() else value


def read(cell: object) -> object:
    """What is written in a cell for a figure, which a grid hands over as text: the number, by the same rule and to its
    last digit; None for a blank; and what is no number, or is one that would be rounded to be held, as it stands."""
    text = "" if cell is None else str(cell).strip()
    bare = text.replace(",", "")
    with suppress(ValueError):  # of more digits than Python reads
        if NUMBER.fullmatch(text) and isfinite(near := float(bare)):
            exact = Fraction(bare)
            if exact.denominator == 1:
                return int(exact)
            if exact == Fraction(str(near)):
                return near
    return text or None


def own(part: dict) -> str:
    """The planner's own name for a place or a platform, if it has one that can be shown."""
    name = part.get("name")
    return name if isinstance(name, str) and name.strip() and name.isprintable() else ""


def chosen(form: dict, name: str, check: dict) -> dict[str, object]:
    """The values a field may be, by their words. A field that says which other kinds of place a place gives care for
    is told as the levels of care it gives, its own among them."""
    if name == form.get("also"):
        return {words.listed(words.LEVELS[kind] for kind in [form["kind"], *value]): value
                for value in check.get("among", ())}
    return {words.CHOICES.get(value, value) if isinstance(value, str) else words.written(value): value
            for value in check.get("among", ())}
