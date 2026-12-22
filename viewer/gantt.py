"""Figures for the HAELU-lite viewer. Pure functions: rows in, Plotly figure out. No Streamlit here, so the
figures can be tested and reused. Rows are (who, pool, mode, units, start, end), as scripts/journal.py makes them.

AS = as simulated (from the run record).  AP = as planned (the owner's expected rows in a hand case).
"""
import plotly.graph_objects as go

# Ledger palette: ink on paper, one colour per time class. Tested in light and dark Streamlit themes.
CLASS = {
    "working": "#1f7a6b",
    "blocked": "#c8501e",
    "reserved": "#6b86b3",
    "turnaround": "#9aa7ae",
    "off": "#8a3fa0",
}
INK, RULE, MISS = "#14222b", "#cdd7dc", "#b00020"
FONT = dict(family="IBM Plex Mono, ui-monospace, Menlo, Consolas, monospace", size=12)


def _lane(row, by):
    who, pool = row[0], row[1]
    return pool if by == "resource" else "%s · %s" % (who, pool)


def super_gantt(as_rows, ap_rows=(), by="resource", title="", markers=(), until=None, open_rows=()):
    """One lane per resource (or per casualty and resource). In each lane the simulated bars sit on top and the
    planned bars, outlined, sit beneath. A planned row with no exact simulated match is outlined in red.

    markers: [(minute, label)] drawn as dashed verticals (state changes).
    until: the minute the record was cut at. The time axis ends there and a dashed line marks it.
    open_rows: the rows still held at the cutoff. Each is drawn to the cutoff with an arrow, and says so.
    """
    have = set(as_rows)
    lanes = []
    for r in list(ap_rows) + list(as_rows):
        if _lane(r, by) not in lanes:
            lanes.append(_lane(r, by))
    index = {name: i for i, name in enumerate(lanes)}
    show_ap = bool(ap_rows)
    fig = go.Figure()
    seen = set()
    for row in as_rows:
        who, pool, mode, units, start, end = row
        y = index[_lane((who, pool), by)] - (0.2 if show_ap else 0)
        fig.add_trace(go.Bar(
            x=[end - start], base=[start], y=[y], orientation="h", width=0.36 if show_ap else 0.6,
            marker=dict(color=CLASS.get(mode, "#555"), line=dict(width=0)),
            name=mode, legendgroup=mode, showlegend=mode not in seen,
            hovertemplate="%s<br>%s · %s<br>%s units, %s<br>%d to %d (%d min)%s<extra>as simulated</extra>" % (
                pool, who or "-", mode, units, mode, start, end, end - start,
                "<br>still held at the cutoff" if row in open_rows else "")))
        seen.add(mode)
    still = [(row[5], index[_lane(row, by)] - (0.2 if show_ap else 0)) for row in as_rows if row in open_rows]
    if still:
        fig.add_trace(go.Scatter(
            x=[x for x, _ in still], y=[y for _, y in still], mode="markers", name="still open at the cutoff",
            marker=dict(symbol="triangle-right", size=11, color=INK),
            hovertemplate="still held at the cutoff<extra></extra>"))
    first_ap = True
    for row in ap_rows:
        who, pool, mode, units, start, end = row
        ok = row in have
        y = index[_lane((who, pool), by)] + 0.2
        fig.add_trace(go.Bar(
            x=[end - start], base=[start], y=[y], orientation="h", width=0.3,
            marker=dict(color="rgba(0,0,0,0)", line=dict(color=CLASS.get(mode, "#555") if ok else MISS,
                                                           width=2 if ok else 3)),
            name="as planned (outline)", legendgroup="ap", showlegend=first_ap,
            hovertemplate="%s<br>%s · %s<br>%s units<br>%d to %d<extra>as planned%s</extra>" % (
                pool, who or "-", mode, units, start, end, "" if ok else " · NOT FOUND in the record")))
        first_ap = False
    for minute, label in markers:
        fig.add_vline(x=minute, line=dict(color=INK, width=1, dash="dot"),
                      annotation_text=label, annotation_position="top", annotation_font=FONT)
    if until is not None:
        fig.add_vline(x=until, line=dict(color=MISS, width=1.5, dash="dash"),
                      annotation_text="cut at %d" % until, annotation_position="top left", annotation_font=FONT)
    fig.update_layout(
        barmode="overlay", bargap=0, title=dict(text=title, font=dict(size=15)),
        height=max(260, 54 * len(lanes) + 120), margin=dict(l=10, r=10, t=60, b=70),
        font=FONT, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", y=-0.22, x=0, title=None),
        xaxis=dict(title="minutes since the first arrival", gridcolor=RULE, zeroline=False, rangemode="tozero",
                   range=None if until is None else [0, until + max(5, until // 40)]),
        yaxis=dict(tickmode="array", tickvals=list(range(len(lanes))), ticktext=lanes, autorange="reversed",
                   gridcolor=RULE, zeroline=False))
    return fig


def time_account_bars(shares, title=""):
    """Share of what each pool gives over the window, by class, then free. shares: {pool: dict(modes, total, free,
    share, ...)} as scripts/journal.py's shares makes them. Only a pool whose capacity the record gives, and whose held
    time fits in it, is drawn: for any other no share and no free time is claimed, so no bar is drawn."""
    pools = sorted(p for p, s in shares.items() if s["share"] is not None)
    fig = go.Figure()
    for mode in ["working", "blocked", "reserved", "turnaround", "off"]:
        vals = [100 * shares[p]["modes"].get(mode, 0) / shares[p]["total"] for p in pools]
        if any(vals):
            fig.add_trace(go.Bar(y=pools, x=vals, orientation="h", name=mode, marker_color=CLASS[mode],
                                 text=["%.0f" % v if v >= 4 else "" for v in vals], textposition="inside",
                                 hovertemplate="%{y}<br>" + mode + " %{x:.2f}%<extra></extra>"))
    free = [100 * shares[p]["free"] / shares[p]["total"] for p in pools]
    fig.add_trace(go.Bar(y=pools, x=free, orientation="h", name="free", marker_color="#e2e8eb",
                         text=["%.0f" % v if v >= 4 else "" for v in free], textposition="inside",
                         hovertemplate="%{y}<br>free %{x:.2f}%<extra></extra>"))
    fig.update_layout(barmode="stack", title=dict(text=title, font=dict(size=15)), font=FONT,
                      height=max(240, 38 * len(pools) + 120), margin=dict(l=10, r=10, t=60, b=40),
                      plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", y=-0.2, x=0, title=None),
                      xaxis=dict(title="share of the pool's time, per cent", range=[0, 100], gridcolor=RULE),
                      yaxis=dict(autorange="reversed"))
    return fig
