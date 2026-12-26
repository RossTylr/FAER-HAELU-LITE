"""Run, reopen, or resume a local experiment. Printing a report never needs the coordinator."""

from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
from .contract import digest, encode, loads, read, require, resolve, routed
from .readback import inspect, observe


def write(path: Path, value: dict) -> None:
    with path.open("xb") as output:
        output.write(encode(value) + b"\n")
    print(f"{path}  {digest(value)}", file=sys.stderr)


def summary(report: dict) -> str:
    """The report as text: each pool's minutes by class, then how far each measured pool was drawn, then each casualty
    with every step the report holds for it, at the minute it was written, and what an open request waits for."""
    columns = ("working", "reserved", "blocked", "turnaround", "free", "off")
    lines = [
        f"Minute {report['until']}  {report['status']}  "
        f"{report['entered']} entered  {report['exited']} departed  {report['inside']} in system",
        "Resource-minutes (staff in point-minutes)",
        f"{'pool':>10}" + "".join(f"{k:>12}" for k in columns),
    ]
    for pool, totals in sorted(report["totals"].items()):
        lines.append(f"{pool:>10}" + "".join(f"{totals[k]:>12}" for k in columns))
    for pool, m in sorted(report["measured"].items()):
        lines.append(f"{pool:>10}  measured, never limiting: {m['present']} present, peak drawn {m['peak_drawn']}, "
                     f"shortfall {m['shortfall']} unit-minutes")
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


def arguments() -> argparse.ArgumentParser:
    """The command line: run a plan, open a saved record, resume a saved record, or restore a saved state."""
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
    return parser


def shown(a: argparse.Namespace, report: dict) -> str:
    return json.dumps(report, sort_keys=True, indent=2) if a.json else summary(report)


def opened(a: argparse.Namespace) -> str:
    """A saved record's report, read at its end or at a minute within it."""
    record = loads(a.path.read_bytes())
    report = inspect(record, a.pin)
    if a.minute is not None:
        require(0 <= a.minute <= record["until"], "Outside saved record")
        events = [e for e in record["events"] if e["t"] <= a.minute]
        report, _ = observe(resolve(record["input"]), events, a.minute)
    return shown(a, report)


def starting(a: argparse.Namespace) -> tuple[dict, list, dict]:
    """What a play starts from: the plan as written, the events already recorded, and the saved state, if any."""
    if a.action == "resume":
        prior = loads(a.path.read_bytes())
        inspect(prior, a.pin)
        return routed(prior["input"]), prior["events"], dict(state=prior["state"], pin=digest(prior["state"]))
    if a.action == "restore":
        return read(a.plan), [], dict(state=loads(a.path.read_bytes()), pin=a.pin)
    return routed(read(a.path)), [], {}


def keep(a: argparse.Namespace, value: dict, state: dict) -> None:
    if a.save:
        write(a.save, value)
    if a.checkpoint:
        write(a.checkpoint, state)


def played(a: argparse.Namespace) -> str:
    """Play on to the minute asked and keep what was made: for a restore its continuation, otherwise the whole record
    and its report."""
    from .engine import prepare, execute

    raw, prefix, extra = starting(a)
    segment = execute(prepare(resolve(raw)), a.until, **extra)
    if a.action == "restore":
        # A state alone has no historical denominator.
        continuation = dict(
            schema="haelu-lite/continuation/1", parent=a.pin, events=segment.events, state=segment.state
        )
        keep(a, continuation, segment.state)
        return encode(continuation).decode()
    record = dict(schema="haelu-lite/1", input=raw, until=a.until, events=prefix + segment.events, state=segment.state)
    report = inspect(record, digest(record))
    keep(a, record, segment.state)
    return shown(a, report)


def main() -> None:
    parser = arguments()
    a = parser.parse_args()
    try:
        print(opened(a) if a.action == "open" else played(a))
    except (ValueError, TypeError, KeyError, UnicodeError, OSError, IndexError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
