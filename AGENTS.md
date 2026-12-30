# AGENTS.md — HAELU-lite

What is in force, and nothing else. Every ruling in the words it was first given in, those no longer in force among
them, is in `reference/docs/AGENTS-as-of-2026-12-27.md`. Where this file could be read two ways, those words decide.

## What this repository is

HAELU-lite plays one planner-designed treatment facility against a stream of casualties and shows how each resource
spent its time: working, blocked, reserved, in turnaround or free. It is the first node of FAER-HAELU, built alone.
Flow and capacity only. It never chooses the facility and never says what happens to a patient.

## The one rule

**One seat builds one turn at a time. Everything else is silent.**
`scripts/evaluate.py` BOUNDS what may be claimed as built. It never generates tasks. Do not add coordinators,
readouts, trackers, plans or evidence folders. `turns.toml` is the plan; the evaluator is the review.
Only what is written here or in `turns.toml` is work. The papers and reviews in `design/`, the debt in `SCALING.md` and
the findings in `learn/digest.md` are not, until a turn names them; the reviews still bound what may be claimed. Nor are
the turns that were parked or replaced: T06, T07, T12 to T16, N06 and N07, in `reference/docs/turns-parked.toml`.

## Who owns what

| Thing | Owner | The loop may |
|---|---|---|
| `turns.toml` (the plan) | the owner | read |
| `cases/` (hand cases: the specification) | the owner | read |
| `kit.toml` | the owner | read |
| `scripts/` (evaluator, ledger) | the owner | run |
| `.claude/` | the owner | read |
| this file | the owner | read; its report names a bracket here that the turn makes untrue |
| `engine/`, `data/` | the builder, in an engine turn | edit |
| `planner/` | the builder, in an app turn | edit |
| `ledger.jsonl`, `learn/digest.md` | the loop | append |

A hand case is a small facility, a few casualties with every draw fixed, and the rows the owner expects, written
BEFORE any code. A turn whose cases have no expected rows is not ready, and the loop stops and says so.

The kit (`scripts/`, `tests/`, `.claude/`) was cut back on 28 December 2026. It is not grown but on the owner's word.

## The build loop

```
next.py ──> turn ──> builder ──> evaluate.py ──> skeptic ──> builder ──> evaluate.py ──> skeptic ──> ledger ──> commit
                        ^            | FAIL       REVISE: one    once                  findings that remain
                        └────────────┘            revision round                       go in the digest and commit
                  one more builder attempt; still failing is BLOCKED
```

`/build-next` runs it once; `/build-next N` runs N turns. Two BLOCKED in a row write `learn/HALT`, which only a
person at a terminal clears. A turn that moved pins on purpose is BLOCKED until the owner has read what moved and pinned
again; it does not count, and no other turn is started before it.

## What a turn is

One mechanism, or one thing moved from code into data. Two rules:

- `identical`: behaviour must not change. Every pinned case still matches its pin.
- `cases`: the named hand cases pass.

Input files do not change: every case file that runs before a turn runs unchanged after it, unless the turn's own entry
names those that do not (NR5).

## Hard constraints

- HC-1 The engine names nothing a planner names: no pool, place, patient type, intervention or stage. Those live in data.
- HC-2 Data is inert TOML or JSON. No code in data; no `eval` or `exec` in the engine.
- HC-3 A bill names a role. The facility file says which pool gives that role.
- HC-4 Every figure a planner sees is computed from the written record of the run, never from inside the engine.
- HC-5 A step happens whole or not at all. The same input gives the same record.
- HC-6 No clinical outcome claim, no time standard, no survival figure. A need may rise only from a draw made at the
  door, never because of waiting, staffing or an intervention given or withheld.
- HC-7 The engine never chooses or improves the facility design.
- HC-8 Staff are assumed present unless the facility file gives real numbers. No rule lets a staff shortage block a
  patient; that problem is unsolved and is in no turn.
- HC-9 The checker imports nothing from the scheduler.
- HC-10 Engine under 1,300 lines of Python. No function over 40 lines. No new dependency.
- HC-11 British English. Patients and casualties, not users.
- HC-12 Most needed first, everywhere (owner's ruling, 22 December 2026). Every queue is ordered by clinical priority,
  then by time of asking. The model never rations care: no expectant category, no care withdrawn, no patient moved out
  of a place to make room for another, and no patient placed where their need cannot be met. When a facility is
  overwhelmed the model shows blocking and waiting, and says capacity is exceeded; it does not model what would then be
  done. Placement order for any need: the right place; a better place standing in; stay where they are (blocked);
  or, where the facility has no such capability, package and send on.

The owner is not raising the ceiling of HC-10 (R7). HC-1 and that ceiling are the engine's and do not cover `planner/`
(R27). Under HC-8 staff are measured (R18). HC-1 is not yet met in full: `SCALING.md`, section 6.

## Two words that must not be mixed

- **Priority** (T1, T2, T3) says who goes first when two casualties want the same thing. It says nothing about which
  kind of bed a casualty needs.
- **Level of care** says which kind of place a casualty needs after surgery: critical care, enhanced care, or ward
  care. A T2 may need surgery and enhanced care; a T1 may need only the ward. Screens, cases and messages name the
  level of care when they mean the place, and the priority only when they mean the order.

## Rulings

By subject. An id is never changed and never used again. The brackets say what built a ruling and which hand cases hold
it, or that it is not built; what would hold the rest is in `SCALING.md`, section 6. A reason is given where the owner
gave one. Where a paper in `design/` and a ruling differ, the ruling stands.

### Who is treated next

- **R10.** Surgery does not start until a bay is reserved. The "TO CONFIRM" on `surgery_reserves_itu_bay` in the cases is
  confirmed. [T00; case 01]
- **R38.** A ward bed is reserved before surgery starts, as a bay is (R10): surgery does not start until the place the
  casualty goes to afterwards is reserved, whichever place that is. The reservation stands (R16). [W1; cases 12 and 13
  show the bed reserved; in no case does surgery wait for one]
- **R16.** A reservation stands against a higher-priority arrival. [T10; case 07 shows it, but would pass without it]
- **R22.** No hold-back. When a resource comes free, the highest-priority casualty waiting on a request that can now be
  met in full is treated. Priority orders each queue (HC-12); it does not hold resources idle for a request that cannot
  yet be met. The bay reservation stands (R10, R16). Reason: held-back resources idle the facility for nobody's benefit
  and the rule does not scale to a larger laydown. [R22; case 08]
- **R44.** Ties. Of two casualties of the same priority who ask for the same thing in the same minute, the one who
  arrived at the facility first is served first; if they arrived in the same minute, the one written first in the list.
  [Q1]
- **R24.** A planner may keep bays for the highest priority. A critical care module may carry a count of bays kept for
  priority T1; a bay is given to any other priority only while more than that count stay free. The planner sets the
  count; the default is nought, which changes nothing. The engine never looks at who is waiting to decide this, so it
  is not the hold-back R22 withdrew. A T2 or T3 who needs a bay takes one of the bays not kept. [Not built: an engine
  change, in its own turn with its own hand case]

### The ward

- **R25.** Step down, never step up. Where a facility has a ward, a casualty needing ward care never takes a critical
  care bay because the ward is full. A ward carries beds and surge places, both set by the planner; the engine sees one
  pool and the page marks time above the bed count as surge. With ward and surge both full, a casualty fit to step down
  stays in the bay, which shows as blocked. Where a facility has no ward (the 1/1/0), the bay holds every level of care
  as it does today. [W1, A13; case 12 holds the blocked bay and case 13 the surge place; in no case does a casualty
  needing ward care meet a full ward]
- **R37.** Both groups use a ward. A casualty needing only ward care goes straight to the ward after surgery. A casualty
  needing critical care goes to the bay and steps down to the ward before leaving the facility. [W1; cases 12, 13]
- **R39.** A critical-care casualty is fit to step down after a set time in the bay, which the planner writes for the
  facility, as "fit to move" is written. A casualty fit to step down with no ward bed or surge place free stays in the
  bay, which is recorded as blocked (R25). [W1; case 12 holds the blocked bay; no case tells the set time from
  `fit_to_move_min`]
- **R40.** A ventilated casualty never steps down to the ward: it stays in the bay until it leaves, as today (R14: not
  extubated here). Only a critical-care casualty who is not ventilated steps down. [W1; held by no case]
- **R41.** A casualty needing only ward care is fit to move `fit_to_move_min` after it is admitted to the ward. A casualty
  who stepped down is fit to move `fit_to_move_min` after stepping down. [W1; cases 12, 13, which cannot tell it from
  the step-down time]
- The ward's pool is named `ward`, its rows are written "ward bed", and its route is `data/routes/ward.toml`. The owner
  signed cases 12 and 13 in principle on 26 December; their arithmetic is in `design/drafts/ward_arithmetic.py`, which
  uses none of the engine.

### The care clock and leaving

- **R13.** Care received keeps counting while a patient is fit to move and cannot leave, in a place that gives it. [Not
  built: parked with T07 and case 02]
- **R19.** Care received counts from admission until the patient leaves the facility, including packaging and handover.
  This changes every leaving record, so it is built as its own turn that moves pins; not now. [Not built: parked, no
  date]
- **R20.** Care received keeps counting while the patient is back in theatre for a return operation. [Not built: parked,
  no date]
- **R14.** A patient due for evacuation is not extubated here. [T00; cases 01, 06, 08, 11]
- **R15.** A platform says what it brings. What the node lends beyond that leaves with the patient and returns with the
  platform. [Not built: parked with T06 and case 02]

### Staff

- **R18.** Standard run: staff are measured, never limiting. Nurse and doctor points are recorded as drawn and no request
  waits for them. Where the draw exceeds what the facility has, the shortfall is printed by resource. Bays, tables,
  ventilators and vehicles still limit. [E1; case 11]
- **R31.** On every page "staff" means the pools that are measured: nurses and doctors. The surgical team is a thing that
  limits, like a table: it is listed and drawn with places and things, a casualty can be short of it, and no sentence
  about staff covers it. [A11]
- **R33.** For planning, staff present are taken as available at 100% for the whole run. No fatigue, rest or decline is
  modelled, in the engine or outside it. An endurance reading laid over the staff load (full effort for 24 hours, then a
  decline) was considered on 25 December and is parked with no date; it would be a wrapper outside the engine.
- **R9**, what is left of it. `s0_110_two_bays` has two nurses by the owner's decision. Staff that block is not started.

### What the record and the pages say

- **R8.** How a wait caused by the bay prints: as the engine records it. The casualty queues for the request, the table
  prints as free, and the page names the bay as the cause. No "blocked table" is invented. [T00; case 05]
- **R23.** "Free but wanted" is shown. A unit that is free while a waiting casualty has asked for it, and lacks something
  else, is marked so on the page and counted in the account as part of Free, so the states still sum. It is derived
  from the record outside the engine; the engine records as R8 says. It is how a blocked chain is seen when R8 and R10
  leave the table recorded as free. [A1]
- **R43.** No verdict on capacity is given from one run. R26 is withdrawn: played on 200 lists drawn from one
  specification it gave opposite verdicts for the same laydown in 26% to 49% of pairs, and it marked about a quarter of
  runs well short of saturation (`design/reviews/2026-12-29/data_science.md`). A run's status line says how it ended
  (complete, locked, cut short) and no more. Every page that shows one run says beside the status that it is one list.
  [B1]
- **R45.** Many lists, shown as a range. A laydown is played against many casualty lists drawn from one specification
  at each of several rates, and every laydown compared is played against the same lists. For each rate the page gives
  the median and the 5th to 95th percentile of each figure, and for two laydowns the share of lists on which each had
  the lower figure. It gives no single capacity number, no rate a laydown "copes with", and no ranking; the planner
  reads the range. Lists of fewer than ten casualties are counted and shown, not hidden. [B1]
- **R28.** What a chain shows belongs to the casualty it is drawn for: the units "free and unusable" in a chain are those
  that casualty asked for. A figure for every waiting casualty together is a different figure and is labelled as one.
  [A6]
- **R29.** A run that locks or is cut short is compared only up to its own last minute. Compare never reads one design's
  resources past the end of that design's run, and never calls a cut-short run "ended". [A5]
- **R30.** In a run that locks, a casualty still waiting may be recorded as holding what its step would have given back.
  The reader accepts it. This is part of what R21 gave up. [L1]

### Names, data, cases and routes

- **R1**, the part in force. A pool, place, type, intervention or stage name in engine code stops the turn. So does a new
  field in a facility file, a hand case or a data table that neither a ruling nor the turn's own entry asks for. No name
  is signed in advance any longer: the builder lists each new one in its report, for the owner to sign, and the turn's
  commit message carries the list.
- **R3.** `ventilated` in `data/pools.toml` is a patient state, not a table field. It stands for now and is NOT signed. It
  is recorded as debt, to be replaced when patient state is built by a general lookup of what a patient in a given state
  needs. Until then no further patient-state, patient-type or intervention name may be added as a field of any data
  table.
- Field names the owner has accepted: `pool`, `name`, `module`, `field`, `counts`, `least`, `scale` and `drawn` (R3);
  `limits`, and in the report `measured`, `present`, `peak_drawn` and `shortfall` (25 December); `when` on a timer and
  `plus` on a pool (R42). The others that turns T01 to T05, N01 to N05, E2 and E3 brought wait for the owner's signature.
- **NR2.** A word that a turn lists as gone is removed when the engine no longer knows it. Renaming it, abbreviating it,
  or assembling it from pieces is not removing it, and fails the skeptic's DODGE check.
- **R11.** A case carries its own facility.
- **R36.** A facility may carry its own route. The standard route stays in `data/route.toml`; a facility that names none
  is played by it. A route is the planner's by way of the app's composer, never written by hand in the app. The plan
  carries the route it is played by as `plan.route`. [E3, A13; cases 12, 13]
- A facility that holds a kind of place its route takes nobody to is refused, and the kind is named: a silent wrong
  answer is worse than a refusal (the owner, 27 December 2026). [W2; held by the self-checks]

### Review and checks

- **R4.** A mutation that no existing case or data file can tell apart IS an untested rule. It is the owner's to close,
  with a case or a data variant. The reviewer reports it as a U-line beginning "For the owner:" and saying which two
  things would have to differ. It is never an F-line and never causes a revision round.
- **R5.** No code is added under `engine/` to answer a reviewer finding about what the cases fail to test. Checks on the
  engine live under `scripts/` and are run by the evaluator. The engine plays a case and writes its record. A scratch
  copy of the repository never includes .venv, .git or another scratch folder. A turn removes the scratch copies it
  made before it is recorded as BUILT.
- **R6.** A turn whose rule is `identical` may not end with more engine code lines than it began with, unless its report
  names the general capability the extra lines buy and the count. The reviewer checks this (SIZE).
- **R21.** The checking laws hold general rules only: nothing held twice, every hold released, queue order kept, timers
  honoured. The route is held by the pins and the hand cases. [L1: the reader, `engine/readback.py`, holds them]
- **NR4**, in general terms. The reader is the check on the scheduler, so a turn edits `engine/readback.py` only where a
  ruling or the turn's own entry lets it, or where the reader could not read a record without the edit, and the turn's
  report says so. A diff that touches it otherwise fails TAMPER.
- **R35.** A run reports what blocks and what it built. "For the owner" carries only: a decision without which the next
  turn cannot start; a ruling the build could not follow; a fault that loses work or shows a wrong figure. Stale prose,
  small faults and untested rules go in `learn/digest.md` in one line each and are not listed in the report. The builder
  fixes prose its own turn makes untrue, in the same commit, and keeps no lists of line numbers.

## The planner app

- The app lives in `planner/`, with its tests in `planner/tests/` and its needs in `planner/requirements.txt`. An app
  turn writes only there. It does not edit `engine/`, `data/`, `cases/`, `scripts/`, `tests/`, `turns.toml` or
  `kit.toml`.
- The app calls the engine in-process and adds nothing to it. If a slice cannot be built without an engine change,
  the builder stops and says which, as a line beginning "For the owner:".
- No module in `planner/` is named `ledger` or `journal` (both names exist under `scripts/`).
- Logic is importable and tested without Streamlit; pages are tested with `streamlit.testing.v1.AppTest`. One test
  holds the account's identity on every pinned case in `cases/`: for each resource the states, less what was short of
  staff, sum to what the facility has times the run length. The account is written as a sweep over time.
- The app never chooses, ranks or recommends a facility, states no clinical outcome and no time standard, labels
  every figure as synthetic model output, and says plainly when a run locks or ends with casualties waiting.
- The app never writes into `cases/`. Designs are saved under `designs/` and streams under `streams/`.
- State is shown by fill and pattern together, never by colour alone. Lanes are pools, not individual beds, and the
  page says so. Staff are drawn as load against those present, not as lanes.
- **R34.** The look of the app is fixed in `planner/ui/` (tokens, style, blocks) and `planner/.streamlit/config.toml`:
  IBM Plex Sans and Mono served from the repository, one masthead with the run's status, a headline, facts as numerals,
  ruled tables, no cards, side borders, shadows or corners above two pixels, five sizes of type. A page file uses only
  those blocks and writes no HTML or style of its own. A later app turn is held to this.
- **R27.** (Provisional.) The line ceiling (HC-10) and the naming rule (HC-1) are the engine's and do not cover
  `planner/`. The app's own limits are in this section; in addition no function there is over 40 lines.
- **R32.** The app is accepted at its size after A10 (2,711 working lines). No feature is cut to reach a number.

## Layout

```
turns.toml               the plan: the turns, in order
kit.toml                 engine command, name map, line ceiling
cases/                   hand cases (owner-written), regression inputs, and the pins of both
data/                    what the engine reads: kinds of place, pools, routes, defaults
engine/                  the engine
planner/                 the planner app and its tests
designs/ streams/        laydowns and lists of casualties the app opens and saves
scripts/evaluate.py      the fixed evaluator: E1 to E9
scripts/selfcheck.py     the self-checks on the engine, one case at a time; the evaluator runs them as E8
scripts/refusals.toml    what the self-checks require the engine to refuse
scripts/journal.py       record -> rows; plan -> rows; compare
scripts/next.py          the next turn, and whether it is ready
scripts/ledger.py        one line each time a turn is run; HALT
tests/                   the tests of the scripts
design/                  the design papers, the reviews and the drafts of hand cases
reference/               throwaway benches, concept documents, what was parked or superseded. Never imported.
README.md BUILD.md SCALING.md   what this is; how a turn is built; the order of work, what may be claimed, the debt
```

## Conventions

- Commit per turn. Message: `turn(T03): built — evaluator clean, skeptic PASS`.
- Report plainly: the evaluator's output verbatim, then what changed in plain words.

## Ids no longer in force

R1 and R2 are the two rulings given for turns T01 to T05, and NR1 to NR5 the five given for N01 to N07, which had no ids.

| Id | What it said | Why it is spent |
|---|---|---|
| R1 (the rest), NR3 | Field names that T01 to T05 and N01 to N07 needed counted as signed in advance | The turns are built, replaced or dropped. The signature for good is open: `SCALING.md`, section 6 |
| R2 | `engine/laws.py` and `engine/readback.py` are not edited in T01 to T05 | It ended with T05 |
| NR1 | N01 to N07 need no hand case; the pins and line E7 hold them | N01 to N05 are built, N06 was replaced by E2, N07 dropped by R21 |
| R9 (the rest) | Staff rise with the bays; the one-nurse runs `l1` to `l4` are meant to lock | Staff no longer limit (R18), and they drain |
| R12 | H01 to H04 close the debt on HC-10, each with at most 15 lines more | They are built; no function is over 40 lines |
| R17 | A lower priority may not take what a waiting higher priority has also asked for | Withdrawn by R22 on the day it was built |
| R42 | W1 may add two general capabilities to the engine | It is built, and both names are accepted |
| R26 | "Capacity exceeded" judged from two counts of the queue in one run | Withdrawn by R43 on 30 December: the verdict changed with the draw |
