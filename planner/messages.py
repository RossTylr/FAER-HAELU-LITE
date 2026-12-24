"""What the engine refuses, told to a planner beside the engine's own words. Pure: words and an input in, words out.

planner/messages.toml is the table: the engine's words as a pattern, the figures they are about, and the sentence. What
fills a sentence is read here from the laydown and the casualties the engine refused, and from the catalogue. The
engine's refusal is the authority. Nothing here decides whether an input can be played, and a refusal the table does not
know is told by its own words alone.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path as File
import re
import tomllib

from planner import words
from planner.catalogue import Box, Catalogue, Part
from planner.design import Path, at
from planner.words import count, listed, written

TABLE = tomllib.loads(File(__file__).with_name("messages.toml").read_text(encoding="utf-8"))
FILE = {"world": "the case", "facility": "the laydown"}  # the engine's labels for what is no part of a laydown


@dataclass(frozen=True)
class Told:
    """One refusal, told."""

    words: str  # what the engine said, word for word
    sentence: str = ""  # the same to a planner; "" if the table has nothing for it
    about: tuple[Path, ...] = ()  # the figures of the laydown it is about
    casualty: str = ""  # the casualty it names, if it names one: the laydown and the casualties decide it together


class Unfilled(LookupError):
    """There is nothing in this input that a slot speaks of, so the row it is in does not fit."""


def explain(said: str, raw: dict, catalogue: Catalogue) -> Told:
    """What the engine said of an input, for a planner to read."""
    for row in TABLE["refusal"]:
        if found := re.fullmatch(row["says"], said, re.DOTALL):
            slots = Slots(found.groupdict(), raw, catalogue, row.get("figure", ""))
            try:
                return Told(said, row["sentence"].format_map(slots), slots.about(row.get("about")),
                            found.groupdict().get("id") or "")
            except Unfilled:
                continue
    return Told(said, casualty=next((str(c.get("id")) for c in people(raw) if said.startswith(f"{c.get('id')} ")), ""))


def people(raw: dict) -> list[dict]:
    """The casualties of an input that are written as tables."""
    given = raw.get("casualty")
    return [c for c in given if isinstance(c, dict)] if isinstance(given, list) else []


@dataclass(frozen=True)
class Slot:
    """A slot of a sentence. What follows a colon in it names another figure, or a field: {wrote:settle}."""

    fill: Callable[[str], str]

    def __format__(self, of: str) -> str:
        return self.fill(of)


class Slots:
    """What fills the slots of one row's sentence. planner/messages.toml says what each slot is; each is a method here,
    or a part of the engine's words."""

    def __init__(self, said: dict[str, str | None], raw: dict, catalogue: Catalogue, figure: str) -> None:
        self.said, self.raw, self.catalogue, self.figure = said, raw, catalogue, figure
        self.facility = raw["facility"] if isinstance(raw.get("facility"), dict) else {}
        self.parts, self.people = catalogue.parts(self.facility), people(raw)

    def __getitem__(self, name: str) -> Slot:
        if name in self.said:
            return Slot(lambda _: self.said[name] or "")
        return Slot(getattr(self, name))

    def about(self, which: str | None) -> tuple[Path, ...]:
        """Where the figures that a refusal is about stand in the laydown."""
        if which == "unfit":
            return tuple(dict.fromkeys(self.catalogue.unfit(self.facility)))
        if which == "care":
            return tuple(box.path for _, box in self.carers)
        if which == "ventilation":
            return tuple(box.path for box in self.ventilators if not at(self.facility, box.path))
        try:
            return (self.box("")[1].path,)
        except Unfilled:
            return ()

    # ---- a figure of the laydown

    def dotted(self, of: str) -> str:
        """The catalogue's name for what the engine calls a figure, if the table has one, or the engine's own."""
        name = of or self.figure.format_map(self) or self.said.get("figure")
        if not name:
            raise Unfilled("figure")
        found = (m.expand(row["field"]) for row in TABLE["called"] if (m := re.fullmatch(row["says"], name)))
        return next(found, name)

    def box(self, of: str) -> tuple[Part, Box]:
        name = self.dotted(of)
        for part in self.parts:
            for box in part.boxes:
                if name in (box.called, box.field):
                    return part, box
        raise Unfilled(name)

    def place(self, of: str) -> str:
        return self.box(of)[0].name

    def name(self, of: str) -> str:
        return self.box(of)[1].name

    def wrote(self, of: str) -> str:
        box = self.box(of)[1]
        return box.written(at(self.facility, box.path))

    def scale(self, of: str) -> str:
        return str(self.box(of)[1].scale)

    def fits(self, of: str) -> str:
        scale = self.box(of)[1].scale
        return listed(str(n) for n in range(1, scale + 1) if scale % n == 0)

    def choices(self, of: str) -> str:
        choices = self.box(of)[1].choices
        if not choices:
            raise Unfilled(of)
        return "; ".join(choices)

    def setting(self, of: str) -> str:
        return written(at(self.facility, ("policy", of)))

    def called(self, _: str) -> str:
        return written(self.facility.get("name"))

    # ---- the places

    def kinds(self, _: str) -> str:
        return listed(count(row["count"], words.KINDS.get(row["kind"], row["kind"]))
                      for row in self.catalogue.forms["module"])

    @cached_property
    def places(self) -> Counter:
        """How many places of each kind the laydown writes."""
        rows = self.facility.get("module")
        return Counter(written(row.get("kind")) if isinstance(row, dict) else written(row)
                       for row in (rows if isinstance(rows, list) else [rows]))

    def here(self, _: str) -> str:
        return listed(count(n, words.KINDS.get(kind, kind)) for kind, n in self.places.items())

    def strange(self, _: str) -> str:
        return listed(kind for kind in self.places if not self.catalogue.form(kind)["fields"])

    def twice(self, _: str) -> str:
        return listed(words.KINDS.get(kind, kind) for kind, n in self.places.items() if n > 1)

    def platforms(self, _: str) -> str:
        rows = self.facility.get("platform")
        return count(len(rows), "platform") if isinstance(rows, list) else written(rows)

    # ---- the file

    def table(self, label: str) -> tuple[str, object]:
        """What a table of the file is called, and what is written there, from the engine's label for it."""
        rows = {part.kind: (part.name, at(self.facility, part.boxes[0].path[:2])) for part in self.parts if part.boxes}
        for kind, (name, row) in rows.items():
            for field, check in self.catalogue.form(kind).get("check", {}).items():
                if check.get("label") == label:
                    return f"{name}, {words.GROUPS.get(field, field)}", row.get(field)
        there = {"world": self.raw, "facility": self.raw.get("facility"), "policy": self.facility.get("policy")}
        return rows.get(label) or (FILE.get(label, label), there.get(label))

    def part(self, _: str) -> str:
        return self.table(self.said["label"])[0]

    def there(self, _: str) -> str:
        return written(self.table(self.said["label"])[1])

    def gaps(self) -> tuple[list[str], list[str]]:
        """The fields the engine says are left out, and those it does not read."""
        return tuple(re.findall(r"'([^']+)'", self.said[k] or "") for k in ("missing", "extra"))

    def lacks(self, _: str) -> str:
        missing, extra = (listed(map(self.plainly, found)) if found else "" for found in self.gaps())
        bare = "the file leaves out" if self.said.get("label") else "nothing is written for"  # which a blank cell is
        return " and ".join(filter(None, [f"{bare} {missing}" if missing else "",
                                          f"the engine does not read {extra}" if extra else ""]))

    def plainly(self, field: str) -> str:
        """A field as the forms or the casualty list call it, or as it is written."""
        label = self.said.get("label")
        found = (box.name for part in self.parts for box in part.boxes if box.field == f"{label}.{field}")
        return next(found, field) if label else words.CASUALTY.get(field, field)

    # ---- the casualties

    def person(self) -> dict:
        found = [c for c in self.people if c.get("id") == self.said.get("id")]
        if not found:
            raise Unfilled("id")
        return found[0]

    def casualty(self, field: str) -> str:
        return written(self.person().get(field))

    def care(self) -> dict:
        """The level of care the casualty the refusal names is placed for."""
        found = self.catalogue.level(self.person())
        if not found:
            raise Unfilled("level")
        return found

    def level(self, _: str) -> str:
        return words.care([self.care()["kind"]])

    def needed(self, _: str) -> str:
        return self.minutes(self.care()["field"])

    def minutes(self, field: str) -> str:
        n = self.person().get(field)
        return f"{written(n)} minute{'' if n == 1 else 's'}"

    def seat(self, _: str) -> str:
        return f"platform.places.{self.care()['place']}"

    def needs(self, _: str) -> str:
        return listed(f"{self.minutes(row['field'])} of {words.care([row['kind']])}"
                      for row in self.catalogue.forms["need"])

    @cached_property
    def carers(self) -> list[tuple[Part, Box]]:
        """The places that give a level of care, each with the box that says which."""
        return [(part, box) for part in self.parts for box in part.boxes
                if box.field == f"{part.kind}.{self.catalogue.form(part.kind).get('also')}"]

    def gives(self, _: str) -> str:
        return listed(f"{part.name}, {box.name}: {box.written(at(self.facility, box.path))}"
                      for part, box in self.carers)

    @cached_property
    def ventilators(self) -> list[Box]:
        """The counts of what a ventilated casualty needs the facility to have."""
        needed = {row["name"] for row in self.catalogue.pools if row.get("ventilated")}
        return [box for part in self.parts for box in part.boxes if box.counts in needed]

    def equipment(self, _: str) -> str:
        return listed(box.name for box in self.ventilators)

    def has(self, _: str) -> str:
        found = [(at(self.facility, box.path), words.RESOURCES.get(box.counts, box.counts)) for box in self.ventilators]
        return listed(count(n, name) if type(n) is int else f"{name} {written(n)}" for n, name in found)

    def column(self) -> str:
        """The field of a casualty that the refusal is about."""
        kind, _, field = self.dotted("").partition(".")
        if kind != "casualty":
            raise Unfilled(field)
        return field

    def field(self, _: str) -> str:
        return words.CASUALTY.get(self.column(), self.column())

    def each(self, _: str) -> str:
        field, least = self.column(), self.said.get("least")

        def fits(v: object) -> bool:
            if least is not None:
                return type(v) is int and v >= int(least)
            named = isinstance(v, str) and bool(v.strip()) and v.isprintable()
            return named and (field != "id" or bool(re.fullmatch("[A-Za-z0-9_.-]{1,64}", v)))

        wrong = [f"{written(c[field])} for casualty {written(c.get('id')) if field != 'id' else n + 1}"
                 for n, c in enumerate(self.people) if field in c and not fits(c[field])]
        if not wrong:
            raise Unfilled(field)
        return listed(wrong)

    def rows(self, _: str) -> str:
        """The casualties that leave out, or write beside, the very fields the engine names of the first of them."""
        missing, extra = self.gaps()
        who = [written(c["id"]) if "id" in c else f"number {n + 1} in the list" for n, c in enumerate(self.people)
               if not {*missing} & c.keys() and {*extra} <= c.keys()]
        return f"{'Casualty' if len(who) == 1 else 'Casualties'} {listed(who)}"

    def same(self, _: str) -> str:
        return listed(who for who, n in Counter(written(c.get("id")) for c in self.people).items() if n > 1)
