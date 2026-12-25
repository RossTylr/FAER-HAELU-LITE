# HAELU-lite engine: independent code review

Reviewed 24 December 2026 against the snapshot at `/home/claude/rev/snap` (engine 1,234 code lines by
`scripts/gates.py`'s count, confirmed). Scope: `engine/*.py`, `data/*.toml`, `cases/*.toml` as inputs. Everything
marked **VERIFIED** was run in `/home/claude/rev/w_engine`; everything marked **INFERRED** was read, not run. Line
numbers are those of the snapshot.

## Verdict

The scheduler is correct on everything I could throw at it. Hand arithmetic for `01_110` and `s0_110_two_bays`
agrees with the engine to the minute and to the resource-minute; 300 random facilities and casualty lists, a
1,000-casualty run, cut-and-resume at every seventh minute, and a set of constructed cases for R8, R10, R16 and R22
produced no overdraw, no unreleased holding, no non-determinism and no reader total that failed to equal capacity
times run length. No hold-back code or data from the withdrawn R17 remains. I found no Critical defect and no defect
reachable from today's data tables that gives a planner a wrong figure. What I did find is of three kinds: latent
defects in the route interpreter that the next turns will walk into (a holding cannot be lowered to nought through a
draw; a pool can be given back at one step only; the leaving record is worked out at the door and cannot express
R19); HC-1 is not met in `contract.py` and `laws.py`, which between them name most of what a planner names; and the
refusals are written for the builder, not the planner, with staff ratios such as one nurse to eight patients
refused outright. Of 30 mutants 17 were killed, and every mutant of the scheduler proper died; the 13 survivors are in the tie rule
under the standard queue, in resume, in the reader's own sums, in refusal boundaries and in guards nothing reaches. About 210 code lines can come out
without losing behaviour a planner sees.

## Findings

| ID | Severity | Where | What | Evidence | Status | Suggested fix (line delta) |
|---|---|---|---|---|---|---|
| F1 | Medium | `flow.py:308` | A holding written by a draw that comes to nought is left out, so a step cannot lower a holding to nothing. The casualty keeps what it held until a step frees the pool by name. | Route variant V1: a non-ventilated critical casualty given a doctor for packing only. `package` takes doctor 30; `handover` (written `["doctor", "working", "cover"]`, cover = 0) writes only the nurse; the doctor stays at 30 until `exit`. Unreachable with today's three levels (every pool drawn for packing is also drawn for cover). | VERIFIED (`adv8.py` V1) | Let the bank treat nought units as "give back if held, otherwise nothing", and drop the static `taken` test in `route()`. About 0 net (+3 bank and reader, −3 flow). Do it before R18, where it would overstate staff drawn. |
| F2 | Medium | `flow.py:305-308`, `allocation.py:24-34` | A pool can be given back at one step only. A second `["pool", "free", 0]` on a later step stops the run with "Unowned release or invalid holding A vent". | Route variant V3 (ventilator freed at `handover` and again at `exit`). The architect's ward route depends on this rule being remembered by whoever writes routes. | VERIFIED (`adv8.py` V3) | Same change as F1 closes it. 0 net. |
| F3 | Medium | `flow.py:303`, `359-372`; `laws.py:93-106` | The leaving record ("still owed") is computed once, at the door, from door figures and `settle`. It does not depend on the run. R13, R19 and R20 make care received depend on the run (admission to leaving, including time held), which a table read before the run cannot say. | `01_110`: A is in the bay 150 to 450 (300 minutes) and leaves with critical 5,520 = 5,760 − 240. The figure is the same whatever the wait for a vehicle (case `late_fleet`: fit at 300, leaves at 630, still owed unchanged). | VERIFIED as behaviour; the conflict with R19 is INFERRED | When R19 is built, derive it in the reader from the record's own minutes and delete `Leave`, `read_leave`, `leaving`, `owing` and `Action.leaving`. About −30 net. Add nothing to `owing` meanwhile. |
| F4 | High (rulings) | `contract.py:76-104`, `202-212`, `242-268`; `laws.py` whole | HC-1 is not met. `contract.py` names in code: `surgery`, `vent`, `critical`, `ward`, `repeat`, `pack`, `handover`, `table_reset`, `bay_reset`, `nursing`, `medical`, `T1`/`T2`/`T3`, `arrives_resuscitated`, `surgery_min`, `ventilated_after_surgery`, `return_to_theatre_due_min`, `fit_to_move_min`, `surgery_reserves_itu_bay`, `ward_nurse_points`, `nonvent_packaging_points`, and `care["critical"]` at `:257`. `laws.py` names every pool, every step and `@fleet`. `engine.py`, `flow.py`, `allocation.py`, `readback.py`, `__main__.py` and `case.py` are clean apart from the classes of time and `"priority_age"` / `"age"`. | grep over string literals: 73 lines in `contract.py`, 42 in `laws.py`, 0 pool or step names elsewhere. | VERIFIED | `laws.py` goes with R21. `contract.py` needs the casualty-field table and figures-by-name (the architect's T-d and T-f). No extra lines. |
| F5 | Medium | `contract.py:192`, `:196` | Staff ratios that do not divide 60 are refused. One nurse to 7, 8, 9, 11 or 16 patients cannot be written. The message ("Non-integral points for nurse_not_ventilated") does not tell a planner what to change. | `adv9.py`: 3, 5, 12 accepted; 7, 8, 9, 11, 16 refused. | VERIFIED | When staff become measured (R18) the divisibility rule has no purpose. Until then, a larger `scale` in `data/pools.toml` is not a data-only fix because policy points are written "of 60". Removing the rule: −2. |
| F6 | Medium | `engine.py:92-93`, `readback.py:137`, `engine.py:33` | Only the head of each line is tested for a grant, which is sound today because everyone in a line asks for the same bill. R24 (bays kept for T1) makes what can be granted depend on the asker's priority. Under `queue = "age"` ranks are all nought (`engine.py:33`), so a T2 at the head who may not take a kept bay would hide a T1 behind it, and the kept bay would stand idle with a T1 waiting. | Read from the code; R24 is not built. | INFERRED | Decide before R24 whether `age` survives (the debt list already questions it). If it goes, the head-only test stays sound and R24 costs about +12 (the same test in `dispatch`, `Bank.reasons`, `feasible` and `held_up`). |
| F7 | Low | `engine.py:69`; `readback.py:146`, `:279`; `__main__.py:47`; `contract.py:70-72` | A line's key is built as `request/pool=n,pool=n` and split back on `/`. `label()` allows `/`, `,` and `=` in step, request and pool names. | Route variant V4: a request named `ad/mit` plays; the key is `ad/mit/nurse=30` and the reader's split gives `ad`. The architect's T-b would go further and parse the whole bill back out of this string. | VERIFIED (`adv8.py` V4) | Refuse the three separators in `label()` (+1), or keep the bill as a field of the event rather than parse a display string. |
| F8 | Low | `case.py:17`, `:40-48` | `play()` runs the engine to minute 10^9, then again to the last event, then the reader replays it: three passes. A casualty arriving after 10^9, or a timer crossing it, is silently cut: the record is saved with status `pending` and no refusal. | `adv3.py`: arrival at 2×10^9 gives `until 510 pending`; arrival at 10^9 − 100 gives a record that stops after `table_ready`; surgery of 10^12 minutes gives `until 0 pending`. | VERIFIED | Let `run()` take no cutoff and end at its last event. −2, one pass fewer, and no horizon. |
| F9 | Low | `__main__.py:97` | `python3 -m engine run cases/01_110.toml` refuses every case file in the repository: "world: missing [], unsupported ['expected']". The main command needs a plan with no `expected` block and with every assumption filled in; only `engine.case` can play a case. Two entry points, one of which cannot read the project's own inputs. | Run as written. With a hand-made plan file `run`, `resume`, `restore` and `open` all work, and resume gives the byte-identical record. | VERIFIED | See S3: fold to one runner. |
| F10 | Low | `allocation.py:36`; `flow.py:210-244` | A timed step that takes more than is free stops the whole run with "Over-allocation vehicle": no casualty, no step, no minute. `read_route` does not refuse a route in which a step reached by a timer takes or raises a holding. | Route variant V2 (`fit` takes the vehicle). Not reachable from today's route. | VERIFIED (`adv8.py` V2) | In `read_route`, refuse a step that is not a request's step and takes units of a pool the step before did not hold; or name who, what and when in the message (+1). |
| F11 | Low | `contract.py:204-206` | Three policy settings have one legal value each (`send_on_when_fit = true`, `surgery_reserves_itu_bay = true`, `transfer = "single"`). A planner who sets `surgery_reserves_itu_bay = false` is told "Unsupported policy surgery_reserves_itu_bay". They are names in engine code for choices that do not exist. | Read; refusal wording in the code. | INFERRED | Check policy by a `[policy]` form in `data/facility.toml` using the existing `written()` (`among`). −6, and eight planner names leave the code. |
| F12 | Low | `contract.py:255-263` and others | Refusals a planner cannot act on. See the list under "Messages". | `adv3.py` output. | VERIFIED | Wording only; 0 lines. |
| F13 | Low | `readback.py:262`, `:279` | `people[pid]["times"][step]` and `people[pid]["wait"][request]` are keyed by name, so a second pass through a step or request (return to theatre, R20) overwrites the first. `wait_total` would still be right; the per-casualty figure would not. | Read. No route loops today. | INFERRED | Lists instead of single values when R20 is built. 0 now. |
| F14 | Low | `engine.py:26-27` | The check that a late pool's holder has no casualty's id cannot fire from a case: ids are held to `[A-Za-z0-9_.-]` (`contract.py:247`) and the only holder is `@fleet`. It guards the data table only. | Mutant m25 (see below). | VERIFIED (m25 survives) | Keep or drop; −2. |
| F15 | Info | `engine/` | 137 of the 1,234 counted lines are docstrings (`flow.py` 57). `gates.code_lines` counts them. | AST count. | VERIFIED | None proposed; it is where 11% of the ceiling is. |

Sound, one line each: the event loop's ordering (all timed events of a minute, then grants, then causes) is right and
deterministic; `Bank.change` validates the whole replacement before changing anything (HC-5); the reader's totals
identity holds at every cutoff tried, including locked runs; every lock found in 300 random runs was a nurse-points
lock on `package`, which is the known staff case R18 removes.

### Messages a planner could not act on (F12)

| Input | Refusal as written | What it means |
|---|---|---|
| `ward_need_min = 240` with `fit_to_move_min = 240` | "A next transition would occur before or at settling" | The care needed must last longer than `fit_to_move_min`. |
| ventilated with `critical_care_need_min = 0`; or no ventilator; or no doctor | "A unsupported ventilation" | Three different causes, one message. |
| no care need at all; or a ward casualty where the bay does not stand in | "A no supported post-op place" | Two causes, one message. |
| `ward_nurse_points = 61`; or doctor ratios the wrong way round | "Unsupported staff ratio" | Does not say which figure. |
| `return_to_theatre_due_min` on a ward casualty, or equal to settling | "A local return unsupported" | |
| `round_trip_min = 0` | "trip needs an integer >= 1" | Names the engine's figure, not the planner's field. Likewise `arrival`, `settle`, `ready`, `repeat`, `packaging`. |
| `priority = "T4"` | "A priority" | |
| a route fault mid-run | "Over-allocation vehicle" | No casualty, step or minute. |
| any case file given to `python3 -m engine run` | "world: missing [], unsupported ['expected']" | |

The engine also stops at the first fault, so a planner with three mistakes makes three round trips.

## Rulings compliance

| Ruling | Result | How checked |
|---|---|---|
| HC-1 | **Not met** in `contract.py` and `laws.py`; met elsewhere (F4). | grep of code and string literals, f-strings included. |
| HC-2 | Met. No `eval`, `exec`, `getattr` or import by name in `engine/`. | grep. |
| HC-5 | Met. Same input twice gives the same bytes, in-process (300 random runs) and across processes (the evaluator's E4). | `adv4.py`. |
| HC-9 | Met. `laws.py` and `readback.py` import only `contract` and each other. | Read. |
| HC-10 | Met: 1,234 lines; longest functions `read_route` 35 and `read_casualties` 34. | `gates.code_lines`, `gates.functions`. |
| R22 (no hold-back) | Met. No hold-back code or field in `engine/`, `data/route.toml` or `data/pools.toml`. A T1 waiting on the ventilator does not stop a T2 taking the table and second bay. | grep; case `r22_vent` (`adv2.py`): C (T2) operates at 90 while B (T1, ventilated) waits to 360. |
| R10 | Met. No `operate` is written without the bay in the same event as reserved. | Cases `r8_bay_cause`, `r16_reservation`; mutant m21 killed. |
| R16 | Met. A T3 holding the only bay as reserved is not disturbed by a T1 arriving ten minutes later; the T1 operates at 360 when the bay is ready. | Case `r16_reservation`. |
| R8 | Met. From 90 to 360 the table is free, B is queued, and each barrier names the bay and its holder with the holder's class (working, then turnaround). | Case `r8_bay_cause`. |
| HC-12 order | Met within a line (priority, then minute of asking, then id) and across lines. Under `age`, minute of asking then id. | `adv9.py`; mutants m01, m02, m16, m27. |

## Independent arithmetic

Derived by hand from `data/route.toml`, `data/pools.toml`, `data/facility.toml` and `data/assumptions.toml` before
the engine's output was read. (Casualty A's draft rows in `01_110.toml` and the first lines of the signed derivation
in `s0_110_two_bays.toml`, to minute 150, were visible in the case files and are not independent.)

Draws: A (ventilated) cover nurse 60, doctor 15, ventilator 1; packing nurse 60, doctor 30. C (critical, not
ventilated) cover nurse 30, packing nurse 60. B (ward) cover nurse 30, packing nurse 60.

### `01_110` (one bay, one nurse)

| Casualty | operate | finished / admit | table ready | fit / package | handover | exit | bay ready | vehicle back |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 0 | 150 | 180 | 390 | 435 | 450 | 480 | 630 |
| C | 480 | 630 | 660 | 870 | 885 | 900 | 930 | 1,080 |
| B | 930 | 990 | 1,020 | 1,230 | 1,245 | 1,260 | 1,290 | 1,440 |

Waits: C 420, B 900, total 1,320. Table: working 360, turnaround 90, free 990. Bay: reserved 360, working 840,
turnaround 90, free 150. Run ends 1,440.

**Engine: agrees on every minute, both waits and all eight totals.** One point of order the tables do not state: at
630 C's `finished` is written before A's `returned` because timed events of one minute are ordered by step name. It
changes no holding.

### `s0_110_two_bays` (two bays, two nurses)

| Casualty | operate | finished / admit | table ready | fit / package | handover | exit | bay ready | vehicle back |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 0 | 150 | 180 | 390 | 435 | 450 | 480 | 630 |
| C | 180 | 330 | 360 | 570 | 585 | 600 | 630 | 780 |
| B | 480 | 540 | 570 | 780 | 795 | 810 | 840 | 990 |

Waits: C 120, B 450, total 570. From 360 to 480 the table is free with B queued for the bay (both bays held by A
and C). Run ends 990.

**Engine: agrees on every minute, both waits, and totals** (table 360 / 90 / 540; bay 360 reserved, 840 working, 90
turnaround, 690 free).

## Mutation

Each mutant is one small edit to a copy of the snapshot. Stage 1 plays every case with the mutant and compares each
pinned case's events and status with the unmutated engine (what E2 holds); a difference is a kill. A mutant that
moves no pin is run through the whole of `python3 scripts/evaluate.py`. Diffs and results are in
`review_cases/mutants/`.

The machine was shared and heavily loaded during the run, and a first pass produced false kills (every failure
"still running after 10 seconds"). For stage 2 the two wall-clock limits in the mutant's own copy of
`scripts/evaluate.py` and `scripts/selfcheck.py` were raised (10 s to 300 s, 5 s to 150 s); nothing else in
`scripts/` was changed. Baseline on the unmutated snapshot: 275 pass, 0 fail, 12 waiting.

**30 mutants: 17 killed, 13 survived.**

| ID | Mutant | File | Result | Killed by / what it shows |
|---|---|---|---|---|
| m01 | Best of the lines' heads becomes worst (`min` to `max`) | `engine.py:96` | Killed | 23 of 41 pins. Hand case `08_priority_across_requests` does not change. |
| m02 | Ties broken by id before minute of asking, both queue settings | `engine.py:71` | Killed | **One** pin only, `r_o01`, and only because the reader refuses the record ("Queue order or grant owner"). `r_o01` uses the `age` queue. |
| m30 | As m02 but only under `priority_age` | `engine.py:71` | **Survived** | Debt T08 U2 is still open: under the standard queue nothing tells minute of asking from id. |
| m03 | Every timer one minute long | `engine.py:81` | Killed | 41 of 41 pins. |
| m04 | Table and bay turnaround figures swapped | `data/facility.toml` | Killed | 28 pins. |
| m05 | Cutoff exclusive (`<=` to `<`) | `engine.py:110` | Killed | 41 pins. |
| m06 | A request needs strictly more than it asks | `engine.py:92` | Killed | 41 pins. |
| m07 | `age` queue ignored | `engine.py:33` | Killed | 10 pins. |
| m08 | Care may equal settling (`>` to `>=`) | `contract.py:256` | **Survived** | Debt H02 U2. |
| m09 | Largest of a list of figures becomes smallest | `flow.py:268` | Killed | 37 pins. |
| m10 | A bill's `less` not taken off | `flow.py:354` | Killed | 41 pins. |
| m11 | Reader does not close holdings open at the cutoff | `readback.py:108` | **Survived** | Debt H04 U3. Totals of a locked run are held by nothing. |
| m12 | Reader does not join back-to-back spans | `readback.py:78` | **Survived** | Debt H04 U2. |
| m13 | Leaving record not checked by the laws | `laws.py:89` | **Survived** | Debt H03 U1. |
| m14 | Resume forgets what was blocked | `engine.py:62` | **Survived** | Debt H01 U1. Behaviour does change: `01_110` cut at 180, 200 or 400 and resumed gains a spurious barrier event (43 events against 42). The self-check's restore at minute 180 does not compare the continuation with the unbroken run. |
| m15 | Grants made after each timed event rather than after all of a minute's | `engine.py:114-115` | Killed | 32 pins. |
| m16 | First feasible line granted, not the best | `engine.py:96` | Killed | 20 pins. |
| m17 | Guard against one pool edited twice in a step removed | `allocation.py:22` | **Survived** | New. "Nothing held twice" in one event is held by nothing; only a route table could trigger it. |
| m18 | "Earlier cutoff" guard on resume removed | `engine.py:150` | **Survived** | Resume, as m14. |
| m19 | Staff scale written back as 60 | `contract.py:193` | **Survived** | Debt N04 U2. |
| m20 | A release gives back one unit too few | `allocation.py:35` | Killed | 28 pins. |
| m21 | Bay reservation dropped from `operate` | `data/route.toml` | Killed | 41 pins (the laws refuse every record). R10 is held. |
| m22 | Return to theatre may fall due at settling (`<` to `<=`) | `contract.py:263` | **Survived** | New. No refusal row at the boundary. |
| m23 | A locked run reported as drained | `engine.py:117` | Killed | 7 pins. |
| m24 | "No suitable transport" not checked | `contract.py:259` | Killed | E8 refusals, all 48 cases. |
| m25 | Late-holder clash check removed | `engine.py:27` | **Survived** | New, and expected (F14): unreachable from a case. |
| m26 | Reader does not check who a grant went to | `readback.py:154` | **Survived** | New. Nothing tests the reader with a record it should refuse on queue order; m02 above was caught by this one line. |
| m27 | Priority inverted within a line | `engine.py:71` | Killed | 23 pins. |
| m28 | Horizon shortened from 10^9 to 10^5 minutes | `case.py:17` | **Survived** | New (F8). No case runs past 69 days, and a cut record is saved as `pending` without complaint. |
| m29 | Assumptions not filled into lists of tables | `case.py:22-24` | Killed | 5 pins. |

What the survivors say, in order of weight:

1. **The tie rule under the standard queue** (m30) rests on nothing, and under `age` on one case and one reader
   line (m02, m26). Retiring `age` and `r_o01`, as the debt list contemplates, would leave "then by time of asking"
   wholly unheld.
2. **Resume** (m14, m18) is unheld and a plausible mistake in it changes the record.
3. **The reader's own sums** (m11, m12) are unheld: the figures a planner reads for a run that ends with holdings
   open are checked only by the identity "states sum to capacity times time", which m11 still satisfies.
4. **Boundaries in refusals** (m08, m22) and the scale (m19) are small and already listed, bar m22.
5. m17, m25 and m28 are guards nothing reaches. m13 goes with `laws.py`.

The scheduler proper (order of events in a minute, grant test, release, timers, bills, cutoff, lock status,
reservation) is fully held: every such mutant died, most on all 41 pins.

## Simplifications

Line savings are code lines as `gates.code_lines` counts them. S1 and S10 are the architect's measured figures,
which I did not rebuild; the rest are my estimates from the code.

| ID | What | Where | Saving |
|---|---|---|---:|
| S1 | Delete `laws.py`; the reader holds the general rules (R21). It restates `data/route.toml` in code, line for line, and is the reason no route variant can be played through `play()`. | `laws.py`, `readback.py` | −90 |
| S2 | Leaving record derived by the reader from the record's minutes, when R19 is built; `Leave`, `read_leave`, `leaving`, `owing`, `Action.leaving` and the `[[leave]]` table go (F3). | `flow.py`, `engine.py:83` | −30 |
| S3 | One runner. `resume` is called by nothing; `run` cannot read a case; `restore` is used only by the owner's self-check. Fold `engine.case` and `engine.__main__` into one command that plays a case and one that opens a record; drop the saved-state branch of `_Clock.__init__`, the checks in `execute` and the restore loop in `Bank.__init__`. The record still carries its state and the reader still compares it. Needs the owner's edit of `scripts/selfcheck.py`'s restore check. | `__main__.py:89-124`, `engine.py:58-64`, `:147-152`, `allocation.py:13-17` | −55 |
| S4 | `play()` in one pass (F8). | `case.py:40-48`, `engine.py:109` | −2 |
| S5 | `readback.pair` is `flow.read_figure`; `readback.figure` is `flow.stated` plus `number`; `readback.ROUTE` is `contract.ROUTE`. Put the one reading of a figure in `contract.py`, which both sides may import. | `readback.py:18`, `:32-35`, `:55-59`; `flow.py:96-99`, `:247-251` | −9 |
| S6 | `open_record` is called by nothing in the repository. | `readback.py:303-304` | −2 |
| S7 | Policy checked by table (F11). | `contract.py:200-212` | −6 |
| S8 | The classes of time are listed three times. One tuple in `contract.py`. | `allocation.py:29`, `__main__.py:21`, `readback.py:109` | −2 |
| S9 | `changes == barriers and (not barriers or encode(changes) == encode(barriers))`: the second test adds only the difference between `1` and `True`. | `readback.py:242` | −1 |
| S10 | Staff figures by name rather than `[whose, which, index]` into tuples; `figure()`'s index branch and `read_units`'s third form go. | `flow.py:146-160`, `:254-260` | −10 |
| S11 | The late-holder clash check (F14). | `engine.py:26-27` | −2 |
| | **Total** | | **about −210** |

Functions doing two jobs: `read_facility` (validates, builds figures, builds capacities and decides ventilation
support, returning a five-part tuple); `read_action` (checks an event's place in time, applies the laws, updates
people, applies changes and joins queues); `dispatch` (grants, then writes causes). None is over the 40-line limit
and I would not split them for its own sake.

Misleading names: `Plan` is the resolved facility and casualties, `Prepared` is called `world` everywhere it is
used, and `world()` in `case.py` returns the raw input; `Bank.reasons` returns what is missing; `settled()` in
`flow.py` tests a setting and has nothing to do with `settle`; `inside` in the report is casualties in the facility.

## Where I disagree with `design/engine-any-laydown.md`

1. **"A pool can be given back at one step only ... not a defect to fix now."** It is a defect, and it has a twin
   the paper does not mention (F1: a draw of nought cannot lower a holding). Both are verified. The paper's own ward
   route leans on both conventions (the ventilator freed at step-down and not at exit; `icu` and `direct` draws of
   nought). Fix it in the bank before a second route is written; it costs nothing.
2. **The route named by the facility (`route = "ward"`).** The paper finds the trap itself: a facility with a ward
   that names no ward route plays with the ward free all run, and the answer offered is an advisory check outside
   the engine. A route the planner must pick to match the modules they wrote is a second statement of the same
   fact. The route should follow from the kinds present, so the mismatch cannot be written. This is a judgement; I
   did not build it.
3. **The ward route reserves the ward before surgery.** `["ward", "reserved", "direct"]` on `operate` extends R10
   from "a bay" to "whatever place the casualty is going to". With the ward full a ward-level casualty does not
   start surgery and the table stands free. That may be what the owner wants, but it is a ruling, not a detail of a
   data table, and R25 does not give it.
4. **T-e2 (a better place standing in, +35 lines).** R25, made after the paper, rules it out: a casualty needing
   ward care never takes a critical care bay because the ward is full. Drop T-e2 and its allowance.
5. **R24 is not in the paper** and is the one planned rule that touches the scheduler's central test (F6). It needs
   the asker's priority where the engine and the reader each test a bill, and it does not sit with the `age` queue.
6. **T-b parses the bill back out of the `join` string.** After that the reader checks the engine against the
   engine's own statement of the bill, read from a display key whose separators may appear in names (F7). The paper
   says the reader "replays the queues independently of the scheduler"; having read both, it is the same algorithm
   written twice (`dispatch` and `feasible`/`grant`; `reasons` and `held_up`; `enqueue` and `join`), reading the
   same route table since N03. Its real value is as a check that runs on every planner's run, for which no pin
   exists. That is worth its lines, but it is not independence, and the paper should not be read as saying so.
7. **Adding a rule to `flow.owing` in T-f** ("nothing still owed may be negative"). `owing` is the code R19
   replaces (F3). Do not invest in it.
8. **Resume and restore as "the cheapest cut if the ceiling comes under pressure".** `resume` is used by nothing
   today and `run` cannot read a case file (F9). I would cut regardless of the ceiling (S3).
9. **T-g keeps the points arithmetic.** With staff measured and never limiting, the rule that a ratio must divide
   60 only refuses facilities (F5). It should go in the same turn.
10. **"The line ceiling is not the constraint."** Agreed on the numbers, with one fact the paper omits: 137 of the
    counted lines are docstrings.

Where I agree, briefly: the shape is right; `laws.py` should go first; R18 should follow it before new pins are
made; figures by name before optional kinds; the self-checks' imports are the real obstacle to those turns.

## Files kept

In `/home/claude/rev/w_engine/review_cases/`:

The adversarial cases are built in Python as the same tables a case's TOML gives (`harness.mk`, `harness.cas`) and
passed to `engine.case.play`, rather than kept as separate `.toml` files; each script prints its inputs' names and
the engine's output. `/home/claude/rev/snap` was not written to.

| File | What it is |
|---|---|
| `harness.py` | Builds a raw world from `01_110`, plays it twice, checks determinism, replays holdings independently of the engine's laws and reader, and checks the reader's totals against capacity times run length. |
| `adv1.py` | Three casualties at one minute with one priority. |
| `adv2.py` | R22 with a scarce ventilator; R16 and R10; R8 causes; vehicle back the minute a bay frees; fleet ready late. |
| `adv3.py` | Forty inputs for refusal or acceptance: duplicate ids, negative, zero, fractional and boolean minutes, zero units, ratios, arrivals past the horizon. |
| `adv4.py` | Cut and resume `01_110` at every seventh minute; 300 random worlds for determinism, conservation, totals and resume. |
| `adv5.py` | What each locked random run is locked on. |
| `adv6.py`, `adv7.py` | 100, 320 and 1,000 casualties; 320 casualties in ten hours on two bays. |
| `adv8.py` | Five route-table variants played by the scheduler alone (V1 to V5). |
| `adv9.py` | Reader totals for the two hand-derived cases; ratios; minute of asking before id; `age` queue; two tables. |
| `quick.py`, `mutants.py` | The mutant runner. |
| `mutants/*.diff`, `mutants/*.result.txt` | Each mutant's diff and what the evaluator said. |
