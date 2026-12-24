"""Spike ledger: a run record -> time by resource by state. Pure: no engine import, no Streamlit, no file access.

Everything is summed from the record's written events (HC-4). The only figure taken from outside the events is each
resource's capacity, which the caller passes in (the adapter reads it from the plan the record's own input resolves
to). Identity, asserted per resource:

    working + blocked + reserved + turnaround + off + free == capacity * until
"""
from __future__ import annotations

STATES = ("working", "blocked", "reserved", "turnaround", "free", "off")


class LedgerError(AssertionError):
    pass


def spans(record: dict) -> list[tuple[str, str, str, int, int, int, bool]]:
    """(resource, holder, state, units, start, end, open_at_cutoff) for every holding the events write."""
    until, live, out = record["until"], {}, []

    def close(k, now, still=False):
        state, units, since = live.pop(k)
        if now > since:
            last = out[-1] if out else None
            if last and last[:4] == (k[0], k[1], state, units) and last[5] == since:
                out[-1] = last[:5] + (now, still)
            else:
                out.append((k[0], k[1], state, units, since, now, still))

    for e in record["events"]:
        for resource, state, units in e.get("changes", ()):
            k = (resource, e["who"])
            if k in live and live[k][:2] == (state, units):
                continue
            if k in live:
                close(k, e["t"])
            if state != "free" and units:
                live[k] = (state, units, e["t"])
    for k in sorted(live):
        close(k, until, True)
    return sorted(out, key=lambda r: (r[0], r[4], r[1]))


def ledger(record: dict, capacities: dict[str, int]) -> list[dict]:
    """Rows {resource, state, minutes, share} with all six states for every resource, identity asserted."""
    until = record["until"]
    held = {r: dict.fromkeys(STATES, 0) for r in capacities}
    for resource, _, state, units, start, end, _ in spans(record):
        if resource not in held:
            raise LedgerError(f"the record holds {resource}, which the facility does not give")
        held[resource][state] += units * (end - start)
    rows = []
    for resource in sorted(capacities):
        total = capacities[resource] * until
        row = held[resource]
        row["free"] = total - sum(v for k, v in row.items() if k != "free")
        if row["free"] < 0 or sum(row.values()) != total:
            raise LedgerError(f"{resource}: states sum to {sum(row.values())}, not {capacities[resource]} x {until}")
        rows += [dict(resource=resource, state=s, minutes=row[s], share=row[s] / total if total else 0.0)
                 for s in STATES]
    return rows


def causes(record: dict) -> list[dict]:
    """Each stretch a request line was held up: {line, start, end, missing:[[resource, need, free, holders]]}."""
    until, open_, out = record["until"], {}, []
    for e in record["events"]:
        if e["event"] != "barrier":
            continue
        if e["line"] in open_:
            t0, missing = open_.pop(e["line"])
            out.append(dict(line=e["line"], start=t0, end=e["t"], missing=missing))
        if e["missing"]:
            open_[e["line"]] = (e["t"], e["missing"])
    out += [dict(line=k, start=t0, end=until, missing=m) for k, (t0, m) in sorted(open_.items())]
    return out


def table(rows: list[dict]) -> str:
    wide = {}
    for r in rows:
        wide.setdefault(r["resource"], {})[r["state"]] = r["minutes"]
    lines = [f"{'resource':>10}" + "".join(f"{s:>12}" for s in STATES) + f"{'total':>10}"]
    for resource, row in wide.items():
        lines.append(f"{resource:>10}" + "".join(f"{row[s]:>12}" for s in STATES) + f"{sum(row.values()):>10}")
    return "\n".join(lines)


if __name__ == "__main__":
    import adapter
    for name in ("01_110.toml", "s0_110_two_bays.toml"):
        record = adapter.run(adapter.load(name))
        caps = dict(adapter.resolve(record["input"]).capacities)
        rows = ledger(record, caps)
        theirs = adapter.report(record)["totals"]
        mine = {}
        for r in rows:
            mine.setdefault(r["resource"], {})[r["state"]] = r["minutes"]
        assert mine == theirs, "ledger disagrees with the engine's own reading"
        print(f"\n{name}  status {record['state']['status']}  until {record['until']}  "
              f"(unit-minutes; nurse and doctor in point-minutes)  identity holds; equals engine totals")
        print(table(rows))
        print(f"held-up stretches with a named cause: {len(causes(record))}")
