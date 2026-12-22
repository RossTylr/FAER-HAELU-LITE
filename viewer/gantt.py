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


def super_gantt(as_rows, ap_rows=(), by="resource", title="", markers=()):
    """One lane per resource (or per casualty and resource). In each lane the simulated bars sit on top and the
    planned bars, outlined, sit beneath. A planned row with no exact simulated match is outlined in red.

    markers: [(minute, label)] drawn as dashed verticals (state changes).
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
    for who, pool, mode, units, start, end in as_rows:
        y = index[_lane((who, pool), by)] - (0.2 if show_ap else 0)
        fig.add_trace(go.Bar(
            x=[end - start], base=[start], y=[y], orientation="h", width=0.36 if show_ap else 0.6,
            marker=dict(color=CLASS.get(mode, "#555"), line=dict(width=0)),
            name=mode, legendgroup=mode, showlegend=mode not in seen,
            hovertemplate="%s<br>%s · %s<br>%s units, %s<br>%d to %d (%d min)<extra>as simulated</extra>" % (
                pool, who or "-", mode, units, mode, start, end, end - start)))
        seen.add(mode)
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
    fig.update_layout(
        barmode="overlay", bargap=0, title=dict(text=title, font=dict(size=15)),
        height=max(260, 54 * len(lanes) + 120), margin=dict(l=10, r=10, t=60, b=70),
        font=FONT, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", y=-0.22, x=0, title=None),
        xaxis=dict(title="minutes since the first arrival", gridcolor=RULE, zeroline=False, rangemode="tozero"),
        yaxis=dict(tickmode="array", tickvals=list(range(len(lanes))), ticktext=lanes, autorange="reversed",
                   gridcolor=RULE, zeroline=False))
    return fig


def time_account_bars(account, capacity, horizon, title=""):
    """Share of each pool's time by class. account: {pool: {mode: unit-minutes}}. Free = capacity x horizon less
    everything else. A pool with no capacity given shows held time only, with no free share claimed."""
    pools = sorted(account)
    fig = go.Figure()
    order = ["working", "blocked", "reserved", "turnaround", "off"]
    totals = {p: capacity.get(p, 0) * horizon for p in pools}
    for mode in order:
        vals = [100 * account[p].get(mode, 0) / totals[p] if totals[p] else 0 for p in pools]
        if any(vals):
            fig.add_trace(go.Bar(y=pools, x=vals, orientation="h", name=mode, marker_color=CLASS[mode],
                                 text=["%.0f" % v if v >= 4 else "" for v in vals], textposition="inside",
                                 hovertemplate="%{y}<br>" + mode + " %{x:.1f}%<extra></extra>"))
    free = [max(0.0, 100 - sum(100 * v / totals[p] for v in account[p].values())) if totals[p] else 0 for p in pools]
    fig.add_trace(go.Bar(y=pools, x=free, orientation="h", name="free", marker_color="#e2e8eb",
                         text=["%.0f" % v if v >= 4 else "" for v in free], textposition="inside",
                         hovertemplate="%{y}<br>free %{x:.1f}%<extra></extra>"))
    fig.update_layout(barmode="stack", title=dict(text=title, font=dict(size=15)), font=FONT,
                      height=max(240, 38 * len(pools) + 120), margin=dict(l=10, r=10, t=60, b=40),
                      plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", y=-0.2, x=0, title=None),
                      xaxis=dict(title="share of the pool's time, per cent", range=[0, 100], gridcolor=RULE),
                      yaxis=dict(autorange="reversed"))
    return fig
