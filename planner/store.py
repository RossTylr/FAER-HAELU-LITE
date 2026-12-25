"""What is in hand in one session, and the files kept of it. The one module that touches either.

In hand are the laydowns and the casualty lists the planner has opened or begun, each by its name, and which one of each
the pages speak of. Every page reads them here. A laydown is kept as a TOML file in designs/ and a list in streams/, and
neither anywhere else, by the same functions; those that read and write a file take the folder, so that a test can give
another.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from hashlib import sha256
import os
from pathlib import Path as File
import re
import tomllib
import unicodedata
from uuid import uuid4

import streamlit as st

from planner import account, chain, design, roster, run, stream, tomlio, words
from planner.catalogue import Catalogue
from planner.design import Casualties, Laydown, Path
from planner.words import count, written

OPENS_ON = "01_110"
EXAMPLES = ("one-bay.toml", "two-bays.toml", "two-bays-one-ambulance.toml"), "three-days.toml"  # designs, and a list
DESIGNS, STREAMS = run.ROOT / "designs", run.ROOT / "streams"
HAND = "in hand"  # where the session keeps it
Kept = Laydown | Casualties  # what is kept in files, each sort in a folder of its own
WHAT = {Laydown: "laydown", Casualties: "list"}  # what each sort is called


@dataclass(frozen=True)
class There:
    """The file of a laydown or a list, and what stands in it."""

    path: File
    holds: str  # "nothing", "this" one as it is in hand, a "namesake" not the same, "another" thing; or it is a "folder"
    lost: str = ""  # what writing over it would lose, told apart from the one in hand; "" if it would lose nothing
    mark: str = ""  # a digest of all that is lost, so that a tick to write over it is for that and nothing put there since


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
    beside: tuple[str, ...] | None = None  # the laydowns Compare puts side by side, as picked; None until any is
    taken: int = 0  # how many of either have been put in hand: it tells the boxes of one from those of the next
    # by list, its form for a draw: what taken was when the form was begun, and what has been filled in on it since
    forms: dict[str, tuple[int, dict]] = field(default_factory=dict)

    def compared(self) -> list[str]:
        """The laydowns to compare: those picked; until any is, the first in hand and the one spoken of, or the next."""
        first = next(iter(self.laydowns))
        return [*self.beside] if self.beside is not None else [*dict.fromkeys([first, self.laydown, *self.laydowns])][:2]

    def named(self, one: Kept) -> dict:
        """Those of its sort that are in hand, by name."""
        return self.laydowns if isinstance(one, Laydown) else self.lists

    def put(self, one: Kept, afresh: bool = False) -> None:
        """Put a laydown or a list in hand, in the place of any of its name, and speak of it. A list new to the hand, or
        put in it afresh, begins a form of its own for a draw; any other keeps the form as it is."""
        self.named(one)[one.name], self.taken = one, self.taken + 1
        if isinstance(one, Laydown):
            self.laydown = one.name
            return
        self.casualties = one.name
        if afresh or one.name not in self.forms:
            self.forms[one.name] = self.taken, {}


# ---- what is in hand


def hand() -> Hand:
    """What is in hand. A session begins with the worked examples, the first design spoken of; or, if any of their files
    cannot be opened, with one hand case, its laydown and its casualties both."""
    if HAND not in st.session_state:
        st.session_state[HAND] = Hand()
        try:
            found = [*map(opened, EXAMPLES[0]), recalled(EXAMPLES[1])]
        except Declined:
            open_case(OPENS_ON)
        else:
            for one in found:
                hand().put(one)
            choose(laydown=found[0].name)
    return st.session_state[HAND]


def laydown() -> Laydown:
    return hand().laydowns[hand().laydown]


def casualties() -> Casualties:
    return hand().lists[hand().casualties]


def world(one: Laydown | None = None) -> dict:
    """The engine's input: a laydown, the one in hand if none is given, against the casualties in hand."""
    one, other = one or laydown(), casualties()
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


@st.cache_resource(max_entries=8, show_spinner=False)
def worked_out(key: str, engine: str, _raw: dict) -> chain.Teller:
    """What the pages say of a run, worked out once for it and never changed: its reading, its stretches and, as each
    is asked for, its chains."""
    return chain.Teller(account.read(record(_raw), run.capacities(_raw), run.measured()),
                        words.names(run.pools(), _raw["facility"]))


def teller(raw: dict) -> chain.Teller:
    """A run read. Raises account.Unbalanced if its record does not add up."""
    return worked_out(run.key(raw), run.ENGINE, raw)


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
    listed(people, f"The hand case {name} cannot be put in hand")
    hand().put(Casualties(name, people, own=True))
    hand().put(Laydown(name, facility, own=True, assumed=tuple(
        path[1:] for path in run.assumed(name) if path[0] == "facility")))


def copy(one: Kept, name: str) -> None:
    """Begin a design, or a list of the planner's own: a copy of this one under a name of its own, in hand in its
    place."""
    hand().put(design.copied(one, free(name, one)))


def free(name: str, like: Kept) -> str:
    """The name, if one like this may go by it. Declined if it may not."""
    if why := design.misnamed(name.strip(), [*hand().named(like), *run.cases()], WHAT[type(like)]):
        raise Declined(why)
    return name.strip()


def draw(name: str, spec: dict, faults: Iterable[str] = ()) -> None:
    """Draw a list from a specification and put it in hand under a name of its own, unless there are faults in it. The
    one place that calls the generator: a list that is kept is played from its rows."""
    name = free(name, casualties())
    if why := [*faults] or stream.faults(spec, roster.called):
        raise Declined(" ".join(why))
    rows = stream.draw(spec)
    if not rows:
        raise Declined("Nobody arrives in the time asked for, so there is no list to play. Another seed, more days or "
                       "more casualties a day may draw some.")
    hand().put(Casualties(name, rows, asked=spec, drawn=design.digest(rows)))


def rewrite(rows: list[dict]) -> None:
    """Change the list in hand to the rows the planner wrote."""
    one = casualties()
    if one.own:
        raise Declined(f"{one.name} is a hand case's own list, the owner's specification. Copy it to change it.")
    hand().lists[one.name] = replace(one, casualty=rows)


def edit(name: str, path: Path, value: object) -> None:
    """Change one figure of a laydown to what the planner wrote. It is named, and not taken to be the one spoken of,
    because a figure can be written and another laydown chosen in one step."""
    one = hand().laydowns[name]
    if one.own:
        raise Declined(f"{one.name} is a hand case's own laydown, the owner's specification. Copy it to change it.")
    hand().laydowns[one.name] = design.edited(one, path, value)


def whole(facility: object, told: str) -> None:
    """Declined, and told so, unless every figure the forms show is there and is one its box can hold."""
    for figure, value, takes in catalogue().gaps(facility):
        raise Declined(f"{told}. {figure}: {written(value)} is written there, and the form takes {takes}.")


def listed(rows: list, told: str) -> None:
    """Declined, and told so, unless every row of a list is one the grid can show as it is."""
    for who, field, value, takes in roster.gaps(rows, catalogue()):
        raise Declined(f"{told}. {who}, {field}: {written(value)} is written there, and the grid takes {takes}.")


# ---- the files


def place(one: Kept) -> File:
    """The folder that keeps its sort."""
    return DESIGNS if isinstance(one, Laydown) else STREAMS


def filed(name: str) -> str:
    """The name of a file: of the name of what it keeps, the letters A to Z, the digits, hyphens and underscores, with a
    hyphen for whatever stands between them. Declined if there is no letter or digit in it."""
    bare = "".join(c for c in unicodedata.normalize("NFKD", name) if not unicodedata.combining(c))
    stem = re.sub(r"[^A-Za-z0-9_-]+", "-", bare).strip("-")[:100]
    if not re.search(r"[A-Za-z0-9]", stem):
        raise Declined(f"A file is named by the letters A to Z and the digits of the name of what it keeps, and {name} "
                       "has none. A copy under another name can be saved.")
    return f"{stem}.toml"


def document(one: Kept) -> dict:
    """What a file holds of a laydown or a list: its name; for this app, where it came from and, of a laydown, which
    settings nobody has stated; and its facility or its casualties, exactly as they are in hand."""
    laydown = isinstance(one, Laydown)
    key, own = ("facility", one.facility) if laydown else ("casualty", one.casualty)
    source = {"copied": {"name": one.copied[0], key: one.copied[1]}} if one.copied else {}
    if laydown:
        source = {"assumed": [".".join(map(str, path)) for path in one.assumed]} | source
    elif one.asked:
        source |= {"drawn": one.drawn, "changed_since_drawn": one.changed, "asked": one.asked}
    return {"name": one.name, "planner": source, key: own}


def kept(one: Kept, folder: File | None = None) -> There:
    """The file one would be saved in, and what opening it would give now. Two names can make one file, Pod 3 and Pod-3,
    so what is there may be another's, and it is told by its own name. One of the same name may be an earlier save of
    this one or have nothing to do with it: the file does not say, and so neither does this."""
    path, what = (folder or place(one)) / filed(one.name), WHAT[type(one)]
    if not (path.exists() or path.is_symlink()):
        return There(path, "nothing")
    if path.is_dir() and not path.is_symlink():
        return There(path, "folder")  # which no file can be written over
    try:
        mark = sha256(path.read_bytes()).hexdigest()  # taken first: a file changed after this is not the one marked
    except OSError:
        mark = "unread"
    try:
        there = (opened if isinstance(one, Laydown) else recalled)(path.name, path.parent)
    except Declined:
        return There(path, "another", f"something this app cannot open as a {what}", mark)
    if there.name != one.name:
        return There(path, "another", f"another {what}, {there.name}", mark)
    if tomlio.same(document(there), document(one)):
        return There(path, "this")
    return There(path, "namesake", f"a {what} of the same name, {one.name}, that is not the same as this one", mark)


def save(one: Kept, over: str = "", folder: File | None = None) -> File:
    """Keep one as a file, if it is one that could be opened again. A file that holds anything but this one as it is now
    is written over only if over is the mark of what it holds, which the planner has said may be lost."""
    folder = folder or place(one)
    if one.own or run.CASES.resolve() in (folder.resolve(), *folder.resolve().parents):
        raise Declined(f"{one.name} was not saved: the app writes nothing in cases/, where the hand cases stand, and "
                       "keeps no other copy of a hand case. A copy under a name of its own can be saved.")
    if isinstance(one, Laydown):
        whole(one.facility, f"{one.name} was not saved")
    else:
        listed(one.casualty, f"{one.name} was not saved")
    there = kept(one, folder)
    if there.holds == "folder":
        raise Declined(f"{one.name} was not saved: {there.path.name} is a folder, and no file can be written in its "
                       "place. A copy under another name can be saved.")
    if there.lost and over != there.mark:
        raise Declined(f"{one.name} was not saved: {there.path.name} is there already and holds {there.lost}. It is "
                       "written over if you tick that it may be.")
    try:
        text = tomlio.dumps(document(one))
        folder.mkdir(parents=True, exist_ok=True)
        write(there.path, text)
    except (OSError, tomlio.Unwritable) as said:
        raise Declined(f"{one.name} was not saved: {getattr(said, 'strerror', None) or said}.") from said
    return there.path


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


def files(folder: File) -> list[str]:
    """The files of a folder that may be opened, by name."""
    return sorted(p.name for p in folder.glob("*.toml"))


def read(path: File) -> dict:
    """The table a file holds. Declined, naming the file, if there is none in it that can be written out in words: a
    number may be too long for that."""
    file = path.name
    try:
        repr(doc := tomllib.loads(path.read_bytes().decode("utf-8")))
        return doc
    except OSError as said:
        raise Declined(f"{file} cannot be opened: {said.strerror}.") from said
    except UnicodeDecodeError as said:
        raise Declined(f"{file} cannot be opened: it is not text.") from said
    except (ValueError, RecursionError) as said:
        raise Declined(f"{file} cannot be opened: it is not TOML ({said}).") from said


def noted(doc: dict, key: str, sort: type) -> tuple[dict, tuple | None]:
    """What a file says for this app, and what it says its own were copied from, if it says that whole."""
    note = doc["planner"] if isinstance(doc.get("planner"), dict) else {}
    was = note.get("copied")
    whole = isinstance(was, dict) and isinstance(was.get("name"), str) and isinstance(was.get(key), sort)
    return note, (was["name"], was[key]) if whole else None


def opened(file: str, folder: File | None = None) -> Laydown:
    """The laydown a file holds. Declined, naming the file, if it holds none that the forms can show."""
    doc = read((folder or DESIGNS) / file)
    if not isinstance(doc.get("facility"), dict):
        raise Declined(f"{file} cannot be opened: it has no laydown in it, which a file writes under [facility].")
    whole(facility := doc["facility"], f"{file} cannot be put in hand")
    if why := design.misnamed(facility["name"], run.cases()):
        raise Declined(f"{file} cannot be opened. {why}")
    note, was = noted(doc, "facility", dict)
    assumed = note.get("assumed")
    paths = [tuple(int(step) if step.isdecimal() else step for step in str(path).split("."))
             for path in (assumed if isinstance(assumed, list) else [])]
    return Laydown(facility["name"], facility, was,
                   assumed=tuple(path for path in paths if design.at(facility, path) is not None))


def recalled(file: str, folder: File | None = None) -> Casualties:
    """The list of casualties a file holds. Declined, naming the file, if it holds none that the grid can show."""
    doc = read((folder or STREAMS) / file)
    rows, name = doc.get("casualty"), doc.get("name")
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise Declined(f"{file} cannot be opened: it has no list of casualties in it, which a file writes as "
                       "[[casualty]] rows.")
    listed(rows, f"{file} cannot be put in hand")
    if not isinstance(name, str):
        raise Declined(f"{file} cannot be opened: it gives the list no name.")
    if why := design.misnamed(name, run.cases(), "list"):
        raise Declined(f"{file} cannot be opened. {why}")
    note, was = noted(doc, "casualty", list)
    if "asked" not in note:
        return Casualties(name, rows, was)
    for what, value, takes in roster.unshown(note, catalogue()):
        there = "a list" if isinstance(value, list) and value else written(value)
        there = f'the text "{there}"' if isinstance(value, str) and value.strip() else there
        return Casualties(name, rows, was, left="What the file said it was drawn from was left out, because this app could "
                          f"not show it as it stood. {what}: {there} was written there, and {takes} is asked for.")
    return Casualties(name, rows, was, asked=note["asked"], drawn=note["drawn"])


def lost(one: Kept) -> str:
    """What would be thrown away if this one were put in hand, in a sentence that says which; "" if nothing would: what
    is in hand and not in the file, and of a list also what it was drawn from and what is filled in to draw another."""
    now, key = hand().named(one).get(one.name), "facility" if isinstance(one, Laydown) else "casualty"
    if not now:
        return ""
    changed = len(design.differs({key: getattr(now, key)}, {key: getattr(one, key)}))
    gone = [f"{count(changed, 'figure')} of it {'is' if changed == 1 else 'are'} not what the file holds"] * bool(changed)
    if key == "casualty" and not tomlio.same(now.asked, one.asked):
        gone.append("the figures a draw from it begins from are not those the file holds")
    if key == "casualty" and undrawn(now):
        gone.append("what is filled in to draw another list from it has not been drawn")
    return (f"A {WHAT[type(one)]} called {one.name} is in hand already, and {words.listed(gone)}. Opening the file throws "
            "those away.") if gone else ""


def undrawn(one: Casualties) -> bool:
    """Whether a name or figures are filled in to draw another list from this one, and no list in hand was drawn from
    them. What was filled in for its kinds before a row was changed is kept too, and comes back if the row does."""
    begin, (_, filled) = one.asked or stream.begun(one.casualty), hand().forms[one.name]
    drawn = [x.asked for x in hand().lists.values() if x.asked]
    form, as_begun = (list(roster.drafted(begin, some)) for some in (filled, {}))
    if filled.get("name", "").strip() or not (tomlio.same(form, as_begun) or any(tomlio.same(form[0], x) for x in drawn)):
        return True
    kinds = [(given, *roster.asked(cells, given)) for given, cells in (v for v in filled.values() if type(v) is tuple)]
    return any(faults or not any(tomlio.same(asks, x) for x in (given, *(x["kind"] for x in drawn)))
               for given, asks, faults in kinds)


def take(one: Kept, over: bool = False) -> None:
    """Put an opened laydown or list in hand. Declined if that would throw anything away and over does not say that it
    may; where it would not, the form for a draw stays as it is."""
    if (loss := lost(one)) and not over:
        raise Declined(f"{loss} Tick that they may be, and open it again.")
    hand().put(one, afresh=bool(loss))
