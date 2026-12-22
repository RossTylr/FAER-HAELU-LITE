"""Run, reopen, or resume a local experiment. Printing a report never needs the coordinator."""

from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
from .contract import digest, encode, loads, read, require, resolve
from .readback import inspect, observe


def write(path: Path, value: dict) -> None:
    with path.open("xb") as output:
        output.write(encode(value) + b"\n")
    print(f"{path}  {digest(value)}", file=sys.stderr)


def summary(report: dict) -> str:
    """The report as text: each pool's minutes by class, then each casualty with every step the report holds for
    it, at the minute it was written, and what an open request waits for."""
    columns = ("working", "reserved", "blocked", "turnaround", "free", "off")
    lines = [
        f"Minute {report['until']}  {report['status']}  "
        f"{report['entered']} entered  {report['exited']} departed  {report['inside']} in system",
        "Resource-minutes (staff in point-minutes, 60 points per person)",
        f"{'pool':>10}" + "".join(f"{k:>12}" for k in columns),
    ]
    for pool, totals in sorted(report["totals"].items()):
        lines.append(f"{pool:>10}" + "".join(f"{totals[k]:>12}" for k in columns))
    lines.append(f"Waiting  {report['wait_total']} patient-minutes")
    for who, p in sorted(report["people"].items(), key=lambda x: (min(x[1]["times"].values()), x[0])):
        steps = sorted(p["times"].items(), key=lambda s: s[1])
        lines.append(
            f"{who}  " + "  ".join(f"{step} {t}" for step, t in steps)
            + f"  waiting {sum(p.get('wait', {}).values())}"
        )
        if "open" in p:
            line = p["open"]
            reason = next(
                r
                for k, _, end, r in reversed(report["pressure"])
                if k == line and end == report["until"]
            )
            for pool, need, free, holders in reason:
                why = ", ".join(f"{owner} {mode} {qty}" for owner, mode, qty in holders)
                lines.append(
                    f"  {line.split('/')[0]} waits for {pool}  needs {need}  free {free}  held by {why}"
                )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for kind in ("run", "open", "resume", "restore"):
        p = sub.add_parser(kind)
        p.add_argument("path", type=Path)
        if kind != "run":
            p.add_argument("--pin", required=True)
        if kind == "restore":
            p.add_argument("--plan", type=Path, required=True)
        if kind != "open":
            p.add_argument("--until", type=int, required=True)
            p.add_argument("--save", type=Path)
            p.add_argument("--checkpoint", type=Path)
        else:
            p.add_argument("--minute", type=int)
        if kind != "restore":
            p.add_argument("--json", action="store_true")
    a = parser.parse_args()
    try:
        if a.action == "open":
            record = loads(a.path.read_bytes())
            report = inspect(record, a.pin)
            if a.minute is not None:
                require(0 <= a.minute <= record["until"], "Outside saved record")
                events = [e for e in record["events"] if e["t"] <= a.minute]
                report, _ = observe(resolve(record["input"]), events, a.minute)
        else:
            from .engine import prepare, execute

            extra = {}
            prefix = []
            if a.action == "resume":
                prior = loads(a.path.read_bytes())
                inspect(prior, a.pin)
                raw = prior["input"]
                prefix = prior["events"]
                extra = dict(state=prior["state"], pin=digest(prior["state"]))
            elif a.action == "restore":
                raw = read(a.plan)
                extra = dict(state=loads(a.path.read_bytes()), pin=a.pin)
            else:
                raw = read(a.path)
            segment = execute(prepare(resolve(raw)), a.until, **extra)
            if a.action == "restore":
                # A state alone has no historical denominator.
                continuation = dict(
                    schema="haelu-lite/continuation/1",
                    parent=a.pin,
                    events=segment.events,
                    state=segment.state,
                )
                if a.save:
                    write(a.save, continuation)
                if a.checkpoint:
                    write(a.checkpoint, segment.state)
                print(encode(continuation).decode())
                return
            record = dict(
                schema="haelu-lite/1",
                input=raw,
                until=a.until,
                events=prefix + segment.events,
                state=segment.state,
            )
            report = inspect(record, digest(record))
            if a.save:
                write(a.save, record)
            if a.checkpoint:
                write(a.checkpoint, segment.state)
        print(json.dumps(report, sort_keys=True, indent=2) if a.json else summary(report))
    except (ValueError, TypeError, KeyError, UnicodeError, OSError, IndexError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
