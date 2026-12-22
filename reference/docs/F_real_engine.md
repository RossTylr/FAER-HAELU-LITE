# F. Real-engine seat: can the route move to data one identical step at a time?

19 December 2026. **[V]** run by me (`scratch_F/run.py` writes `run.txt`; every figure below is in it) or read in a
named file. **[P]** reasoned. **[U]** could not check. I had `flow_py_transcribed.py` and `NOTES.md` only. The real
`engine.py`, `laws.py` and the other four files are **[U]**; where I needed an executor I wrote a one-patient
stand-in (`sim.py`), and say so each time.

**Answer: yes.** The hard-coded route became data in five steps, each identical to the original on 9,216 input
combinations. The two pending rule changes then cost about as many rows as they would lines of code.

## 1. Harness

`harness.py` runs the unedited transcription over ventilated yes/no, three critical care figures, both admission
policies, four nursing and four medical settings (one with packing below cover), four packing-point values, three
repeat settings and two timer sets: **9,216 cases, 1,056 distinct outputs** [V]. REFERENCE digest `8300e9d9016b0057`.

## 2. Extraction, step by step

Each step takes one more facet from data and leaves the rest to the old `route()`, so each could ship alone.

| Step | New code lines | Data lines (cumulative) | Grid | What was awkward |
|---|---|---|---|---|
| 1 Sequence and timers | 6 | 13 (13) | identical, 9,216 | Nothing. A timer is `[where the minutes come from, next step]` |
| 2 Place holdings | 9 | 11 (24) | identical | Edit ORDER inside an action is part of the output. It worked only because every action lists places before staff; one interleaved action would have forced an order column |
| 3 Staff draws by lookup | 9 | 17 (41) | identical | Three quirks had to be carried as data: the nurse edit is written even at 0 units, the doctor edit only when non-zero, and the doctor is freed at exit "if ventilated", not "if a doctor is held". Needs a per-edit "only if this quantity is non-zero" column |
| 4 Bills | 4 | 6 (47) | identical | The packaging bill is a DIFFERENCE of two draws, so the data needs subtraction; the admission variant is a keyed pair with a default |
| 5 Onward record | 2 | 7 (54) | identical | Keyed on "critical" alone, not on the level used for staff. Needs a lazy "if" in data because `repeat` may be absent |

The final `route_from_data` with its expression reader is **36 lines**; the tables are **58 lines** and survive a
JSON round trip [V]. A case-insensitive grep of `interp.py` for table, team, bay, vent, nurse, doctor, vehicle,
operate, admit, package, handover, exit, fit returns nothing [V].

No step failed. One structural fact: steps 1 and 2 retire **none** of the original lines, because sequence, places
and staff are fused in the same 16 action lines. Those lines can be deleted only when step 3 lands [V, by reading].

## 3. The two rule changes, both ways

Both versions match REFERENCE on all 9,216 with the changes off, and match EACH OTHER on all 9,216 with the changes
on, in three flag settings [V].

| Change | (i) hard-coded `route()` | (ii) data | Data only? |
|---|---|---|---|
| (b) `brings_ventilator` | 3 lines added | 4 rows added, 0 code | **Yes** |
| (a) clocks keep running; due repeat asks for the table | 18 added, 11 replaced (about 6 are reshaping `return Route(...)` into named parts) | 19 rows added, 7 replaced; generic compiler 9 added, 2 replaced | **No** |

- (a) needs four generic capabilities whichever way it is written: a clock with a trigger at a figure, a guard
  ("skip if the patient already holds a platform place"), withdrawal of a waiting request and a pending timer, and
  a leaving record computed at loading instead of at compile. In my stand-in executor they are about 29 of 75
  lines [V]. In the real `engine.py` their cost is [U]. They are the real work of change (a); the route-side edit is
  small both ways.
- Does (i) make the later extraction harder? Not in kind: the changed hard-coded route and the changed tables give
  identical output, so the extraction target is the same. It adds an `if` block, two actions, a bill and a clock
  tuple to carry across, and the 21 hard-coded lines are written to be thrown away.
- On the stand-in, hand case `02_held` casualty A, held to 7,000: repeat due 1,590; table 1,590 to 1,740; fit again
  1,980; loaded 7,060; ventilator reserved during the repeat operation; nothing held at the end. With the node's
  ventilator aboard it is back at 630 instead of 450 [V, stand-in]. These match the red team's arithmetic and Codex's 7,060; they are not the owner's expected rows.

## 4. The checker

`check.py` (43 lines) reads the raw rows and the record. It never calls the compiler and never replays edits
forward. Three laws:

- **L1** every holding opened is closed by the end.
- **L2** at each recorded step, each pool's holding equals the LAST row, walking backwards through the record, that
  names that pool.
- **L3** no step raises a holding by more than its bill; only a granted request opens one.

The outside anchor is the 13 hand rows of `01_110.toml` casualty A, compared with intervals rebuilt from the record:
13 of 13 [V, stand-in]. Shared with the compiler: the rows and the small expression reader.

Ten injected faults [V]:

| Fault | Table-derived laws | Hand anchor |
|---|---|---|
| Engine: a pool never freed | caught | caught |
| Engine: blocked recorded as working | caught | **missed** |
| Engine: timers one minute late | **missed** | caught |
| Engine: compiler drops an edit | caught | caught |
| Engine: compiler adds a staff unit | caught | caught |
| Table: exit forgets to free the nurse | caught (L1) | caught |
| Table: package bill omits the vehicle | caught (L3) | **missed** |
| Table: bay "reserved" at admission | **missed** | caught |
| Table: fit timer reads the wrong figure | **missed** | caught |
| Table: handover keeps the packaging nurse figure | **missed** | **missed** |

Caught: engine or compiler faults in holdings, and tables that contradict themselves. Not caught: a table that is
consistent and wrong, and anything about time. Only hand cases catch those; the fault that passed both concerns a
non-ventilated patient, for whom no hand rows exist (B and C are empty in `01_110.toml` [V]).

## 5. The concurrent path

**Recommended order: extraction steps 1 to 5 on `flow.py` first, each gated on the pinned REFERENCE digest, with
`laws.py` left untouched; then (b) as four rows; then (a) as rows plus its engine capabilities.**

Evidence:

1. All five steps were identical on 9,216 cases, for 30 new code lines in total [V].
2. Leaving `laws.py` hand-written through the extraction keeps today's independent check on the data-driven
   route at no cost; the 6,144 reconciled cases should carry over [P; the real suite is U].
3. After extraction (b) is four rows and no code, against three lines of new hard-coded route [V].
4. (a) costs about the same either way, so doing it hard-coded saves nothing and adds 21 lines to discard [V].
5. A second department placed in series ahead of surgery (a resuscitation bay and its doctor, blocked until the
   table is granted) was **five data lines and no code**, with compiler, executor and checker file hashes unchanged
   and the laws clean on 188 runs [V, stand-in]. It becomes data-only once step 4 has landed.

"Two rule changes now, extract later" is nearly the same cost, but it adds hard-coded route now, which is the
opposite of concurrent. Reversing the order is cheap, so reverse it.

Limits. One state supported in TWO place kinds, which is the real test, needs the level lookup keyed by place as
well; here that would be new quantity names per place, data only but clumsy [P]. A patient type that skips a
department needs branching, which I did not build [U]. Several patients contending is [U].

## 6. Size

| | Today | Measured here |
|---|---|---|
| `route()` body | 43 lines (of `flow.py`'s 85) | 36 generic + 58 data; with both changes 43 + 74 |
| Hard-coded with both changes | | 53 lines |
| Route-restating check | `laws.py` 112 | 43 generic, plus hand cases as data |

Estimate for `flow.py` + `laws.py` (197 lines): **about 100 to 150 lines of code plus about 75 rows of data** [P].
The upper end allows for whatever else `laws.py` checks. It is below the engine seat's 290 because nothing here
builds stays or succession; it is the same route, moved.

## Findings

- **FAULT 1 (existing route).** When packing points are below cover points, the packaging bill carries a NEGATIVE
  doctor amount (1,152 of 9,216 cases), and under `packaging_margin` admission takes a doctor it never asked for.
  Law L3 found this unprompted (17 of 62 sampled runs) [V]. Exact text for the plan loader: "Refused: doctor points
  for packaging (x) are below doctor points for cover (y)."
- **FAULT 2 (existing route).** A ventilated patient with no critical care figure leaves classed "stretcher"
  (1,536 cases); remaining critical care goes negative when settling time exceeds it (1,536 cases) [V].
- **GAP 3 (change (a), both ways).** If the repeat falls due before the table reset ends, the old `table_ready`
  timer frees the table mid-operation: working from 160, freed at 180, surgery to 310 [V, stand-in]. No law catches
  it, because the row itself says so. The repeat request must also withdraw `table_ready`.
- **GAP 4.** Hand rows exist for one ventilated casualty only. One of ten injected faults passed both checks for
  that reason.
- **REFINEMENT 5.** Gates a machine can run on every change, all demonstrated in `run.py`:
  (1) flags off, output digest equals `8300e9d9016b0057`;
  (2) the name grep of the generic files is empty;
  (3) the second-department fixture runs with engine file hashes unchanged and laws clean;
  (4) hand rows 13 of 13;
  (5) every listed injected fault is caught by a law or a hand row (today 9 of 10).

**MIND-CHANGER:** if the real engine's record depends on something `route()` does not show (for example the
alphabetical event order making step names load-bearing, or `laws.py` importing from `flow.py`), then "identical
route output" does not guarantee "identical record", and the first step must be pinning the record of the 6,144
cases, not the route output. Separately, if the owner's `02_held` rows need a stay that changes place, the row-level
tables here are not enough and the engine seat's stay model is needed sooner.

**VERDICT: ON TRACK - modularity can be built concurrently, and was: five identical extraction steps, after which
one rule change is four rows and the other costs no more as data than as code; the sequencing agreed this morning
should be reversed.**
