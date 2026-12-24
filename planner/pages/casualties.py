"""Casualties: the list a laydown is played against, written row by row or drawn from what the planner asks for. Widgets
and layout only: a list is the store's, its cells are roster's, and a draw is stream's."""

import streamlit as st

if "asked for" not in st.session_state:  # opened at its own address, and app.py has not run: Streamlit runs it alone
    st.session_state["asked for"] = "pages/casualties.py"
    st.switch_page("app.py")

import pandas as pd

from planner import charts, design, roster, store, stream, words
from planner.catalogue import BIGGEST
from planner.design import Casualties
from planner.pages import shared
from planner.pages.shared import Shelf
from planner.words import count, number, plain

BASE = "casualties/base"  # the grid's key, and what it was last begun from
AGAIN = "casualties/again"  # how many times it has been begun again since the session began
SHAPES = (("circle", "●"), ("diamond", "◆"), ("square", "■"), ("triangle-up", "▲"))  # one to each level of care
NONE, UNKNOWN = ("cross", "✚"), ("x", "✕")  # for needs that fit no level, and for needs that are not all written


def source(one: Casualties) -> str:
    """Where the list in hand came from."""
    said = [f"A copy of {one.copied[0]}."] if one.copied else []
    if one.asked:
        said.append(f"Drawn with seed {one.asked['seed']}{', and changed by hand since' if one.changed else ''}.")
    return " ".join(said) or "Opened from a file."


def columns(frame: pd.DataFrame) -> dict:
    """How the grid writes each column: its name in plain words, and what may be written in it. What the engine takes one
    value of is given to a new row, and shown."""
    out = {}
    for field in frame.columns:
        name = words.CASUALTY.get(field, field).capitalize()
        if field in roster.CHOICES:
            out[field] = st.column_config.SelectboxColumn(name, options=roster.CHOICES[field],
                                                          default=roster.NO.get(roster.GIVEN.get(field)))
        elif field in roster.TEXT or field == roster.LEVEL:
            out[field] = st.column_config.TextColumn(name, pinned=field == "id")
        else:
            out[field] = st.column_config.NumberColumn(name, min_value=0, max_value=BIGGEST, step=1)
    return out


def framed(cells: list[dict], fields: list[str], words: tuple[str, ...]) -> pd.DataFrame:
    """Cells as a table with a column to each field, whether or not there is a row: words in some, and in the others
    whole numbers that stay whole. A blank stays a blank."""
    return pd.DataFrame(cells, columns=fields, dtype=object).astype({f: "Int64" for f in fields if f not in words})


def cells(rows: list[dict]) -> list[dict]:
    """The same, back: a blank is None, and a number is a plain one."""
    return [{f: None if pd.isna(v) or v == "" else v if isinstance(v, str) else int(v) for f, v in row.items()}
            for row in rows]


# ---- the list, in a grid


def grid_key() -> str:
    """The key of the grid: another for each list put in hand, and each time the grid is begun again."""
    return f"casualties/{store.hand().casualties}/{store.hand().taken}/{st.session_state.get(AGAIN, 0)}"


def begun() -> bool:
    """Whether a grid begun from the list in hand is on the page, with whatever is written over it."""
    return grid_key() in st.session_state and st.session_state.get(BASE, ("",))[0] == grid_key()


def standing() -> list[dict]:
    """The cells that stand in the grid: those it was begun from, with what is written over them."""
    key, base, fields = st.session_state[BASE]
    over = st.session_state[key]
    kept = [cell | over["edited_rows"].get(n, {}) for n, cell in enumerate(base) if n not in over["deleted_rows"]]
    return cells(kept + [dict.fromkeys(fields) | row for row in over["added_rows"]])


def listed() -> Casualties:
    """The list in hand, with whatever stands in the grid written in it. The grid calls this when it is written in, and
    a button when it asks for the list, so that neither acts before what was written in the same step is in hand."""
    one = store.casualties()
    if not one.own and begun() and not design.same(rows := roster.rows(standing()), one.casualty):
        store.rewrite(rows)
    return store.casualties()


def grid() -> None:
    """The list, row by row. What is written in it is in hand at once. The grid is begun from the list, and keeps what
    is written over it until the page is left. It is begun again when that changes a level of care, which it cannot show
    otherwise, because that column is worked out and not written."""
    one, catalogue = listed(), store.catalogue()
    if begun() and [cell[roster.LEVEL] or "" for cell in standing()] != [
            roster.level(row, catalogue) for row in one.casualty]:
        st.session_state[AGAIN] = st.session_state.get(AGAIN, 0) + 1
    if not begun():
        st.session_state[BASE] = (grid_key(), roster.cells(one.casualty, catalogue),
                                  roster.fields(one.casualty, catalogue))
    key, base, fields = st.session_state[BASE]
    frame = framed(base, fields, (*roster.TEXT, *roster.CHOICES, roster.LEVEL))
    st.data_editor(frame, key=key, column_config=columns(frame), hide_index=True, alt="The list of casualties",
                   num_rows="fixed" if one.own else "dynamic", disabled=one.own or [roster.LEVEL], placeholder="",
                   on_change=listed)
    st.caption("The engine plays casualties who arrive resuscitated, and no resuscitation; a row added here is given as "
               "one who does. A type's name is a label on a row of durations and needs, and carries no clinical meaning "
               "here. A blank cell is left out of the list, and the engine says what a row still needs.")


def choose(name: str) -> None:
    """Speak of another list, once what stands in the grid is written in this one."""
    listed()
    store.choose(casualties=name)


def arriving(one: Casualties) -> None:
    """The arrival strip, with the key to its marks, and how many have none. What is counted is what is drawn."""
    catalogue, there = store.catalogue(), charts.placed(one.casualty)
    cared, bare = roster.cared(there, catalogue), len(one.casualty) - len(there)
    known = dict(zip((words.care([need["kind"]]) for need in catalogue.forms["need"]), SHAPES)) | {roster.NONE: NONE}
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
            one.asked, one.casualty, cared)}, 480, "What was asked for beside what was drawn")
        st.caption("There may be more casualties or fewer than were asked for, because each arrival is drawn after the "
                   "one before until the days are over; and the shares of a short list may lie far from those asked "
                   "for." + (" The list was changed by hand after it was drawn." if one.changed else ""))


def kinds(one: Casualties, given: list[dict], key: str, filled: dict) -> tuple[list[dict], list[str]]:
    """The kinds of a draw in a grid, a row to each, and what is asked of them. What is written stands beside the kind it
    was written for, so the grid is begun again if the kinds change."""
    now = f"{key}/kinds/{design.digest(given)}"
    shown = filled.get(now) or roster.kinds(given)

    def keep() -> None:
        filled[now] = [cell | st.session_state[now]["edited_rows"].get(n, {}) for n, cell in enumerate(shown)]

    fields = [*shown[0]] if shown else ["weight"]
    frame = framed(shown, fields, tuple(f for f in fields if f != "weight"))
    frame.index = range(1, len(frame) + 1)
    st.markdown(plain(f"In each figure write {stream.WAYS}. " + (
        "The kinds are those this list was drawn from, which a change made to it by hand does not touch." if one.asked
        else "The kinds are those of the list in hand, but for a casualty with no type yet; if they change, this grid is "
             "begun again from them.")))
    config = {f: st.column_config.TextColumn(roster.called(f).capitalize()) for f in frame.columns}
    config |= {"weight": st.column_config.NumberColumn("Weight", min_value=0, max_value=BIGGEST, step=1),
               "_index": st.column_config.Column("Kind")}
    found = st.data_editor(frame, key=now, disabled=roster.fixed(shown), column_config=config, on_change=keep,
                           alt="The kinds of casualty", placeholder="")
    return roster.asked(cells(found.to_dict("records")), given)


def drawing(one: Casualties) -> None:
    """The form a new list is drawn from. It begins from what the list in hand was drawn from, or, if it was not drawn,
    from its own kinds and mix. What is filled in is kept with that list for the session: Streamlit forgets a box when
    its page is left."""
    st.subheader("Draw a list")
    st.markdown("The same figures and the same seed draw the same list. Priority and kind are drawn apart: a T2 may "
                "need critical care, and a T1 ward care.")
    begin = one.asked or stream.begun(one.casualty)
    key = f"casualties/draw/{one.name}/{store.hand().since[one.name]}"  # another for a list put in hand anew by its name
    filled = st.session_state.setdefault(f"{key}/filled", {})

    def keep(field: str) -> None:
        filled[field] = st.session_state[f"{key}/{field}"]

    def ask(column, name: str, field: str, value: int) -> int:
        return column.number_input(name, 0, BIGGEST, filled.get(field, value), 1, key=f"{key}/{field}", on_change=keep,
                                   args=(field,))

    top, mix = st.columns(3), st.columns(3)
    spec = {field: ask(column, name, field, begin[field]) for column, name, field in zip(
        top, ("Seed", "Casualties a day", "Days"), ("seed", "per_day", "days"))}
    spec["priority"] = {p: ask(column, f"Weight of {p}", p, begin["priority"].get(p, 0))
                        for column, p in zip(mix, stream.PRIORITIES)}
    spec["kind"], faults = kinds(one, begin["kind"], key, filled)
    name = st.text_input("Name for the list", filled.get("name", ""), key=f"{key}/name", on_change=keep, args=("name",),
                         placeholder="a name of your own")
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
    shelf = Shelf("casualties", "list", store.STREAMS, listed, lambda: store.hand().lists, store.recalled)
    with boxes[0]:
        shared.begun(shelf, choose, source(one))
    with boxes[1]:
        shared.kept(shelf)
    with boxes[2]:
        shared.opened(shelf)
    with head:
        _, record, told = shared.played()
        if record:
            st.info(plain(f"The engine plays {one.name} against the laydown in hand, {store.laydown().name}. Read "
                          "shows the run."))
        else:
            shared.refused(told)
    with strip:
        arriving(one)
    compared(one)
    drawing(one)


page()
