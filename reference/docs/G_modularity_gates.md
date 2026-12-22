# G. Assurance seat: modularity as gates a machine runs on every change

19 December 2026. **[V]** read in a named file or run by me (scripts in `scratch_G/`, gates in `out/gates.py`).
**[P]** reasoned. **[U]** not checked. Of the real engine I had only the 64-line transcription of `flow.py`.

## 1. What "modular" means here (five properties)

| # | Property | Owner's words |
|---|---|---|
| A | The engine names nothing that a planner names: no pool, place, type or intervention | "focus on architecture, primitives" |
| B | A facility, a department, a patient type and an intervention are each inert data files | "user-designed facility" |
| C | Adding one of those files needs no engine edit | "can then apply to 1/1/0, UKR mesh, Role 1+" |
| D | The same engine, unchanged, gives the owner's expected figures for a facility it was not built around | "the most tricky part that can then apply" |
| E | The checker stands apart from the scheduler | "code approach and hygiene" |

Cut: "outputs from the record alone" (auditability); "a leaving record is another node's arrival" (the chain, outside
HAELU-lite). "Without ledger code bloat" is a size ceiling in the ratchet.

## 2. Requirements and gates

One command: `python3 gates.py`, one PASS/FAIL line each, non-zero exit on any FAIL (0.5 s for the selftest **[V]**).

| Req | Requirement | Gate (pass condition) | Cheapest cheat, and the tightening | Status |
|---|---|---|---|---|
| **M1** | Engine code contains no word that the data names | Vocabulary is GENERATED from every key and identifier value in `data/` and `cases/`, less `engine/schema.json` (the field names the engine reads). Count its occurrences in engine names and strings. Pass: count no higher than recorded; target 0 | Add "vent" to the schema: refused if declared by `name =`, and growth trips R. Empty data: refused. Rename in code only: NOT caught (section 5) | [V] |
| **M2** | Data is inert | Only TOML or JSON under `data/` and `cases/`; every file parses; no value looks like code; engine uses no `eval`, `exec`, `compile`, `getattr`, `importlib` | A rule language inside strings: partly caught. A label such as "T1(urgent)" would raise a false alarm | [V] |
| **M3** | A new data file lands with the engine untouched | Files in `data/` now, against the list in `ratchet.json`; if any is new, the engine hash must equal the recorded one | Split into two changes. The engine half then meets M1 and R alone | [V] |
| **M4** | Same engine, new data, expected figures met | Every case of `kind = "same_engine"` passes `engine --check`; then the gate raises one expected figure by one and the engine must FAIL it. At least one such case must exist | An engine that always reports success: caught by the nudge. Deleting a failing case: caught by R. Special-casing the case: its names are vocabulary, so M1 | [V] |
| **M5** | The checker imports nothing from the engine | `laws.py` and `readback.py` import the standard library only | Paste the scheduler into the checker: the pasted names meet M1 | [V] |

What I ran beyond the selftest **[V]**:

- Bench engine `bench/state.py` against 29 names generated from `state_data.py`: **0 hits**. That bench claim holds.
- `bench/state_data.py` is Python, with 15 functions and lambdas (`EXTUBATE`, `RTT`, `preset`, `stream`). Under M2 it
  is not data: "ran from two data tables" is weaker than reported.
- The real route (transcription) with `01_110.toml` as its data: **27 hits** (doctor 10, nurse 7, table 5, ward 3,
  two others). M4 and M5 FAIL: no same-engine case, and no checker file was available to me.

## 3. "Concurrently": the ratchet

Recorded in `ratchet.json`, which the owner alone writes (`gates.py --record`):

| Figure | How computed | May only |
|---|---|---|
| `clinical_hits` | M1's count | fall |
| `schema_words` | length of `engine/schema.json`: the concepts the engine knows | fall, unless waived |
| `same_engine_cases` | number of M4 cases | rise |
| `engine_lines` | lines of Python in `engine/` | stay under `engine_lines_max` (1,300) |

A change that worsens a figure is blocked. The only way through is one line added by the owner, for example
`{"field": "schema_words", "to": 11, "why": "trigger"}`; recording clears it. A new engine concept is thus always an
owner-signed event. For the loop, specified only **[P]**: no requirement that printed PASS may print FAIL; once M4
first passes, all must pass.

**Applied to today's sequence.** "Two rule changes now, tables later" does move the ratchet the wrong way as the red
team wrote it **[V]**: the platform rule written as `j.vent and not platform.brings_ventilator` took the real route from
27 to 28 and failed M1. The same rule written as "what the node lent, less what the platform `supplies`", with the
list in the platform's data, stayed at 27 and passed. So the smallest adjustment is:

1. the platform class carries `supplies = [...]`, not a named boolean;
2. the figures that stop freezing are read as a list of clocks from the case file, not as further named attributes;
3. `laws.py` is counted as engine.

Neither change then adds a name to code. That is modularity not lost, not modularity gained.

## 4. The hand-case contract

One new kind of case. The engine hash is pinned in `ratchet.json` (M3), not in the case, where nothing could fail it.

```toml
name = "s1_role1plus"
kind = "same_engine"            # M4 runs it
facility = "role1plus.toml"     # a file in data/, added in the same change
[[casualty]]                    # as in 01_110.toml
[expected]                      # owner-written before the run; at least one whole-number figure
```

- **S1, `s1_role1plus`.** A Role 1+: a resuscitation bay, a holding bay, no table, no ITU bay. Must show a missing
  capability becoming "package in place and send on", and one ventilated patient held where no critical care exists.
- **S2, `s2_role2_two_tables`.** Two tables, one surgical team, two ITU bays, a ward. Must show two like modules
  sharing an indivisible team, and a place kind the 1/1/0 does not have.

## 5. Red team

**Passes every gate, still not modular.**

1. *Names that differ.* The real route says `vent`, `team`, `bay`; `01_110.toml` spells them otherwise, so M1 counted
   none of them **[V]**. Until the route's names live in data, M1 is a tripwire and M4 is the only real test.
2. *Two tables, one team.* Nothing catches it unless S2 exists.
3. *Shared staff across departments* (the bay doctor is the team's second anaesthetist). Every gate passes; the
   facility may lock. No gate looks for locks. Nor does any gate cover a pair of nodes.

**Ahead of need?** For: the owner names three targets; the bench engine carries no clinical name in 499 lines
**[V]**. Against: one pathway exists, and in the 1/1/0 a table has one live column (**[V]** `R_redteam_state.md`).
Cheapest insurance: the ratchet, which costs no engine work, plus S1 written by the owner now. S1 stays red until
extraction and says so on every run.

**Staff that block.** A separate problem (whether a rule set can always proceed, not how parts are assembled), but
it bounds the claim. A facility that assembles and then locks is composable, not usable: claim "modular for fully
resourced bays" only.

**Gate bloat.** Ceiling: six gates, 150 lines, one file, five seconds. `gates.py` is 149 lines. Cut first: M5, then
M2's text test. Never M4. None added without one removed.

**Limits.** `ratchet.json` and `gates.py` are owner-owned by convention only **[P]**. The 27 is for the
transcription, not the 982 lines **[U]**.

## 6. Selftest output [V]

```
clean repository:
PASS  M1 engine names nothing the data names (hits no higher than recorded; target 0)
PASS  M2 data is inert and the engine cannot execute it
PASS  M3 a new data file lands with the engine untouched
PASS  M4 same engine, new data, expected figures met
PASS  M5 checker imports nothing from the engine
PASS  R  ratchet {"clinical_hits": 0, "schema_words": 9, "same_engine_cases": 1}
ok    break M1 (engine tests a pool by name): failing = ['M1']
ok    break M2 (a data file carries code): failing = ['M2']
ok    break M3 (new facility file plus an engine edit): failing = ['M3']
ok    break M4 (engine reports success whatever it is given): failing = ['M4']
ok    break M5 (checker imports the scheduler): failing = ['M5']
ok    break R  (a word added to schema.json, no waiver): failing = ['R']
SELFTEST PASSED: clean passes; each break fails its own gate
```

## 7. The assurance statement

Modularity is not yet being built concurrently. It has been shown on throwaway benches, whose "data" is Python code,
and not on the real engine, whose one route names its resources in code. What is now established is a check that runs
in under a second on every change and stops the real engine becoming less modular: the two planned rule changes pass
it only if written against data lists. What is not established is that the real engine can run a facility it was not
written for. The answer becomes "yes" on one condition: hand case S1, a Role 1+ written by the owner, passes with the
engine untouched.

**MIND-CHANGER:** if the owner rules that only the 1/1/0 will run before FAER-HAELU proper, M3 and M4 are ahead of
need and only the ratchet should be kept. Conversely, if the 982-line engine's true hit count is several times 27,
extraction should not wait for the second department.

**VERDICT: DRIFTING - modularity is proven only on benches and nothing yet stops the real engine losing it; the
ratchet and one owner-written same-engine case make it checkable on every change without a rewrite.**
