# Stand-in engine and the route extraction

Not product. Present so the kit can be seen working before the real engine is brought in, and as a worked example
for turns T01 to T05.

- `flow_py_transcribed.py`: a transcription of the real engine's one hard-coded surgical route.
- `harness.py`: makes it runnable and builds 9,216 input combinations as the reference.
- `extract.py`, `interp.py`, `tables.py`, `tables.json`: the route moved into data in five steps, each identical to
  the reference. `interp.py` is the 36-line generic compiler; it names no pool, step or stage.
- `route_changed.py`, `tables_changed.py`, `interp_changed.py`: the two pending rule changes made both ways.
- `sim.py`, `check.py`: a one-patient executor and a checker that reads the raw tables and the record only.
- `run.py`: reproduces every figure into `run.txt`.
- `run_case.py`: plays one casualty of a hand case and writes a record. This is what `kit.toml` runs until the real
  engine is in.

`python3 -I run.py` reproduces `../docs/F_real_engine.md`.
