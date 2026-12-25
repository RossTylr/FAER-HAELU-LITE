# Scaling the build

> **Order revised by the owner, 24 December 2026.** The stages below are kept as the record of the first plan. The
> order now in force puts the planner's own facility first:
>
> | Line | Turns, in order |
> |---|---|
> | The planner app (`planner/`, no engine change) | A1 read a run; A2 design by counts; A3 casualty streams; A4 compare; later A5 any laydown with a route composer; A6 staff shortfall |
> | The engine | the laws as general rules (R21); staff measured, never limiting (R18); facility figures by name; any module kinds, with the route carried by the facility; a ward with surge places (R25); resuscitation in front; bays kept for the highest priority (R24) |
> | Then | the owner designs two or three facilities and reads them; what is missing sets the next turns |
>
> Parked with no date: case 02, T06, T07 and the rules of care behind them; the table removed (Role 1+); patient
> types; interventions; staff that block; the second node. Dropped: N07 and the hold-back rule R17 (withdrawn by
> R22). `turns.toml` is the plan the loop reads; `AGENTS.md` holds the rulings; `design/` holds the papers.

How HAELU-lite grows from one surgical pathway in a 1/1/0 to a modular node and then a chain. This file is the
order; `turns.toml` holds the turns for stages 1 to 4, and later stages get their turns when the stage before
passes. Three decisions shape it:

1. **The 1/1/0 is the test bed.** Build it out fully, then prove modularity by modifying it with data alone.
2. **The engine is frozen before anything is added.** A modification that needs an engine edit is a finding.
3. **Most needed first, and no triage in extremis** (hard constraint HC-12). It is proven in the plain 1/1/0
   before any department is added, so every later facility inherits it.

## The stages

Move on only when the stage passes **on the real engine**. One thing per turn; the owner's hand case comes first.

| Stage | What is added | Arrives as | Passed when | Held back |
|---|---|---|---|---|
| **0. Hand cases** (owner) | Expected timelines: 01 B and C, 02, and the five rule cases 03 to 07 | Case files | The evaluator shows no case of stages 1 to 3 as waiting | Cases for stage 4 can follow |
| **1. Pin** (T00) | The existing engine, unchanged | Nothing new | Case 01 passes and is pinned | Any new behaviour |
| **2. Names into data** (T01 to T05, N01 to N07) | The surgical pathway moved out of the route code, then every pool, step, module kind and facility figure moved out of the rest of the engine | Data tables | All 32 pins still match, rows and events; line E7 passes for every N turn; the owner signs the engine's own words and records the ratchet | New departments; policy settings and casualty fields stay in code |
| **3. Rules of care** (T06 to T10) | Platform says what it brings; care keeps counting; most needed first; a place once given is kept; reservation against priority | Data rows, a trigger, and the queue rule | Cases 02 to 07 pass; no run places a patient below need; no lock | Extubation while waiting; moving a patient back when the right bed frees |
| **4. Freeze, then modify the 1/1/0** (T11 to T16) | Two bays; a ward; two tables with one team; table removed (Role 1+); resuscitation in front; the owner's own layout | Facility files only | Each case passes with the engine hash unchanged, or the missing capability is named, added once, and every earlier case re-run | Two separately staffed modules of one kind |
| **5. Role 2 reference** | The stage 4 pieces composed into one facility | One facility file | The same engine runs 1/1/0, Role 1+ and Role 2 | Minor treatment, observation |
| **6. Patient types** | From one surgical type to the four deep types, then the rest | Data rows | Each type's mechanism has its own hand case | Types whose mechanism is not built |
| **7. Interventions** | Advanced airway, return to theatre, then others | Catalogue rows | Return to theatre runs with no lock | Burn dressings, blood, imaging, laboratory |
| **8. Many runs** | Hundreds of casualty streams per design | A runner outside the engine | Saturation is a band; "capacity exceeded" is stated, with queue by priority and staff drawn printed | Any single capacity number |
| **9. Real staff numbers** | The detailed run | Facility file | Shortfall prints by resource and nothing locks | Staff that block patients |
| **10. Staff that block** | The hard rules | Engine work | A lean facility runs 40 streams with no lock | The unsolved problem: do not start early |
| **11. Second node** | One node's leaving record is the next node's arrival | A driver outside the engine | Role 1+ feeding a 1/1/0 runs with both unchanged | Mesh routing, shared platform pools |

## Why this order

- **Stage 2 is larger than the route function.** After T05 the route code names nothing, but the input contract
  still accepts exactly one theatre, one critical care module and one platform pool, and the scheduler, the reader
  and the laws still name pools and steps. A ward cannot arrive as data until those are tables too. N01 to N07 do
  that with behaviour held identical, so they need no hand case and the loop can run them with the owner away.
- **Rules of care come before any department.** The queue rule is engine behaviour. In the 1/1/0 every resource is
  a single unit, so each rule can be read off a timeline of two or three casualties.
- **The department stages are one frozen-engine stage.** Six modifications of the same 1/1/0, simplest first: a
  count, a new place behind, a shared team, a capability removed, a new place in front, then a layout the builder
  has not seen.
- **Stage 4 adds one report.** Each place's occupied time splits into patients who needed exactly that place and
  patients who needed less. It needs the ward to exist, so it is checked in T12.

## What the real engine showed on 22 December

- **Priority is already a setting.** Under `queue = "priority_age"` a T1 who asked later is operated on before an
  earlier T2; under `queue = "age"` it is not. T08 is therefore a hand case and the removal of the `age` setting.
- **Blocking can show as a queue.** Operating reserves the ITU bay first, so a casualty waiting on the bay queues
  for the table while the table is recorded as free.
- **Lean staff lock the engine today.** 4 of 240 generated facilities ended locked, each on nurse points: with
  one nurse and two or three bays, the occupied bays leave too few points to package anyone, so nobody leaves and
  nobody is admitted. The 1/1/0 has one bay and does not meet this. T11 (two bays) will, unless the staff figures
  rise with the bays. This is HC-8 and stage 10 arriving early; it wants an owner's ruling before T11.

## Rules that hold at every stage

- **One thing per turn, hand case first.** If the timeline cannot be written by hand, the component is not ready.
- **From stage 4 the engine is frozen.** An engine edit is allowed only as a named general capability, added once,
  with every earlier case re-run.
- **Most needed first; care is never rationed (HC-12).** No expectant category, no care withdrawn, no patient
  displaced, no patient placed below need. Overwhelmed means blocked.
- **Every result prints its limit:** "Results describe the facility up to saturation. Beyond it the model shows
  that capacity is exceeded and does not model what would then be done."
- **Staff are assumed present through stage 8.**
- **No outcome claims at any stage.**

## What each stage lets you claim

| After stage | You may say |
|---|---|
| 2 | The engine's code names nothing a planner names, and behaves exactly as it did on 18 December |
| 3 | A 1/1/0 plays a casualty stream with care going to the most needed first, and shows where it blocks |
| 4 | The facility is modular and user-designed: changed by data, with the engine untouched (or with N named additions) |
| 5 | One engine runs a 1/1/0, a Role 1+ and a Role 2 |
| 8 | The casualty rate band at which a planner's laydown stops coping |
| 11 | A two-node chain |

## Open rulings this plan waits on

| Ruling | Needed before | Reviewer's default |
|---|---|---|
| Does a reservation stand against a higher-priority arrival? | T10 | It stands |
| Does time on the table after surgery count as care? | T07 | Yes |
| Is a patient due for evacuation extubated here? | T07 | No |
| Is "most needed first" applied only when a resource is given, never by displacing? | T09 | Yes |
| How does a wait caused by the ITU bay print: as a queue for the table, or as a blocked table? | T09 | As the engine records it, with the cause named |
| With more bays than one nurse can cover, do staff figures rise with the bays, or is the lock printed? | T11 | Staff rise with the bays until stage 9 |

## Evidence behind the order

Stage 2: turns T01 and T02 were checked against the 18 December engine on 240 generated inputs and gave the same
events on every one. Stages 4 to 7 and 11 were run on a throwaway bench: seven of nine additions needed no engine
line and the other two needed 13 lines once. The rules of care in stage 3 follow the owner's ruling; only the
queue rule has been observed on the real engine. Nothing beyond stage 2 has been built on the real engine.
