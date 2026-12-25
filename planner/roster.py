"""A list of casualties as a grid shows it: its columns, its cells, and back to rows. Pure: rows in, cells out.

A cell holds text, a whole number or a choice, or nothing. A blank cell becomes a field that is left out of the row, for
the engine to refuse: nothing is filled in here. The columns are the fields the engine reads of a casualty
(engine/contract.py, read_casualties), by the names words.py has for them, and one for each level of care that
data/facility.toml's [[need]] rows know.
"""

from __future__ import annotations

from collections.abc import Iterator

from planner import design, stream, words
from planner.catalogue import BIGGEST, Catalogue, read
from planner.stream import PRIORITIES

YES = {"yes": True, "no": False}
NO = {value: word for word, value in YES.items()}
CHOICES = {"priority": PRIORITIES, "arrives_resuscitated": tuple(YES), "ventilated_after_surgery": tuple(YES)}
TEXT = ("id", "type")  # every field that is neither of these nor a choice is a whole number of minutes
# The engine plays no resuscitation, so every casualty arrives resuscitated: said in words, and given to each row. It is
# a column of the grid only when a row of the list says otherwise.
GIVEN = {"arrives_resuscitated": True}
LEVEL = "level of care"  # the one column that is worked out and not written
UNSAID = "not known yet"  # of a casualty whose needs are not all written
NONE = "none"  # of one whose needs fit no level


def called(field: str) -> str:
    return words.CASUALTY.get(field, field)


def fields(rows: list[dict], catalogue: Catalogue) -> list[str]:
    """The columns of a grid of these rows, in order. The level of care stands beside the priority, the two being
    things that must not be mixed."""
    known = dict.fromkeys([*words.CASUALTY, *(need["field"] for need in catalogue.forms["need"])])
    out = [f for f in known if f not in GIVEN or any(row.get(f) is not GIVEN[f] for row in rows)]
    out.insert(out.index("priority") + 1, LEVEL)
    return out


def level(row: dict, catalogue: Catalogue) -> str:
    """The level of care a casualty is placed for after surgery, by its needs and never by its priority: blank while a
    need is not written yet, and NONE if its needs fit none."""
    if any(need["field"] not in row for need in catalogue.forms["need"]):
        return ""
    found = catalogue.level(row)
    return words.care([found["kind"]]) if found else NONE


def cells(rows: list[dict], catalogue: Catalogue) -> list[dict]:
    """The rows as a grid shows them, with the level of care worked out beside them."""
    return [{f: level(row, catalogue) if f == LEVEL else NO[row[f]] if isinstance(row.get(f), bool) else row.get(f)
             for f in fields(rows, catalogue)} for row in rows]


def rows(cells: list[dict]) -> list[dict]:
    """The casualties that a grid's cells write, each figure read from the text it is written as. A blank is left out, and
    so is what is worked out."""
    out = []
    for cell in cells:
        row = {f: YES.get(v, v) if f in CHOICES else v if f in TEXT else read(v) for f, v in cell.items() if f != LEVEL}
        out.append({f: v for f, v in row.items() if v not in (None, "")}
                   | {f: v for f, v in GIVEN.items() if f not in cell})
    return out


def gaps(rows: list[dict], catalogue: Catalogue) -> Iterator[tuple[str, str, object, str]]:
    """What a list holds and no grid can show as it is: which casualty, which field, what is written, what is taken."""
    known = {*words.CASUALTY, *(need["field"] for need in catalogue.forms["need"])}
    for n, row in enumerate(rows, 1):
        for field, value in row.items():
            if field not in known:
                takes = "no such figure"
            elif field in CHOICES:
                good = isinstance(value, bool) if "yes" in CHOICES[field] else value in CHOICES[field]
                takes = "" if good else words.listed(CHOICES[field]).replace(" and ", " or ")
            elif field in TEXT:
                takes = "" if isinstance(value, str) and value else "text"
            else:
                takes = "" if type(value) is int and 0 <= value <= BIGGEST else (
                    f"a whole number from 0 to {words.number(BIGGEST)}")
            if takes:
                yield f"casualty {n}", called(field), value, takes


def cared(rows: list[dict], catalogue: Catalogue) -> dict[str, list[str]]:
    """The casualties of each level of care, by id, in the order of the list."""
    out = {}
    for row in rows:
        out.setdefault(level(row, catalogue) or UNSAID, []).append(str(row.get("id", "no id yet")))
    return out


# ---- the kinds of casualty a draw is asked for


def kinds(given: list[dict]) -> list[dict]:
    """The kinds of a specification as a grid shows them, a row to each: a weight, and every figure as it is asked for,
    in the words that stream.asked reads back."""
    fields = [f for f in words.CASUALTY if any(
        f in kind if f not in GIVEN else kind.get(f) is not GIVEN[f] for kind in given)]
    return [{"weight": kind["weight"]} | {
        f: None if f not in kind else NO[kind[f]] if isinstance(kind[f], bool) else stream.written(kind[f])
        for f in fields} for kind in given]


def fixed(cells: list[dict]) -> list[str]:
    """The columns of that grid that say which kind it is, and are not written in."""
    return [f for f in (cells[0] if cells else {}) if f in TEXT or f in CHOICES]


def place(given: list[dict]) -> str:
    """Where what is written in the grid of these kinds is kept: by the kinds, so that it is asked of no others."""
    return f"kinds/{design.digest(given)}"


def standing(given: list[dict], filled: dict) -> list[dict]:
    """The cells that stand in the grid of these kinds: as they are filled in, or as the grid begins."""
    return filled.get(place(given), (given, None))[1] or kinds(given)


def drafted(begin: dict, filled: dict) -> tuple[dict, list[str]]:
    """The specification that a form for a draw asks for, begun from one and filled in, field by field; and a sentence
    for each cell of it that asks for nothing a draw can give."""
    flat = numbers(begin) | filled
    kind, faults = asked(standing(begin["kind"], filled), begin["kind"])
    return {f: flat[f] for f in ("seed", "per_day", "days")} | {
        "priority": {p: flat[p] for p in PRIORITIES}, "kind": kind}, faults


def numbers(spec: dict) -> dict[str, int]:
    """The numbers a specification asks for, beside its kinds, by the field each has in the form."""
    return {f: (spec | spec["priority"]).get(f, 0) for f in stream.NUMBERS}


def asked(cells: list[dict], given: list[dict]) -> tuple[list[dict], list[str]]:
    """The kinds that grid's cells ask for, and a sentence for each cell that asks for nothing a draw can give. What the
    grid does not show of a kind stays as it was given."""
    out, faults = [], []
    for n, (cell, kind) in enumerate(zip(cells, given), 1):
        cell = cell | {"weight": read(cell["weight"])}
        hidden = {f: v for f, v in kind.items() if f not in cell}
        found = {f: kind[f] for f in fixed(cells) if f in kind}
        for f, text in cell.items():
            if f == "weight":
                found[f] = text
                if text is None:
                    faults.append(f"Kind {n}, weight: nothing is written there.")
            elif f not in fixed(cells) and text is not None and text.strip():
                found[f] = stream.asked(text)
                if found[f] is None:
                    faults.append(f"Kind {n}, {called(f)}: write {stream.WAYS}. You wrote {text}.")
        out.append(hidden | found)
    return out, faults
