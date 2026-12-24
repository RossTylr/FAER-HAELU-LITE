"""Spike page: pick a case, set the ITU bay count, run in-process, read the ledger and a lanes chart.
    streamlit run spike/mini_app.py
Evidence only. Synthetic data; flow and capacity only; no outcome claim."""
import sys
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adapter  # noqa: E402
import edit_roundtrip as E  # noqa: E402
import ledger as L  # noqa: E402

LOOK = dict(working=("#1f7a6b", ""), blocked=("#c8501e", "/"), reserved=("#6b86b3", "."),
            turnaround=("#9aa7ae", "-"), off=("#8a3fa0", "x"))  # colour and pattern: reads in greyscale


@st.cache_data(show_spinner=False)
def played(key: str, _raw: dict) -> dict:
    """One run per plan key. The key covers the facility, the casualties and every data table."""
    return adapter.run(_raw)


def pack(spans: list) -> dict:
    """A sub-lane for each span so that two holders of one resource at once never overdraw."""
    ends, lane = {}, {}
    for i, (resource, _, _, _, start, end, _) in enumerate(spans):
        rows = ends.setdefault(resource, [])
        n = next((j for j, e in enumerate(rows) if e <= start), len(rows))
        rows[n:n + 1] = [end]
        lane[i] = n
    return lane


def lanes(spans: list, until: int) -> go.Figure:
    lane = pack(spans)
    names = sorted({(s[0], lane[i]) for i, s in enumerate(spans)})
    y = {k: n for n, k in enumerate(names)}
    fig = go.Figure()
    for state, (colour, pattern) in LOOK.items():
        part = [(i, s) for i, s in enumerate(spans) if s[2] == state]
        if part:
            fig.add_trace(go.Bar(
                orientation="h", name=state, y=[y[s[0], lane[i]] for i, s in part], base=[s[4] for _, s in part],
                x=[s[5] - s[4] for _, s in part], customdata=[[s[0], s[1], s[3], s[4], s[5]] for _, s in part],
                marker=dict(color=colour, pattern=dict(shape=pattern)),
                hovertemplate="%{customdata[0]}: " + state + " for %{customdata[1]}, %{customdata[2]} units<br>"
                              "%{customdata[3]} to %{customdata[4]}<extra></extra>"))
    fig.update_layout(barmode="overlay", height=120 + 26 * len(names), margin=dict(l=10, r=10, t=10, b=40),
                      xaxis=dict(title="minutes", range=[0, until]), legend=dict(orientation="h"),
                      yaxis=dict(tickvals=list(range(len(names))), autorange="reversed",
                                 ticktext=[r if n == 0 else "" for r, n in names]))
    return fig


st.set_page_config(page_title="HAELU-lite spike", layout="wide")
st.title("HAELU-lite spike: one change, one run")
st.caption("Synthetic. Shows how each resource spent its time; says nothing about what happens to patients.")

case = st.selectbox("Case", ["01_110.toml", "s0_110_two_bays.toml"], key="case")
base = adapter.load(case)
written = E.module(base, "critical_care")["places"]
bays = st.number_input("ITU bays (nurses rise with the bays, ruling R9)", 1, 6, written, key="bays")
raw = base if bays == written else E.set_bays(base, int(bays))

try:
    record = played(adapter.key(raw), raw)
except adapter.Refused as exc:
    st.error(f"The engine cannot play this laydown yet. It said: {exc}")
    st.stop()

status, until = record["state"]["status"], record["until"]
if status == "locked":
    st.error(f"LOCKED at minute {until}: {len(record['state']['waiting'])} still waiting and nothing further is due.")
elif status == "pending":
    st.info(f"Cut at minute {until} with the run still going.")
else:
    st.success(f"Drained at minute {until}: every casualty has left.")

rows = L.ledger(record, dict(adapter.resolve(record["input"]).capacities))
table = {}
for r in rows:
    table.setdefault(r["resource"], {"resource": r["resource"]})[r["state"]] = r["minutes"]
st.subheader("Resource time (unit-minutes; staff in point-minutes)")
st.dataframe(list(table.values()), hide_index=True, key="ledger")
st.subheader("Lanes")
st.plotly_chart(lanes(L.spans(record), until), key="lanes")
with st.expander("Why requests were held up"):
    st.dataframe([dict(request=c["line"].split("/")[0], start=c["start"], end=c["end"],
                       short_of=", ".join(f"{m[0]} (needs {m[1]}, {m[2]} free)" for m in c["missing"]))
                  for c in L.causes(record)], hide_index=True, key="causes")
