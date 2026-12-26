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
from planner.ui import blocks as ui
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
        # in the laydown as it is by now, whichever is spoken of: a browser can send more than one change at once
        shared.tried("edit", store.change, design.edited(
            store.hand().laydowns[one.name], b.path, b.choices[now] if b.kind == "choice" else typed(now)))

    given = dict(key=key, disabled=one.own, on_change=write)
    if b.kind == "number":
        shared.figure(st, capital(b.name), value, **given)
    elif b.kind == "text":
        st.text_input(capital(b.name), value=value, **given)
    else:
        st.selectbox(capital(b.name), [*b.choices], index=[*b.choices].index(b.written(value)), **given)
    if told and b.path in told.about:
        ui.notice("warning", plain(told.sentence), icon=shared.REFUSED)
        ui.note(shared.own_words(told))


def rows(one: Laydown, boxes: list[Box], told: Told | None) -> None:
    """Boxes side by side: four to a row, or two if one of them has a long name."""
    wide = 2 if any(len(b.name) > LONG for b in boxes) else 4
    for n in range(0, len(boxes), wide):
        for column, b in zip(st.columns(wide), boxes[n:n + wide]):
            with column:
                box(one, b, told)


def part(one: Laydown, p: Part, told: Told | None) -> None:
    """One place, the platform or the policy: its own figures, the things it has among them; then its staff, and each
    other table of figures within it."""
    kind, catalogue = words.KINDS.get(p.kind, p.kind), store.catalogue()
    offered = [b for b in p.boxes if b.path not in catalogue.moot]
    with st.container():
        ui.section(capital(kind) if p.name == kind else plain(f"{p.name} · {kind}"))
        if not p.boxes:
            ui.body(plain("data/facility.toml has no form for a place of this kind, so its figures are not shown."))
        rows(one, [b for b in offered if not b.under], told)
        for head in dict.fromkeys(b.under for b in offered if b.under):
            ui.body(f"**{capital(head)}**")
            within = [b for b in offered if b.under == head]
            rows(one, within, told)
            limits, measured = words.staffing({b.counts: b.scale for b in within if b.counts}, catalogue.measured)
            if limits or measured:
                ui.body(plain("Staff do not rise by themselves when places do. As the engine stands, " + "; ".join(
                    filter(None, [limits and f"a casualty can wait for {limits}, and a run can lock for want of one",
                                  measured and f"no casualty waits for {measured}: what is drawn beyond those written "
                                  "here is counted on Read"])) + "."))
        if p.kind == "policy":
            ui.body("**What the engine plays today, and no box sets**")
            ui.body(ui.bullets(catalogue.facts(one.facility)))


def changed(one: Laydown) -> None:
    """What has changed since the laydown was copied, figure by figure."""
    if one.copied:
        source, was = one.copied
        ui.section("What has changed since it was copied")
        found = store.catalogue().changes(was, one.facility | {"name": was.get("name")})
        ui.body(ui.bullets([f"{figure}: was {before}, now {now}" for figure, (before, now) in found] or [
            f"nothing but its name: every figure is as it was in {source}"]))


def page() -> None:
    ui.title("Laydown")
    ui.body("Set out a facility here: the planner sets every figure of it, and this app neither chooses the "
                "facility nor improves it.")
    one = store.laydown()
    shared.shelf(st.columns(3), "laydown", store.laydown)
    told = shared.answered(f"{one.name} against the casualties in hand, {store.casualties().name}")
    shared.declined("edit")
    for p in store.catalogue().parts(one.facility):
        part(one, p, told)
    changed(one)


shared.framed("Laydown", page)
