"""Laydown: the places of a facility and every figure of them, set here by the planner, kept and opened, and whether the
engine plays it. Widgets and layout only: the forms come from the catalogue, and what is in hand from the store."""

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

ACROSS, LONG = 6, 70  # fields in a row; and one whose name has more letters than this, or a choice, takes two of them


def capital(name: str) -> str:
    return plain(words.capital(name))


def box(one: Laydown, b: Box) -> None:
    """One figure in its box. The box takes the figure from the laydown in hand and gives back whatever is written in it,
    which is the engine's to refuse and not the box's."""
    key = f"{one.name}/{store.hand().taken}/{'.'.join(map(str, b.path))}"
    value = design.at(one.facility, b.path)

    def write() -> None:
        now = st.session_state[key]
        # in the laydown as it is by now, whichever is spoken of and wherever its places stand: a browser can send more
        # than one change at once. The figure of a place that has gone meanwhile has gone with it
        held = store.hand().laydowns[one.name]
        if path := design.moved(b.path, one.facility, held.facility):
            shared.tried("edit", store.change, design.edited(
                held, path, b.choices.get(now) if b.kind == "choice" else typed(now)))

    given = dict(key=key, disabled=one.own, on_change=write)
    if b.kind == "number":
        shared.figure(st, capital(b.name), value, **given)
    elif b.kind == "text":
        st.text_input(capital(b.name), value=value, **given)
    else:
        there = None if value is None else [*b.choices].index(b.written(value))
        st.selectbox(capital(b.name), [*b.choices], index=there, **given)


def row(one: Laydown, name: str, boxes: list[Box], told: Told | None) -> None:
    """One row of a table: its name, and its figures side by side; and under it what the engine refuses of any."""
    lines = [[]]
    for b in boxes:
        wide = 2 if len(b.name) > LONG or b.kind == "choice" else 1
        if sum(w for w, _ in lines[-1]) + wide > ACROSS:
            lines.append([])
        lines[-1].append((wide, b))
    for line in filter(None, lines):
        with ui.row(name if line is lines[0] else "", ".".join(map(str, line[0][1].path)), [w for w, _ in line],
                    ACROSS) as fields:
            for field, (_, b) in zip(fields, line):
                with field:
                    box(one, b)
    if told and any(b.path in told.about for b in boxes):
        ui.notice("warning", plain(told.sentence), icon=shared.REFUSED)
        ui.note(shared.own_words(told))


def titled(p: Part) -> str:
    """What a place, a platform or the policy is called: the planner's name for it, and what it is."""
    kind = words.KINDS.get(p.kind, p.kind)
    return capital(kind) if p.name == kind else plain(f"{p.name} · {kind}")


def places(one: Laydown, parts: list[Part], told: Told | None) -> None:
    """The places, a row to each: its own figures, the things it has among them. Each kind that it may have besides is
    offered, and one that it may do without can be taken away; and which route plays them, and why."""
    ui.section("Places")
    tables = store.catalogue()
    moot, spare = tables.moot(one.facility), tables.removable(one.facility)
    for p in parts:
        if p.boxes:
            row(one, titled(p), [b for b in p.boxes if not b.under and b.field not in moot], told)
        else:
            ui.head(titled(p))
            ui.body(plain("data/facility.toml has no form for a place of this kind, so its figures are not shown."))
        if p.kind in spare:
            standing(one, p.kind, "", f"Take the {words.KINDS[p.kind]} away", there=False)
    for kind in tables.addable(one.facility):
        standing(one, kind, capital(words.KINDS[kind]), f"Add a {words.KINDS[kind]}", there=True)
    if line := tables.routed(one.facility, one.own):
        ui.body(plain(line))


def standing(one: Laydown, kind: str, name: str, act: str, there: bool) -> None:
    """A row with one button, which gives the laydown a place of a kind, or takes that away with all its figures."""
    with ui.row(name, f"place/{kind}", [2], ACROSS) as (field, *_), field:
        if there:
            ui.note("None in this laydown. One that is added has no figure in it until the planner writes them.")
        st.button(plain(act), key=f"laydown/{act}", disabled=one.own, on_click=shared.tried,
                  args=("edit", store.with_place, one.name, kind, there))


def staff(one: Laydown, parts: list[Part], told: Told | None) -> None:
    """The staff of each place, and each other table of figures within it; and whether a casualty waits for any."""
    ui.section("Staff")
    if not any(b.under for p in parts for b in p.boxes):
        ui.body(words.UNSTAFFED)
    for p in parts:
        for head in dict.fromkeys(b.under for b in p.boxes if b.under):
            name = titled(p) + (f", {plain(head)}" if head != words.STAFF else "")
            row(one, name, [b for b in p.boxes if b.under == head], told)
    counted = {b.counts: b.scale for p in parts for b in p.boxes if b.under and b.counts}
    limits, measured = words.staffing(counted, store.catalogue().measured)
    if limits or measured:
        ui.note(plain("Staff do not rise by themselves when places do. As the engine stands, " + "; ".join(
            filter(None, [limits and f"a casualty can wait for {limits}, and a run can lock for want of one",
                          measured and f"no casualty waits for {measured}: what is drawn beyond those written "
                          "here is counted on Read"])) + "."))


def platforms_and_policy(one: Laydown, parts: list[Part], told: Told | None) -> None:
    """The platforms, a row to each; and the policy, with what the engine plays and no box sets."""
    ui.section("Platforms")
    for p in parts:
        if p.kind == "platform":
            row(one, titled(p), p.boxes, told)
    policy, moot = next(p for p in parts if p.kind == "policy"), store.catalogue().moot(one.facility)
    ui.section("Policy")
    row(one, "Set by the planner", [b for b in policy.boxes if b.field not in moot], told)
    ui.head("What the engine plays today, and no box sets")
    ui.body(ui.bullets(store.catalogue().facts(one.facility)))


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
    ui.note("The planner sets every figure of the facility: this app neither chooses the facility nor improves it.")
    one = store.laydown()
    shared.shelf(st.columns(3), "laydown", store.laydown)
    told = shared.answered(f"{one.name} against the casualties in hand, {store.casualties().name}")
    shared.declined("edit")
    if parts := store.catalogue().parts(one.facility):
        within = [p for p in parts if p.kind not in ("platform", "policy")]
        places(one, within, told)
        staff(one, within, told)
        platforms_and_policy(one, parts, told)
    changed(one)


shared.framed("Laydown", page)
