# Throwaway benches

Evidence from the design rounds. Not product, never imported by the engine or the kit's scripts.

- `state.py` / `engine_frozen.py`: a 499-line data-driven test engine (patient state, standing need, interventions).
- `engine_v2.py`: the same with 13 lines added for three general capabilities.
- `mods/`: nine additions made as JSON data only (resuscitation, ward, more bays and tables, new types, a new
  intervention, minor treatment, Role 1+, fully resourced bays, a second node).
- `run_mods.py`: runs them all and writes `mods_run.txt`; `bench_gates.py` holds that round's own checks.
- `state_data.py`, `run_state.py`: the earlier state-first round (hard against soft rules, care clocks).

`python3 -I run_mods.py` reproduces the modularity ledger in `../docs/M_modularity_ledger.md`.
