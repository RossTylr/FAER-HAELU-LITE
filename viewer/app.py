"""HAELU-lite viewer. Reads a run record and, optionally, a hand case; draws the record as a Gantt with the
owner's plan beneath it. It never runs the engine and never changes a file.

    pip install -r viewer/requirements.txt
    streamlit run viewer/app.py
"""
import glob
import os
import sys
import tomllib

import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import journal as J  # noqa: E402
from gantt import super_gantt, time_account_bars  # noqa: E402

st.set_page_config(page_title="HAELU-lite viewer", layout="wide")


def wide(draw, thing, key):
    """Full-width element on old and new Streamlit (the argument was renamed)."""
    try:
        draw(thing, width="stretch", key=key)
    except TypeError:
        draw(thing, use_container_width=True, key=key)


def frame(data, key):
    try:
        st.dataframe(data, width="stretch", hide_index=True, key=key)
    except TypeError:
        st.dataframe(data, use_container_width=True, hide_index=True)

KIT = tomllib.load(open(os.path.join(ROOT, "kit.toml"), "rb"))

st.title("HAELU-lite viewer")
st.caption(
    "This shows how one facility's resources spent their time in one run. It says nothing about what happens to "
    "patients. Every care time, share and chance is a planning placeholder unless marked with a source. No figure "
    "here is a time standard, a survival estimate or a statement of capacity.")

with st.sidebar:
    st.header("Record")
    journals = sorted(glob.glob(os.path.join(ROOT, "viewer", "records", "*.json")))
    upload = st.file_uploader("Run record (journal JSON)", type="json", key="journal_upload")
    pick = st.selectbox("or a saved record", [os.path.relpath(p, ROOT) for p in journals], key="journal_pick") if journals else None
    st.header("Plan")
    cases = sorted(glob.glob(os.path.join(ROOT, "cases", "*.toml")))
    names = ["none"] + [os.path.basename(p) for p in cases]
    guess = next((i for i, n in enumerate(names) if i and pick and os.path.basename(pick).startswith(n[:-5])), 0)
    case_pick = st.selectbox("Hand case (as planned)", names, index=guess, key="case_pick")
    by = st.radio("One lane per", ["resource", "casualty and resource"], key="lane_by")
    horizon_in = st.number_input("Horizon, minutes (0 = end of record)", min_value=0, value=0, step=60, key="horizon")

path = None
if upload is not None:
    path = os.path.join(ROOT, "viewer", ".uploaded.json")
    open(path, "wb").write(upload.getvalue())
elif pick:
    path = os.path.join(ROOT, pick)
if not path:
    st.info("Choose a run record in the sidebar. To make one with the stand-in: "
            "`python3 -I reference/standin/run_case.py cases/01_110.toml --only A --save viewer/records/01_110_A.json`")
    st.stop()

try:
    events = J.load_events(path)
except Exception as e:  # a wrong file is the common case; say what to fix
    st.error("Could not read that record: %s. The viewer expects a list of events with t, who and changes." % e)
    st.stop()

rows, still_open = J.intervals(events)
horizon = horizon_in or max((r[5] for r in rows), default=0)
ap, markers, block_label = [], [], ""
if case_pick != "none":
    case = J.load_case(os.path.join(ROOT, "cases", case_pick))
    labels = [(b.get("casualty") or b.get("platform_setting") or "all") for b in case.get("expected", ())]
    if labels:
        block_label = st.sidebar.selectbox("Expected block", labels, key="block_pick")
        block = case["expected"][labels.index(block_label)]
        ap = J.planned(case, KIT["names"], block)
        markers = [(m, text.split(";")[0][:28]) for m, text in block.get("state", ())]

matched, missing, unplanned = J.compare(rows, ap) if ap else ([], [], [])
c1, c2, c3, c4 = st.columns(4)
c1.metric("Events in the record", len(events))
c2.metric("Holdings (rows)", len(rows))
c3.metric("Planned rows found", "%d of %d" % (len(matched), len(ap)) if ap else "no plan")
c4.metric("Never released", len(still_open))
if case_pick != "none" and not ap:
    st.warning("That expected block has no rows yet. The owner writes them by hand before any code for that turn.")
if missing:
    st.error("%d planned rows are not in the record. They are outlined in red." % len(missing))

tab_gantt, tab_time, tab_rows = st.tabs(["Gantt: as simulated over as planned", "Resource time", "Rows"])
with tab_gantt:
    wide(st.plotly_chart, super_gantt(rows, ap, by="resource" if by == "resource" else "casualty", markers=markers,
                                      title="Filled bars: as simulated. Outlined bars beneath: as planned."), "gantt_chart")
    st.caption("Working is care or work in progress. Blocked is occupied but unable to hand the patient on. Reserved "
               "is held ahead for a patient not yet there. Turnaround is a place being reset with nobody in it.")
with tab_time:
    account = J.time_account(rows, horizon)
    wide(st.plotly_chart, time_account_bars(account, KIT.get("capacity", {}), horizon,
                                            title="Share of each pool's time to minute %d" % horizon), "time_chart")
    st.caption("Free time is capacity times horizon less everything held; capacity comes from kit.toml, not from the "
               "record. A free share is an average, not a reserve: the same pool may have been full for hours.")
with tab_rows:
    def table(data):
        return [dict(zip(("casualty", "pool", "class", "units", "from", "to"), r)) for r in data]
    st.subheader("As simulated")
    frame(table(rows), "rows_as")
    if ap:
        st.subheader("As planned, not found in the record")
        frame(table(missing), "rows_missing")
        st.subheader("Simulated on the same pools, not in the plan")
        frame(table(unplanned), "rows_unplanned")
    if still_open:
        st.subheader("Holdings never released")
        st.write(still_open)
