"""The figures a planner may set, read from the tables the engine checks a facility by. Pure: tables in, forms out.

data/facility.toml says which kinds of place a facility may hold, which fields each carries and how each is written;
data/pools.toml says which of them counts what, and how many points of staff time one person gives. Neither a kind of
place nor a field of one is named here, so one added to those tables appears in the forms, under its own raw name if
words.py has no other for it. The policy is in neither table, so what may be set of it is listed below.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import suppress
from dataclasses import dataclass, field
from fractions import Fraction
from itertools import pairwise
from math import isfinite
import re

from planner import words
from planner.design import Path, at, differs
from planner.tomlio import same

# A number as a planner writes one: 1440, 1,440 or 1.5, and not 1_5, 1,5 or 0,500, each of which may be meant for another
NUMBER = re.compile(r"[+-]?(\d+|[1-9]\d{0,2}(,\d{3})+)(\.\d*)?(e[+-]?\d{1,3})?", re.ASCII | re.IGNORECASE)
BIGGEST = 10**9  # the greatest figure a box or a cell takes: the last minute the engine plays to (engine/case.py, FAR)
# The settings of the policy a planner may change, and for a choice the values the engine plays. Every other setting is
# told in words: the engine plays one value of it, or, for who goes first, the owner has ruled (HC-12).
POLICY = {"fit_to_move_min": (), "admission": ("coverage", "packaging_margin"), "ward_nurse_points": (),
          "nonvent_packaging_points": ()}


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

    def holds(self, value: object) -> bool:
        """Whether a box can show this value as it is. Whether the engine plays it is the engine's to say."""
        if self.kind == "number":
            return type(value) is int and 0 <= value <= BIGGEST
        if self.kind == "text":
            return isinstance(value, str) and not {"\n", "\r"} & {*value}
        return any(same(value, choice) for choice in self.choices.values())

    @property
    def takes(self) -> str:
        """What a box holds, in words."""
        return {"number": f"a whole number from 0 to {words.number(BIGGEST)}", "text": "one line of text"}.get(
            self.kind, f"one of these: {'; '.join(self.choices)}")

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

    def form(self, kind: str) -> dict:
        """How a part of this kind is written. A kind the tables do not have has no fields to show."""
        if kind == "policy":
            return {"fields": " ".join(POLICY), "check": {k: {"among": v} for k, v in POLICY.items() if v}}
        found = {row["kind"]: row for row in self.forms["module"]} | {"platform": self.forms["platform"]}
        return found.get(kind, {"fields": ""})

    def parts(self, facility: dict) -> list[Part]:
        """The parts of a facility in turn, each with its boxes. None if it does not have the shape of one."""
        if self.misshapen(facility):
            return []
        found = [(row["kind"], row, ("module", n)) for n, row in enumerate(facility["module"])]
        found += [("platform", row, ("platform", n)) for n, row in enumerate(facility["platform"])]
        found += [("policy", {}, ("policy",))]
        return [Part(kind, own(row) or words.KINDS.get(kind, kind), self.boxes(kind, path))
                for kind, row, path in found]

    def changes(self, before: dict, after: dict) -> list[tuple[str, str, str]]:
        """The figures that differ between two facilities, in the forms' words: which, what it was, what it is now. A
        figure no form shows goes by where it stands in the file."""
        boxes = {box.path: (part, box) for each in (before, after) for part in self.parts(each) for box in part.boxes}
        out = []
        for d in differs(before, after):
            part, box = boxes.get(d.path, (None, None))
            tell = box.written if box else words.written
            out.append((f"{part.name}, {box.name}" if box else ".".join(map(str, d.path)), tell(d.was), tell(d.now)))
        return out

    def beside(self, facilities: list[dict]) -> tuple[list[tuple[str, list[str]]], int]:
        """Several facilities side by side: each figure that is not the same in all of them, in the forms' words, with
        what it is in each; and how many of the forms' figures are the same in all. What a facility, a place or a
        platform is called is no figure, and changes nothing in a run: one goes by each name it has. Places are matched
        by kind, in whatever order each file writes them, and two that are called alike are told apart by it."""
        alike = [one | {"name": "", "module": sorted(one["module"], key=lambda row: row["kind"])} for one in facilities]
        boxes = {box.path: (part, box) for one in reversed(alike) for part in self.parts(one) for box in part.boxes
                 if box.path[-1] != "name"}
        paths = dict.fromkeys(d.path for other in alike[1:] for d in differs(alike[0], other) if d.path[-1] != "name")
        called, out = words.together({kind: [part.name for one in alike for part in self.parts(one) if part.kind == kind]
                                      for kind in {part.kind for part, _ in boxes.values()}}, words.KINDS), []
        for path in paths:
            part, box = boxes.get(path, (None, None))
            tell = box.written if box else words.written
            out.append((f"{called[part.kind]}, {box.name}" if box else ".".join(map(str, path)),
                        [tell(at(one, path)) for one in alike]))
        return out, len(boxes.keys() - paths.keys())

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
        """The settings of the policy that are not the planner's to change, each told as what it does."""
        return [words.setting(k, v, self.measured) for k, v in facility["policy"].items() if k not in POLICY]

    def misshapen(self, facility: object) -> list[tuple[str, object, str]]:
        """Where a facility is not made of the tables the forms are drawn from: what of it, what is written there (None
        for nothing), and what the forms take."""
        shape = {"name": (str, "a name"), "module": (list, "a list of places"),
                 "platform": (list, "a list of platforms"), "policy": (dict, "a table of settings")}
        found = facility if isinstance(facility, dict) else {}
        bad = [(k, found.get(k), takes) for k, (kind, takes) in shape.items() if not isinstance(found.get(k), kind)]
        if bad:
            return bad
        bad = [(f"module {n + 1}", row, "a table with its kind") for n, row in enumerate(facility["module"])
               if not isinstance(row, dict) or not isinstance(row.get("kind"), str)]
        return bad + [(f"platform {n + 1}", row, "a table") for n, row in enumerate(facility["platform"])
                      if not isinstance(row, dict)]

    def gaps(self, facility: object) -> Iterator[tuple[str, object, str]]:
        """What the forms show and a facility leaves out or writes as no box can show it, told as misshapen tells it."""
        yield from self.misshapen(facility)
        for part in self.parts(facility):
            for box in part.boxes:
                if not box.holds(at(facility, box.path)):
                    yield f"{part.name}, {box.name}", at(facility, box.path), box.takes

    def unfit(self, facility: dict) -> list[Path]:
        """The figures of staff time that do not fit together by data/facility.toml's [[figure]] rows: one worth more
        points than a person gives, or two of a figure that has to rise, the second worth less than the first."""
        boxes, out = {box.called: box for part in self.parts(facility) for box in part.boxes}, []
        ratios = {row.get("ratios") for row in self.forms["module"]}
        for row in self.forms["figure"]:
            items = [(boxes[k], at(facility, boxes[k].path)) for k in row["items"] if k in boxes]
            worth = [(b.path, b.scale / n if b.group in ratios and n else n, b.scale)
                     for b, n in items if type(n) is int]
            out += [path for path, points, most in worth if points > most]
            if row.get("rising"):
                out += [path for one, other in pairwise(worth) if other[1] < one[1] for path in (one[0], other[0])]
        return out

    def level(self, casualty: dict) -> dict | None:
        """The level of care a casualty is placed for after surgery, as data/facility.toml's [[need]] rows work it out
        from its needs; None if its needs fit none. Never from its priority, which is another thing."""
        needs = {row["figure"]: casualty.get(row["field"]) for row in self.forms["need"]}
        found = [row for row in self.forms["need"] if all(bool(needs[k]) == want for k, want in row["when"].items())]
        return found[0] if len(found) == 1 else None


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
        return {words.care([form["kind"], *value]): value for value in check.get("among", ())}
    return {words.CHOICES.get(value, value) if isinstance(value, str) else words.written(value): value
            for value in check.get("among", ())}
