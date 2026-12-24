"""pytest for the spike. Run from anywhere: python3 -m pytest spike/test_spike.py -q"""
import sys
from pathlib import Path
import tomllib

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import adapter  # noqa: E402
import edit_roundtrip as E  # noqa: E402
import ledger as L  # noqa: E402
import stream  # noqa: E402
import tomlout  # noqa: E402

BOTH = ("01_110.toml", "s0_110_two_bays.toml")
PINNED = sorted(p.name[:-9] + ".toml" for p in adapter.CASES.glob("*.pin.json"))


def wide(record):
    out = {}
    for r in L.ledger(record, dict(adapter.resolve(record["input"]).capacities)):
        out.setdefault(r["resource"], {})[r["state"]] = r["minutes"]
    return out


@pytest.mark.parametrize("case", BOTH)
def test_adapter_runs_in_process(case):
    record = adapter.run(adapter.load(case))
    assert sorted(record) == ["events", "input", "schema", "state", "until"]
    assert record["state"]["status"] == "drained"
    assert adapter.run(adapter.load(case)) == record  # same input, same record


@pytest.mark.parametrize("case", PINNED)
def test_ledger_identity_on_every_pinned_case(case):
    record = adapter.run(adapter.load(case))
    caps = dict(adapter.resolve(record["input"]).capacities)
    table = wide(record)  # ledger() raises LedgerError if any resource's states do not sum
    for resource, row in table.items():
        assert set(row) == set(L.STATES)
        assert sum(row.values()) == caps[resource] * record["until"]
    assert table == adapter.report(record)["totals"]  # and equals the engine's own reading of the record


def test_ledger_refuses_a_broken_record():
    record = adapter.run(adapter.load("01_110.toml"))
    with pytest.raises(L.LedgerError):
        L.ledger(record, dict(dict(adapter.resolve(record["input"]).capacities), bay=0))


@pytest.mark.parametrize("case", sorted(p.name for p in adapter.CASES.glob("*.toml")))
def test_toml_writer_round_trips_every_case_file(case):
    doc = tomllib.loads((adapter.CASES / case).read_text(encoding="utf-8"))
    assert tomllib.loads(tomlout.dumps(doc)) == doc


def test_edit_bays_round_trip_changes_the_ledger(tmp_path):
    base = adapter.load("01_110.toml")
    edited = E.set_bays(base, 2)
    back = E.roundtrip(edited, tmp_path)
    assert back == edited
    before, after = adapter.run(base), adapter.run(back)
    assert wide(before) != wide(after) and (before["until"], after["until"]) == (1440, 990)
    assert after["events"] == adapter.run(adapter.load("s0_110_two_bays.toml"))["events"]


def test_two_bays_one_nurse_locks_and_is_read_not_refused():
    record = adapter.run(E.set_bays(adapter.load("01_110.toml"), 2, staff_rise=False))
    assert record["state"]["status"] == "locked" and len(record["state"]["waiting"]) == 2
    wide(record)


@pytest.mark.parametrize("what, message", [
    ("add a ward module", "Expected theatre + critical_care modules"),
    ("a second theatre module", "Expected theatre + critical_care modules"),
    ("a second platform", "Expected one platform"),
])
def test_engine_refusals_today(what, message):
    raw = dict(E.probes(adapter.load("01_110.toml")))[what]
    with pytest.raises(adapter.Refused, match=message.replace("+", r"\+")):
        adapter.run(raw)


def test_stream_is_reproducible_and_runs():
    base = adapter.load("s0_110_two_bays.toml")
    a = stream.generate(base["casualty"], 40, 0.5, seed=11, mix=dict(T1=1, T2=2, T3=1))
    assert a == stream.generate(base["casualty"], 40, 0.5, seed=11, mix=dict(T1=1, T2=2, T3=1))
    assert a != stream.generate(base["casualty"], 40, 0.5, seed=12, mix=dict(T1=1, T2=2, T3=1))
    wide(adapter.run(dict(base, name="gen", casualty=a)))


def test_mini_app_runs_under_apptest():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(HERE / "mini_app.py"), default_timeout=30).run()
    assert not at.exception, at.exception
    assert at.success[0].value.startswith("Drained at minute 1440")
    assert len(at.dataframe) == 2
    at.number_input(key="bays").set_value(2).run()
    assert not at.exception and at.success[0].value.startswith("Drained at minute 990")
    at.selectbox(key="case").set_value("s0_110_two_bays.toml").run()
    assert not at.exception
