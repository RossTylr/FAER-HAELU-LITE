"""Laydown: every figure of a facility, set here by the planner, kept and opened, and whether the engine plays it.
Widgets and layout only: the forms come from the catalogue, and what is in hand from the store."""

import streamlit as st

if "asked for" not in st.session_state:  # opened at its own address, and app.py has not run: Streamlit runs it alone
    st.session_state["asked for"] = "pages/laydown.py"
    st.switch_page("app.py")

from planner import design, store, words
from planner.catalogue import Box, Part, typed
from planner.design import Laydown
from planner.messages import Told
from planner.pages import shared
from planner.pages.shared import Shelf
from planner.words import plain

LONG = 34  # a label of more letters than this takes half the width of the page, and not a quarter


def capital(name: str) -> str:
    return plain(words.capital(name))


def box(one: Laydown, b: Box, told: Told | None) -> None:
    """One figure in its box, and under it what the engine refuses of it. The box takes the figure from the laydown in
    hand and gives back whatever is written in it, which is the engine's to refuse and not the box's."""
    key = f"{one.name}/{store.hand().taken}/{'.'.join(map(str, b.path))}"
    value = design.at(one.facility, b.path)

    def write() -> None:
        now = st.session_state[key]
        shared.tried("edit", store.edit, one.name, b.path, b.choices[now] if b.kind == "choice" else typed(now))

    given = dict(key=key, disabled=one.own, on_change=write)
    if b.kind == "number":
        shared.figure(st, capital(b.name), value, **given)
    elif b.kind == "text":
        st.text_input(capital(b.name), value=value, **given)
    else:
        st.selectbox(capital(b.name), [*b.choices], index=[*b.choices].index(b.written(value)), **given)
    if told and b.path in told.about:
        st.warning(plain(told.sentence), icon=shared.REFUSED)
        st.caption(shared.own_words(told))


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
            staff = {b.counts: f"a {words.RESOURCES.get(b.counts, b.counts)}" for b in within if b.counts and b.scale > 1}
            measured = " or ".join(name for r, name in staff.items() if r in store.catalogue().measured)
            limits = " or ".join(name for r, name in staff.items() if r not in store.catalogue().measured)
            if staff:
                st.markdown(plain("Staff do not rise by themselves when places do. As the engine stands, " + "; ".join(
                    filter(None, [limits and f"a casualty can wait for {limits}, and a run can lock for want of one",
                                  measured and f"no casualty waits for {measured}: what is drawn beyond those written "
                                  "here is counted on Read"])) + "."))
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
    one, now = store.laydown(), store.hand().laydowns
    shelf = Shelf("laydown", "laydown", store.DESIGNS, store.laydown, lambda: now, store.opened)
    first, second, third = st.columns(3, border=True)
    with first:
        shared.begun(shelf, lambda name: store.choose(laydown=name), f"A copy of {one.copied[0]}." if one.copied else
                     "Opened from a file.", lambda name: shared.called(now[name]))
    with second:
        shared.kept(shelf)
    with third:
        shared.opened(shelf)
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
