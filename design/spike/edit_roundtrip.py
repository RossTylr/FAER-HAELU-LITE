"""Spike: edit a facility as a dict, write it to TOML, read it back, run it, and show the ledger moved.
Then try edits a planner will want and print what today's engine says, verbatim."""
from __future__ import annotations
import copy
import tempfile
from pathlib import Path
import adapter
import ledger as L
import tomlout


def module(raw: dict, kind: str) -> dict:
    return next(m for m in raw["facility"]["module"] if m["kind"] == kind)


def set_bays(raw: dict, bays: int, staff_rise: bool = True) -> dict:
    """ITU bays set to bays; with staff_rise the nurses rise with them (ruling R9)."""
    out = copy.deepcopy(raw)
    cc = module(out, "critical_care")
    cc["places"] = bays
    if staff_rise:
        cc["staff"]["nurse"] = bays
    out["name"] = f"{raw['name']}_bays{bays}"
    out["facility"]["name"] = f"{raw['facility']['name']}, {bays} ITU bays"
    return out


def roundtrip(raw: dict, folder: Path) -> dict:
    path = folder / f"{raw['name']}.toml"
    path.write_text(tomlout.dumps(raw, header="written by the spike; synthetic"), encoding="utf-8")
    return adapter.load(path)


def wide(raw: dict) -> tuple[dict, dict]:
    record = adapter.run(raw)
    rows = L.ledger(record, dict(adapter.resolve(record["input"]).capacities))
    out = {}
    for r in rows:
        out.setdefault(r["resource"], {})[r["state"]] = r["minutes"]
    return record, out


def probes(base: dict) -> list[tuple[str, dict]]:
    """Edits a planner will reach for. Each is (what, edited input)."""
    def edit(fn):
        out = copy.deepcopy(base)
        fn(out)
        return out
    ward = dict(kind="ward", name="ward", places=4, staff=dict(nurse=1), turnaround_min=30)
    return [
        ("2 bays, nurses rise to 2 (R9)", set_bays(base, 2)),
        ("3 bays, 3 nurses", set_bays(base, 3)),
        ("2 bays, still 1 nurse", set_bays(base, 2, staff_rise=False)),
        ("2 tables (places = 2), 1 team", edit(lambda r: module(r, "theatre").update(places=2))),
        ("2 tables, 2 teams", edit(lambda r: module(r, "theatre").update(places=2, staff=dict(surgical_team=2)))),
        ("a second theatre module", edit(lambda r: r["facility"]["module"].append(copy.deepcopy(module(r, "theatre"))))),
        ("add a ward module", edit(lambda r: r["facility"]["module"].append(ward))),
        ("rename the bay module (name = 'ICU')", edit(lambda r: module(r, "critical_care").update(name="ICU"))),
        ("a second platform", edit(lambda r: r["facility"]["platform"].append(
            dict(r["facility"]["platform"][0], name="helicopter")))),
        ("3 ambulances", edit(lambda r: r["facility"]["platform"][0].update(count=3))),
        ("0 ventilators (A is ventilated)", edit(lambda r: module(r, "critical_care").update(ventilators=0))),
        ("an unknown casualty field", edit(lambda r: r["casualty"][0].update(blood_units=4))),
        ("priority 'P1'", edit(lambda r: r["casualty"][0].update(priority="P1"))),
    ]


def main() -> None:
    base = adapter.load("01_110.toml")
    rec0, led0 = wide(base)
    with tempfile.TemporaryDirectory() as tmp:
        back = roundtrip(set_bays(base, 2), Path(tmp))
    assert back == set_bays(base, 2), "TOML round trip changed the input"
    rec1, led1 = wide(back)
    print(f"01_110 as written : until {rec0['until']}  {rec0['state']['status']}  bay {led0['bay']}")
    print(f"2 bays, 2 nurses  : until {rec1['until']}  {rec1['state']['status']}  bay {led1['bay']}")
    assert led0 != led1 and rec1["until"] != rec0["until"]
    s0 = adapter.run(adapter.load("s0_110_two_bays.toml"))
    print(f"same events as the owner's s0_110_two_bays: {s0['events'] == rec1['events']}")
    print("\nWhat today's engine says to each edit:")
    for what, raw in probes(base):
        try:
            rec, led = wide(raw)
            said = f"runs: {rec['state']['status']} at minute {rec['until']}, {len(rec['state']['waiting'])} still waiting"
        except adapter.Refused as exc:
            said = f"REFUSED: {exc}"
        print(f"  {what:38} {said}")


if __name__ == "__main__":
    main()
