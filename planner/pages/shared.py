"""What the pages share: widgets and layout. What they show comes from the modules beside this folder."""

from collections.abc import Callable

import streamlit as st

from planner import account, facts, messages, run, store, words
from planner.chain import Teller
from planner.design import Casualties, Laydown
from planner.store import Kept
from planner.ui import blocks as ui
from planner.words import plain

REFUSED = ":material/error:"  # beside what the engine or the app refuses, on every page


PAGES = {"Read": "pages/read.py", "Laydown": "pages/laydown.py", "Casualties": "pages/casualties.py",
         "Compare": "pages/compare.py"}


def framed(here: str, page: Callable[[], None]) -> None:
    """A page under the masthead. What is in hand is said there last, when the page has taken in what was written on it."""
    ui.begin()
    in_hand = ui.masthead(PAGES, here, words.SYNTHETIC)
    page()
    in_hand(in_brief())


def told(teller: Teller, name: str = "") -> None:
    """How a run ended, by its name if it is one of several: a lock in red, capacity exceeded as a warning, any other in
    blue. The words say which, and not the colour alone."""
    head, lines = facts.status(teller.reading, teller)
    kind = "locked" if teller.reading.status == "locked" else "status" if teller.reading.exceeded is None else "warning"
    ui.notice(kind, f"**{plain(f'{name}. {head}' if name else head)}**\n\n{ui.bullets(lines)}")


def labelled(*said: str) -> None:
    """Beside the figures of a run whose capacity was exceeded, that it was, and from which minute (ruling R26)."""
    for line in filter(None, said):
        ui.note(f"**{plain(line)}**")


def key_to_states(stood: set[str], beds: bool, none: str = "none in this run") -> None:
    """Every state, always, and those that nothing shown stood in said to be so; and surge, if a place shown has
    beds."""
    ui.key({s: "" if s in stood else f" ({none})" for s in [*account.STATES, "wanted", *["surge"] * beds]})


def meanings(beds: bool) -> None:
    """What each state means, to be opened by whoever wants it."""
    with st.expander("What each state means"):
        ui.key({s: f": {means}" for s, means in (
            words.STATES | {"wanted": words.wanted(store.catalogue().staff[1])}
            | ({"surge": words.OVER_BEDS} if beds else {})).items()})


def called(one: Kept) -> str:
    """The name of a laydown or a list; with a hand case's laydown, the name the case gives its facility."""
    return f"{one.name} ({one.facility['name']})" if one.own and isinstance(one, Laydown) else one.name


def figure(where, label: str, value: float | None, key: str, **given: object) -> None:
    """A box for a figure, blank if there is none yet. It hands over whatever is written in it, a fraction or a figure
    below nought among it, and goes on showing it. Streamlit takes no value that is too large for a float, and shows the
    largest there is."""
    shown = None if value is None else max(-1e308, min(1e308, float(value)))
    where.number_input(label, value=shown, step=1.0, format="%g", key=key, **given)


def in_hand(where, label: str, key: str, now: Callable[[], Kept]) -> None:
    """A box of the laydowns or the lists in hand, showing the one spoken of, which now gives. The store says which that
    is, so one that is copied or opened anywhere is shown here at once."""
    one = now()
    there = store.hand().named(one)
    if st.session_state.get(key) != one.name:
        st.session_state[key] = one.name

    def choose() -> None:
        now()  # which writes in it what was written a moment before, so that it is not lost when it is left
        store.hand().choose(there[st.session_state[key]])

    where.selectbox(label, [*there], key=key, format_func=lambda name: called(there[name]), on_change=choose)


def tried(where: str, act: Callable, *given: object) -> bool:
    """Do what a button or a box asks for. If the store declines it, its sentence is kept to be shown there, once, on
    the page that is drawn next. If that page has no such place, app.py drops it."""
    try:
        act(*given)
    except store.Declined as said:
        st.session_state.setdefault("declined", {})[where] = str(said), said.words
        return False
    return True


def declined(where: str, shown: str = "") -> None:
    """What the store said when it last declined something here, with the engine's own words if it gave them; not what is
    shown there already."""
    sentence, words = st.session_state.get("declined", {}).pop(where, ("", ""))
    if sentence and sentence != shown:
        ui.notice("warning", plain(sentence), icon=REFUSED)
    if words:
        ui.note(f"The engine's own words: {plain(words)}")


# ---- the three boxes that a laydown and a list both have. Their keys begin with the name of the page, and now gives
# the one in hand, with whatever was written in it a moment before


def shelf(columns: list, page: str, now: Callable[[], Kept]) -> None:
    """Each box in its column. If the store declines what a box is to show, it says why there, and shows no more. Under
    each stands what the store last declined to do there, whatever the box shows by then."""
    for column, box, act in zip(columns, (begun, kept, opened), ("copy", "save", "open")):
        with column:
            shown = ""
            try:
                box(page, now)
            except store.Declined as said:
                ui.notice("warning", plain(shown := str(said)))
            declined(f"{page}/{act}", shown)


def source(one: Kept) -> str:
    """Where a laydown or a list came from, and what of its file is left out."""
    said = [f"A copy of {one.copied[0]}."] if one.copied else []
    if isinstance(one, Casualties) and one.asked:
        said.append(f"Drawn with seed {one.asked['seed']}{', and changed by hand since' if one.changed else ''}.")
    return " ".join([*(said or ["Opened from a file."]), getattr(one, "left", "")]).strip()  # only a list has any left


def begun(page: str, now: Callable[[], Kept]) -> None:
    """Which one is in hand, where it came from, and a copy of it."""
    one, box = now(), f"{page}/copy"
    what = store.WHAT[type(one)]
    in_hand(st, f"{what.capitalize()} in hand", f"{page}/in hand", now)
    ui.note((f"A hand case's own {what}: the owner's specification, shown and not changed here. **Copy it to "
                "change it.**" if one.own else plain(source(one)))
               + " It is in hand until this page is closed or loaded again; save it to keep it.")

    def copy() -> None:
        if tried(box, store.copy, now(), st.session_state[box]):
            st.session_state[box] = ""

    st.text_input("Name for a copy", key=box, placeholder="a name of your own")
    st.button("Copy it", key=f"{page}/copy it", on_click=copy)


def kept(page: str, now: Callable[[], Kept]) -> None:
    """Whether the one in hand is kept in a file, what stands there if it is not, and saving it. A tick to write over is
    for what the file held when it was given: if the file comes to hold anything else, it is asked for again."""
    one = now()
    ui.head("Save")
    if one.own:
        ui.note("It stands in cases/, where this app writes nothing. A copy can be saved.")
        return
    there = store.kept(one)
    file = f"{there.path.parent.name}/{there.path.name}"
    ui.note(plain({"this": f"Saved: {file} holds it as it is now.",
                      "nothing": f"Not saved. It would be kept in {file}.",
                      "folder": f"Not saved, and it cannot be under this name: {file} is a folder, and no file can be "
                                "written in its place. A copy under another name can be saved."}.get(
        there.holds, f"{file} is there already, and holds {there.lost}. Saving this one replaces it.")))
    over = f"{page}/over/{one.name}/{there.mark}"
    if there.lost:
        st.checkbox(f"Write over {plain(there.lost)}", key=over)

    def save() -> None:
        """Save this one as it is by now, whichever is spoken of: a browser can send more than one change at once, and
        what the button and the tick say is of this one. What is in hand is then as the file gives it: nothing is said
        still of what it held before."""
        now()  # which writes in it what was written a moment before
        held = store.hand().named(one)
        leave = there.mark if st.session_state.get(over) else ""
        tried(f"{page}/save", lambda: held.update(
            {one.name: store.opened(store.save(held[one.name], leave).name, type(one))}))

    st.button("Save it", key=f"{page}/save it", on_click=save, disabled=there.holds in ("this", "folder"))


def opened(page: str, now: Callable[[], Kept]) -> None:
    """The files of the folder that keeps what this page is of, and putting one in hand. A tick to throw away what is in
    hand is for the name it was given for: if the file opened holds another by then, the tick is asked for again."""
    ui.head("Open")
    sort, box = type(now()), f"{page}/file"
    folder = store.place(sort)
    file = st.selectbox(f"A {store.WHAT[sort]} saved in {folder.name}/", store.files(folder), index=None, key=box,
                        placeholder="choose a file")
    if file:
        one, lose = store.opened(file, sort), f"{page}/lose/"  # with a name after it, the key of the tick for that name
        if loss := store.lost(one):
            ui.notice("warning", plain(loss))
            st.checkbox("Throw away what is in hand under that name", key=lose + one.name)

        def put(chosen: str) -> None:
            one = store.opened(chosen, sort)
            store.take(one, st.session_state.get(lose + one.name, False))

        def take() -> None:
            """Open the file chosen by now, whichever the button was drawn for: a browser can send more than one change at
            once. If the box was cleared, there is nothing to open."""
            now()  # which writes in it what was written a moment before, so that it is not lost with its place
            if (chosen := st.session_state[box]) and tried(f"{page}/open", put, chosen):
                st.session_state[box] = None

        st.button("Open it", key=f"{page}/open it", on_click=take)


def played(one: Laydown | None = None) -> tuple[dict, dict | None, messages.Told | None]:
    """A laydown, the one in hand if none is given, against the casualties in hand: the engine's input, and the record
    of its run; or, if it is not played, why."""
    one, people = one or store.laydown(), store.casualties()
    raw = run.world(one.name, one.facility, people.name, people.casualty)
    if told := messages.unasked(raw, store.catalogue()):
        return raw, None, told
    try:
        return raw, store.record(raw), None
    except run.Refused as said:
        return raw, None, messages.explain(str(said), raw, store.catalogue())


def in_brief() -> str:
    """The laydown and the list in hand, and how the run of the one against the other stands, in one line."""
    laydown, people = store.laydown(), store.casualties()
    raw, _, refusal = played()
    try:
        stands = "Not played: see Read" if refusal else facts.brief(store.teller(raw).reading)
    except account.Unbalanced:
        stands = "The account of the run does not add up"
    return f"{plain(called(laydown))} against {plain(people.name)} · **{plain(stands)}**"


def own_words(told: messages.Told) -> str:
    """The engine's own words for a refusal; or, for one this app makes before it asks the engine, that it did not."""
    return f"The engine's own words: {plain(told.words)}." if told.words else "This app does not ask the engine to play it."


def refused(told: messages.Told) -> None:
    """A refusal at the head of a page: what it means to a planner, and the engine's own words under it."""
    ui.notice("warning", f"**This laydown is not played against these casualties, so there is no run to read.** "
               f"{plain(told.sentence) or 'The engine refused this, in these words:'}", icon=REFUSED)
    own = f"{own_words(told)} It" if told.sentence else "The engine"
    if not told.sentence:
        st.code(told.words, language=None)
    who = f" Whether casualty {plain(told.casualty)} can be played depends on both the laydown and the casualties." \
        if told.casualty else ""
    ui.note(f"{own} names one thing at a time, so there may be another behind this one.{who}")


def answered(pair: str) -> messages.Told | None:
    """Whether the engine plays the laydown and the list in hand, said in a box at the head of a page; and, if it does
    not, why."""
    _, record, told = played()
    if record:
        ui.notice("status", plain(f"The engine plays {pair}. Read shows the run."))
    else:
        refused(told)
    return told
