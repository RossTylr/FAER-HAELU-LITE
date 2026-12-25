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
from planner.catalogue import BIGGEST, Box, Catalogue, Part
from planner.design import Path, at
from planner.words import count, listed, number, written

TABLE = tomllib.loads(File(__file__).with_name("messages.toml").read_text(encoding="utf-8"))
SLOT = re.compile(r"{(\w+):?(\w*)}")  # what follows the colon names another figure, or a field: {wrote:settle}
FILE = {"world": "the case", "facility": "the laydown"}  # the engine's labels for what is no part of a laydown


@dataclass(frozen=True)
class Told:
    """One refusal, told."""

    words: str  # what the engine said, word for word; "" for what the app refuses before the engine plays it
    sentence: str = ""  # the same to a planner; "" if the table has nothing for it
    about: tuple[Path, ...] = ()  # the figures of the laydown it is about
    casualty: str = ""  # the casualty it names, if it names one: the laydown and the casualties decide it together


class Unfilled(LookupError):
    """There is nothing in this input that a slot speaks of, so the row it is in does not fit."""


def sure(found: object, slot: str) -> object:
    """What was found for a slot, if anything was."""
    if not found:
        raise Unfilled(slot)
    return found


def explain(said: str, raw: dict, catalogue: Catalogue) -> Told:
    """What the engine said of an input, for a planner to read."""
    for row in TABLE["refusal"]:
        if found := re.fullmatch(row["says"], said, re.DOTALL):
            slots = Slots(found.groupdict(), raw, catalogue, row.get("figure", ""))
            try:
                return Told(said, SLOT.sub(slots.fill, row["sentence"]), slots.about(row.get("about")),
                            found.groupdict().get("id") or "")
            except Unfilled:
                continue
    return Told(said, casualty=next((str(c.get("id")) for c in people(raw) if said.startswith(f"{c.get('id')} ")), ""))


def large(raw: dict, catalogue: Catalogue) -> Told | None:
    """The first figure of an input that is over the engine's last minute, told as a refusal is; None if there is none.
    The engine refuses none: it plays to that minute and stops there, with the run still going."""
    found = [(f"{part.name}, {box.name}", at(raw["facility"], box.path), (box.path,))
             for part, box in boxes(raw["facility"], catalogue)]
    found += [(f"Casualty {who}, {words.CASUALTY.get(field, field)}", value, ())
              for who, c in zip(called(raw), people(raw)) for field, value in c.items()]
    for figure, value, about in found:
        if type(value) is int and value > BIGGEST:
            return Told("", f"{figure}: the model takes no figure over {number(BIGGEST)}. You wrote {number(value)}.",
                        about)
    return None


def boxes(facility: dict, catalogue: Catalogue) -> list[tuple[Part, Box]]:
    """Every box of a laydown, each with the part it is of."""
    return [(part, box) for part in catalogue.parts(facility) for box in part.boxes]


def people(raw: dict) -> list[dict]:
    """The casualties of an input that are written as tables."""
    given = raw.get("casualty")
    return [c for c in given if isinstance(c, dict)] if isinstance(given, list) else []


def called(raw: dict) -> list[str]:
    """What each of them goes by: its id, or, if it has none yet, where it stands in the list."""
    return [written(c["id"]) if "id" in c else f"number {n} in the list" for n, c in enumerate(people(raw), 1)]


class Slots:
    """What fills the slots of one row's sentence: a part of the engine's words, or what fills() has by the slot's name.
    planner/messages.toml says what each is."""

    def __init__(self, said: dict[str, str | None], raw: dict, catalogue: Catalogue, figure: str) -> None:
        self.said, self.raw, self.catalogue, self.figure = said, raw, catalogue, figure
        self.facility = raw["facility"] if isinstance(raw.get("facility"), dict) else {}
        self.boxes, self.people = boxes(self.facility, catalogue), people(raw)

    def fill(self, slot: re.Match) -> str:
        """What fills one slot."""
        name, of = slot.groups()
        return sure(self.said[name] if name in self.said else self.fills()[name](of), name)

    def fills(self) -> dict[str, Callable[[str], str]]:
        """What fills each slot that is no part of the engine's words, from what follows the colon in it."""
        facility, forms = self.facility, self.catalogue.forms
        return {
            # a figure of the laydown
            "place": lambda of: self.box(of)[0].name,
            "name": lambda of: self.box(of)[1].name,
            "wrote": lambda of: self.wrote(self.box(of)[1]),
            "scale": lambda of: str(self.box(of)[1].scale),
            "fits": lambda of: listed(str(n) for n in range(1, 1 + self.box(of)[1].scale) if self.box(of)[1].scale % n == 0),
            "choices": lambda of: "; ".join(self.box(of)[1].choices),
            "setting": lambda of: written(at(facility, ("policy", of))),
            "called": lambda _: written(facility.get("name")),
            # its places
            "kinds": lambda _: listed(count(row["count"], kind(row["kind"])) for row in forms["module"]),
            "here": lambda _: listed(count(n, kind(k)) for k, n in self.places.items()),
            "strange": lambda _: listed(k for k in self.places if not self.catalogue.form(k)["fields"]),
            "twice": lambda _: listed(kind(k) for k, n in self.places.items() if n > 1),
            "platforms": lambda _: count(len(facility["platform"]), "platform") if isinstance(
                facility.get("platform"), list) else written(facility.get("platform")),
            # the file
            "part": lambda _: self.table()[0],
            "there": lambda _: written(self.table()[1]),
            "lacks": lambda _: self.lacks(),
            # the casualties
            "casualty": lambda of: written(self.person().get(of)),
            "minutes": self.minutes,
            "level": lambda _: words.care([self.care()["kind"]]),
            "needed": lambda _: self.minutes(self.care()["field"]),
            "seat": lambda _: f"platform.places.{self.care()['place']}",
            "needs": lambda _: listed(f"{self.minutes(n['field'])} of {words.care([n['kind']])}" for n in forms["need"]),
            "gives": lambda _: listed(f"{part.name}, {box.name}: {self.wrote(box)}" for part, box in self.carers),
            "equipment": lambda _: listed(box.name for box in self.ventilators),
            "has": lambda _: listed(map(self.has, self.ventilators)),
            "field": lambda _: words.CASUALTY.get(self.column(), self.column()),
            "each": lambda _: self.each(self.column()),
            "rows": lambda _: self.rows(),
            "same": lambda _: listed(who for who, n in Counter(
                written(c.get("id")) for c in self.people).items() if n > 1),
        }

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
        name = sure(of or SLOT.sub(self.fill, self.figure) or self.said.get("figure"), "figure")
        found = (m.expand(row["field"]) for row in TABLE["called"] if (m := re.fullmatch(row["says"], name)))
        return next(found, name)

    def box(self, of: str) -> tuple[Part, Box]:
        name = self.dotted(of)
        return sure([(part, box) for part, box in self.boxes if name in (box.called, box.field)], name)[0]

    def wrote(self, box: Box) -> str:
        return box.written(at(self.facility, box.path))

    # ---- the places, and the file

    @cached_property
    def places(self) -> Counter:
        """How many places of each kind the laydown writes."""
        rows = self.facility.get("module")
        return Counter(written(row.get("kind")) if isinstance(row, dict) else written(row)
                       for row in (rows if isinstance(rows, list) else [rows]))

    def table(self) -> tuple[str, object]:
        """What the table of the file that the engine names is called, and what is written there."""
        label = self.said["label"]
        rows = {part.kind: (part.name, at(self.facility, box.path[:2])) for part, box in self.boxes}
        for of, (name, row) in rows.items():
            for field, check in self.catalogue.form(of).get("check", {}).items():
                if check.get("label") == label:
                    return f"{name}, {words.GROUPS.get(field, field)}", row.get(field)
        there = {"world": self.raw, "facility": self.raw.get("facility"), "policy": self.facility.get("policy")}
        return rows.get(label) or (FILE.get(label, label), there.get(label))

    def gaps(self) -> tuple[list[str], list[str]]:
        """The fields the engine says are left out, and those it does not read."""
        return tuple(re.findall(r"'([^']+)'", self.said[k] or "") for k in ("missing", "extra"))

    def lacks(self) -> str:
        missing, extra = (listed(map(self.plainly, found)) if found else "" for found in self.gaps())
        bare = "the file leaves out" if self.said.get("label") else "nothing is written for"  # which a blank cell is
        return " and ".join(filter(None, [f"{bare} {missing}" if missing else "",
                                          f"the engine does not read {extra}" if extra else ""]))

    def plainly(self, field: str) -> str:
        """A field as the forms or the casualty list call it, or as it is written."""
        label = self.said.get("label")
        found = (box.name for _, box in self.boxes if box.field == f"{label}.{field}")
        return next(found, field) if label else words.CASUALTY.get(field, field)

    # ---- the casualties

    def person(self) -> dict:
        return sure([c for c in self.people if c.get("id") == self.said.get("id")], "id")[0]

    def care(self) -> dict:
        """The level of care the casualty the refusal names is placed for."""
        return sure(self.catalogue.level(self.person()), "level")

    def minutes(self, field: str) -> str:
        n = self.person().get(field)
        return f"{written(n)} minute{'' if n == 1 else 's'}"

    @cached_property
    def carers(self) -> list[tuple[Part, Box]]:
        """The places that give a level of care, each with the box that says which."""
        return [(part, box) for part, box in self.boxes
                if box.field == f"{part.kind}.{self.catalogue.form(part.kind).get('also')}"]

    @cached_property
    def ventilators(self) -> list[Box]:
        """The counts of what a ventilated casualty needs the facility to have."""
        needed = {row["name"] for row in self.catalogue.pools if row.get("ventilated")}
        return [box for _, box in self.boxes if box.counts in needed]

    def has(self, box: Box) -> str:
        n, name = at(self.facility, box.path), words.RESOURCES.get(box.counts, box.counts)
        return count(n, name) if type(n) is int else f"{name} {written(n)}"

    def column(self) -> str:
        """The field of a casualty that the refusal is about."""
        of, _, field = self.dotted("").partition(".")
        return sure(of == "casualty" and field, field)

    def each(self, field: str) -> str:
        """What is written in a field for each casualty that the engine refuses it of."""
        least = self.said.get("least")

        def fits(v: object) -> bool:
            if least is not None:
                return type(v) is int and v >= int(least)
            named = isinstance(v, str) and bool(v.strip()) and v.isprintable()
            return named and (field != "id" or bool(re.fullmatch("[A-Za-z0-9_.-]{1,64}", v)))

        wrong = [f"{written(c[field])} for casualty {written(c.get('id')) if field != 'id' else n}"
                 for n, c in enumerate(self.people, 1) if field in c and not fits(c[field])]
        return listed(wrong) if wrong else ""

    def rows(self) -> str:
        """The casualties that leave out, or write beside, the very fields the engine names of the first of them."""
        missing, extra = self.gaps()
        who = [name for name, c in zip(called(self.raw), self.people)
               if not {*missing} & c.keys() and {*extra} <= c.keys()]
        return f"{'Casualty' if len(who) == 1 else 'Casualties'} {listed(who)}"


def kind(name: str) -> str:
    """What a kind of place is called."""
    return words.KINDS.get(name, name)
