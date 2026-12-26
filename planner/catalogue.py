"""The figures a planner may set, read from the tables the engine checks a facility by. Pure: tables in, forms out.

data/facility.toml says which kinds of place a facility may hold, which fields each carries and how each is written;
data/pools.toml says which of them counts what, and how many points of staff time one person gives. Neither a kind of
place nor a field of one is named here, so one added to those tables appears in the forms, under its own raw name if
words.py has no other for it. The first says how the policy is written too, but not which of its settings a planner may
change: those are listed below.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import suppress
from dataclasses import dataclass, field
from fractions import Fraction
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


@dataclass(frozen=True)
class Catalogue:
    """The two tables, and what follows from them for any facility."""

    forms: dict  # data/facility.toml
    pools: list[dict]  # the rows of data/pools.toml

    @property
    def measured(self) -> set[str]:
        """The resources no request waits for (ruling R18)."""
        return {row["name"] for row in self.pools if row.get("measured")}

    @property
    def staff(self) -> tuple[str, str]:
        """The staff a casualty can wait for, and those nobody waits for: see words.staffing."""
        return words.staffing({row["name"]: row["scale"] for row in self.pools}, self.measured)

    @property
    def moot(self) -> set[Path]:
        """The settings of the policy that change nothing in a run, as the tables stand. Admission after surgery is one
        while no casualty waits for any staff, for it says how many of them are asked for and nothing else. Each is told
        in words: no box is offered for it, and no run differs from another by it."""
        return set() if self.staff[0] else {("policy", "admission")}

    def form(self, kind: str) -> dict:
        """How a part of this kind is written. A kind the tables do not have has no fields to show."""
        by = {row["kind"]: row for row in self.forms["module"]} | {"platform": self.forms["platform"], "policy": POLICY}
        return by.get(kind, {"fields": ""})

    def parts(self, facility: dict) -> list[Part]:
        """The parts of a facility in turn, each with its boxes. None if it does not have the shape of one."""
        if self.misshapen(facility):
            return []
        found = [(row["kind"], row, ("module", n)) for n, row in enumerate(facility["module"])]
        found += [("platform", row, ("platform", n)) for n, row in enumerate(facility["platform"])]
        found += [("policy", {}, ("policy",))]
        return [Part(kind, own(row) or words.KINDS[kind], self.boxes(kind, path)) for kind, row, path in found]

    def changes(self, before: dict, after: dict) -> list[tuple[str, list[str]]]:
        """The figures that differ between two facilities, in the forms' words: which, with what it was and what it is
        now. One that is nothing now goes by the place it stood in."""
        then, here = ({box.path: (part.name, box) for part in self.parts(one) for box in part.boxes}
                      for one in (before, after))
        return [told(then if now is None else here, path, [was, now]) for path, was, now in differs(before, after)]

    def beside(self, facilities: list[dict]) -> tuple[list[tuple[str, list[str]]], int]:
        """Several facilities side by side: each figure that is not the same in all of them, in the forms' words, with
        what it is in each; and how many of the forms' figures are the same in all. What a facility, a place or a
        platform is called is no figure, and changes nothing in a run: one goes by each name it has. Nor is a setting
        that is moot. Places are matched by kind, in whatever order each file writes them, and two that are called alike
        are told apart by it."""
        def counts(path: Path) -> bool:
            return path[-1] != "name" and path not in self.moot

        alike = [one | {"name": "", "module": sorted(one["module"], key=lambda row: row["kind"])} for one in facilities]
        parts = [part for one in alike for part in self.parts(one) if part.boxes]
        names = {kind: [part.name for part in parts if part.kind == kind] for kind in {part.kind for part in parts}}
        called = words.together(names, words.KINDS)
        boxes = {box.path: (called[part.kind], box) for part in reversed(parts) for box in part.boxes
                 if counts(box.path)}
        paths = dict.fromkeys(path for one in alike[1:] for path, *_ in differs(alike[0], one) if counts(path))
        found = [told(boxes, path, [at(one, path) for one in alike]) for path in paths]
        return found, len(boxes.keys() - paths.keys())

    def boxes(self, kind: str, path: Path) -> list[Box]:
        """A box to each field of a part, or, where the field is a table, to each figure of the table."""
        form, out = self.form(kind), []
        counted = {".".join(row["field"]): row for row in self.pools if row["module"] == kind}
        drawn = {name: row["scale"] for row in self.pools for name in row.get("drawn", ())}
        for name in form["fields"].split():
            check = form.get("check", {}).get(name, {})
            shape = "choice" if "among" in check else "text" if check.keys() == {"label"} else "number"
            for key in check["keys"].split() if "keys" in check else [""] if name != "kind" else []:
                dotted, last = f"{name}.{key}" if key else name, key or name
                pool = counted.get(dotted, {"counts": dotted, "name": "", "scale": drawn.get(last, 1)})
                called = pool["counts"] if dotted in counted else check["label"] if shape == "text" else last
                out.append(Box((*path, name, key) if key else (*path, name), f"{kind}.{dotted}",
                               words.figure(pool["counts"], pool["scale"], self.measured), called,
                               name if key else "", shape, chosen(form, name, check), pool["name"], pool["scale"]))
        return out

    def facts(self, facility: dict) -> list[str]:
        """The settings of the policy that no box is offered for, each told as what it does: those that are not the
        planner's to change, and those that are moot. A route the facility carries is told of first."""
        ours = [name for name in POLICY["fields"].split() if ("policy", name) not in self.moot]
        return words.settings(facility, self.staff[1], but=ours)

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


def told(boxes: dict[Path, tuple[str, Box]], path: Path, values: list) -> tuple[str, list[str]]:
    """A figure in the forms' words, by what its part is called and the box it has there, with each of its values. One
    that no form shows goes by where it stands in the file."""
    if path not in boxes:
        return ".".join(map(str, path)), [*map(words.filed, values)]
    part, box = boxes[path]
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
