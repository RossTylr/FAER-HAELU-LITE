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
| `data/refusals.toml` (what the self-checks expect refused) | the owner | read |
| the engine directory, the rest of `data/` | the builder | edit |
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

## The owner's rulings of 22 December (R3 to R7)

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
R6. A turn whose rule is `identical` may not end with more engine code lines than it began with, unless its report
   names the general capability the extra lines buy and the count. The reviewer checks this (SIZE).
R7. `line_ceiling` stays at 1,300. The owner is not raising it.

### Debt

- `ventilated` (`data/pools.toml`, on the `vent` and `doctor` rows): a patient state written as a field of a data
  table (R3). It says which pools must give at least one unit before a casualty ventilated after surgery is taken.
  Not signed. It goes when patient state is built as a general lookup of what a patient in a given state needs.
- The staff scale written back into code (N04's U2): while the nurse and doctor scales in `data/pools.toml` are both
  60, writing 60 for the scale in `contract.py`'s `staffing()` (the points at `:180`, the cap at `:181`) or in the
  cap on `nonvent_packaging_points` (`:207`) fails no line, and nor does moving `ward_nurse_points` from the nurse
  row's `drawn` to the doctor row's. Open. It is closed when a pinned case plays under nurse and doctor scales that
  differ from 60 and from each other, the nurse's the larger, with `ward_nurse_points` and `nonvent_packaging_points`
  each above both 60 and the doctor's scale and at most the nurse's. Every case plays under `data/`, so this needs
  either a way to pin a case under data of its own, which the kit does not have, or those scales written into
  `data/pools.toml` and every pin recorded again.
- Four refusals of the facility's form that no case and no row of `data/refusals.toml` holds (N05's F1, the owner's
  under R4): `contract.py:147` (a module or the platform written with a field not listed), `:150` (a field that must
  hold exactly the keys listed), `:179` (a staff ratio that does not divide its pool's scale) and `:183` (a staff
  figure over its pool's scale). Open. A row of `data/refusals.toml` closes each. On 01_110,
  `put.facility.module = { staff = 5 }` is refused `Expected theatre.staff = {...}` (`:150`);
  `put.facility.module = { patients_per = { nurse_not_ventilated = 7 } }` is refused
  `Non-integral points for nurse_not_ventilated` (`:179`); and `put.facility.policy = { ward_nurse_points = 90 }` is
  refused `Unsupported staff ratio` (`:183`). For `:147`, the row puts a platform list whose one table has a field
  the platform does not list.

## Layout

```
turns.toml               the plan: ordered turns
kit.toml                 engine command, name map, line ceiling
cases/                   hand cases (owner-written) and their pins
data/                    what the engine reads: facility, types, tables (grows as turns land)
engine/                  the engine (the owner brings the existing one in at turn T00)
scripts/evaluate.py      the fixed evaluator: E1 to E8
scripts/selfcheck.py     the self-checks on the engine, one case at a time; the evaluator runs them as E8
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
