"""What is in hand in one session, and the files kept of it. The one module that touches either.

In hand are the laydowns and the casualty lists the planner has opened or begun, each by its name, and which one of each
the pages speak of. Every page reads them here. A laydown is kept as a TOML file in designs/ and nowhere else; the
functions that read and write a file take the folder, so that a test can give another.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import os
from pathlib import Path as File
import re
import tomllib
import unicodedata
from uuid import uuid4

import streamlit as st

from planner import design, run, tomlio
from planner.catalogue import Catalogue
from planner.design import Casualties, Laydown, Path
from planner.words import count, written

OPENS_ON = "01_110"
DESIGNS = run.ROOT / "designs"
HAND = "in hand"  # where the session keeps it


class Declined(ValueError):
    """The app does not do this. str() is a sentence for the planner that says why; words are the engine's, if any."""

    def __init__(self, sentence: str, words: str = "") -> None:
        super().__init__(sentence)
        self.words = words


@dataclass
class Hand:
    """The laydowns and the lists in hand, by name, and which of each the pages speak of."""

    laydowns: dict[str, Laydown] = field(default_factory=dict)
    lists: dict[str, Casualties] = field(default_factory=dict)
    laydown: str = ""
    casualties: str = ""
    taken: int = 0  # how many laydowns have been put in hand: it tells the boxes of one from those of the next

    def put(self, laydown: Laydown) -> None:
        """Put a laydown in hand, in the place of any of its name."""
        self.laydowns[laydown.name], self.laydown, self.taken = laydown, laydown.name, self.taken + 1


# ---- what is in hand


def hand() -> Hand:
    """What is in hand. A session begins with one hand case, its laydown and its casualties both."""
    if HAND not in st.session_state:
        st.session_state[HAND] = Hand()
        open_case(OPENS_ON)
    return st.session_state[HAND]


def laydown() -> Laydown:
    return hand().laydowns[hand().laydown]


def casualties() -> Casualties:
    return hand().lists[hand().casualties]


def world() -> dict:
    """The engine's input: the laydown in hand against the casualties in hand."""
    one, other = laydown(), casualties()
    return run.world(one.name, one.facility, other.name, other.casualty)


def assumed() -> dict[str, object]:
    """Each setting of the laydown in hand that no case and no planner has stated, and the value it is played by."""
    return {str(path[-1]): design.at(laydown().facility, path) for path in laydown().assumed}


def catalogue() -> Catalogue:
    return Catalogue(run.forms(), run.pools())


@st.cache_data(max_entries=64, show_spinner=False)
def played(key: str, engine: str, _raw: dict) -> dict:
    """One run for each plan key and engine. The key covers the facility, the casualties and every data table."""
    return run.play(_raw)


def record(raw: dict) -> dict:
    """The run of an input. Raises run.Refused, in the engine's words, if the engine does not play it."""
    return played(run.key(raw), run.ENGINE, raw)


def choose(laydown: str = "", casualties: str = "") -> None:
    """Speak of another laydown, or another list, of those in hand."""
    now = hand()
    now.laydown = laydown if laydown in now.laydowns else now.laydown
    now.casualties = casualties if casualties in now.lists else now.casualties


def open_case(name: str) -> None:
    """Put a hand case's laydown and its casualties in hand together. Declined if the case does not write both, or
    writes a figure no box can show; what was in hand is then in hand still."""
    still = "There is nothing to put in hand, and what was in hand is in hand still."
    try:
        raw = run.load(name)
    except run.Refused as said:
        raise Declined(f"The hand case {name} cannot be read. {still}", str(said)) from said
    facility, people = raw.get("facility"), raw.get("casualty")
    if not isinstance(facility, dict) or not isinstance(people, list):
        lacks = f"no laydown: it names a file for it, {facility}, and the engine reads a laydown from the case itself" \
            if isinstance(facility, str) else "no laydown" if not isinstance(facility, dict) else "no casualties"
        raise Declined(f"The hand case {name} writes {lacks}. {still}", run.refusal(raw))
    whole(facility, f"The hand case {name} cannot be put in hand")
    hand().lists[name], hand().casualties = Casualties(name, people), name
    hand().put(Laydown(name, facility, own=True, assumed=tuple(
        path[1:] for path in run.assumed(name) if path[0] == "facility")))


def copy(name: str) -> None:
    """Begin a design: a copy of the laydown in hand under a name of its own, in hand in its place."""
    name = name.strip()
    if why := design.misnamed(name, [*hand().laydowns, *run.cases()]):
        raise Declined(why)
    hand().put(design.copied(laydown(), name))


def edit(path: Path, value: object) -> None:
    """Change one figure of the laydown in hand to what the planner wrote."""
    one = laydown()
    if one.own:
        raise Declined(f"{one.name} is a hand case's own laydown, the owner's specification. Copy it to change it.")
    hand().laydowns[one.name] = design.edited(one, path, value)


def whole(facility: object, told: str) -> None:
    """Declined, and told so, unless every figure the forms show is there and is one its box can hold."""
    for figure, value, takes in catalogue().gaps(facility):
        there = "nothing is written there" if value is None else f"{written(value)} is written there"
        raise Declined(f"{told}. {figure}: {there}, and the form takes {takes}.")


# ---- the files


def filed(name: str) -> str:
    """The name of a laydown's file: of its own name, the letters A to Z, the digits, hyphens and underscores, with a
    hyphen for whatever stands between them. Declined if there is no letter or digit in it."""
    bare = "".join(c for c in unicodedata.normalize("NFKD", name) if not unicodedata.combining(c))
    stem = re.sub(r"[^A-Za-z0-9_-]+", "-", bare).strip("-")[:100]
    if not re.search(r"[A-Za-z0-9]", stem):
        raise Declined(f"A file is named by the letters A to Z and the digits of its laydown's name, and {name} has "
                       "none. A copy under another name can be saved.")
    return f"{stem}.toml"


def document(one: Laydown) -> dict:
    """What a laydown's file holds: its name; for this app, what it was copied from and which settings nobody has
    stated; and its facility, exactly as it is in hand."""
    source = {"copied": {"name": one.copied[0], "facility": one.copied[1]}} if one.copied else {}
    return {"name": one.name, "planner": {"assumed": [".".join(map(str, path)) for path in one.assumed]} | source,
            "facility": one.facility}


def kept(one: Laydown, folder: File | None = None) -> tuple[File, str]:
    """A laydown's file, and what it holds: "nothing" if it is not there, "this" laydown as it is in hand, or
    "another" thing."""
    path = (folder or DESIGNS) / filed(one.name)
    if not (path.exists() or path.is_symlink()):
        return path, "nothing"
    try:
        there = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return path, "another"
    return path, "this" if tomlio.same(there, document(one)) else "another"


def save(one: Laydown, over: bool = False, folder: File | None = None) -> File:
    """Keep a laydown as a file, if it is one that could be opened again. A file that holds something else is written
    over only if over says that it may be."""
    folder = folder or DESIGNS
    if one.own or run.CASES.resolve() in (folder.resolve(), *folder.resolve().parents):
        raise Declined(f"{one.name} was not saved: the app writes nothing in cases/, where the hand cases stand, and "
                       "keeps no other copy of a hand case. A copy under a name of its own can be saved.")
    whole(one.facility, f"{one.name} was not saved")
    path, holds = kept(one, folder)
    if holds == "another" and not over:
        raise Declined(f"{path.name} is there already and holds something else, so {one.name} was not saved. It is "
                       "written over if you tick that it may be.")
    try:
        text = tomlio.dumps(document(one))
        folder.mkdir(parents=True, exist_ok=True)
        write(path, text)
    except (OSError, tomlio.Unwritable) as said:
        raise Declined(f"{one.name} was not saved: {getattr(said, 'strerror', None) or said}.") from said
    return path


def write(path: File, text: str) -> None:
    """Write a file beside its place and then move it there, so that a stop at any moment leaves the old one whole or
    the new one whole, and never half of either."""
    beside = path.with_name(f".{uuid4().hex}.part")
    try:
        with beside.open("x", encoding="utf-8", newline="\n") as file:
            file.write(text)
            file.flush()
            os.fsync(file.fileno())
        os.replace(beside, path)
    finally:
        beside.unlink(missing_ok=True)


def files(folder: File | None = None) -> list[str]:
    """The files of the folder that may be opened, by name."""
    return sorted(p.name for p in (folder or DESIGNS).glob("*.toml"))


def opened(file: str, folder: File | None = None) -> Laydown:
    """The laydown a file holds. Declined, naming the file, if it holds none that the forms can show."""
    try:
        doc = tomllib.loads(((folder or DESIGNS) / file).read_bytes().decode("utf-8"))
    except OSError as said:
        raise Declined(f"{file} cannot be opened: {said.strerror}.") from said
    except UnicodeDecodeError as said:
        raise Declined(f"{file} cannot be opened: it is not text.") from said
    except (ValueError, RecursionError) as said:
        raise Declined(f"{file} cannot be opened: it is not TOML ({said}).") from said
    if not isinstance(doc.get("facility"), dict):
        raise Declined(f"{file} cannot be opened: it has no laydown in it, which a file writes under [facility].")
    whole(facility := doc["facility"], f"{file} cannot be put in hand")
    if why := design.misnamed(facility["name"], run.cases()):
        raise Declined(f"{file} cannot be opened. {why}")
    note = doc["planner"] if isinstance(doc.get("planner"), dict) else {}
    was, assumed = note.get("copied"), note.get("assumed")
    known = isinstance(was, dict) and isinstance(was.get("name"), str) and isinstance(was.get("facility"), dict)
    paths = [tuple(int(step) if step.isdecimal() else step for step in str(path).split("."))
             for path in (assumed if isinstance(assumed, list) else [])]
    return Laydown(facility["name"], facility, (was["name"], was["facility"]) if known else None,
                   assumed=tuple(path for path in paths if design.at(facility, path) is not None))


def lost(one: Laydown) -> str:
    """What would be thrown away if this laydown were put in hand, in a sentence; "" if nothing would."""
    now = hand().laydowns.get(one.name)
    changed = design.differs(now.facility, one.facility) if now else []
    return (f"A laydown called {one.name} is in hand already, and {count(len(changed), 'figure')} of it "
            f"{'is' if len(changed) == 1 else 'are'} not what the file holds. Opening the file throws those away."
            ) if changed else ""


def take(one: Laydown, over: bool = False) -> None:
    """Put an opened laydown in hand. Declined if that would throw changes away and over does not say that it may."""
    if (loss := lost(one)) and not over:
        raise Declined(f"{loss} Tick that they may be, and open it again.")
    hand().put(one)
