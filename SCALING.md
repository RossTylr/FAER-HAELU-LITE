# Scaling the build: the order of work

**In one line.** The planner's own facility comes first: the app is built on the engine as it is, then the engine is
opened to any laydown, then the owner designs facilities and what is missing sets the next turns.

**In one paragraph.** HAELU-lite began as one surgical pathway in a 1/1/0 (one table, one critical care bay, no
ward). The first plan, of 22 December 2026, grew it by stages: names out of the code, rules of care, then one
modification of the 1/1/0 at a time on a frozen engine. Stages 1 and 2 and most of stage 3 are built. On 24 December
the owner revised the order, because the thing a planner needs first is to design a facility and read it, and the
frozen-engine stage could not give that. This file holds the order now in force, what is built, what is parked, what
each step lets the owner claim, and the debt. `turns.toml` is the plan the loop reads; `AGENTS.md` holds the
rulings; `design/` holds the papers. The first plan is kept whole in
`reference/docs/SCALING-first-plan-2026-12-22.md`.

## 1. The order in force (owner, 24 December 2026, revised on 26 December)

| Line | Turns, in order | State |
|---|---|---|
| The planner app (`planner/`, no engine change) | A1 read a run; A2 design by counts; A3 casualty streams; A4 compare | built, 24 December |
| The planner app, after the five reviews | A5 to A12: what the pages say is true of the run; chains and long streams can be read; capacity exceeded, by R26; the staff shortfall; no unsaved work is lost | built, 25 and 26 December |
| The planner app, any laydown | A13: a ward added or taken away; the route chosen by the app from the kinds of place a laydown holds; surge (R25) | built, 27 December |
| The engine | the laws as general rules (R21); staff measured, never limiting (R18); facility figures by name; any module kinds, with the route carried by the facility; a ward with surge places (R25) | built (L1 and E1, 25 December; E2 and E3, 26 December; W1, 27 December). The design is `design/engine-any-laydown.md` |
| Both, on the owner's yes to two questions | W2: a kind of place that the route never uses is refused; long names cut no figure off | built, 28 December |
| Next | the owner designs two or three facilities and reads them; what is missing sets the next turns. Resuscitation in front, and bays kept for the highest priority (R24), stood ahead of this on 24 December; the order of 26 December does not have them, and they are in no turn | |

**Parked with no date:** case 02, turns T06 and T07 and the rules of care behind them (R13, R15, R19, R20); the
table removed (Role 1+); patient types; interventions; staff that block; the second node.

**Dropped:** turn N07 (R21) and the hold-back rule R17 (withdrawn by R22).

**Where the loop stands.** The engine turns written ahead of the parked ones are built: L1, E1 (its pins re-recorded
by the owner), E2, E3, W1 and W2, which writes in the app as well. Of the app's, A1 to A13 are built. `turns.toml` now
lists the parked turns T06 and T07 ahead of everything else unbuilt, and `python3 scripts/next.py` names T06 and says it
is not ready, because case `02_held` has no expected rows. The loop builds nothing further until the owner writes the
next turns into `turns.toml` ahead of them.

## 2. What is built

Taken from `ledger.jsonl`; the ledger is the authority.

| Turns | What they did | Date |
|---|---|---|
| T00 | The 18 December engine brought in under `engine/` and pinned (the owner, by hand) | 22 Dec |
| T01 to T05 | The hard-coded route moved into `data/route.toml`: sequence and timers, place holdings, staff draws, bills, leaving record | 22 Dec |
| N01 to N05 | Every pool, step and module kind taken out of the route code, scheduler, reader, report and input contract | 22 Dec |
| R01 | A saved run names its rules | 23 Dec |
| T08, T09 | Most needed first; a place once given is kept (cases 03 to 06) | 23 Dec |
| T11 | Same engine, counts only: the 1/1/0 with two bays (case `s0_110_two_bays`) | 23 Dec |
| H01 to H04 | No engine function over 40 lines | 23 Dec |
| T10 | A reservation stands against priority (case 07) | 24 Dec |
| R17, R22 | The hold-back built, then withdrawn; the engine is back to what it did before R17 | 24 Dec |
| A1 to A4 | The planner app, slices 1 to 4 | 24 Dec |
| A5 to A7 | The planner app: only what is true of a run is said; chains; a day's stream is readable | 25 Dec |
| L1 | The laws hold general rules only, in the reader; `engine/laws.py` removed (R21) | 25 Dec |
| A8 to A10 | The planner app: capacity exceeded as amended (R26); the account ready for measured staff; fewer lines | 25 Dec |
| E1 | Staff measured, never limiting (R18); the pins it moved re-recorded by the owner | 25 Dec |
| A11 | The planner app: the pages follow staff that are measured (R31) | 26 Dec |
| E2 | A facility's figures carried by name, from `data/facility.toml` | 26 Dec |
| E3 | A facility may lack any kind of module, and may carry its own route (R36) | 26 Dec |
| A12 | The planner app: no unsaved work is lost when a file or a hand case is opened; a setting written as a list or a table is refused in words | 26 Dec |
| W1 | A ward with surge places (R25, R37 to R41; cases 12 and 13): its kind, pool and route by data, and two general capabilities in the engine, a timer for some casualties only and a pool that counts more than one field (R42) | 27 Dec |
| A13 | The planner app: a laydown may have a ward or none, and the app chooses the route that plays it; surge is marked (R25); laydowns that hold different kinds of place are compared | 27 Dec |
| W2 | The engine refuses to play a facility that holds a kind of place its route takes nobody to, and names the kind. In the app the heads of a table wrap between their words, where long names pushed its last figures off the edge of the page | 28 Dec |

Still in `turns.toml` and not built: T06, T07 (parked); T12 to T16 (their cases `s1` to `s5` have no rows, and the
engine line above replaces the frozen-engine premise they were written under); N06 (replaced by E2, which is built); N07
(dropped). They stay in the plan because `tests/test_kit.py` looks T06 up by its id.

## 3. What each step lets the owner claim

| Claim | Stands today? |
|---|---|
| The engine's code names nothing a planner names, and behaves exactly as it did on 18 December on every pinned input (41 pins, rows and events) | In part. The words turns N01 to N05 list are gone from the files they list (line E7), and all 41 pins match; but 19 of them were recorded again on 25 December, when E1 changed the behaviour on purpose (R18), so those 19 no longer show the behaviour of 18 December. And gate M1, which counts every word the data names that is also written in engine code, reports 1,667 against a target of nought (`python3 scripts/gates.py .`), and the gates are not armed: `ratchet.json` is not recorded, so line E6 does not run. `ventilated` is a standing exception (R3) |
| A 1/1/0 plays a casualty stream with care going to the most needed first, and shows where it blocks | Yes (cases 03 to 07) |
| The facility is changed by data with the engine untouched | For a count (two bays, T11), a kind of place left out and a route of the facility's own (E3, shown by two unsigned drafts in `design/drafts/`). Not for the one new kind of place so far: the ward (cases 12 and 13) needed two general capabilities added to the engine (W1, R42) |
| A planner can design a facility by counts, play it against a stream of their choosing, and compare designs | Yes, in the app, within what its pages offer: one theatre, one critical care module, a ward or none, one platform pool |
| One engine runs a 1/1/0, a Role 1+ and a Role 2 | No |
| The casualty rate band at which a laydown stops coping | No. One run is one run |
| A two-node chain | No |

With every gate passing, the honest claim would still be "modular for fully resourced bays": the gates do not look
for locks, do not cover staff that block patients, and do not cover routing between two modules of the same kind.

## 4. What the real engine showed, and how each was settled

- **Priority was already a setting.** Under `queue = "priority_age"` a T1 who asked later is operated on before an
  earlier T2; under `queue = "age"` it is not. T08 held it with hand cases. Removing the `age` setting is debt (below).
- **Blocking can show as a queue.** Operating reserves the bay first, so a casualty waiting on the bay queues for the
  table while the table is recorded as free. Settled by R8 (print it as recorded) and R23 (mark "free but wanted").
- **Lean staff locked the engine.** 4 of 240 generated facilities ended locked, each on nurse points. Settled at first
  by R9 (staff rise with the bays), and for good by R18, built as turn E1: staff are measured and nobody waits for
  them. The runs that locked are kept as cases `l1` to `l3` and `r_l01` to `r_l04`. They drain now, and the report says
  how far beyond those present staff were drawn.

## 5. What is not to be built yet

- **Staff that block patients.** Every rule tried locked when staff were lean (HC-8). R18 measures staff instead.
- **Routing between two modules of the same kind** ("whichever ward is free"). Write a fixed split in the facility file.
- **A second node.** The leaving record is designed to become another node's arrival; nothing here joins two.
- **Many runs.** Saturation is a band over hundreds of streams, produced by a runner outside the engine. No single
  capacity number is printed before then.

## 6. Debt

Left open, each with what would close it. Each is the owner's to close (R4, R5), and none is work until a turn names it.
Line numbers are as they stood when the finding was written and move as the engine is edited. What reviewers have found
of the app's own tests and sentences is in `learn/digest.md` alone, under each turn.

- The ratchet is not recorded. `ratchet.json` does not exist, so the modularity gates are not armed (the evaluator
  prints `NOT ARMED E6`; `gates.py .` gives M1 as 1,667 hits against a target of nought), and the data field names that
  T01 to T05, N01 to N05, E2 and E3 brought are not yet signed, but for those that `AGENTS.md` lists as accepted (R1).
  Closed by the owner running `python3 scripts/gates.py . --record` (`BUILD.md`, Part 2).
- HC-1 is not met in `engine/contract.py`: the platform, the settings of the policy (`surgery_reserves_itu_bay` among
  them), the three priorities and the fields of a casualty are still named in its code. N05, E2 and E3 took out the names
  of modules and pools, and of every figure but `settle`. No turn is written for the rest.
- N04 U2: a scale written back into code (in `staffing()` and the cap, `engine/contract.py`) fails nothing while
  both staff scales are 60. Needs a pinned case played under nurse and doctor scales that differ from 60 and each other.
- `ventilated` in `data/pools.toml` (R3): a patient state written as a table field, not signed. Goes when patient state
  is built as a general lookup of what a patient in a given state needs.
- `scripts/selfcheck.py` imports engine internals (the names it imports, and Plan, Person, Route and Action's fields).
  A turn that reshapes one needs the owner's edit of it in step. For L1, E2 and E3 it was made before the turn ran; W1 was
  BLOCKED until it was made (27 December).
- Care accruing while a patient is held: R13 rules that it keeps counting, but no expected row fixes it or what may
  fall due on it (`02_held` has none, and marks two of its rules TO CONFIRM). Needs `02_held`'s rows before T06 and T07.
- Platform settings: the case runner refuses every one (`engine/case.py:54`, "Unsupported platform setting"), and each
  block of `02_held` names one (`on_time`, `on_time_node_ventilator`, `held`). Needs the case runner to play a setting
  the case states, before T06.
- Removing the `age` queue setting and retiring the `r_age` pin is in no turn (taken out of T08 on 23 December). Nine
  pinned cases besides `r_age` use the `age` queue (`r_w03`, `r_w06`, `r_w07`, `r_w08`, `r_w10`, `r_w13`, `r_w16`,
  `r_w19`, `r_w22`), and so does their copy `r_o01`. Needs the owner's ruling on each before `age` is removed: retired
  with `r_age`, or moved to `priority_age` and pinned again.
- Since N03 the reader takes the steps it tells apart (first, last, requests, late openings) from the route the plan
  carries (`readback.roles`), which the scheduler plays, so it no longer checks the route independently of it; R01
  holds only each arrival to the case's own minute. Closed when the reader states what it checks apart from that route.
- On a casualty's way a pool can be given back at one step only, and a holding cannot be lowered to nothing by a draw
  (`design/reviews/engine.md`, F1 and F2). The ward's route needed neither. Closed in the turn of the first route that does.
- Each pool that opens late needs step names of its own: the scheduler accepts shared names and the reader refuses them.
- T10 U1: no line holds R16 for a bay, a ward place or a ventilator: one reserved for a less urgent casualty and given to a
  more urgent arrival fails nothing. Needs case 07 with two tables and two teams, where the more urgent casualty operates
  at 450 if the reservation stands.
- W1 U2: no ruling says whether minutes in the ward count towards a return to theatre. `data/routes/ward.toml` says that
  they do not.
- W1 U3 to U9: no case tells `step_down_after_min` from `fit_to_move_min` (R39, R41), has surgery wait for a ward place
  (R38), or has a ventilated casualty beside a ward (R40). Nor does any hold what a casualty who stepped down leaves with,
  which place's turnaround is which, the staff drawn in the ward, or a wait there for an ambulance. `learn/digest.md`, W1,
  says what would have to differ.
- E2 and E3: some refusals in `engine/contract.py` and `engine/flow.py` (a figure given twice, a pool the facility lacks, a
  step nothing starts, a route that never ends, and the like), and the rule that a facility with no critical care sends its
  casualties on, are held by no line. Needs `design/drafts/theatre_alone.toml` pinned, and rows in `scripts/refusals.toml`
  that change a data table or a route.
- E3 F1 and F2, which stand and which no route in `data/` meets: a draw may name a figure that nobody gives, and is not
  refused, if nothing takes what it draws; and a pool that comes to nought for a casualty must still be one the facility has.
- E3 U1: in a facility's own route, two steps of one casualty that fall due in one minute and write the same pool are
  settled by the alphabetical order of their names. No route in `data/` meets it. Needs the owner's rule for which goes
  first.
- W1 U11: with a ward, a casualty's critical care and its return to theatre are held against `fit_to_move_min`, not
  against `step_down_after_min`. Where a planner sets the two apart, some casualties that could be played are refused
  (critical care of 200 minutes with a step-down after 120), and one is refused in words that name no figure the planner
  wrote ("care still owed needs an integer >= 0"). Needs the owner's rule for each.
- W2 F1 and F2, which stand and which nothing in `data/` meets: a route whose timers let no casualty come to the step that
  takes a place is played, with the place empty and nothing said; and a kind of place that no row of `data/pools.toml`
  counts is not found unused.
- W2, what counts as a place the route takes somebody to: not one it only gives back, asks for, opens late or draws at
  nought; the platform is no such place; one pool of a kind is enough; and every level of care is looked at. The app's tests
  hold these, and no line of the evaluator does. `learn/digest.md`, W2, says what would have to differ.
- Held by no line, with what would have to differ in `learn/digest.md`: that the identity of a saved state covers
  `data/pools.toml` and `data/facility.toml` (R01 U3); the order of the measured pools in the plan key (E1 U5); the
  scheduler's refusal to overdraw a pool that limits (E1 U6); and the refusal of a route on which a casualty never comes
  to the step it leaves at (W1 U10).
- H01 U1: no line runs `python3 -m engine resume`, so a resume that drops the saved record's events fails nothing.
  Needs a check under E8 that saves case 01 partway, resumes it to the end and requires the unbroken run's events.
- H02 U2: the settling refusals (`engine/contract.py:256` and `:263`) hold nothing if settle reaches them as 0. Needs a
  row in `scripts/refusals.toml` whose care at its placed level lasts no longer than `fit_to_move_min`.
- H02 U3: the order of capacities in the plan key (`sorted()` at `engine/contract.py:231`) is held by no line. Needs a
  case played with `data/pools.toml`'s rows as written and reversed, required to give the same plan key.
- What a step takes, keeps and gives back, a wrong timer and a wrong leaving record (H03 U1) are held only by the pins and
  the hand cases. In a planner's own run nothing checks them. This is the trade R21 made.
- Nine of the reader's rules can be taken out with no evaluator line failing. Closed when the kit is cut back, by one check
  that feeds the reader broken records, in place of weight removed elsewhere.
- The pin-moving states of 24 December (MOVED, REPINNED, AHEAD) are too loose, and gate E6 has never been armed. Closed
  when the kit is cut back.
- No hand case holds that the doctor is measured (the pins of `r_w07` and `r_w22` do), and no line holds the figures of the
  report: its totals, intervals and waits, and the newer `measured`, `present`, `peak_drawn` and `shortfall`. The app reads
  none of them, and its tests hold the totals, the intervals and the minutes waited against its own count of the record.
  Since R18 no playable case locks; the kit's tests of a lock play one in a copy where staff limit.

Closed: N05 F1 (four refusal rules, now held by rows in `scripts/refusals.toml` under E8); HC-10 (H01 to H04); H03 U2
(its rule went with the laws, L1); H04 U2 and U3 (L1: the reader refuses spans not joined and holdings left open); T08
U2, equal priority falling to time of asking (case 09); a signed row that shows a resource as blocked (case 10); the rows
of case 01 for B and C, and case 08 under R22 (signed on 25 December); W1 U1, a ward that its facility's route never uses
(W2).

## 7. Evidence behind the first plan

Turns T01 and T02 were checked against the 18 December engine on 240 generated inputs and gave the same events on
every one. The later stages of the first plan were run on a throwaway bench (`reference/bench/`): seven of nine
additions needed no engine line and the other two needed 13 lines once. That bench is not this engine; nothing it
showed is claimed of HAELU-lite.
