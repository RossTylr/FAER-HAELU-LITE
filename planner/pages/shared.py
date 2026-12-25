"""What the pages share: widgets and layout. What they show comes from the modules beside this folder."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path as File

import pandas as pd
import streamlit as st

from planner import account, charts, facts, messages, run, store, words
from planner.chain import Teller
from planner.design import Laydown
from planner.store import Kept
from planner.words import number, plain

REFUSED = ":material/error:"  # beside what the engine or the app refuses, on every page


@dataclass(frozen=True)
class Shelf:
    """What a page puts in hand, keeps and opens: laydowns, or lists of casualties. Each has the same three boxes."""

    page: str  # with which the keys of its boxes begin
    what: str  # what one of them is called
    folder: File  # where they are kept
    now: Callable[[], Kept]  # the one in hand
    named: Callable[[], dict]  # those in hand, by name
    opened: Callable[[str], Kept]  # the one a file holds

    @property
    def name(self) -> str:
        """The key of the box for a copy's name."""
        return f"{self.page}/copy"

    @property
    def file(self) -> str:
        """The key of the box for a file to open."""
        return f"{self.page}/file"


def bullets(lines: list[str]) -> str:
    return "\n".join(f"- {plain(line)}" for line in lines)


def told(teller: Teller, name: str = "") -> None:
    """How a run ended, by its name if it is one of several: a lock in red, capacity exceeded as a warning, any other in
    blue. The words say which, and not the colour alone."""
    head, lines = facts.status(teller.reading, teller)
    box = st.error if teller.reading.status == "locked" else st.info if teller.reading.exceeded is None else st.warning
    box(f"**{plain(f'{name}. {head}' if name else head)}**\n\n{bullets(lines)}")


def labelled(*said: str) -> None:
    """Beside the figures of a run whose capacity was exceeded, that it was, and from which minute (ruling R26)."""
    for line in filter(None, said):
        st.caption(f"**{plain(line)}**")


def table(rows: dict[str, dict], alt: str) -> None:
    """A ruled table, a row to each name: figures to the right with their thousands marked, a nought printed but greyed.
    It is as wide as its figures, and in a window with less room than that it scrolls sideways under its names."""
    frame = pd.DataFrame.from_dict({plain(name): row for name, row in rows.items()}, orient="index")
    figures = list(frame.select_dtypes("number"))
    st.table(frame.style.format(number, subset=figures).map(lambda n: "" if n else "color: #66797d", subset=figures),
             border="horizontal", width=1000, alt=alt)  # a number of pixels, or the names do not stay as it scrolls


def key_to_states(stood: set[str], none: str = "none in this run") -> None:
    """Every state, always, with those that nothing shown stood in said to be so."""
    means = words.STATES | {"wanted": words.WANTED_MEANS}
    items = "".join(f'<span>{charts.swatch(s)} <b>{words.WANTED if s == "wanted" else s}</b>: {means[s]}'
                    f'{"" if s in stood else f" <i>({none})</i>"}</span>'
                    for s in [*account.STATES, "wanted"])
    st.html("<style>.states{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:14px;line-height:1.35}"
            ".states img{display:inline;vertical-align:-3px;margin-right:4px}</style>"
            f'<div class="states">{items}</div>')


def called(one: Laydown) -> str:
    """A laydown's name; with a hand case's, the name the case gives its facility."""
    return f"{one.name} ({one.facility['name']})" if one.own else one.name


def figure(where, label: str, value: float, key: str, **given: object) -> None:
    """A box for a figure. It hands over whatever is written in it, a fraction or a figure below nought among it, and
    goes on showing it. Streamlit takes no value that is too large for a float, and shows the largest there is."""
    where.number_input(label, value=max(-1e308, min(1e308, float(value))), step=1.0, format="%g", key=key, **given)


def in_hand(label: str, options: list[str], now: str, key: str, choose: Callable[[str], None],
            shown: Callable[[str], str] = str) -> None:
    """A box of what is in hand, showing the one spoken of now. The store says which that is, so one that is copied or
    opened anywhere is shown here at once."""
    if st.session_state.get(key) != now:
        st.session_state[key] = now
    st.selectbox(label, options, key=key, format_func=shown, on_change=lambda: choose(st.session_state[key]))


def tried(where: str, act: Callable, *given: object) -> bool:
    """Do what a button or a box asks for. If the store declines it, its sentence is kept to be shown there, once."""
    try:
        act(*given)
    except store.Declined as said:
        st.session_state[f"declined/{where}"] = str(said), said.words
        return False
    return True


def declined(where: str) -> None:
    """What the store said when it last declined something here, with the engine's own words if it gave them."""
    sentence, words = st.session_state.pop(f"declined/{where}", ("", ""))
    if sentence:
        st.warning(plain(sentence), icon=REFUSED)
    if words:
        st.caption(f"The engine's own words: {plain(words)}")


def begun(shelf: Shelf, choose: Callable[[str], None], source: str, shown: Callable[[str], str] = str) -> None:
    """Which one is in hand, where it came from, and a copy of it."""
    one = shelf.now()
    in_hand(f"{shelf.what.capitalize()} in hand", [*shelf.named()], one.name, f"{shelf.page}/in hand", choose, shown)
    st.caption((f"A hand case's own {shelf.what}: the owner's specification, shown and not changed here. **Copy it to "
                "change it.**" if one.own else plain(source))
               + " It is in hand until this page is closed or loaded again; save it to keep it.")

    def copy() -> None:
        if tried(shelf.name, store.copy, shelf.now(), st.session_state[shelf.name]):
            st.session_state[shelf.name] = ""

    st.text_input("Name for a copy", key=shelf.name, placeholder="a name of your own")
    st.button("Copy it", key=f"{shelf.page}/copy it", on_click=copy)
    declined(shelf.name)


def kept(shelf: Shelf) -> None:
    """Whether the one in hand is kept in a file, what stands there if it is not, and saving it. A tick to write over is
    for what the file held when it was given: if the file comes to hold anything else, it is asked for again."""
    one = shelf.now()
    st.markdown("**Save**")
    if one.own:
        st.caption("It stands in cases/, where this app writes nothing. A copy can be saved.")
        return
    try:
        there = store.kept(one)
    except store.Declined as said:
        st.warning(plain(said))
        return
    file = f"{shelf.folder.name}/{there.path.name}"
    st.caption(plain({"this": f"Saved: {file} holds it as it is now.",
                      "nothing": f"Not saved. It would be kept in {file}.",
                      "folder": f"Not saved, and it cannot be under this name: {file} is a folder, and no file can be "
                                "written in its place. A copy under another name can be saved."}.get(
        there.holds, f"{file} is there already, and holds {there.lost}. Saving this one replaces it.")))
    over = f"{shelf.page}/over/{one.name}/{there.mark}"
    if there.lost:
        st.checkbox(f"Write over {plain(there.lost)}", key=over)

    def save() -> None:  # what is in hand is then as the file gives it: nothing is said still of what it held before
        tried(f"{shelf.page}/save", lambda: shelf.named().update({one.name: shelf.opened(
            store.save(shelf.now(), there.mark if st.session_state.get(over) else "").name)}))

    st.button("Save it", key=f"{shelf.page}/save it", on_click=save,
              disabled=there.holds in ("this", "folder"))
    declined(f"{shelf.page}/save")


def opened(shelf: Shelf) -> None:
    """The files of the folder, and putting one in hand."""
    st.markdown("**Open**")
    file = st.selectbox(f"A {shelf.what} saved in {shelf.folder.name}/", store.files(shelf.folder), index=None,
                        key=shelf.file, placeholder="choose a file")
    if file:
        try:
            one = shelf.opened(file)
        except store.Declined as said:
            st.warning(plain(said))
            return
        over = f"{shelf.page}/lose/{one.name}"
        if loss := store.lost(one):
            st.warning(plain(loss))
            st.checkbox("Throw away what is in hand under that name", key=over)

        def take() -> None:
            shelf.now()  # which writes in it what was written a moment before, so that it is not lost with its place
            if tried(f"{shelf.page}/open", lambda: store.take(shelf.opened(file), st.session_state.get(over, False))):
                st.session_state[shelf.file] = None

        st.button("Open it", key=f"{shelf.page}/open it", on_click=take)
    declined(f"{shelf.page}/open")


def played(one: Laydown | None = None) -> tuple[dict, dict | None, messages.Told | None]:
    """A laydown, the one in hand if none is given, against the casualties in hand: the engine's input, and the record
    of its run; or, if it is not played, why. The engine is not asked to play a figure over its last minute."""
    raw = store.world(one)
    if told := messages.large(raw, store.catalogue()):
        return raw, None, told
    try:
        return raw, store.record(raw), None
    except run.Refused as said:
        return raw, None, messages.explain(str(said), raw, store.catalogue())


def own_words(told: messages.Told) -> str:
    """The engine's own words for a refusal; or, for one this app makes before it asks the engine, why it does."""
    return f"The engine's own words: {plain(told.words)}." if told.words else (
        "This app refuses it, before the engine plays it: no figure may be over the last minute the engine plays to.")


def refused(told: messages.Told) -> None:
    """A refusal at the head of a page: what it means to a planner, and the engine's own words under it."""
    st.warning(f"**This laydown is not played against these casualties, so there is no run to read.** "
               f"{plain(told.sentence) or 'The engine refused this, in these words:'}", icon=REFUSED)
    own = f"{own_words(told)} It" if told.sentence else "The engine"
    if not told.sentence:
        st.code(told.words, language=None)
    who = f" Whether casualty {plain(told.casualty)} can be played depends on both the laydown and the casualties." \
        if told.casualty else ""
    st.caption(f"{own} names one thing at a time, so there may be another behind this one.{who}")
