"""The building blocks of the pages, and the only ones: a page puts its widgets among these, and writes no HTML and no
style of its own. Text goes in as Streamlit's Markdown, with whatever a case file holds already made plain by the
caller; the few blocks that are HTML escape what they are given."""

from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from html import escape

import pandas as pd
import streamlit as st

from planner import charts
from planner.ui import tokens
from planner.ui.style import SHEET
from planner.words import number, plain

Fact = tuple[str, str]  # a numeral, and the one line under it


def begin() -> None:
    """The style sheet, before anything else is drawn."""
    st.html(SHEET)


def masthead(pages: dict[str, str], here: str, under: str) -> Callable[[str], None]:
    """The name, the pages, and room for one line on what is in hand and how its run stands, which is given afterwards,
    when the page has taken in whatever was written on it; and under them the one line that is said on every page."""
    with st.container(key="ui-masthead", horizontal=True, vertical_alignment="center", gap="small"):
        with st.container(key="ui-name", width="content"):
            st.markdown("HAELU-lite")
        for name, file in pages.items():
            with st.container(key=f"ui-nav-{'here' if name == here else name}", width="content"):
                st.page_link(file, label=name)
        room = st.container(key="ui-hand", width="content")
    with st.container(key="ui-under"):
        st.caption(under)
    return room.markdown


def title(text: str) -> None:
    st.title(text, anchor=False)


def section(text: str) -> None:
    st.subheader(text, anchor=False)


def head(text: str) -> None:
    """A heading within a section, at the size of the text."""
    st.markdown(f"**{text}**")


def body(text: str) -> None:
    st.markdown(text)


def note(text: str) -> None:
    st.caption(text)


def bullets(lines: Iterable[str]) -> str:
    return "\n".join(f"- {plain(line)}" for line in lines)


def headline(text: str, under: str = "") -> None:
    """The largest thing the page has to say, in one sentence, with one line under it if it needs one."""
    with st.container(key="ui-headline"):
        st.markdown(text)
        if under:
            st.caption(under)


def facts(found: list[Fact]) -> None:
    """Numerals side by side, each with one line under it."""
    with st.container(key="ui-facts"):
        for column, (numeral, line) in zip(st.columns(len(found)), found):
            column.markdown(f"**{plain(numeral)}** {plain(line)}")


def notice(kind: str, text: str, icon: str | None = None) -> None:
    """A plain notice between two rules. Its first words say what it is, and not a colour alone."""
    {"locked": st.error, "wrong": st.error, "status": st.info, "warning": st.warning}[kind](text, icon=icon)


def ledger(rows: dict[str, dict], alt: str) -> None:
    """A ruled table, a row to each name: figures to the right with their thousands marked, a nought printed but greyed.
    It is as wide as its heads and its figures. Where there is less room than that its heads wrap between their words, and
    in a window too narrow for that as well it scrolls sideways under its names."""
    frame = pd.DataFrame.from_dict({plain(name): row for name, row in rows.items()}, orient="index")
    figures = list(frame.select_dtypes("number"))
    # the page inside its margins, as a number of pixels: given none, the names do not stay as it scrolls
    st.table(frame.style.format(number, subset=figures).map(lambda n: "" if n else f"color: {tokens.FAINT}", subset=figures),
             border="horizontal", width=tokens.WIDTH - 2 * tokens.PAGE, alt=alt)


def shares(rows: dict[str, dict[str, int]]) -> None:
    """A bar to each resource, filled with the shares of its time in each state, in the fills and patterns of the lanes.
    The table beside it holds the figures."""
    def part(state: str, units: int, whole: int) -> str:
        return f'<i style="width:{100 * units / whole:.3f}%;background:url({charts.tile(state)})"></i>'

    st.html('<div class="ui-bars">' + "".join(
        f'<span>{escape(name)}</span><div class="ui-bar" role="img" aria-label="' + escape(f"{name}: " + ", ".join(
            f"{charts.called(state)} {number(units)}" for state, units in row.items() if units)) + '">'
        + "".join(part(state, units, sum(row.values())) for state, units in row.items() if units) + "</div>"
        for name, row in rows.items()) + "</div>")


def lanes(figure: object, key: str, alt: str | None = None, pick: Callable | None = None, bar: bool = True) -> None:
    """The frame every chart stands in. If a click on it is to do something, pick is called."""
    chosen = dict(on_select=pick, selection_mode="points") if pick else {}
    with st.container(key=f"ui-lanes-{key}"):
        st.plotly_chart(figure, theme=None, key=key, alt=alt, **chosen,
                        config=dict(displaylogo=False) if bar else dict(displayModeBar=False))


def chain(links: list[tuple[str, list[str]]]) -> None:
    """What held a thing up, a column to each link: what it is, and its lines."""
    with st.container(key="ui-chain"):
        for n, (column, (what, lines)) in enumerate(zip(st.columns(len(links)), links)):
            column.markdown(f"**{'→ ' if n else ''}{plain(what)}**\n\n{bullets(lines)}")


def key(states: dict[str, str]) -> None:
    """Each state with its fill and pattern, and after its name whatever is to be said of it."""
    st.html('<div class="ui-key">' + "".join(
        f"<span>{charts.swatch(state)} <b>{escape(charts.called(state))}</b>{escape(said)}</span>"
        for state, said in states.items()) + "</div>")


@contextmanager
def row(name: str, key: str, widths: list[int], whole: int) -> Iterator[list]:
    """A ruled row of fields: its name at the side, and a column to each, so many parts wide of the whole."""
    with st.container(key=f"ui-row-{key}"):
        rest = [whole - sum(widths)] if whole > sum(widths) else []
        side, *fields = st.columns([1.3, *widths, *rest], vertical_alignment="bottom")
        if name:
            side.markdown(f"**{name}**")
        yield fields
