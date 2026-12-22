# M. Modularity bench: the ledger

Seat: modularity bench. 19 December 2026. Throwaway evidence, not product. **[V]** = run by me and printed in
`/home/claude/final/bench/mods_run.txt` by `python3 -I run_mods.py` (repeats exactly: two runs, same SHA-256
`1621f66d…`); **[P]** reasoned; **[U]** not checked.

**Method.** `bench/state.py` was copied to `bench/engine_frozen.py` (SHA-256 `294ee444…10a504`, 499 lines) and never
edited. Every addition is a JSON file under `bench/mods/` (18 files, 188 lines; JSON so that "data" cannot hide
code). A generic loader (`load_v1.py`, 36 lines) merges files into one facility. Engine edits went into a separate
copy, `engine_v2.py` (512 lines: 13 lines added, 0 removed, each tagged E1, E2 or E3). Every case ran on both
engines. "Hand A" means casualty A of `01_110.toml` alone in that facility: its whole record must be identical to
the start point, and 11 resource-time sums must equal the draft rows in the toml.

## 1. The ledger [V]

| Addition | Engine lines changed | Data lines added | Forced edit (general capability) | Regression check |
|---|---|---|---|---|
| A1 resuscitation in front of the theatre | 0 | 23 | none | v2 identical; hand A identical |
| A2 ward and step-down | 0 | 18 | none | v2 identical; hand A identical |
| A3 two ITU bays; two tables one team; two tables two teams | 0 | 1 each | none | v2 identical; hand A identical |
| A4 critical-care-only type; ward-only type | 0 | 14 | none | v2 identical; hand A identical |
| A5 sedated dressing change, listed five times | 0 | 15 | none | v2 identical; hand A identical |
| A5 the same, recurring through a long wait | **2 (E2)** | 7 | a trigger that repeats on care received | all earlier cases identical |
| A6 minor treatment (a kind the engine had never seen) | 0 | 12 | none | v2 identical; hand A identical |
| A7 Role 1+ (no theatre) | **7 (E1)** | 12 + 5 | a route step whose place kind the facility does not offer is carried forward as owed | 12 of 12 earlier cases identical |
| A8 fully resourced bays, one flag | 0 (loader: 3) | 1 | the loader reads one flag; peak staff is sampled by the runner | hand A identical under the flag in 6 facilities; 0 locks in 7 |
| A9 second node fed by the first | **3 (E3)** | 0 | the leaving record carries owed steps as data, not as a sentence; driver `chain.py` is 10 lines | 12 of 12 earlier cases identical |

Evidence that each new thing was exercised **[V]**:

- A1: 3 casualties used a bay; 1 advanced airway started in the bay; emergency doctor worked 3,600 point-minutes.
- A2: 3 casualties used the ward; ward bed worked 4,410 minutes; the "standing in" row was not used.
- A3: with two tables and one team the second casualty reached a table at minute 60, not 90 (the first table was
  still in turnaround); with two teams, at minute 10.
- A4: the critical-care-only type went bay, critical care, ward, platform; the ward-only type bay, ward, platform.
  One surgery in four casualties.
- A5: 10 dressing changes started, each holding a doctor and two nurses for 30 minutes; ward nurse peak 150 of 180.
- A6: 3 casualties used a couch and left from it; medic worked 8,100 point-minutes; no platform used.
- A7 on v2: surgical casualty resuscitated, packaged and loaded at minute 70 with table and critical care owed.
- A8: airway waits fell from 2,130 minutes to 0; peak staff read off: critical care nurse 120 points, ventilators 3.
- A9: Role 1+ feeding a 1/1/0: two casualties arrived at node 2 at 130 and 210 carrying their owed table and
  critical care steps, and were operated there. 1/1/0 feeding a 1/1/0: casualty A arrived with extubation due after
  950 more minutes of care (1,250 less 300 received) and return to theatre after 1,140.

## 2. Once, or every time?

**Needed once (a missing general capability, 13 engine lines in all).** E1, E2, E3 above. Also outside the engine:
the loader's flag (3 lines) and its rule that a later file's row replaces an earlier one whole (3 lines, found at
A7 when a deep merge left the old doctor in a bill).

**True modularity failures (would recur every time).**

- **FAULT 1. A second, separately staffed module of the same kind is never used.** Probe A3x: a second ITU module
  with its own bed and nurse worked 0 minutes while a casualty waited 300 minutes for the first. The standing table
  returns the first matching row. Counts scale; like modules do not. Not fixed in v2. **[V]**
- **FAULT 2. Catalogue bills name staff pools, so every facility with differently named staff must restate the
  interventions.** At Role 1+ with the catalogue as it stood, packaging asked for a critical care doctor that the
  facility does not have: permanent lock, on both engines. Cost: 5 data lines per facility shape, every time.
  Exact fix text: *"A bill names a role. The facility file says which pool gives that role."* Not made. **[V]**

**Faults found that E1 closed.**

- **FAULT 3. The frozen engine operates where there is no theatre.** Role 1+, frozen: "enters table holding {}",
  surgery started and finished, casualty left as operated, no error. A type's route was only valid for the facility
  shape it was written for. After E1 one type runs in any shape. **[V]**

**Silent acceptance.**

- **GAP 4. An unknown key is ignored without a word.** `"every"` on the frozen engine gave 1 dressing instead of
  12; the flag with loader v1 gave output identical to no flag. **[V]**
- **GAP 5. Data alone can create a permanent lock.** One casualty, two ward nurses: the dressing change needs 120
  points, the casualty's own standing need holds 10 of them, so it never starts. No engine change involved. **[V]**
- **REFINEMENT 6.** Listing a recurring intervention row by row stops at the planned stay: held to minute 6,000 the
  casualty had 5 dressings by enumeration and 12 with E2. **[V]**
- **REFINEMENT 7.** Types and departments should be separate files. I bundled a type into each department file and
  could not then reuse the type in a facility without that department.

## 3. Gates, each run here [V]

All from `/home/claude/final/bench`. G2 to G9 are `python3 -I gates.py` (140 lines, also appended to the run file).

| Gate | Command | Result on this bench |
|---|---|---|
| G1 Engine and loader unchanged when a data file is added | `sha256sum -c frozen.sha256` | PASS (3 files OK, 18 data files present) |
| G2 No name defined in data appears in code | `gates.py` (46 names against each code file) | PASS frozen; PASS v2, loader, driver, runner. It failed once: my edit tag collided with a care-level name |
| G3 Every key used in data is read by some code | `gates.py` | FAIL frozen (`every`); PASS v2 |
| G4 Every hand case yields its recorded result | `test $(grep -c "hand A identical" mods_run.txt) -eq 18 && ! grep -q FAILS mods_run.txt` | PASS (9 facilities, both engines, 11 toml sums each) |
| G5 Same input, same output | `python3 -I run_mods.py >/dev/null; sha256sum mods_run.txt` twice | PASS |
| G6 Data is data | `gates.py` (every file under `mods/` parses as JSON) | PASS (19 files) |
| G7 No casualty enters a place that holds nothing | `gates.py` | FAIL frozen (4 phantom moves); PASS v2 |
| G8 Every bill that can be reached names a pool the facility has | `gates.py` | FAIL Role 1+ as it stands (`cc_doc`); PASS Role 1+ with staff named; PASS full facility |
| G9 The engine imports nothing | `gates.py` | PASS both |
| G10 An engine edit changes no earlier output | `grep -c "output IDENTICAL to frozen" mods_run.txt` equals 12 | PASS; the 3 that differ (A5e, A7, A7s) are the three tagged edits |
| G11 No permanent lock outside a named probe | `grep -c "permanent lock: YES" mods_run.txt` equals 0 | FAIL: 3 (the two-nurse probe; Role 1+ as it stands on each engine) |

G3 is weak: it passed the flag on the frozen engine because the word "full" occurs there for another purpose. The
behavioural proof is the identical-output line. For the real engine, one further gate follows from reading, not
running: **G12 ratchet**, the number of lines in `flow.py` that name a pool must never rise. On the transcription
it is 18 of 64 (`grep -cE '"(table|team|bay|vent|nurse|doctor|vehicle)"' codex/flow_py_transcribed.py` and the
keyword form) **[V on the transcription; U on the real file]**.

## 4. What the ledger does NOT show

- **Staff that block.** Every case here ran with staff at or above need, or locked (GAP 5). Zero engine lines says
  nothing about whether a lean facility runs. B's 36 of 40 locks stand.
- **Routing among like modules.** FAULT 1. "Two ITU bays" here means a count of 2 in one pool with shared staff.
- **Shifts, rosters, rest.** Absent. A pool is a constant.
- **The checker.** The bench has no independent checker, so nothing here says a checker stays independent when it
  reads the same data. **[U]**
- **The real engine.** None of this was run on the 982-line engine. Record log, replay and restore are not in the
  bench.
- **Clinical sense.** At Role 1+ the surgical casualty left 70 minutes after arrival because every figure is a
  placeholder. A carried step restarts its settling clock at the next node.
- **Streams.** Three or four hand-placed casualties per case; no drawn streams.
- **Order of owed steps** when a skipped step lies before a part-done one is not right in E3. **[P]**

## 5. Bearing on the sequence

Evidence, not opinion:

- Seven additions (A1 to A6, A8) cost 0 engine lines because the route and bills were already data. With the route
  in code, each would be an edit to `flow.py` and a second edit to `laws.py`, which restates it. **[V bench; P real]**
- All three engine edits I was forced to make sit in the same three places the two rule changes touch: the trigger
  (when care falls due), the loading step (what leaves with the patient) and arrival. In the real route those are
  lines 59 to 61 of the transcription, where remaining care, ward and repeat interval are computed as
  `x - world.settle` at fitness, inside `route()`, the function extraction replaces. **[V read]**
- On the bench the two rule changes are one flag read in one function and one data row (B's Variant B). **[V by B]**

So: adding the two rule changes to the hard-coded route first makes extraction **slightly harder, by a bounded
amount**: the same lines are written twice and the checker restates them twice. It does not make it structurally
harder provided G12 holds (no new pool name or stage enters `flow.py`) and hand case 02 is pinned first as the
result extraction must reproduce. It becomes harder without limit if a third rule follows the same way. **[P]**

**MIND-CHANGER:** if the Role 1+ case had run correctly on the frozen engine, or if any of the 12 earlier cases had
changed under v2, I would not trust "13 lines, once"; conversely a real-engine run of G2 and G7 that passes would
move this to ON TRACK.

**VERDICT: DRIFTING - on the bench the claim holds for seven of nine additions and the rest cost 13 engine lines
once, but the product's route is still code, two failures recur every time, and no gate yet runs on the real
engine, so modularity is shown beside the build rather than built with it.**
