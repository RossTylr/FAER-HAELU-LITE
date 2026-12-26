"""Read: what each resource did in one run, and why each stretch was held up. Widgets and layout only; what is said and
drawn comes from the modules beside this folder."""

from functools import partial

import streamlit as st

if "asked for" not in st.session_state:  # opened at its own address, and app.py has not run: Streamlit runs it alone
    st.session_state["asked for"] = "pages/read.py"
    st.switch_page("app.py")

from planner import account, chain, charts, facts, run, store, words
from planner.pages.shared import (bullets, called, declined, in_hand, key_to_states, labelled, played, refused, table,
                                  told, tried)
from planner.words import number, plain


def chosen() -> None:
    """Which laydown is played against which casualties; and a hand case's two put in hand together. That box goes back
    to blank, so it never says that the case is what is shown."""
    laydown, casualties, case = st.columns(3)
    in_hand(laydown, "Laydown", "read/laydown", store.laydown)
    in_hand(casualties, "Casualties", "read/casualties", store.casualties)

    def opened() -> None:
        name, st.session_state["read/case"] = st.session_state["read/case"], None
        if name:  # and not if the box is cleared while the page is still being drawn
            tried("case", store.open_case, name)

    case.selectbox("Open a hand case", run.cases(), index=None, key="read/case", on_change=opened,
                   placeholder="its laydown and its casualties together")
    declined("case")


def drawn(title: str, teller: chain.Teller) -> None:
    """The lanes, the list of stretches, and the chain behind the one chosen. A click on a chart sets the list. Of a run
    with too much in it to draw, the whole is drawn by its shares, and the stretch chosen by itself below."""
    reading, names, found = teller.reading, teller.names, teller.found
    chosen, clicked, things = f"stretch/{title}", f"lanes/{title}", charts.lanes_of(reading, names)
    whole, by = charts.whole(reading, things), {s.id: s for s in found}
    if found and st.session_state.get(chosen) not in by:
        st.session_state[chosen] = chain.opening(reading, found).id
    shown = by.get(st.session_state.get(chosen))

    def pick(chart: str) -> None:
        points = st.session_state[chart]["selection"]["points"]
        s = chain.picked(reading, found, points[0]["customdata"][:5]) if points else None
        if s:
            st.session_state[chosen] = s.id
        elif points:
            st.toast("What you clicked held nobody up, so the stretch shown is the one shown before.")

    def chart(view: charts.View, key: str, alt: str) -> None:
        st.plotly_chart(charts.lanes(reading, names, title, shown, view), theme=None, key=key,
                        on_select=partial(pick, key), selection_mode="points", config=dict(displaylogo=False),
                        alt=alt)

    chart(whole, clicked, charts.described(reading, names))
    st.caption(f"{words.FLOW} {words.lanes(whole.step, bool(reading.waits))} {words.SPARE}")
    if not found:
        st.markdown("Nothing was held up in this run, so there is no chain to show.")
        return
    marks = "a bar on either chart" if whole.step else "a block, a dotted stretch or a wait on the chart"
    st.selectbox(f"Why was it held up? Choose a stretch here, or click {marks}.", list(by),
                 format_func=lambda i: teller.label(by[i]), key=chosen)
    if whole.step:
        part = charts.near(reading, things, shown)
        chart(part, f"part/{title}", f"{charts.LABEL}. {part.about}")
        st.caption(words.lanes(part.step, False))
    explained(teller, shown)


def explained(teller: chain.Teller, shown: chain.Stretch) -> None:
    """The chain behind one stretch, a box to each link."""
    links, closing = teller.chain(shown)
    for column, link in zip(st.columns(len(links), border=True), links):
        column.markdown(f"**{'' if link is links[0] else '→ '}{plain(link.head)}**\n\n{bullets(link.lines)}")
    labelled(facts.growing(teller.reading))
    if closing:
        st.markdown(f"**{plain(closing)}**")


def tabled(teller: chain.Teller) -> None:
    """The account of the places and things, with its identity, and what the waits were short of."""
    reading, names = teller.reading, teller.names
    st.subheader("Where the time went, in unit-minutes")
    things = {names.of(r): row for r, row in reading.rows.items() if not names.staff(r)}
    table({name: {"have": row.have, **row.states, "all states": sum(row.states.values()),
                  "= have × run": f"= {number(row.have)} × {number(reading.end)}", words.WANTED: row.wanted}
           for name, row in things.items()}, "Unit-minutes of each place and thing in each state")
    labelled(facts.growing(reading))
    less, means = (" − short", " Short is what was drawn of staff beyond those present.") if reading.measured else ("", "")
    st.caption(f"Checked for every resource, staff included: {' + '.join(account.STATES)}{less} = have × "
               f"{number(reading.end)} minutes, " + ("which the run is read for." if reading.cut else
                                                     "the length of the run.") + means)
    st.markdown(f"Free but wanted is part of free: {plain(facts.idle(reading, names))}")
    waited = sum(w.end - w.start for w in reading.waits)
    st.subheader("What waiting casualties were short of")
    measured = f"casualty-minutes, of {number(waited)} waited"
    table({names.of(r): {measured: row.waited} for r, row in reading.rows.items()},
          "Casualty-minutes waited short of each resource")
    labelled(facts.growing(reading))
    st.caption(f"One wait can be short of several things at once, so the rows do not sum. {words.FLOW}")


def staffed(teller: chain.Teller, title: str) -> None:
    """The staff drawn against those present: where any are measured what was drawn beyond them, in person-minutes and as
    the engine's own report counts it, and where any limit the waits for want of them."""
    reading, names = teller.reading, teller.names
    limits, measured = facts.kinds(reading, names)
    staff = {r: row for r, row in reading.rows.items() if names.staff(r)}
    st.subheader("Staff drawn")
    st.plotly_chart(charts.staff(reading, names, title), theme=None, key="staff", config=dict(displayModeBar=False))
    table({names.of(r): {
        "present": row.have / names.scale[r],
        "person-minutes drawn": row.held / names.scale[r],
        "most drawn at once": row.peak / names.scale[r],
        "drawn beyond those present": max(0, row.peak - row.have) / names.scale[r],
        **({"person-minutes short": row.short / names.scale[r], "unit-minutes short": row.short} if measured else {}),
        **({"casualty-minutes waited for them": row.waited} if limits else {})} for r, row in staff.items()},
          f"Staff present, drawn, and {'waited for' if limits else 'short'}")
    labelled(facts.growing(reading))
    st.caption(" ".join(filter(None, [
        "The level dashed line is those present.", measured and "What is drawn above it is short.",
        limits and f"As the engine stands, a casualty can wait for {limits}, and none is drawn beyond those present: "
                   "the last column counts those waits."])))


def page() -> None:
    st.title("What each resource did")
    st.markdown("**Synthetic flow in a model.** " + words.SYNTHETIC.format("one planner-designed facility's resources"))
    chosen()
    raw, record, refusal = played()
    if refusal:
        refused(refusal)
        return
    try:
        teller = store.teller(raw)
    except account.Unbalanced as said:
        st.error(f"**The account of this run does not add up, so none of its figures are shown.** {plain(said)}")
        return
    one = store.laydown()
    title = f"laydown {called(one)} against casualties {store.casualties().name}"
    reading = teller.reading
    told(teller)
    st.markdown(bullets(facts.facts(reading, teller.names)))
    labelled(facts.growing(reading))
    st.subheader("The run, minute by minute")
    key_to_states(reading.stood)
    drawn(title, teller)
    tabled(teller)
    staffed(teller, title)
    st.subheader("What was assumed")
    st.markdown(bullets(facts.assumptions(reading, teller.names, store.assumed(), run.ENGINE)))


page()
