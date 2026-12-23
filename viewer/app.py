"""HAELU-lite viewer. Reads a run record and, optionally, a hand case; draws the record as a Gantt with the
owner's plan beneath it. It never runs the engine and never changes a file.

The time window runs to the minute the record was cut at (its until). A holding or a wait still open there is
measured to it and marked open, and a record whose final status is locked says so before anything else, with what
each waiting casualty is short of. How much of each pool the facility has is read from the record's own facility
through data/pools.toml; a pool whose figure cannot be read gets no share and no free time.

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
from page import lock_chain  # noqa: E402   the one chain both viewers print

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


NAMES = tomllib.load(open(os.path.join(ROOT, "kit.toml"), "rb")).get("names", {})   # planner's names -> pools
POOLS = os.path.join(ROOT, "data", "pools.toml")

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
    horizon_in = st.number_input("Window ends at minute (0 = where the record was cut)", min_value=0, value=0,
                                 step=60, key="horizon")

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
    record = J.load_record(path)
except Exception as e:  # a wrong file is the common case; say what to fix
    st.error("Could not read that record: %s. The viewer expects a list of events with t, who and changes." % e)
    st.stop()

events = record["events"]
until, said = J.cutoff(record)
rows, still_open = J.intervals(events, close_at=until)
open_rows = {r for r in rows if r[:2] in still_open and r[5] == until}
horizon = min(horizon_in, until) if horizon_in else until
waits, barriers = J.waits(events, until), J.barriers(events)
waited, waited_total = J.waited(waits)
facility = record["input"].get("facility") if isinstance(record["input"], dict) else None
shares = J.shares(rows, J.capacities(facility, POOLS), horizon)

if record["status"] == "locked":
    stuck = sorted((w for w in waits if w["open"]), key=lambda w: w["start"])
    st.error("**LOCKED** at minute %d. Nothing further is due and %d %s still waiting, so no step can happen after "
             "this.\n\n" % (until, len(stuck), "casualty is" if len(stuck) == 1 else "casualties are")
             + "\n".join("- **%s** has waited since minute %d for “%s”, short of %s." % (
                 w["who"], w["start"], w["line"].split("/")[0],
                 J.short_of(barriers, w["line"], until) or "nothing the record names") for w in stuck)
             + "\n\n**Who waits on whom:** %s" % lock_chain(waits, barriers, NAMES))
elif record["status"] == "pending":
    st.info("The record was cut at minute %d with the run still going. A holding or a wait still open then is "
            "measured to minute %d and marked open." % (until, until))
elif not said:
    st.info("The record does not give the minute it was cut at, so it is read to its last event, at minute %d."
            % until)

ap, markers, block_label = [], [], ""
if case_pick != "none":
    case = J.load_case(os.path.join(ROOT, "cases", case_pick))
    labels = [(b.get("casualty") or b.get("platform_setting") or "all") for b in case.get("expected", ())]
    if labels:
        block_label = st.sidebar.selectbox("Expected block", labels, key="block_pick")
        block = case["expected"][labels.index(block_label)]
        ap = J.planned(case, NAMES, block)
        markers = [(m, text.split(";")[0][:28]) for m, text in block.get("state", ())]

matched, missing, unplanned = J.compare(rows, ap) if ap else ([], [], [])
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Events in the record", len(events))
c2.metric("Holdings (rows)", len(rows))
c3.metric("Planned rows found", "%d of %d" % (len(matched), len(ap)) if ap else "no plan")
c4.metric("Holdings still open at minute %d" % until, len(still_open))
c5.metric("Minutes waited", waited_total)
if case_pick != "none" and not ap:
    st.warning("That expected block has no rows yet. The owner writes them by hand before any code for that turn.")
if missing:
    st.error("%d planned rows are not in the record. They are outlined in red." % len(missing))

tab_gantt, tab_time, tab_waits, tab_rows = st.tabs(
    ["Gantt: as simulated over as planned", "Resource time", "Waits", "Rows"])
with tab_gantt:
    wide(st.plotly_chart, super_gantt(rows, ap, by="resource" if by == "resource" else "casualty", markers=markers,
                                      title="Filled bars: as simulated. Outlined bars beneath: as planned.",
                                      until=until, open_rows=open_rows), "gantt_chart")
    st.caption("Working is care or work in progress. Blocked is occupied but unable to hand the patient on. Reserved "
               "is held ahead for a patient not yet there. Turnaround is a place being reset with nobody in it. "
               "The axis ends at minute %d, where the record was cut; an arrow marks a holding still open there."
               % until)
with tab_time:
    wide(st.plotly_chart, time_account_bars(shares, title="Share of what each pool gives, to minute %d" % horizon),
         "time_chart")
    frame([{"pool": p, "capacity": "not read" if s["capacity"] is None else str(s["capacity"]), "held": s["held"],
            "capacity × minutes": "-" if s["total"] is None else str(s["total"]),
            "held, per cent": "-" if s["share"] is None else "%.2f" % s["share"]} for p, s in sorted(shares.items())],
          "time_table")
    unread = sorted(p for p, s in shares.items() if s["share"] is None)
    st.caption("Unit-minutes to minute %d. What the facility gives of each pool is read from the record's own "
               "facility through data/pools.toml; free time is that, times the window, less everything held. A free "
               "share is an average, not a reserve: the same pool may have been full for hours.%s" % (
                   horizon, " No share and no free time is shown for %s: %s." % (
                       ", ".join(unread), "the record's facility gives no figure that can be read for it"
                       if len(unread) == 1 else "the record's facility gives no figure that can be read for them")
                   if unread else ""))
with tab_waits:
    st.markdown("**%d minutes waited in all**%s" % (waited_total, ": " + ", ".join(
        "%s %d" % kv for kv in waited.items()) if waited else ""))
    frame([{"casualty": w["who"], "waiting for": w["line"].split("/")[0],
            "short of": J.short_of(barriers, w["line"], w["start"]), "from": w["start"], "to": w["end"],
            "minutes": w["end"] - w["start"], "still open at the cutoff": w["open"]}
           for w in sorted(waits, key=lambda w: w["start"]) if w["end"] > w["start"] or w["open"]], "waits")
with tab_rows:
    def table(data):
        return [dict(zip(("casualty", "pool", "class", "units", "from", "to"), r),
                     **{"open at the cutoff": r in open_rows}) for r in data]
    st.subheader("As simulated")
    frame(table(rows), "rows_as")
    if ap:
        st.subheader("As planned, not found in the record")
        frame(table(missing), "rows_missing")
        st.subheader("Simulated on the same pools, not in the plan")
        frame(table(unplanned), "rows_unplanned")
    if still_open:
        st.subheader("Holdings still open at minute %d" % until)
        st.write(still_open)
