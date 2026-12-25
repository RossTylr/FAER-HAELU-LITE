"""Casualties: the list a laydown is played against, written row by row or drawn from what the planner asks for. Widgets
and layout only: a list is the store's, its cells are roster's, and a draw is stream's."""

from dataclasses import replace

import streamlit as st

if "asked for" not in st.session_state:  # opened at its own address, and app.py has not run: Streamlit runs it alone
    st.session_state["asked for"] = "pages/casualties.py"
    st.switch_page("app.py")

import pandas as pd

from planner import charts, design, roster, store, stream, words
from planner.catalogue import read, typed
from planner.design import Casualties
from planner.pages import shared
from planner.words import count, number, plain

BASE = "casualties/base"  # the grid's key, and what it was last begun from
SHAPES = (("circle", "●"), ("diamond", "◆"), ("square", "■"), ("triangle-up", "▲"))  # one to each level of care
NONE, UNKNOWN = ("cross", "✚"), ("x", "✕")  # for needs that fit no level, and for needs that are not all written


def column(field: str, numbers: bool) -> dict:
    """How the grid writes a column: its name in plain words, and what may be written in it, or numbers, if nobody
    writes in it. What the engine takes one value of is given to a new row, and shown."""
    name = words.CASUALTY[field].capitalize()
    if field in roster.CHOICES:
        given = roster.NO.get(roster.GIVEN.get(field))
        return st.column_config.SelectboxColumn(name, options=roster.CHOICES[field], default=given)
    if field in roster.TEXT or field == roster.LEVEL:
        return st.column_config.TextColumn(name, pinned=field == "id")
    figure = st.column_config.NumberColumn if numbers else st.column_config.TextColumn
    return figure(name, alignment="right")


def framed(cells: list[dict], fields: list[str], numbers: tuple[str, ...] = ()) -> pd.DataFrame:
    """Cells as a table with a column to each field, whether or not there is a row. A blank stays a blank. All of it is
    text, which a browser hands over as it was typed, but for the columns of numbers. A browser sorts those as numbers,
    and shows in them the number it hands over: what is none it does not take, and what stood there stands."""
    cells = [{f: read(v) if f in numbers else v if v is None else str(v) for f, v in cell.items()} for cell in cells]
    frame = pd.DataFrame(cells, columns=fields, dtype=object)
    return frame.assign(**{f: pd.to_numeric(frame[f], errors="coerce").astype("Float64") for f in numbers})


# ---- the list, in a grid


def grid_key() -> str:
    """The key of the grid: another each time one is begun. So if it is in the session, a grid begun from the list in
    hand is on the page, with whatever is written over it."""
    return f"casualties/{store.hand().casualties}/{store.hand().taken}"


def standing() -> list[dict]:
    """The cells that stand in the grid: those it was begun from, with what is written over them."""
    key, base, fields = st.session_state[BASE]
    over = st.session_state[key]
    kept = [cell | over["edited_rows"].get(n, {}) for n, cell in enumerate(base) if n not in over["deleted_rows"]]
    return kept + [dict.fromkeys(fields) | row for row in over["added_rows"]]


def listed() -> Casualties:
    """The list in hand, with whatever stands in the grid written in it. The grid calls this when it is written in, and
    a button when it asks for the list, so that neither acts before what was written in the same step is in hand."""
    one = store.casualties()
    if not one.own and grid_key() in st.session_state:
        if not design.same(rows := roster.rows(standing()), one.casualty):
            store.change(replace(one, casualty=rows))
    return store.casualties()


def grid() -> None:
    """The list, row by row. What is written in it is in hand at once. The grid is begun from the list, and keeps what
    is written over it until the page is left. It is begun again when that changes a level of care, which it cannot show
    otherwise, because that column is worked out and not written."""
    one, catalogue = listed(), store.catalogue()
    if grid_key() not in st.session_state or [cell[roster.LEVEL] or "" for cell in standing()] != [
            roster.level(row, catalogue) for row in one.casualty]:
        store.hand().taken += 1
        st.session_state[BASE] = (grid_key(), roster.cells(one.casualty, catalogue),
                                  roster.fields(one.casualty, catalogue))
    key, base, fields = st.session_state[BASE]
    figures = tuple(f for f in fields if f not in (*roster.TEXT, *roster.CHOICES, roster.LEVEL))
    st.data_editor(framed(base, fields, figures if one.own else ()), key=key, hide_index=True, placeholder="",
                   column_config={f: column(f, one.own) for f in fields}, alt="The list of casualties",
                   num_rows="fixed" if one.own else "dynamic", disabled=one.own or [roster.LEVEL], on_change=listed)
    st.caption("The engine plays casualties who arrive resuscitated, and no resuscitation; a row added here is given as "
               "one who does. A type's name is a label on a row of durations and needs, and carries no clinical meaning "
               "here. A blank cell is left out of the list, and the engine says what a row still needs.")


def arriving(one: Casualties) -> None:
    """The arrival strip, with the key to its marks, and how many have none. What is counted is what is drawn."""
    catalogue, there = store.catalogue(), charts.placed(one.casualty)
    cared, bare = roster.cared(there, catalogue), len(one.casualty) - len(there)
    known = dict(zip((words.LEVELS[need["kind"]] for need in catalogue.forms["need"]), SHAPES)) | {roster.NONE: NONE}
    marks = {name: known.get(name, UNKNOWN) for name in sorted(cared, key=lambda name: [*known, name].index(name))}
    st.plotly_chart(charts.arrivals(one.casualty, lambda row: roster.level(row, catalogue) or roster.UNSAID,
                                    {name: shape for name, (shape, _) in marks.items()}, f"casualties {one.name}"),
                    theme=None, key="casualties/strip", config=dict(displayModeBar=False),
                    alt=f"When each of {count(len(there), 'casualty')} arrives, by priority")
    said = ["Nobody is in this list."] if not one.casualty else []
    if there:
        said.append(f"{count(len(there), 'casualty')} drawn, a mark to each; its shape is the level of care it needs after "
                    "surgery: " + "; ".join(f"{sign} {name} ({number(len(cared[name]))})"
                                            for name, (_, sign) in marks.items()) + ".")
    if bare:
        said.append(f"{count(bare, 'casualty')} not drawn, with no minute or no priority written yet.")
    st.caption(plain(" ".join(said)) + " Priority says who goes first; level of care says which kind of place. Neither "
               "is worked out from the other.")


# ---- a list drawn, and what was asked for


def compared(one: Casualties) -> None:
    """What was asked for beside the list as it is."""
    if one.asked:
        st.subheader("Asked for, and drawn")
        now = "in the list as it is now" if one.changed else "drawn"
        cared = {name: len(who) for name, who in roster.cared(one.casualty, store.catalogue()).items()}
        shared.table({name: {"asked for": asked, now: there} for name, asked, there in stream.against(
            one.asked, one.casualty, cared)}, "What was asked for beside what was drawn")
        st.caption("There may be more casualties or fewer than were asked for, because each arrival is drawn after the "
                   "one before until the days are over; and the shares of a short list may lie far from those asked "
                   "for." + (" The list was changed by hand after it was drawn." if one.changed else ""))


def kinds(one: Casualties, given: list[dict], key: str, filled: dict) -> None:
    """The kinds of a draw in a grid, a row to each. What is written stands beside the kind it was written for, so the
    grid is begun again if the kinds change, and never while they stand: that would lose the cell being written in."""
    place = roster.place(given)
    now, shown = f"{key}/{place}", roster.standing(given, filled)

    def keep() -> None:
        filled[place] = given, [cell | st.session_state[now]["edited_rows"].get(n, {}) for n, cell in enumerate(shown)]

    frame = framed(shown, [*shown[0]] if shown else ["weight"], ("weight",))
    frame.index = range(1, len(frame) + 1)
    st.markdown(plain(f"In each figure write {stream.WAYS}. " + (
        "The kinds are those this list was drawn from, which a change made to it by hand does not touch." if one.asked
        else "The kinds are those of the list in hand, but for a casualty with no type yet; if they change, this grid is "
             "begun again from them.")))
    config = {f: st.column_config.TextColumn(words.CASUALTY[f].capitalize()) for f in frame.columns}
    config |= {"weight": st.column_config.NumberColumn("Weight"),
               "_index": st.column_config.Column("Kind")}
    st.data_editor(frame, key=now, disabled=roster.fixed(shown), column_config=config, on_change=keep,
                   alt="The kinds of casualty", placeholder="")


def drawing(one: Casualties) -> None:
    """The form a new list is drawn from. It begins from what the list in hand was drawn from, or, if it was not drawn,
    from its own kinds and mix as they are now. What is filled in is kept with that list for the session, whatever is
    done to its rows: Streamlit forgets a box when its page is left."""
    st.subheader("Draw a list")
    st.markdown("The same figures and the same seed draw the same list. Priority and kind are drawn apart: a T2 may "
                "need critical care, and a T1 ward care.")
    begin, (since, filled) = one.asked or stream.begun(one.casualty), store.hand().forms[one.name]
    key = f"casualties/draw/{one.name}/{since}"  # another for a list put in hand afresh by its name

    def keep(field: str, box: str) -> None:
        filled[field] = typed(st.session_state[box])

    for column, (field, value) in zip([*st.columns(3), *st.columns(3)], roster.numbers(begin).items()):
        box = f"{key}/{value}/{field}"  # another when the figure it begins from changes: one not filled in follows it
        shared.figure(column, stream.NUMBERS[field][0], filled.get(field, value), box, on_change=keep, args=(field, box))
    kinds(one, begin["kind"], key, filled)
    name = st.text_input("Name for the list", filled.get("name", ""), key=f"{key}/name", on_change=keep,
                         args=("name", f"{key}/name"), placeholder="a name of your own")
    spec, faults = roster.drafted(begin, filled)
    if st.button("Draw it", key="casualties/draw it") and shared.tried("draw", store.draw, name, spec, faults):
        filled.pop("name", None)  # which is the new list's now
        st.rerun()
    shared.declined("draw")


def page() -> None:
    st.title("Casualties")
    st.markdown("Set out who arrives, when, and what each needs. The list is written or drawn by the planner: it is an "
                "input to a run, and not a forecast.")
    boxes, head = st.columns(3, border=True), st.container()
    st.subheader("When they arrive")
    strip = st.container()
    st.subheader("The list")
    grid()
    one = store.casualties()  # as the grid has just left it: everything else on the page is drawn from this
    shared.shelf(boxes, "casualties", listed)
    with head:
        shared.answered(f"{one.name} against the laydown in hand, {store.laydown().name}")
    with strip:
        arriving(one)
    compared(one)
    drawing(one)


page()
