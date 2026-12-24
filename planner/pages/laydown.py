"""Laydown: every figure of a facility, set here by the planner, kept and opened, and whether the engine plays it.
Widgets and layout only: the forms come from the catalogue, and what is in hand from the store."""

import streamlit as st

if "asked for" not in st.session_state:  # opened at its own address, and app.py has not run: Streamlit runs it alone
    st.session_state["asked for"] = "pages/laydown.py"
    st.switch_page("app.py")

from planner import design, store, words
from planner.catalogue import Box, Part
from planner.design import Laydown
from planner.messages import Told
from planner.pages import shared
from planner.words import plain

LONG = 34  # a label of more letters than this takes half the width of the page, and not a quarter
NAME, FILE = "laydown/copy", "laydown/file"  # the box for a copy's name, and the one for a file to open


def capital(name: str) -> str:
    return plain(name[:1].upper() + name[1:])


def begun(one: Laydown) -> None:
    """Which laydown is in hand, and a copy of it."""
    now = store.hand()
    shared.in_hand("Laydown in hand", [*now.laydowns], one.name, "laydown/in hand", lambda name: store.choose(name),
                   lambda name: shared.called(now.laydowns[name]))
    st.caption("A hand case's own laydown: the owner's specification, shown and not changed here. **Copy it to change "
               "it.**" if one.own else plain(f"A copy of {one.copied[0]}." if one.copied else "Opened from a file.")
               + " It is in hand until this page is closed or loaded again; save it to keep it.")

    def copy() -> None:
        if shared.tried("copy", store.copy, st.session_state[NAME]):
            st.session_state[NAME] = ""

    st.text_input("Name for a copy", key=NAME, placeholder="a name of your own")
    st.button("Copy it", key="laydown/copy it", on_click=copy)
    shared.declined("copy")


def kept(one: Laydown) -> None:
    """Whether the laydown in hand is kept in a file, and saving it."""
    st.markdown("**Save**")
    if one.own:
        st.caption("It stands in cases/, where this app writes nothing. A copy can be saved.")
        return
    try:
        path, holds = store.kept(one)
    except store.Declined as said:
        st.warning(plain(said))
        return
    over = f"laydown/over/{one.name}"
    st.caption(plain({"this": f"Saved: designs/{path.name} holds it as it is now.",
                      "nothing": f"Not saved. It would be kept in designs/{path.name}."}.get(
        holds, f"designs/{path.name} is there already, and what it holds is not this laydown as it is now.")))
    if holds == "another":
        st.checkbox("Write over what the file holds", key=over)

    def save() -> None:
        shared.tried("save", store.save, store.laydown(), st.session_state.get(over, False))

    st.button("Save it", key="laydown/save it", on_click=save, disabled=holds == "this")
    shared.declined("save")


def opened() -> None:
    """The files of designs/, and putting one in hand."""
    st.markdown("**Open**")
    file = st.selectbox("A laydown saved in designs/", store.files(), index=None, key=FILE,
                        placeholder="choose a file")
    if file:
        try:
            one = store.opened(file)
        except store.Declined as said:
            st.warning(plain(said))
            return
        over = f"laydown/lose/{one.name}"
        if loss := store.lost(one):
            st.warning(plain(loss))
            st.checkbox("Throw away what is in hand under that name", key=over)

        def take() -> None:
            if shared.tried("open", lambda: store.take(store.opened(file), st.session_state.get(over, False))):
                st.session_state[FILE] = None

        st.button("Open it", key="laydown/open it", on_click=take)
    shared.declined("open")


def box(one: Laydown, b: Box, told: Told | None) -> None:
    """One figure in its box, and under it what the engine refuses of it. The box takes the figure from the laydown in
    hand and gives back whatever is written in it, which is the engine's to refuse and not the box's."""
    key = f"{one.name}/{store.hand().taken}/{'.'.join(map(str, b.path))}"
    value = design.at(one.facility, b.path)

    def write() -> None:
        now = st.session_state[key]
        shared.tried("edit", store.edit, b.path, b.choices[now] if b.kind == "choice" else now)

    given = dict(key=key, disabled=one.own, on_change=write)
    if b.kind == "number":
        st.number_input(capital(b.name), min_value=0, step=1, value=value, **given)
    elif b.kind == "text":
        st.text_input(capital(b.name), value=value, **given)
    else:
        st.selectbox(capital(b.name), [*b.choices], index=[*b.choices].index(b.written(value)), **given)
    if told and b.path in told.about:
        st.warning(plain(told.sentence), icon=shared.REFUSED)
        st.caption(f"The engine's own words: {plain(told.words)}")


def rows(one: Laydown, boxes: list[Box], told: Told | None) -> None:
    """Boxes side by side: four to a row, or two if one of them has a long name."""
    wide = 2 if any(len(b.name) > LONG for b in boxes) else 4
    for n in range(0, len(boxes), wide):
        for column, b in zip(st.columns(wide), boxes[n:n + wide]):
            with column:
                box(one, b, told)


def part(one: Laydown, p: Part, told: Told | None) -> None:
    """One place, the platform or the policy: its own figures, then each table of figures within it."""
    kind = words.KINDS.get(p.kind, p.kind)
    with st.container(border=True):
        st.subheader(capital(kind) if p.name == kind else plain(f"{p.name} · {kind}"))
        if not p.boxes:
            st.markdown(plain("data/facility.toml has no form for a place of this kind, so its figures are not shown."))
        rows(one, [b for b in p.boxes if not b.group], told)
        for group in dict.fromkeys(b.group for b in p.boxes if b.group):
            st.markdown(f"**{capital(words.GROUPS.get(group, group))}**")
            within = [b for b in p.boxes if b.group == group]
            rows(one, within, told)
            staff = [words.RESOURCES.get(b.counts, b.counts) for b in within if b.counts and b.scale > 1]
            if staff:
                st.markdown(plain(
                    "Staff do not rise by themselves when places do. As the engine stands, a casualty can wait for "
                    f"{' or '.join(f'a {name}' for name in staff)}, and a run can lock for want of one."))
        if p.kind == "policy":
            st.markdown("**What the engine plays today, and no box sets**")
            st.markdown(shared.bullets(store.catalogue().facts(one.facility)))


def changed(one: Laydown) -> None:
    """What has changed since the laydown was copied, figure by figure."""
    if one.copied:
        source, was = one.copied
        st.subheader("What has changed since it was copied")
        found = store.catalogue().changes(was, one.facility | {"name": was.get("name")})
        st.markdown(shared.bullets([f"{figure}: was {before}, now {now}" for figure, before, now in found] or [
            f"nothing but its name: every figure is as it was in {source}"]))


def page() -> None:
    st.title("Laydown")
    st.markdown("Set out a facility here: the planner sets every figure of it, and this app neither chooses the "
                "facility nor improves it.")
    one = store.laydown()
    for column, show in zip(st.columns(3, border=True), (lambda: begun(one), lambda: kept(one), opened)):
        with column:
            show()
    _, record, told = shared.played()
    if record:
        st.info(plain(f"The engine plays {one.name} against the casualties in hand, {store.casualties().name}. Read "
                      "shows the run."))
    else:
        shared.refused(told)
    shared.declined("edit")
    for p in store.catalogue().parts(one.facility):
        part(one, p, told)
    changed(one)


page()
