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


def load_record(path):
    """A run record: its events in order, and what the record says of itself where it says it: the minute it was cut
    at (until), its final status (state.status: "drained", "locked" or "pending") and the input it was played from.
    Each is None in a record that does not say it, such as a bare list of events."""
    doc = json.load(open(path))
    own = doc if isinstance(doc, dict) else {}
    state = own.get("state") if isinstance(own.get("state"), dict) else {}
    until = own.get("until")
    return dict(events=events_of(doc, path), until=until if type(until) is int else None,
                status=state.get("status"), input=own.get("input"))


def load_events(path):
    return load_record(path)["events"]


def events_of(doc, path):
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


def who_of(case, block):
    """The casualty one [[expected]] block plans: the casualty it names, or else the case's first casualty."""
    return block.get("casualty") or (case.get("casualty") or [{}])[0].get("id", "")


def planned(case, names, block):
    """AP rows from one [[expected]] block of a hand case. names maps the planner's resource names to pool names."""
    who = who_of(case, block)
    rows = []
    for resource, units, start, end, mode in block.get("rows", ()):
        rows.append((who, names.get(resource, resource), mode, units, start, end))
    return rows


def compare(as_rows, ap_rows, complete=False):
    """Every planned row must be present, exactly, in the simulated rows for that casualty.
    Returns (matched, missing, unplanned). unplanned = simulated rows the plan did not list, for a casualty it plans:
    on the pools it names, or with complete on any pool. The caller decides whether they fail."""
    have, plan = set(as_rows), set(ap_rows)
    matched = [r for r in ap_rows if r in have]
    missing = [r for r in ap_rows if r not in have]
    scope = {r[0] for r in ap_rows} if complete else {(r[0], r[1]) for r in ap_rows}
    unplanned = [r for r in as_rows if (r[0] if complete else (r[0], r[1])) in scope and r not in plan]
    return matched, missing, unplanned


def judge(case, names, block, events, rows):
    """E1 for one [[expected]] block, against the record of the run the block names: (ok, text) for its rows, then
    one for each of state and leaves_with that the block gives.
      rows         every planned row is in the record's rows, exactly. With complete = true, every row the record
                   gives the block's casualty is planned too, and one that is not fails; without it, a row the plan
                   does not give on a pool it names is a note.
      state        [[minute, words], ...]: at each minute the record writes a step of the block's casualty. The words
                   are the owner's description and are not read.
      leaves_with  a table of the fields of the leaving record: each field given is what the record's leaving record
                   for the casualty says. An empty string or table gives nothing. Anything else cannot be checked
                   against the record, and fails.
    The block's casualty is the one it names, or else the case's first (who_of)."""
    who = who_of(case, block)
    out = [rows_judged(rows, planned(case, names, block), who, block.get("complete") is True)]
    if block.get("state"):
        out.append(state_judged(block["state"], events, who))
    if block.get("leaves_with") not in (None, "", {}):
        out.append(leaving_judged(block["leaves_with"], events, who))
    return out


def rows_judged(rows, ap, who, complete):
    matched, missing, unplanned = compare(rows, ap, complete)
    text = "%d of %d planned rows found%s" % (len(matched), len(ap), "".join("\n          missing %s" % (m,)
                                                                            for m in missing[:6]))
    if complete and unplanned:
        text += "\n          complete = true, and the plan does not give %d of the record's rows for %s%s" % (
            len(unplanned), who, "".join("\n          not planned %s" % (u,) for u in unplanned[:6]))
    elif unplanned:
        text += "\n          note: %d simulated rows on the same pools are not in the plan" % len(unplanned)
    return not missing and not (complete and unplanned), text


def state_judged(state, events, who):
    if not (isinstance(state, list) and all(isinstance(s, list) and s and type(s[0]) is int for s in state)):
        return False, "state cannot be checked: write it as [[minute, words], ...]"
    written = {e["t"] for e in events if e.get("who") == who and e.get("event") != "barrier"}
    off = [s[0] for s in state if s[0] not in written]
    if off:
        return False, "state: the record writes no step of %s at minute %s" % (who, ", ".join(map(str, off)))
    return True, "state: the record writes a step of %s at each of the %d minutes given" % (who, len(state))


def leaving_judged(given, events, who):
    left = [e["onward"] for e in events if e.get("who") == who and isinstance(e.get("onward"), dict)]
    if not left:
        return False, "leaves_with: the record writes no leaving record for %s" % who
    record = left[-1]
    if not isinstance(given, dict):
        return False, "leaves_with cannot be checked: write it as a table of the leaving record's fields (%s)" % (
            ", ".join(sorted(record)))
    wrong = ["%s = %r, the record %s" % (k, v, repr(record[k]) if k in record else "has no such field")
             for k, v in given.items() if k not in record or type(record[k]) is not type(v) or record[k] != v]
    if wrong:
        return False, "leaves_with differs from the leaving record of %s: %s" % (who, "; ".join(wrong))
    return True, "leaves_with: the leaving record of %s gives %s as written" % (who, ", ".join(sorted(given)))


def cutoff(record):
    """The minute a record (load_record) was cut at, and whether it says so itself: its own until, or else, in a
    record that does not give one, its last event. The viewers measure every open holding and wait to it."""
    if record["until"] is not None:
        return record["until"], True
    return (record["events"][-1]["t"] if record["events"] else 0), False


def waits(events, until):
    """Each wait in the record: a casualty's request from the minute it joined its line to the minute it was taken,
    as dict(who, line, start, end, open). A wait still open at the cutoff (until) is measured to it, and is open."""
    out, joined = [], {}
    for e in events:
        who = e.get("who", "")
        if e.get("event") == "barrier":
            continue
        if e.get("take") and (who, e["take"]) in joined:
            out.append(dict(who=who, line=e["take"], start=joined.pop((who, e["take"])), end=e["t"], open=False))
        if e.get("join"):
            joined[(who, e["join"])] = e["t"]
    return out + [dict(who=who, line=line, start=start, end=until, open=True) for (who, line), start in joined.items()]


def waited(waits):
    """Minutes waited by each casualty that waited at all, in the order each first waited, and in all."""
    by = {}
    for w in sorted(waits, key=lambda w: w["start"]):
        if w["end"] > w["start"]:
            by[w["who"]] = by.get(w["who"], 0) + w["end"] - w["start"]
    return by, sum(by.values())


def barriers(events):
    """The record's barrier lines: at minute t, each pool a request line was short of, with what it needed, what was
    free and who held the rest ([who, class, units], or a name beginning @ for a pool not yet open)."""
    return [dict(t=e["t"], line=e["line"], missing=[dict(pool=m[0], need=m[1], free=m[2], holders=m[3])
                                                     for m in e.get("missing", ())])
            for e in events if e.get("event") == "barrier"]


def short_of(barriers, line, minute):
    """What a request line is short of at a minute, in words, from the last barrier line for it at or before that
    minute. Empty when the record gives nothing as short."""
    last = ([b for b in barriers if b["line"] == line and b["t"] <= minute] or [dict(missing=())])[-1]
    return "; ".join("%s: needs %s, %s free%s" % (m["pool"], m["need"], m["free"], held_by(m["holders"]))
                     for m in last["missing"])


def held_by(holders):
    names = ["not yet available" if h[0].startswith("@") else "%s (%s %s)" % tuple(h[:3]) for h in holders]
    return ", held by " + " and ".join(names) if names else ""


def capacities(facility, pools_path):
    """Units of each pool the facility in a record's input gives, read as data/pools.toml says the engine reads them:
    the field of the module the row names, times the row's scale. A pool whose figure cannot be read is left out,
    and no share of its time and no free time can then be shown."""
    out = {}
    try:
        rows = tomllib.load(open(pools_path, "rb"))["pool"]
    except (OSError, KeyError, TypeError, ValueError):
        return out
    for row in rows if isinstance(rows, list) else ():
        try:
            homes = facility.get(row["module"]) or [m for m in facility["module"] if m.get("kind") == row["module"]]
            value = homes[0] if isinstance(homes, list) else homes
            for key in row["field"]:
                value = value[key]
            if type(value) is int and value >= 0 and type(row["scale"]) is int:
                out[row["name"]] = value * row["scale"]
        except (AttributeError, KeyError, IndexError, TypeError):
            continue
    return out


def shares(rows, capacity, until):
    """For each pool the rows hold: unit-minutes by class to the cutoff, all held, and, where its capacity is known
    and the held time fits in it, the capacity times the window and the held and free shares in per cent."""
    out = {}
    for pool, modes in time_account(rows, until).items():
        held, total = sum(modes.values()), capacity.get(pool, 0) * until
        fits = capacity.get(pool) is not None and total > 0 and held <= total
        out[pool] = dict(modes=modes, held=held, capacity=capacity.get(pool), total=total if fits else None,
                         share=100 * held / total if fits else None, free=total - held if fits else None)
    return out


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
