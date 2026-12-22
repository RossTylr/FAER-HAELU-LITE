"""Read a run record (journal) and a hand case; turn both into the same rows; compare them.

Standard library only. No engine import: everything here is computed from the written record.
A row is (who, pool, mode, units, start, end). AS = as simulated (from the journal). AP = as planned (the
owner's expected rows in a hand case).

Journal shape accepted (the shape the 982-line engine writes): a list of events, or an object holding that list
under "events", "journal" or "history". Each event has t, event, who and changes = [[pool, mode, units], ...],
where mode "free" releases the holding. If your engine wraps its record differently, change load_events only.
"""
import hashlib
import json
import tomllib

MODES = ("working", "blocked", "reserved", "turnaround", "off")


def load_events(path):
    doc = json.load(open(path))
    if isinstance(doc, dict):
        for key in ("events", "journal", "history"):
            if isinstance(doc.get(key), list):
                doc = doc[key]
                break
        else:
            raise ValueError("%s: no list of events under events, journal or history" % path)
    events = [e for e in doc if isinstance(e, dict) and "t" in e]
    if not events:
        raise ValueError("%s: no events with a time field t" % path)
    return sorted(events, key=lambda e: (e["t"], e.get("seq", 0)))


def intervals(events, close_at=None):
    """Rows from the record. Adjacent spans with the same mode and units merge; zero-length spans drop.
    Returns (rows, still_open). still_open lists holdings never released."""
    live, rows = {}, []

    def close(key, now):
        mode, units, since = live.pop(key)
        if now > since:
            if rows and rows[-1][:4] == (key[0], key[1], mode, units) and rows[-1][5] == since:
                rows[-1] = rows[-1][:5] + (now,)
            else:
                rows.append((key[0], key[1], mode, units, since, now))

    for e in events:
        for pool, mode, units in e.get("changes", ()):
            key = (e.get("who", ""), pool)
            if key in live:
                close(key, e["t"])
            if mode != "free" and units:
                live[key] = (mode, units, e["t"])
    still_open = sorted(live)
    end = close_at if close_at is not None else (events[-1]["t"] if events else 0)
    for key in list(live):
        close(key, end)
    merged = []
    for r in sorted(rows, key=lambda r: (r[0], r[1], r[4])):
        if merged and merged[-1][:4] == r[:4] and merged[-1][5] == r[4]:
            merged[-1] = merged[-1][:5] + (r[5],)
        else:
            merged.append(r)
    return merged, still_open


def load_case(path):
    return tomllib.load(open(path, "rb"))


def planned(case, names, block):
    """AP rows from one [[expected]] block of a hand case. names maps the planner's resource names to pool names."""
    who = block.get("casualty") or (case.get("casualty") or [{}])[0].get("id", "")
    rows = []
    for resource, units, start, end, mode in block.get("rows", ()):
        rows.append((who, names.get(resource, resource), mode, units, start, end))
    return rows


def compare(as_rows, ap_rows):
    """Every planned row must be present, exactly, in the simulated rows for that casualty.
    Returns (matched, missing, unplanned). unplanned = simulated rows for the same casualty and pools that the
    plan did not list: information, not a failure."""
    have = set(as_rows)
    matched = [r for r in ap_rows if r in have]
    missing = [r for r in ap_rows if r not in have]
    scope = {(r[0], r[1]) for r in ap_rows}
    unplanned = [r for r in as_rows if (r[0], r[1]) in scope and r not in set(ap_rows)]
    return matched, missing, unplanned


def digest(rows):
    return hashlib.sha256(json.dumps(sorted(rows), separators=(",", ":")).encode()).hexdigest()[:16]


def time_account(rows, horizon=None):
    """Per pool: unit-minutes by mode. Free time needs the pool's capacity, which the record does not hold;
    the caller supplies it."""
    out = {}
    for who, pool, mode, units, start, end in rows:
        if horizon is not None:
            start, end = min(start, horizon), min(end, horizon)
        out.setdefault(pool, {}).setdefault(mode, 0)
        out[pool][mode] += units * max(0, end - start)
    return out
