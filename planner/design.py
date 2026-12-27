"""A laydown and a list of casualties as the app holds them, and what may be done to one. Pure: no engine, no Streamlit,
no file.

A laydown's facility is the engine's own shape, the plain tables that tomllib reads from a case file, so no kind of
place and no field of one is named here. Nothing changes a facility where it stands: an edit gives a new one, and the
one it was made from stays as it was.
"""

from __future__ import annotations

from collections.abc import Iterable
from copy import deepcopy
from dataclasses import dataclass, field, replace
from hashlib import sha256
import json

from planner.tomlio import same

Path = tuple[str | int, ...]  # where a figure stands in a facility: field by field, and by position in a list


@dataclass(frozen=True)
class Laydown:
    """A facility as the planner designs it, with where it came from."""

    name: str  # what it goes by in the app; a design's facility carries the same name
    facility: dict
    copied: tuple[str, dict] | None = None  # the name and the facility it was copied from, as they then were
    own: bool = False  # a hand case's own: the owner's specification, shown and never changed
    assumed: tuple[Path, ...] = ()  # the settings no case or planner has stated: data/assumptions.toml gave them


@dataclass(frozen=True)
class Casualties:
    """A list of casualties, as a case file writes them, with where it came from."""

    name: str
    casualty: list[dict]
    copied: tuple[str, list[dict]] | None = None  # the name and the rows it was copied from, as they then were
    own: bool = False  # a hand case's own: the owner's specification, shown and never changed
    asked: dict | None = None  # the specification it was drawn from, with its seed; None for a list that was not drawn
    drawn: str = ""  # the digest of the rows as they were drawn, so that a change made since is told
    left: str = field(default="", compare=False)  # what of the file it was opened from was left out, and why; "" if nothing

    @property
    def changed(self) -> bool:
        """Whether a list that was drawn is no longer as it was drawn. A change put back is none."""
        return self.asked is not None and digest(self.casualty) != self.drawn


def digest(rows: list[dict]) -> str:
    """A short name for a list of casualties as it stands: the same for the same rows and for no others."""
    return sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()[:12]


def misnamed(name: str, taken: Iterable[str], what: str = "laydown") -> str:
    """Why a laydown, or a list, cannot go by this name, in a sentence; "" if it can."""
    if not name.strip():
        return f"A {what} needs a name, and this one is blank."
    if not name.isprintable():
        return f"A {what}'s name is one line of printable text, and {name!r} is not."
    return f"There is a {what} called {name} already, and each goes by a name of its own." if name in taken else ""


def copied(source: Laydown | Casualties, name: str) -> Laydown | Casualties:
    """A design begun from a laydown, or a list from a list: the same figures under a name of its own, and what they
    were kept beside them. A copy of a drawn list says still what was asked for."""
    if isinstance(source, Casualties):
        return replace(source, name=name, own=False, copied=(source.name, deepcopy(source.casualty)), left="")
    return Laydown(name, put(source.facility, ("name",), name), (source.name, deepcopy(source.facility)),
                   assumed=source.assumed)


def edited(laydown: Laydown, path: Path, value: object) -> Laydown:
    """The laydown with one figure as the planner wrote it, whether or not the engine will play it."""
    return replace(laydown, facility=put(laydown.facility, path, value),
                   assumed=tuple(p for p in laydown.assumed if p != path))


def added(laydown: Laydown, place: dict) -> Laydown:
    """The laydown with one more place."""
    return replace(laydown, facility=put(laydown.facility, ("module",), [*laydown.facility["module"], place]))


def without(laydown: Laydown, kind: str) -> Laydown:
    """The laydown without its place of a kind."""
    facility = put(laydown.facility, ("module",), [row for row in laydown.facility["module"] if row["kind"] != kind])
    stand = (moved(path, laydown.facility, facility) for path in laydown.assumed)
    return replace(laydown, facility=facility, assumed=tuple(path for path in stand if path))


def moved(path: Path, before: dict, after: dict) -> Path | None:
    """Where the figure at a path in one facility stands in another: a place is found by its kind, wherever each of them
    writes it, as paired says. None if the other has not got the place. What stands in no one place, and so the list of
    the places too, is where it was."""
    if path[0] != "module" or len(path) == 1:
        return path
    n = next(n for (m, _), (n, _) in paired(before["module"], after["module"]) if m == path[1])
    return None if n is None else ("module", n, *path[2:])


def at(found: object, path: Path) -> object:
    """The figure at a path in a facility; None, which no case file can hold, if nothing is written there."""
    for step in path:
        if not (step in found if isinstance(found, dict) else isinstance(found, list) and step in range(len(found))):
            return None
        found = found[step]
    return found


def put(facility: dict, path: Path, value: object) -> dict:
    """A facility with one figure changed. The one given is left as it was."""
    out = deepcopy(facility)
    at(out, path[:-1])[path[-1]] = deepcopy(value)
    return out


def differs(before: object, after: object, path: Path = (), stood: Path = ()) -> list[tuple[Path, object, object]]:
    """The figures that differ between two facilities, in the order the earlier writes them, then what is new. Of each:
    where it stands in the later, or where it stood in the earlier if it is not in the later; what it was; and what it is
    now, None if it is not there. A table that one of them lacks gives each of its figures."""
    given = [x for x in (before, after) if x is not None]
    if any(given) and all(isinstance(x, dict) for x in given):
        before, after = before or {}, after or {}
        return [d for key in dict.fromkeys([*before, *after])
                for d in differs(before.get(key), after.get(key), (*path, key), (*stood, key))]
    if any(given) and all(isinstance(x, list) and all(isinstance(row, dict) for row in x) for x in given):
        return [d for (m, one), (n, other) in paired(before or [], after or [])
                for d in differs(one, other, (*path, n), (*stood, m))]
    return [] if same(before, after) else [(stood if after is None else path, before, after)]


def paired(before: list[dict], after: list[dict]) -> list[tuple[tuple, tuple]]:
    """The tables of two lists in pairs, each with its position in its own list; None and None for one that a list has
    not got. They are paired by kind, where every table of both lists names a kind that its list holds once, whatever the
    order they are written in; otherwise by position."""
    kinds = [[row.get("kind") for row in rows] for rows in (before, after)]
    if not all(all(isinstance(k, str) for k in found) and len(set(found)) == len(found) for found in kinds):
        kinds = [range(len(before)), range(len(after))]
    was, nothing = dict(zip(kinds[0], enumerate(before))), (None, None)
    return [(was.get(kind, nothing), row) for kind, row in zip(kinds[1], enumerate(after))] + [
        (row, nothing) for kind, row in was.items() if kind not in kinds[1]]
