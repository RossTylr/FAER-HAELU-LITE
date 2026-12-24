"""Read: what each resource did in one run, and why each stretch was held up. Widgets and layout only; what is said and
drawn comes from the modules beside this folder."""

import pandas as pd
import streamlit as st

from planner import account, chain, charts, facts, run, words
from planner.words import number, plain

OPENS_ON = "01_110"


@st.cache_data(max_entries=64, show_spinner=False)
def played(key: str, engine: str, _raw: dict) -> dict:
    """One run for each plan key and engine. The key covers the facility, the casualties and every data table."""
    return run.play(_raw)


def bullets(lines: list[str]) -> str:
    return "\n".join(f"- {plain(line)}" for line in lines)


def table(rows: dict[str, dict], width: int, alt: str) -> None:
    """A ruled table, a row to each name: figures to the right with their thousands marked, a nought printed but greyed.
    On a window narrower than width it scrolls sideways under its names."""
    frame = pd.DataFrame.from_dict({plain(name): row for name, row in rows.items()}, orient="index")
    figures = list(frame.select_dtypes("number"))
    st.table(frame.style.format(number, subset=figures).map(lambda n: "" if n else "color: #66797d", subset=figures),
             border="horizontal", width=width, alt=alt)


def told(teller: chain.Teller) -> None:
    """How the run ended, a lock first and in full."""
    head, lines = facts.status(teller.reading, teller)
    if teller.reading.status == "locked":
        st.error(f"**{plain(head)}**\n\n{bullets(lines)}")
    else:
        st.info(f"**{plain(head)}**")


def key_to_states(reading: account.Reading) -> None:
    """Every state, always, with those this run does not have said to be so."""
    total = {s: sum(row.states[s] for row in reading.rows.values()) for s in account.STATES}
    total["wanted"] = sum(row.wanted for row in reading.rows.values())
    means = words.STATES | {"wanted": words.WANTED_MEANS}
    items = "".join(f'<span>{charts.swatch(s)} <b>{words.WANTED if s == "wanted" else s}</b>: {means[s]}'
                    f'{"" if total[s] else " <i>(none in this run)</i>"}</span>' for s in [*account.STATES, "wanted"])
    st.html("<style>.states{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:14px;line-height:1.35}"
            ".states img{display:inline;vertical-align:-3px;margin-right:4px}</style>"
            f'<div class="states">{items}</div>')


def drawn(case: str, teller: chain.Teller, found: list[chain.Stretch]) -> None:
    """The lanes, the list of stretches, and the chain behind the one chosen. A click on the chart sets the list."""
    reading, names = teller.reading, teller.names
    chosen, clicked = f"stretch/{case}", f"lanes/{case}"
    by = {s.id: s for s in found}
    if found and st.session_state.get(chosen) not in by:
        st.session_state[chosen] = chain.opening(reading, found).id
    shown = by.get(st.session_state.get(chosen))

    def pick() -> None:
        points = st.session_state[clicked]["selection"]["points"]
        s = chain.picked(reading, found, points[0]["customdata"][:5]) if points else None
        if s:
            st.session_state[chosen] = s.id
        elif points:
            st.toast("Nobody was held up there, so the stretch shown is the one shown before.")

    title = f"{case}, {reading.record['input']['facility']['name']}"
    st.plotly_chart(charts.lanes(reading, names, title, shown), theme=None, key=clicked, on_select=pick,
                    selection_mode="points", config=dict(displaylogo=False), alt=charts.described(reading, names))
    st.caption("A lane is a pool, not a bed or a vehicle: the record says how many units are held and by whom, never "
               "which one, so the row a block sits on is a drawing convention. The letters in a block are the casualty "
               "it is held for. Free but wanted is worked out from the record's own lines on what each waiting "
               "casualty was short of; it is part of free.")
    if not found:
        st.markdown("Nothing was held up in this run, so there is no chain to show.")
        return
    st.selectbox("Why was it held up? Choose a stretch here, or click a block, a dotted stretch or a wait on the "
                 "chart.", list(by), format_func=lambda i: teller.label(by[i]), key=chosen)
    links, closing = teller.chain(shown)
    for column, link in zip(st.columns(len(links), border=True), links):
        column.markdown(f"**{'' if link is links[0] else '→ '}{plain(link.head)}**\n\n{bullets(link.lines)}")
    if closing:
        st.markdown(f"**{plain(closing)}**")


def tabled(teller: chain.Teller) -> None:
    """The account of the places and things, with its identity, and what the waits were short of."""
    reading, names = teller.reading, teller.names
    end = reading.end
    st.subheader("Where the time went, in unit-minutes")
    things = {names.of(r): row for r, row in reading.rows.items() if not names.staff(r)}
    table({name: {"have": row.have, **row.states, "all states": sum(row.states.values()),
                  "= have × run": f"= {number(row.have)} × {number(end)}", words.WANTED: row.wanted}
           for name, row in things.items()}, 1000, "Unit-minutes of each place and thing in each state")
    st.caption(f"Checked for every resource, staff included: {' + '.join(account.STATES)} = have × {number(end)} "
               "minutes, the length of the run.")
    wanted = [f"{names.of(r)}, {names.minutes(r, row.wanted)}, for want of {facts.because(names, r, row.wants)}"
              for r, row in reading.rows.items() if row.wanted]
    st.markdown(f"Free but wanted is part of free: {plain('; '.join(wanted) or 'none in this run')}.")
    waited = sum(w.end - w.start for w in reading.waits)
    st.subheader("What waiting casualties were short of")
    measured = f"casualty-minutes, of {number(waited)} waited"
    table({names.of(r): {measured: row.waited} for r, row in reading.rows.items()}, 340,
          "Casualty-minutes waited short of each resource")
    st.caption("One wait can be short of several things at once, so the rows do not sum. Waits are flow in a model: "
               "they are not a clinical result and are measured against no time standard.")


def staffed(teller: chain.Teller, title: str) -> None:
    """The staff drawn against those present, and where a run shows it, the waits for want of them."""
    reading, names = teller.reading, teller.names
    staff = {r: row for r, row in reading.rows.items() if names.staff(r)}
    st.subheader("Staff drawn")
    st.plotly_chart(charts.staff(reading, names, title), theme=None, key="staff", config=dict(displayModeBar=False))
    table({names.of(r): {
        "present": row.have / names.scale[r],
        "person-minutes drawn": row.held / names.scale[r],
        "most drawn at once": row.peak / names.scale[r],
        "drawn beyond those present": max(0, row.peak - row.have) / names.scale[r],
        "casualty-minutes waited for them": row.waited} for r, row in staff.items()}, 1000,
          "Staff present, drawn, and waited for")
    st.caption("The dashed line is those present. As the engine stands, no more staff are drawn than are present: a "
               "casualty waits instead, and the last column counts those waits.")


def page() -> None:
    st.title("What each resource did")
    st.markdown(f"**Synthetic flow in a model.** {words.SYNTHETIC} {words.SATURATION}")
    names = run.cases()
    case = st.selectbox("Case", names, index=names.index(OPENS_ON), key="case")
    try:
        raw = run.load(case)
        record, have = played(run.key(raw), run.ENGINE, raw), run.capacities(raw)
    except run.Refused as said:
        st.warning("The engine does not play this case as it is written, so there is no run to read. It said:")
        st.code(str(said), language=None)
        return
    try:
        reading = account.read(record, have)
    except account.Unbalanced as said:
        st.error(f"**The account of this run does not add up, so none of its figures are shown.** {plain(said)}")
        return
    teller = chain.Teller(reading, words.names(run.pools(), raw["facility"]))
    told(teller)
    st.markdown(bullets(facts.facts(reading, teller.names)))
    st.subheader("The run, minute by minute")
    key_to_states(reading)
    drawn(case, teller, chain.stretches(reading, teller.names))
    tabled(teller)
    staffed(teller, f"{case}, {raw['facility']['name']}")
    st.subheader("What was assumed")
    st.markdown(bullets(facts.assumptions(reading, teller.names, run.assumed(case), run.ENGINE)))


page()
