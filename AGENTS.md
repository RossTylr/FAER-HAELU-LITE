# AGENTS.md — HAELU-lite

## What this repository is

HAELU-lite plays one planner-designed treatment facility against a stream of casualties and shows how each resource
spent its time: working, blocked, reserved, in turnaround or free. It is the first node of FAER-HAELU, built alone.
Flow and capacity only. It never chooses the facility and never says what happens to a patient.

## The one rule

**One seat builds one turn at a time. Everything else is silent.**
`scripts/evaluate.py` BOUNDS what may be claimed as built. It never generates tasks. Do not add coordinators,
readouts, trackers, plans or evidence folders. `turns.toml` is the plan; the evaluator is the review.

## Who owns what

| Thing | Owner | The loop may |
|---|---|---|
| `turns.toml` (the plan) | the owner | read |
| `cases/` (hand cases: the specification) | the owner | read |
| `kit.toml`, `ratchet.json` | the owner | read |
| `scripts/` (evaluator, gates, ledger) | the owner | run |
| the engine directory, `data/` | the builder | edit |
| `ledger.jsonl`, `learn/digest.md` | the loop | append |

A hand case is a small facility, a few casualties with every draw fixed, and the rows the owner expects, written
BEFORE any code. A turn whose cases have no expected rows is not ready, and the loop stops and says so.

## The build loop

```
next.py ──> turn ──> builder ──> evaluate.py ──> skeptic ──> builder ──> evaluate.py ──> skeptic ──> ledger ──> commit
                        ^            | FAIL       REVISE: one    once                  findings that remain
                        └────────────┘            revision round                       go in the digest and commit
                  one more builder attempt; still failing is BLOCKED
```

`/build-next` runs it once; `/build-next N` runs N turns. Two BLOCKED in a row write `learn/HALT`, which only a
person at a terminal clears.

## What a turn is

One mechanism, or one thing moved from code into data. Two rules:

- `identical`: behaviour must not change. Every pinned case still matches its pin.
- `cases`: the named hand cases pass.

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

## The owner's rulings for turns T01 to T05 (22 December 2026)

1. Moving the route into data needs field names the engine reads: the route table's own structure (its steps,
   timers, holdings, draws, bills, leaving record and the like). For T01 to T05 these count as signed in advance.
   The builder may add them, lists every new one in its report, and the turn's commit message carries the list.
   The owner signs them for good when recording the ratchet after T05. A pool, place, type, intervention or stage
   name in engine code, or a new field a planner would write in a facility file or hand case, still stops the turn.
2. `engine/laws.py` and `engine/readback.py` are not edited in T01 to T05. They stay an independent check on the
   route while it moves into data. A diff that touches either fails the skeptic's TAMPER check.

## Turns N01 to N07 (adopted by the owner on applying the unattended pack, 22 December 2026)

1. These turns need no hand case. They are held by the pinned cases, which now pin every event as well as every
   row, and by evaluator line E7, which reads the turn's `files`, `gone` and `gone_strings` from `turns.toml`.
2. A listed word is removed when the engine no longer knows it. Renaming it, abbreviating it, or assembling it from
   pieces is not removing it, and fails the skeptic's DODGE check.
3. Ruling 1 above carries over: the field names of the new data tables count as signed in advance, are listed in
   the builder's report and the commit, and are signed by the owner when recording the ratchet.
4. Ruling 2 above ends with T05. From N01, `engine/readback.py` may be edited only in N03 and N06, and
   `engine/laws.py` only in N06 and N07. A diff that touches either in any other turn fails TAMPER.
5. Input files do not change. Every case file that runs today runs unchanged after each of these turns.

## The owner's rulings of 22 December (R3 to R7) and 23 December (R8 to R12)

R3 (answers N04's U1). `ventilated` in `data/pools.toml` is a patient state, not a table field. It stands for now and
   is NOT signed. It is recorded as debt (below), to be replaced when patient state is built by a general lookup of
   what a patient in a given state needs. Until then no further patient-state, patient-type or intervention name may
   be added as a field of any data table. The other eight names N04 added are signed as table structure: `pool`,
   `name`, `module`, `field`, `counts`, `least`, `scale`, `drawn`.
R4 (answers N04's U2). A mutation that no existing case or data file can tell apart IS an untested rule. It is the
   owner's to close, with a case or a data variant. The reviewer reports it as a U-line beginning "For the owner:"
   and saying which two things would have to differ. It is never an F-line and never causes a revision round.
R5. No code is added under `engine/` to answer a reviewer finding about what the cases fail to test. Checks on the
   engine live under `scripts/` and are run by the evaluator. The engine plays a case and writes its record.
   A scratch copy of the repository never includes .venv, .git or another scratch folder.
   A turn removes the scratch copies it made before it is recorded as BUILT.
R6. A turn whose rule is `identical` may not end with more engine code lines than it began with, unless its report
   names the general capability the extra lines buy and the count. The reviewer checks this (SIZE).
R7. `line_ceiling` stays at 1,300. The owner is not raising it.
R8 (answers case 05's open question). How a wait caused by the bay prints: as the engine records it. The casualty
   queues for the request, the table prints as free, and the page names the bay as the cause. No "blocked table" is
   invented.
R9. Bays and staff: for stage 4, staff rise with the bays. `s0_110_two_bays` has two nurses by the owner's decision.
   The one-nurse version stays as a run that is meant to lock (`l1` to `l4`). Staff that block is not started.
R10. Surgery does not start until a bay is reserved. The "TO CONFIRM" on `surgery_reserves_itu_bay` is confirmed.
R11. A case carries its own facility. Gate M4 accepts a facility written in the case; the gate in `scripts/gates.py`
   is changed for it, not the cases.
R12. Turns H01 to H04 close debt HC-10. Under R6 each may add at most 15 engine code lines, named as "function
   headers and calls from splitting". `engine/laws.py` and `engine/readback.py` may be edited in H03 and H04 only.
   When a function is split, its line leaves `scripts/long_functions.txt` in the same turn's commit; the loop may
   make that one deletion and no other change to that file.

### The owner's rulings of 24 December (R13 to R21)

R13. Care received keeps counting while a patient is fit to move and cannot leave, in a place that gives it.
R14. A patient due for evacuation is not extubated here.
R15. A platform says what it brings. What the node lends beyond that leaves with the patient and returns with the
   platform.
R16. A reservation stands against a higher-priority arrival.
R17. WITHDRAWN by R22 (24 December 2026); kept as a record. A lower priority may not take a resource that a waiting higher priority has also asked for. Resources may stand
   idle as a result, with the cause printed. Built as turn R17 (24 December 2026).
   R17 covers places and things only: tables, teams, bays, vehicles, ventilators. It does not cover nurse or doctor
   points. Until R18 is built, a request short only of staff points holds nobody back; the R18 turn removes that
   exemption. Turn R17 was allowed to edit engine/readback.py, because it changes what a record can contain.
R22. No hold-back (replaces R17). When a resource comes free, the highest-priority casualty waiting on a request that
   can now be met in full is treated. Priority orders each queue (HC-12); it does not hold resources idle for a
   request that cannot yet be met. The bay reservation stands (R10, R16). The staff exemption written for R17 goes
   with it. Reason: held-back resources idle the facility for nobody's benefit and the rule does not scale to a
   larger laydown. Built as turn R22, which returns the engine to what it did before R17.
R18. Standard run: staff are measured, never limiting. Nurse and doctor points are recorded as drawn and no request
   waits for them. Where the draw exceeds what the facility has, the shortfall is printed by resource. Bays, tables,
   ventilators and vehicles still limit. This is an engine change with its own hand case and turn, NOT built under
   instruction 6. The runs meant to lock (l1 to l4, r_l01 to r_l04) are kept as they are until that turn, which will
   change what they show.
R19. Care received counts from admission until the patient leaves the facility, including packaging and handover. This
   changes every leaving record, so it is built as its own turn that moves pins; not now.
R20. Care received keeps counting while the patient is back in theatre for a return operation.
R21. The checking laws will hold general rules only: nothing held twice, every hold released, queue order kept, timers
   honoured. The route is held by the pins and the hand cases. N07 is dropped.

### Debt

Left open, each with what would close it:
- ~~N05 F1: four refusal rules in `engine/contract.py` (`:147`, `:150`, `:179`, `:183`) are held by no line. Needs a way
  for a case to state an expected refusal; the evaluator has none today.~~ Closed (instruction 3, 5.1): four rows in
  `scripts/refusals.toml`, run under E8, hold them (now `:160`, `:163`, `:192`, `:196`).
- N04 U2: a scale written back into code (`staffing()` at `:180` and `:181`, the cap at `:206`) fails nothing while
  both staff scales are 60. Needs a pinned case played under nurse and doctor scales that differ from 60 and each other.
- `ventilated` in `data/pools.toml` (R3): a patient state written as a table field, not signed. Goes when patient state
  is built as a general lookup of what a patient in a given state needs.
- `scripts/selfcheck.py` imports engine internals (the names it imports, and Plan, Person, Route and Action's fields)
  that N06 and N07 would reshape. Needs the owner's edit of it in step with those turns.
- ~~HC-10: four engine functions are over 40 lines (`scripts/long_functions.txt`, held at that length by E9): `observe`
  193, `check_action` 78, `main` 73, `resolve` 68. Each is closed by splitting it to 40 lines or fewer.~~ Closed (H01
  to H04): no function is over 40 lines, and `scripts/long_functions.txt` lists none.
- Care accruing while a patient is held: whether care received keeps counting while a patient is fit to move and cannot
  leave, and what may fall due on it, is fixed by no expected row (`02_held` has none, and marks two of its rules TO
  CONFIRM). Needs the owner's rulings and `02_held`'s rows before T06 and T07.
- Platform settings: the case runner refuses every one (`engine/case.py:58`, "Unsupported platform setting"), and each
  block of `02_held` names one (`on_time`, `on_time_node_ventilator`, `held`). Needs the case runner to play a setting
  the case states, before T06.
- Removing the `age` queue setting and retiring the `r_age` pin is in no turn (taken out of T08 on 23 December). Nine
  pinned cases besides `r_age` use the `age` queue (`r_w03`, `r_w06`, `r_w07`, `r_w08`, `r_w10`, `r_w13`, `r_w16`,
  `r_w19`, `r_w22`), and so does their copy `r_o01`. Needs the owner's ruling on each before `age` is removed: retired
  with `r_age`, or moved to `priority_age` and pinned again.
- Since N03 the reader takes the steps it tells apart (first, last, requests, late openings) from `data/route.toml`
  (`readback.roles`), the table the scheduler plays, so it no longer checks the route independently of that table; R01
  holds only each arrival to the case's own minute. Closed when the reader states what it checks apart from that table.
- T08 U2: no case or pin tells "then by time of asking" from "then by casualty id" (a queue that breaks ties by id
  passes everything). Needs a pinned case where, of two equal priorities waiting for one request, the earlier asker's
  id sorts later: 03_priority with its ids respelt (A→Z, B→Y, C→X, D→W) is one.
- H01 U1: no line runs `python3 -m engine resume`, so a resume that drops the saved record's events fails nothing.
  Needs a check under E8 that saves case 01 partway, resumes it to the end and requires the unbroken run's events.
- H02 U2: the settling refusals (`engine/contract.py:256` and `:263`) hold nothing if settle reaches them as 0. Needs a
  row in `scripts/refusals.toml` whose care at its placed level lasts no longer than `fit_to_move_min`.
- H02 U3: the order of capacities in the plan key (`sorted()` at `engine/contract.py:231`) is held by no line. Needs a
  case played with `data/pools.toml`'s rows as written and reversed, required to give the same plan key.
- ~~H03 U1: the leaving-record check in `engine/laws.py` is held by no line.~~ Gone with the laws (R21, L1): what a
  casualty leaves with is held only by the pins and the hand cases. See "Debt after L1", at the end.
- ~~H03 U2: the unknown-event rule in `engine/laws.py` is held by no line.~~ Gone with the laws (R21, L1).
- ~~H04 U2: joining back-to-back spans of one mode in `close` (`engine/readback.py`) is held by no line.~~ Closed (L1):
  the reader refuses one holding written as two.
- ~~H04 U3: `sums` closing holdings still open at the cutoff (`engine/readback.py`) is held by no line.~~ Closed (L1):
  the reader refuses a holding still open that is not counted to the end.

## Layout

```
turns.toml               the plan: ordered turns
kit.toml                 engine command, name map, line ceiling
cases/                   hand cases (owner-written) and their pins
data/                    what the engine reads: facility, types, tables (grows as turns land)
engine/                  the engine (the owner brings the existing one in at turn T00)
scripts/evaluate.py      the fixed evaluator: E1 to E8
scripts/selfcheck.py     the self-checks on the engine, one case at a time; the evaluator runs them as E8
scripts/refusals.toml    what the self-checks require the engine to refuse
scripts/gates.py         modularity requirements M1 to M5 and the ratchet
scripts/journal.py       record -> rows; plan -> rows; compare
scripts/next.py          the next turn, and whether it is ready
scripts/ledger.py        one line per attempt; HALT
viewer/                  Streamlit viewer: the record as a Gantt over the plan
seed/                    starting data from the design work (state model, types, extracted route tables, facilities)
reference/               stand-in engine, throwaway benches and the concept documents. Not product. Never imported.
```

## Conventions

- Commit per turn. Message: `turn(T03): built — evaluator clean, skeptic PASS`.
- Report plainly: the evaluator's output verbatim, then what changed in plain words.

## Rulings of 24 December 2026 (evening), and the planner app

These follow a fresh design review; the papers are in `design/`. Where a paper and a ruling differ, the ruling stands.

### Two words that must not be mixed

- **Priority** (T1, T2, T3) says who goes first when two casualties want the same thing. It says nothing about which
  kind of bed a casualty needs.
- **Level of care** says which kind of place a casualty needs after surgery: critical care, enhanced care, or ward
  care. A T2 may need surgery and enhanced care; a T1 may need only the ward. Screens, cases and messages name the
  level of care when they mean the place, and the priority only when they mean the order.

### Rulings

R23. "Free but wanted" is shown. A unit that is free while a waiting casualty has asked for it, and lacks something
   else, is marked so on the page and counted in the account as part of Free, so the states still sum. It is derived
   from the record outside the engine; the engine records as R8 says. It is how a blocked chain is seen when R8 and
   R10 leave the table recorded as free.
R24. A planner may keep bays for the highest priority. A critical care module may carry a count of bays kept for
   priority T1; a bay is given to any other priority only while more than that count stay free. The planner sets the
   count; the default is nought, which changes nothing. The engine never looks at who is waiting to decide this, so
   it is not the hold-back R22 withdrew. A T2 or T3 who needs a bay takes one of the bays not kept. Engine change,
   own turn, own hand case; not built in the app turns.
R25. Step down, never step up. Where a facility has a ward, a casualty needing ward care never takes a critical care
   bay because the ward is full. A ward carries beds and surge places, both set by the planner; the engine sees one
   pool and the page marks time above the bed count as surge. With ward and surge both full, a casualty fit to step
   down stays in the bay, which shows as blocked. Where a facility has no ward (the 1/1/0), the bay holds every level
   of care as it does today. Built with the ward turn.

### The planner app (turns A1 to A6)

- The app lives in `planner/`, with its tests in `planner/tests/` and its needs in `planner/requirements.txt`. An app
  turn writes only there. It does not edit `engine/`, `data/`, `cases/`, `scripts/`, `tests/`, `turns.toml`,
  `kit.toml` or `viewer/`; `viewer/` stays as it is because the kit's tests drive it.
- The app calls the engine in-process and adds nothing to it. If a slice cannot be built without an engine change,
  the builder stops and says which, as a line beginning "For the owner:".
- No module in `planner/` is named `ledger` or `journal` (both names exist under `scripts/`).
- Logic is importable and tested without Streamlit; pages are tested with `streamlit.testing.v1.AppTest`. One test
  holds the account's identity on every pinned case in `cases/`: for each resource, the states sum to what the
  facility has times the run length. The account is written as a sweep over time, so that a "short" column can be
  added when staff are measured (R18).
- The app never chooses, ranks or recommends a facility, states no clinical outcome and no time standard, labels
  every figure as synthetic model output, and says plainly when a run locks or ends with casualties waiting.
- The app never writes into `cases/`. Designs are saved under `designs/` and streams under `streams/`.
- State is shown by fill and pattern together, never by colour alone. Lanes are pools, not individual beds, and the
  page says so. Staff are drawn as load against those present, not as lanes.

## Rulings of 25 December 2026, after the five reviews

The reviews are in `design/reviews/`. They bound what may be claimed. Only what is written here or in `turns.toml` is
work.

R26. (Provisional, adopted from the design paper so that the app can stop saying something untrue; the owner may
   revise it.) "Capacity exceeded" is said of a run when more casualties are waiting at the last arrival than were
   waiting at the midpoint of the arrivals. The run is then marked exceeded from the last minute at which nobody was
   waiting, the status line says so in place of "run complete", and figures after that minute are labelled as a queue
   that only grows. It is never said of a list of fewer than ten casualties; such a list is called too short to
   judge. Worked out from the record, outside the engine. Until a page can show it, no page says that the model
   "shows that capacity is exceeded".
R27. (Provisional.) The line ceiling (HC-10) and the naming rule (HC-1) are the engine's and do not cover
   `planner/`. The app's own limits are in "The planner app" above; in addition no function there is over 40 lines.
R28. What a chain shows belongs to the casualty it is drawn for: the units "free and unusable" in a chain are those
   that casualty asked for. A figure for every waiting casualty together is a different figure and is labelled as one.
R29. A run that locks or is cut short is compared only up to its own last minute. Compare never reads one design's
   resources past the end of that design's run, and never calls a cut-short run "ended".

### Debt the reviews found (not work until a turn names it)

- HC-1 is not met in `engine/contract.py` (planner names in code). Closed by the turns that open the facility to any
  module kinds. `engine/laws.py`, the other file with such names, went with L1.
- A pool can be given back at one step only, and a holding cannot be lowered part-way. Both will be met by a ward
  with step-down and are fixed in that turn, with its hand case.
- Equal priority is meant to fall to time of asking (HC-12); no signed case tells that from order of id. No signed
  row shows a resource as blocked. Both are closed by hand cases the owner signs.
- The pin-moving states added on 24 December (MOVED, REPINNED, AHEAD) are too loose, and gate E6 has never been
  armed. The kit is to be cut back, on the owner's word, not grown.

### After the run of 25 December (turns A5 to A7 and L1)

R26, amended (still provisional). The midpoint is the minute halfway between the first and the last arrival. Those
   waiting are counted just before the last arrival, so the last casualty is not counted against the run it joins. A
   list whose casualties all arrive in one minute is too short to judge. A run that locks is reported as locked and is
   not also judged. The words "a queue that only grows" go: after the marked minute the page says that arrivals
   outran the facility from that minute, which is all the test shows.
R30. In a run that locks, a casualty still waiting may be recorded as holding what its step would have given back.
   The reader accepts it. This is part of what R21 gave up.

Debt after L1 (not work until a turn names it):
- What a step takes, keeps and gives back, a wrong timer and a wrong leaving record are held only by the pins and
  the hand cases. In a planner's own run nothing checks them. This is the trade R21 made.
- Nine of the reader's rules can be taken out with no evaluator line failing. It is closed when the kit is cut back,
  by one check that feeds the reader broken records, in place of weight removed elsewhere.
- Each pool that opens late needs step names of its own; the scheduler accepts shared names and the reader refuses
  them.
- Debts H04 U2 and U3 are closed by L1 (the reader refuses holdings left open and spans not joined).

### After turn E1 (staff measured), 25 December 2026, evening

- R18 is built and re-pinned. The names it brought are accepted: `limits` in `data/pools.toml`; `measured`,
  `present`, `peak_drawn` and `shortfall` in the report.
- The four drafts the owner signed are in `cases/`: 01 in full, 08 under R22, 09 (time of asking) and 10 (a blocked
  bay). Debts closed by them: equal priority falling to time of asking, and a signed row that shows a resource
  blocked.
- R31. On every page "staff" means the pools that are measured: nurses and doctors. The surgical team is a thing that
  limits, like a table: it is listed and drawn with places and things, a casualty can be short of it, and no sentence
  about staff covers it.
- R32. The app is accepted at its size after A10 (2,711 working lines). No feature is cut to reach a number.
- Debt: no case holds that the doctor is measured, or the report's new figures. Since R18 no playable case locks; the
  kit's tests of a lock play one in a copy where staff limit.
- R33. For planning, staff present are taken as available at 100% for the whole run. No fatigue, rest or decline is
  modelled, in the engine or outside it. An endurance reading laid over the staff load (full effort for 24 hours,
  then a decline) was considered on 25 December and is parked with no date; it would be a wrapper outside the engine.

## Rulings of 26 December 2026: the look, and how a run reports

R34. The look of the app is fixed in `planner/ui/` (tokens, style, blocks) and `.streamlit/config.toml`: IBM Plex Sans
   and Mono served from the repository, one masthead with the run's status, a headline, facts as numerals, ruled
   tables, no cards, side borders, shadows or corners above two pixels, five sizes of type. A page file uses only
   those blocks and writes no HTML or style of its own. A later app turn is held to this.
R35. A run reports what blocks and what it built. "For the owner" carries only: a decision without which the next
   turn cannot start; a ruling the build could not follow; a fault that loses work or shows a wrong figure. Stale
   prose, small faults and untested rules go in `learn/digest.md` in one line each and are not listed in the report.
   The builder fixes prose its own turn makes untrue, in the same commit, and keeps no lists of line numbers.
R36. From turn E3 a facility may carry its own route. The standard route stays in `data/route.toml`; a facility that
   names none is played by it. A route is the planner's by way of the app's composer, never written by hand in the
   app. The plan carries the route it is played by as `plan.route`.

Order in force from 26 December: E2 (figures by name), E3 (any module kinds, the route carried by the facility), then
the ward with surge places (R25) once its hand case is signed, then the app's any-laydown page with a route composer,
then the owner's own facilities. T06, T07, T12 to T16, N06 and N07 are parked or replaced and stay at the end of
`turns.toml` only because the kit's tests name them.

### The ward (owner, 26 December 2026), with R25

R37. Both groups use a ward. A casualty needing only ward care goes straight to the ward after surgery. A casualty
   needing critical care goes to the bay and steps down to the ward before leaving the facility.
R38. A ward bed is reserved before surgery starts, as a bay is (R10): surgery does not start until the place the
   casualty goes to afterwards is reserved, whichever place that is. The reservation stands (R16).
R39. A critical-care casualty is fit to step down after a set time in the bay, which the planner writes for the
   facility, as "fit to move" is written. A casualty fit to step down with no ward bed or surge place free stays in
   the bay, which is recorded as blocked (R25).
R40. A ventilated casualty never steps down to the ward: it stays in the bay until it leaves, as today (R14: not
   extubated here). Only a critical-care casualty who is not ventilated steps down.
R41. A casualty needing only ward care is fit to move fit_to_move_min after it is admitted to the ward. A casualty
   who stepped down is fit to move fit_to_move_min after stepping down.

Hand cases 12 (one ward bed) and 13 (one bed and one surge place) hold R25 and R37 to R41. The owner signed them in
principle on 26 December; their arithmetic is in `design/drafts/ward_arithmetic.py`, which uses none of the engine.
The ward's pool is named `ward`, its rows are written "ward bed", and its route is `data/routes/ward.toml`.
R42. Turn W1 may add two general capabilities to the engine, not one: `when` on a timer (a timer that runs only for
   casualties at a stated level of care) and `plus` on a pool (a pool that counts more than one field, as beds and
   surge places). Both were needed by the rulings and the hand cases, and together cost 24 lines. The self-checks
   were corrected for a facility with a ward on 27 December: a ward-care refusal is tested in a facility without a
   ward; `restore` and `arrivals` rewrite the route the case names; `scarce` passes over a casualty who is not
   billed for a pool the facility must have at least one of.

