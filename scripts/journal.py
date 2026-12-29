"""Read a run's record and a hand case; turn both into the same rows; compare them.

Standard library only, and nothing of the engine: everything here is worked out from the written record. A row is (who,
pool, mode, units, start, end). Those of the record are as simulated; the owner's [[expected]] rows are as planned.

A record is an object with its events under "events" and its final status under "state". Each event has t, seq and event; and,
unless it is a barrier, who and changes = [[pool, mode, units], ...], where mode "free" gives the holding back.
"""
import hashlib
import json
import tomllib


def load_record(path):
    """A run's record: its events in order, and its final status ("drained", "locked" or "pending")."""
    record = json.load(open(path))
    events = [e for e in record["events"] if "t" in e]
    if not events:
        raise ValueError("%s: no events with a time field t" % path)
    return dict(events=sorted(events, key=lambda e: (e["t"], e.get("seq", 0))), status=record["state"]["status"])


def intervals(events):
    """Rows from the record. Adjacent spans with the same mode and units merge; zero-length spans drop.
    Returns (rows, still_open). still_open lists holdings never released."""
    live, rows = {}, []

    def close(key, now):
        mode, units, since = live.pop(key)
        if now > since:
            rows.append((key[0], key[1], mode, units, since, now))

    for e in events:
        for pool, mode, units in e.get("changes", ()):
            key = (e.get("who", ""), pool)
            if key in live:
                close(key, e["t"])
            if mode != "free" and units:
                live[key] = (mode, units, e["t"])
    still_open = sorted(live)
    for key in list(live):
        close(key, events[-1]["t"])
    merged = []
    for r in sorted(rows, key=lambda r: (r[0], r[1], r[4])):
        if merged and merged[-1][:4] == r[:4] and merged[-1][5] == r[4]:
            merged[-1] = merged[-1][:5] + (r[5],)
        else:
            merged.append(r)
    return merged, still_open


def digest(rows):
    return hashlib.sha256(json.dumps(sorted(rows), separators=(",", ":")).encode()).hexdigest()[:16]


def load_case(path):
    return tomllib.load(open(path, "rb"))


def blocks(case):
    """Each [[expected]] block of a case with what it is called: its casualty, its platform setting, or "all"."""
    return [(b.get("casualty") or b.get("platform_setting") or "all", b) for b in case.get("expected", ())]


def who_of(case, block):
    """The casualty one [[expected]] block plans: the casualty it names, or else the case's first casualty."""
    return block.get("casualty") or (case.get("casualty") or [{}])[0].get("id", "")


def regression(case):
    """Whether the case is there for its pin alone: it has a block, none names a casualty or a setting, and none plans a
    row."""
    found = blocks(case)
    return bool(found) and all(label == "all" and not b.get("rows") for label, b in found)


def unwritten(case):
    """What the owner has still to write in a hand case, one line each: a case with no block; a block with no rows; and a
    casualty that no block names."""
    found = blocks(case)
    named = {who_of(case, b) for _, b in found}
    return (["the case has no [[expected]] block"] if not found else []) + [
        "[%s]: the owner has not written the expected rows" % label for label, b in found if not b.get("rows")] + [
        "[%s]: no expected block of its own" % c.get("id") for c in case.get("casualty", ()) if c.get("id") not in named]


def signed(case):
    """What the owner has signed in a case: how many rows; how many facts besides them (each state minute, each field of a
    leaving record, each complete = true, and the case's expect_status); and in how many blocks."""
    found = [b for _, b in blocks(case) if b.get("rows")]
    besides = sum(len(b.get(k) or ()) for b in found for k in ("state", "leaves_with")) + sum(
        bool(x) for x in (case.get("expect_status"), *(b.get("complete") for b in found)))
    return sum(len(b["rows"]) for b in found), besides, len(found)


def planned(case, names, block):
    """The planned rows of one [[expected]] block. names maps the planner's resource names to the engine's pool names."""
    who = who_of(case, block)
    return [(who, names.get(resource, resource), mode, units, start, end)
            for resource, units, start, end, mode in block.get("rows", ())]


def judge(case, names, block, events, rows):
    """E1 for one [[expected]] block, against the record of the run it names: (ok, text), one line for the whole block.
      rows         every planned row is in the record's rows, exactly. With complete = true, every row the record gives the
                   block's casualty is planned too; without it, a row the plan does not give on a pool it names is a note.
      state        [[minute, words], ...]: at each minute the record writes a step of the casualty. The words are the
                   owner's description and are not read.
      leaves_with  each field given is what the record's leaving record for the casualty says; "" is one it leaves empty.
    What cannot be read against the record fails. The casualty is the one the block names, or else the case's first."""
    who = who_of(case, block)
    parts = [rows_judged(rows, planned(case, names, block), who, block.get("complete") is True)]
    if block.get("state"):
        parts.append(state_judged(block["state"], events, who))
    if block.get("leaves_with") not in (None, "", {}):
        parts.append(leaving_judged(block["leaves_with"], events, who))
    wrong = [text for ok, text in parts if not ok]
    return not wrong, "; ".join(wrong or [text for _, text in parts])


def rows_judged(rows, plan, who, complete):
    missing = [r for r in plan if r not in rows]
    pools = {r[1] for r in plan}
    unplanned = [r for r in rows if r[0] == who and r not in plan and (complete or r[1] in pools)]
    text = "%d of %d planned rows found" % (len(plan) - len(missing), len(plan))
    text += "".join("\n          missing %s" % (m,) for m in missing[:6])
    if complete and unplanned:
        text += "\n          complete = true, and the plan does not give %d of the record's rows for %s" % (len(unplanned), who)
        text += "".join("\n          not planned %s" % (u,) for u in unplanned[:6])
    elif unplanned:
        text += " (not complete: %d more rows on the same pools are not in the plan)" % len(unplanned)
    return not missing and not (complete and unplanned), text


def state_judged(state, events, who):
    if not (isinstance(state, list) and all(isinstance(s, list) and s and type(s[0]) is int for s in state)):
        return False, "state cannot be checked: write it as [[minute, words], ...]"
    written = {e["t"] for e in events if e.get("who") == who and e.get("event") != "barrier"}
    off = [s[0] for s in state if s[0] not in written]
    if off:
        return False, "state: the record writes no step of %s at minute %s" % (who, ", ".join(map(str, off)))
    return True, "a step at each of the %d minutes given" % len(state)


def leaving_judged(given, events, who):
    left = [e["onward"] for e in events if e.get("who") == who and isinstance(e.get("onward"), dict)]
    if not left:
        return False, "leaves_with: the record writes no leaving record for %s" % who
    record = left[-1]
    if not isinstance(given, dict):
        return False, "leaves_with cannot be checked: write it as a table of the leaving record's fields (%s)" % (
            ", ".join(sorted(record)))
    given = {k: None if v == "" else v for k, v in given.items()}
    wrong = ["%s = %r, the record %s" % (k, v, repr(record[k]) if k in record else "has no such field")
             for k, v in given.items() if k not in record or type(record[k]) is not type(v) or record[k] != v]
    if wrong:
        return False, "leaves_with differs from the leaving record of %s: %s" % (who, "; ".join(wrong))
    return True, "leaves with %s as written" % ", ".join(sorted(given))
