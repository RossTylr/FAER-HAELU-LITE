"""What is in hand in one session, and the files kept of it. The one module that touches either.

In hand are the laydowns and the casualty lists the planner has opened or begun, each by its name, and which one of each
the pages speak of. Every page reads them here. A laydown is saved as a TOML file in designs/, a list in streams/, and
neither anywhere else, by the same functions. A session begins with worked examples. One that stands in neither folder
comes with the app, in planner/examples/, where nothing is written. Once one has been saved in a file of that name, a
session begins with that.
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
from planner.catalogue import Catalogue, kinds, unlike
from planner.design import Casualties, Laydown
from planner.words import count, written

OPENS_ON = "01_110"
DESIGNS, STREAMS = run.ROOT / "designs", run.ROOT / "streams"
# What a session begins with: laydowns, and a list. Each is read in the folder that keeps its sort, if there is a file
# of that name there, and else in SUPPLIED, where it comes with the app
EXAMPLES = (("one-bay.toml", "two-bays.toml", "two-bays-one-ambulance.toml", "one-bay-and-a-ward.toml"),
            "three-days-seed-18.toml")
SUPPLIED = File(__file__).with_name("examples")
HAND = "in hand"  # where the session keeps it
Kept = Laydown | Casualties  # what is kept in files, each sort in a folder of its own
WHAT = {Laydown: "laydown", Casualties: "list"}  # what each sort is called
FIGURES = {Laydown: "facility", Casualties: "casualty"}  # the field that holds its figures, and the table in its file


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
    taken: int = 0  # it rises when either is put in hand or a grid is begun, and tells the boxes of one from the next's
    # by list, its form for a draw: what taken was when the form was begun, and what has been filled in on it since
    forms: dict[str, tuple[int, dict]] = field(default_factory=dict)

    def compared(self) -> list[str]:
        """The laydowns to compare: those picked; until any is, the first in hand and the one spoken of, or the next."""
        first = next(iter(self.laydowns))
        return [*self.beside] if self.beside is not None else [*dict.fromkeys([first, self.laydown, *self.laydowns])][:2]

    def named(self, one: Kept) -> dict:
        """Those of its sort that are in hand, by name."""
        return self.laydowns if isinstance(one, Laydown) else self.lists

    def choose(self, one: Kept) -> None:
        """Speak of this one, of those in hand."""
        if isinstance(one, Laydown):
            self.laydown = one.name
        else:
            self.casualties = one.name

    def put(self, one: Kept, afresh: bool = False) -> None:
        """Put a laydown or a list in hand, in the place of any of its name, and speak of it. A list new to the hand, or
        put in it afresh, begins a form of its own for a draw; any other keeps the form as it is."""
        self.named(one)[one.name], self.taken = composed(one), self.taken + 1
        self.choose(one)
        if isinstance(one, Casualties) and (afresh or one.name not in self.forms):
            self.forms[one.name] = self.taken, {}


# ---- what is in hand


def hand() -> Hand:
    """What is in hand. A session begins with the worked examples, the first design spoken of; or, if any of their files
    cannot be opened, with one hand case, its laydown and its casualties both."""
    if HAND not in st.session_state:
        st.session_state[HAND] = Hand()
        try:
            # all of them opened before any is put
            for one in [*(example(file, Laydown) for file in EXAMPLES[0]), example(EXAMPLES[1], Casualties)]:
                hand().put(one)
            hand().choose(next(iter(hand().laydowns.values())))
        except Declined:
            open_case(OPENS_ON)
    return st.session_state[HAND]


def laydown() -> Laydown:
    return hand().laydowns[hand().laydown]


def casualties() -> Casualties:
    return hand().lists[hand().casualties]


def assumed() -> dict[str, object]:
    """Each setting of the laydown in hand that no case and no planner has stated, and the value it is played by."""
    return {str(path[-1]): design.at(laydown().facility, path) for path in laydown().assumed}


def catalogue() -> Catalogue:
    return Catalogue(run.forms(), run.pools(), run.routes())


def composed(one: Kept) -> Kept:
    """A laydown of the planner's with the route in it that plays its kinds of place, so that what is in hand is what is
    played and what is saved (ruling R36: the planner writes none). A hand case's own is the owner's and stays as it is,
    and a list has no route."""
    return replace(one, facility=catalogue().composed(one.facility)) if (
        isinstance(one, Laydown) and not one.own) else one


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
    return chain.Teller(account.read(record(_raw), run.capacities(_raw), run.measured(), run.beds(_raw)),
                        words.names(run.pools(), _raw["facility"]))


def teller(raw: dict) -> chain.Teller:
    """A run read. Raises account.Unbalanced if its record does not add up."""
    return worked_out(run.key(raw), run.ENGINE, raw)


def open_case(name: str) -> None:
    """Put a hand case's laydown and its casualties in hand together. Declined if the case does not write both, if it
    writes a figure no box can show, or if either would throw away something of the planner's own that goes by its name;
    what was in hand is then in hand still."""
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
    for held in (facility, people):
        whole(held, f"The hand case {name} cannot be put in hand")
    both = (Casualties(name, people, own=True), Laydown(name, facility, own=True, assumed=tuple(
        path[1:] for path in run.assumed(name) if path[0] == "facility")))
    for one in both:
        if (loss := lost(one)) and not hand().named(one)[name].own:  # a hand case's own is read again
            raise Declined(f"{loss} So the hand case {name} is not put in hand, and what was in hand is in hand still.")
    for one in both:
        hand().put(one)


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
    if why := [*faults] or stream.faults(spec):
        raise Declined(" ".join(why))
    rows = stream.draw(spec)
    if not rows:
        raise Declined("Nobody arrives in the time asked for, so there is no list to play. Another seed, more days or "
                       "more casualties a day may draw some.")
    hand().put(Casualties(name, rows, asked=spec, drawn=design.digest(rows)))


def change(one: Kept) -> None:
    """Put a laydown or a list as the planner has just changed it in the place of what it was."""
    if one.own:
        raise Declined(f"{one.name} is a hand case's own {WHAT[type(one)]}, the owner's specification. "
                       "Copy it to change it.")
    hand().named(one)[one.name] = composed(one)


def with_place(name: str, kind: str, there: bool) -> None:
    """Give a laydown in hand a place of a kind, with no figure written in it, or take its place of that kind away; do
    nothing if it may not have one, or not be without. The boxes are then begun anew: each is known by where its place
    stands."""
    one, tables = hand().laydowns[name], catalogue()
    if kind in (tables.addable(one.facility) if there else tables.removable(one.facility)):
        change(design.added(one, tables.blank(kind)) if there else design.without(one, kind))
        hand().taken += 1


def whole(held: dict | list, told: str) -> None:
    """Declined, and told so, unless every figure of a facility is there and is one its box can hold, or every row of a
    list is one the grid can show as it is."""
    gaps, shown = (roster.gaps(held, catalogue()), "the grid") if isinstance(held, list) else (
        catalogue().gaps(held), "it")
    for *which, value, takes in gaps:
        raise Declined(f"{told}. {', '.join(which)}: {words.filed(value)} is written there, and {shown} takes {takes}.")


# ---- the files


def place(sort: type[Kept]) -> File:
    """The folder that keeps a sort."""
    return DESIGNS if sort is Laydown else STREAMS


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
    key = FIGURES[type(one)]
    source = {"copied": {"name": one.copied[0], key: noted(one.copied[1])}} if one.copied else {}
    if isinstance(one, Laydown):
        source = {"assumed": [".".join(map(str, path)) for path in one.assumed]} | source
    elif one.asked:
        source |= {"drawn": one.drawn, "changed_since_drawn": one.changed, "asked": one.asked}
    return {"name": one.name, "planner": source, key: getattr(one, key)}


def noted(was: object) -> object:
    """What one was copied from, as a file can hold it. It was copied as it then stood, whole or not, and that stops no
    save of a copy that is whole by now. What was blank is left out, for so a file writes nothing; and a figure that
    there is no TOML for, a fraction say, is kept in the words the page has for it, and goes on being told by them."""
    if isinstance(was, dict):
        return {k: noted(v) for k, v in was.items() if v is not None}
    if isinstance(was, list):
        return [*map(noted, was)]
    try:
        tomlio.value(was, ())
    except tomlio.Unwritable:
        return written(was)
    return was


def kept(one: Kept) -> There:
    """The file one would be saved in, and what opening it would give now. Two names can make one file, Pod 3 and Pod-3,
    so what is there may be another's, and it is told by its own name. One of the same name may be an earlier save of
    this one or have nothing to do with it: the file does not say, and so neither does this."""
    path, what = place(type(one)) / filed(one.name), WHAT[type(one)]
    if not (path.exists() or path.is_symlink()):
        return There(path, "nothing")
    if path.is_dir() and not path.is_symlink():
        return There(path, "folder")  # which no file can be written over
    mark = "unread"
    try:
        mark = sha256(path.read_bytes()).hexdigest()  # taken first: a file changed after this is not the one marked
        there = opened(path.name, type(one))
    except (OSError, Declined):
        return There(path, "another", f"something this app cannot open as a {what}", mark)
    if there.name != one.name:
        return There(path, "another", f"another {what}, {there.name}", mark)
    if tomlio.same(document(there), document(one)):
        return There(path, "this")
    return There(path, "namesake", f"a {what} of the same name, {one.name}, that is not the same as this one", mark)


def save(one: Kept, over: str = "") -> File:
    """Keep one as a file, if it is one that could be opened again. A file that holds anything but this one as it is now
    is written over only if over is the mark of what it holds, which the planner has said may be lost."""
    folder = place(type(one))
    if one.own or run.CASES.resolve() in (folder.resolve(), *folder.resolve().parents):
        raise Declined(f"{one.name} was not saved: the app writes nothing in cases/, where the hand cases stand, and "
                       "keeps no other copy of a hand case. A copy under a name of its own can be saved.")
    whole(getattr(one, FIGURES[type(one)]), f"{one.name} was not saved")
    there = kept(one)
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


def opened(file: str, sort: type[Kept], folder: File | None = None) -> Kept:
    """The laydown, or the list of casualties, that a file holds, with what the file says of it for this app where that
    is whole. It is read in the folder that keeps its sort, if no other is given. Declined, naming the file, if it holds
    none that the forms, or the grid, can show."""
    doc, key = read((folder or place(sort)) / file), FIGURES[sort]
    held = doc.get(key)
    if sort is Laydown and not isinstance(held, dict):
        raise Declined(f"{file} cannot be opened: it has no laydown in it, which a file writes under [facility].")
    if sort is Casualties and not (isinstance(held, list) and all(isinstance(row, dict) for row in held)):
        raise Declined(f"{file} cannot be opened: it has no list of casualties in it, which a file writes as "
                       "[[casualty]] rows.")
    whole(held, f"{file} cannot be put in hand")
    name = held["name"] if sort is Laydown else doc.get("name")
    if not isinstance(name, str):
        raise Declined(f"{file} cannot be opened: it gives the list no name.")
    if why := design.misnamed(name, run.cases(), WHAT[sort]):
        raise Declined(f"{file} cannot be opened. {why}")
    note = doc["planner"] if isinstance(doc.get("planner"), dict) else {}
    was = design.at(note, ("copied", "name")), design.at(note, ("copied", key))
    one = sort(name, held, was if isinstance(was[0], str) and isinstance(was[1], type(held)) else None)
    if sort is Laydown:
        assumed = note["assumed"] if isinstance(note.get("assumed"), list) else []
        paths = [tuple(int(step) if step.isdecimal() else step for step in str(path).split(".")) for path in assumed]
        return replace(one, assumed=tuple(path for path in paths if design.at(held, path) is not None))
    if "asked" not in note:
        return one
    for what, value, takes in roster.unshown(note, catalogue()):
        there = "a list" if isinstance(value, list) and value else written(value)
        there = f'the text "{there}"' if isinstance(value, str) and value.strip() else there
        return replace(one, left="What the file said it was drawn from was left out, because this app could not show "
                       f"it as it stood. {what}: {there} was written there, and {takes} is asked for.")
    return replace(one, asked=note["asked"], drawn=note["drawn"])


def example(file: str, sort: type[Kept]) -> Kept:
    """One of those that a session begins with: as it was last saved, or else as it comes with the app."""
    return opened(file, sort, place(sort) if (place(sort) / file).is_file() else SUPPLIED)


def lost(one: Kept) -> str:
    """What would be thrown away if this one were put in hand, in a sentence that says which; "" if nothing would: what
    is in hand and not in the file, and of a list also what it was drawn from and what is filled in to draw another."""
    now, a_list = hand().named(one).get(one.name), isinstance(one, Casualties)
    if not now:
        return ""
    # a place that the file has not got is told of as a whole, for there may be no figure in it yet, and its kind is no
    # figure. Nor is what a facility is called: a hand case calls its own otherwise, and both go by the one name
    added = [] if a_list else [words.KINDS[kind] for kind in sorted(kinds(now.facility) - kinds(one.facility))]
    many = len(design.differs(one.casualty, now.casualty)) if a_list else sum(
        path != ("name",) and path[-1] != "kind" for path, *_ in unlike(one.facility, now.facility))
    gone = [f"its {words.listed(added)} {'is' if len(added) == 1 else 'are'} not in the file"] * bool(added)
    gone += [f"{count(many, 'figure')} of it {'is' if many == 1 else 'are'} not what the file holds"] * bool(many)
    if a_list and not tomlio.same(now.asked, one.asked):
        gone.append("the figures a draw from it begins from are not those the file holds")
    if a_list and undrawn(now):
        gone.append("what is filled in to draw another list from it has not been drawn")
    return (f"A {WHAT[type(one)]} called {one.name} is in hand already, and {words.listed(gone)}. Opening the file throws "
            f"{'it' if len(gone) == len(added) == 1 else 'those'} away.") if gone else ""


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
        raise Declined(f"{loss} Tick that this may be done, and open it again.")
    hand().put(one, afresh=bool(loss))
