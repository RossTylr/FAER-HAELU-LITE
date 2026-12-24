"""What the pages share: widgets and layout. What they show comes from the modules beside this folder."""

from collections.abc import Callable

import streamlit as st

from planner import messages, run, store
from planner.design import Laydown
from planner.words import plain

REFUSED = ":material/error:"  # beside what the engine or the app refuses, on every page


def bullets(lines: list[str]) -> str:
    return "\n".join(f"- {plain(line)}" for line in lines)


def called(one: Laydown) -> str:
    """A laydown's name; with a hand case's, the name the case gives its facility."""
    return f"{one.name} ({one.facility['name']})" if one.own else one.name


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


def played() -> tuple[dict, dict | None, messages.Told | None]:
    """What is in hand as the engine's input, and the record of its run; or, if it is not played, why."""
    raw = store.world()
    try:
        return raw, store.record(raw), None
    except run.Refused as said:
        return raw, None, messages.explain(str(said), raw, store.catalogue())


def refused(told: messages.Told) -> None:
    """A refusal at the head of a page: what it means to a planner, and the engine's own words under it."""
    st.warning(f"**The engine does not play this laydown against these casualties, so there is no run to read.** "
               f"{plain(told.sentence) or 'The engine refused this, in these words:'}", icon=REFUSED)
    own = f"The engine's own words: {plain(told.words)}. It" if told.sentence else "The engine"
    if not told.sentence:
        st.code(told.words, language=None)
    who = f" Whether casualty {plain(told.casualty)} can be played depends on both the laydown and the casualties." \
        if told.casualty else ""
    st.caption(f"{own} names one thing at a time, so there may be another behind this one.{who}")
