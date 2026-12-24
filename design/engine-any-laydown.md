# HAELU-lite: reaching "any laydown by data"

An outside architect's design for turns T-b to T-g. Written 24 December 2026 against `engine_after_r22` (1,234 code
lines, counted as `scripts/gates.py` counts them) and the repository at HEAD.

Everything marked **verified** was run in a scratch copy (`/home/claude/arch_scratch`); the patches and route tables
are in `/home/claude/design/prototype/`. Everything marked **inferred** was not run. Nothing under `/home/claude/snap`
was touched.

---

## 0. The short version

- The shape (route table, pools, bank, reader) is right and should be kept. It is closer to the goal than the plan
  assumes: after three small turns a ward with step-down, and a resuscitation bay in front, both play with **no
  engine line added** (verified).
- The plan has one hole. No turn says where a *second route* lives. There is one `data/route.toml` for every
  facility, and adding a ward's steps to it changes the events of every pinned case. The route has to travel with the
  facility. That is about three engine lines, and without it T-e cannot be done by data without moving pins.
- The line ceiling is not the constraint. All of T-b to T-g, prototyped, ends at **1,145** lines. The laws turn alone
  returns 90.
- The real constraint is outside the engine: `scripts/selfcheck.py` imports the names these turns reshape. After T-b
  all 48 E8 lines fail on `ModuleNotFoundError: No module named 'engine.laws'` (verified). The loop may not edit that
  file, so each of T-b, T-d, T-c and T-f stops until the owner edits it in step.
- One thing the route table cannot say: "take the ward bed, or failing that the ITU bay". Every casualty takes every
  step in one order. HC-12's second rung (a better place standing in when the right one is full) needs one new
  mechanism, roughly 35 lines, as its own turn.

---

## 1. Honest assessment

### Is this the right shape?

Yes. A step is a set of holdings, some timers and at most one request; a request is a bill that must be free all at
once; a casualty's differences are amounts looked up at the door. That is enough to express a place in front, a place
behind, a shared indivisible team, a reservation ahead and a blocking chain. I did not expect it to reach a ward and
a resuscitation bay without new code, and it did.

### What is structurally wrong

1. **One route for all facilities.** `flow.read_route()` and `readback.roles()` both default to
   `data/route.toml`. A facility with a ward needs steps the 1/1/0 does not have. Put those steps in the one table
   and every existing record gains events, so every pin moves. The route must be part of the laydown.
2. **The route has no branches.** Every casualty takes every step, in one order. Casualties differ only by amounts
   (a holding of nought units is left out) and by durations (a timer of nought minutes). This carries further than it
   looks, but it has three hard limits: a choice between two places at the moment of asking (stand-in), a race
   between two timers (leave from the bay if the platform comes before step-down), and going round again (return to
   theatre). None of these is in T-b to T-g except the first, which the ward case's own wording touches.
3. **Levels are a cross product.** Each casualty must match exactly one `[[level]]`. Add one independent attribute
   (arrives resuscitated or not) and the three levels become six; a second makes twelve. Tolerable for the next two
   facilities, not for stage 6.
4. **A pool can be given back at one step only.** `flow.route` decides statically whether a casualty ever takes a
   pool; a second `["vent", "free", 0]` at a later step is an unowned release. The ward route must release the
   ventilator at step-down and *not* again at exit. This is a rule for whoever writes routes, not a defect to fix now.
5. **Refusals come from two places.** `contract.resolve` refuses a bad facility; `flow.route` (reached through
   `engine.prepare`) refuses a casualty the route has no level for, or a bill naming a pool the facility lacks. A
   check that calls only `resolve` (as `selfcheck.refused` does) will see some bad laydowns as playable.
6. **A kind's fields are all compulsory.** `contract.written` has no optional fields, so adding a figure to an
   existing kind breaks every existing case. New figures must arrive on new kinds, or the catalogue needs `optional`
   (one line).

### Where the lines go that should not

| File | Code lines | What is poor value |
|---|---:|---|
| `laws.py` | 98 | All of it. It restates the route in code; R21 has already ruled it out. |
| `flow.py` | 296 | About 170 lines read and validate route TOML into eight dataclasses, with three grammars for "units". The `[whose, which, index]` form exists only because staff figures are tuples. |
| `contract.py` | 238 | A small schema interpreter whose chief product is refusal wording; a fixed `Person` and `Plan`; three cross-field refusals that name `vent`, `critical` and `repeat` in code. |
| `__main__.py` | 114 | Four verbs. `resume` and `restore` (with the saved-state branch of `engine._Clock` and `Bank`) cost about 50 lines for a product whose cases play in well under a second. |
| `readback.py` | 255 | Earns its lines: see below. |

### Does the reader still earn its lines?

Yes, and after T-b it is where the laws live. It does two jobs. It produces every figure the planner sees from the
written record (HC-4): minutes by class, intervals, waits, causes. And it replays the queues independently of the
scheduler: funded grants, queue order, no overdraw, release only by the holder, every due item on its minute, no
feasible request left waiting, every barrier with its true cause. Those are exactly R21's general rules. A reader that
merely trusted the record would be about 120 lines, but it would give up the queue-order law, which is the one rule a
planner's conclusions rest on.

---

## 2. Target shape

A laydown is three things, all data:

- **Places and their figures**: `[[facility.module]]` rows, any kinds from the catalogue, each bringing its own
  counts and its own named figures.
- **A route**: the steps, named by the facility (`route = "ward"`, read from `data/routes/ward.toml`) or written in
  the case. Absent, it is `data/route.toml`, so every existing case runs unchanged.
- **Casualties**: rows whose fields the catalogue lists.

The engine keeps two catalogues, which grow as a library and never need a facility to use all of them:

- `data/facility.toml`: kinds of place (fields, checks, the figures each brings), casualty fields, levels of care.
- `data/pools.toml`: pools, each counted by one field of one kind. **A pool whose kind the facility does not hold is
  not a pool of that facility.**

### The catalogue (additions shown; existing rows otherwise as they are)

```toml
# data/facility.toml

[[module]]
kind = "theatre"
fields = "kind places staff turnaround_min"
check.staff = { label = "theatre.staff", keys = "surgical_team" }
figures = { table_reset = ["turnaround_min", 1] }          # was: turnaround = "table_reset"; count = 1 is gone

[[module]]
kind = "critical_care"
fields = "kind name places ventilators staff patients_per stands_in_for turnaround_min"
# checks as today
figures = { bay_reset = ["turnaround_min", 1] }
ratios = "patients_per"
also = "stands_in_for"

[[module]]                                                  # new kind: data only
kind = "ward"
fields = "kind places turnaround_min step_down_after_min"
figures = { ward_reset = ["turnaround_min", 1], step_down = ["step_down_after_min", 1] }

[[module]]                                                  # new kind: data only
kind = "resus"
fields = "kind places turnaround_min"
figures = { resus_reset = ["turnaround_min", 1] }

[platform]
fields = "name count ready_min round_trip_min places"
figures = { trip = ["round_trip_min", 1], ready = ["ready_min", 0] }

[policy]
figures = { settle = ["fit_to_move_min", 1], pack_points = ["nonvent_packaging_points", 1] }

[[field]]                                                   # a casualty's fields, beyond id, type and priority
field = "arrives_min"
figure = "entry"
least = 0

[[field]]
field = "arrives_resuscitated"                              # no least: a flag, true or false
figure = "resuscitated"

[[field]]
field = "surgery_min"
figure = "surgery"
least = 1

[[field]]
field = "ventilated_after_surgery"
figure = "vent"

# packaging_min -> pack, handover_min -> handover, as surgery_min

[[field]]
field = "return_to_theatre_due_min"
figure = "repeat"
least = 1
optional = true

[[field]]                                                   # new field: data only
field = "resuscitation_min"
figure = "resus"
least = 0
optional = true

[[need]]                                                    # as today, plus the figure the care must outlast
field = "critical_care_need_min"
figure = "critical"
when = { critical = true }
over = "settle"
kind = "critical_care"
place = "critical_care"
```

```toml
# data/pools.toml (additions)

[[pool]]
name = "ward"
module = "ward"
field = ["places"]
counts = "ward beds"
least = 1
scale = 1

[[pool]]
name = "resus"
module = "resus"
field = ["places"]
counts = "resuscitation bays"
least = 1
scale = 1

[[pool]]                                # existing row; T-g adds one field, and `ventilated` goes in T-f
name = "nurse"
module = "critical_care"
field = ["staff", "nurse"]
counts = "nurses"
least = 1
scale = 60
limits = false                          # R18: measured, never limiting
drawn = ["ward_nurse_points", "nurse_not_ventilated", "nurse_ventilated", "nonvent_packaging_points"]
```

Staff figures stop being tuples. `["facility", "nursing", 2]` in the route becomes
`["facility", "nurse_ventilated"]`, and so on for the other five. The numbers are the same, so the events are the
same (verified: all 41 pins).

### Facility 1: 1/1/0, two bays (exists; runs today)

```toml
[facility]
name = "1/1/0, two ITU bays"                 # no route named: data/route.toml

[[facility.module]]
kind = "theatre"
places = 1
staff = { surgical_team = 1 }
turnaround_min = 30

[[facility.module]]
kind = "critical_care"
name = "itu bay"
places = 2
ventilators = 1
staff = { nurse = 2, doctor = 1 }
patients_per = { nurse_ventilated = 1, nurse_not_ventilated = 2, doctor_cover = 4, doctor_packaging = 2 }
stands_in_for = ["ward"]
turnaround_min = 30

[facility.policy]
fit_to_move_min = 240
send_on_when_fit = true
surgery_reserves_itu_bay = true

[[facility.platform]]
name = "ambulance"
count = 2
round_trip_min = 180
places = { critical_care = 1, stretcher = 2 }
```

### Facility 2: the same, with a ward and step-down

```toml
[facility]
name = "1/1/0 with a ward"
route = "ward"                               # data/routes/ward.toml

# theatre and platform as above

[[facility.module]]
kind = "critical_care"
name = "itu bay"
places = 1
ventilators = 1
staff = { nurse = 2, doctor = 1 }
patients_per = { nurse_ventilated = 1, nurse_not_ventilated = 2, doctor_cover = 4, doctor_packaging = 2 }
stands_in_for = []                           # the ward is here, so the bay no longer stands in by default
turnaround_min = 30

[[facility.module]]
kind = "ward"
places = 1
turnaround_min = 20                          # its own figure: ward_reset
step_down_after_min = 120                    # its own figure: step_down
```

The ward route is the base route with these rows changed or added. The whole table that ran is
`prototype/ward.toml` (151 lines).

```toml
[[step]]
name = "operate"                             # reserves the place the casualty is going to: bay OR ward, by its level
hold = [["table", "working", 1], ["team", "working", 1],
        ["bay", "reserved", "icu"], ["ward", "reserved", "direct"], ["vent", "reserved", "cover"]]
timer = [{ after = ["casualty", "surgery"], then = "finished" }]

[[step]]
name = "admit"
hold = [["table", "turnaround", 1], ["team", "free", 0], ["bay", "working", "icu"], ["ward", "working", "direct"],
        ["nurse", "working", "cover"], ["doctor", "working", "cover"]]
timer = [{ after = ["facility", "table_reset"], then = "table_ready" },
         { after = ["facility", "step_down"], then = "stable" }]

[[step]]
name = "stable"                              # fit to step down: the bay stands blocked until a ward bed is given
ask = "step_down"
hold = [["bay", "blocked", "icu"]]

[[step]]
name = "step_down"
hold = [["bay", "turnaround", "icu"], ["ward", "working", 1], ["vent", "free", 0]]
timer = [{ after = ["facility", "bay_reset"], then = "bay_ready" },
         { after = ["facility", "settle"], then = "fit" }]

[[step]]
name = "fit"
ask = "package"
hold = [["ward", "blocked", 1]]

# package, handover as the base route with "ward" for "bay"

[[step]]
name = "exit"
leave = true
hold = [["ward", "turnaround", 1], ["vehicle", "working", 1], ["nurse", "free", 0], ["doctor", "free", 0]]
timer = [{ after = ["facility", "ward_reset"], then = "ward_ready" },
         { after = ["facility", "trip"], then = "returned" }]

[[step]]
name = "ward_ready"
hold = [["ward", "free", 0]]

[[level]]                                    # each level gains three draws; shown for two of the three levels
when = { vent = false, critical = true }
draw.cover = { nurse = ["facility", "nurse_not_ventilated"] }
draw.packing = { nurse = [["facility", "nurse_not_ventilated"], ["facility", "pack_points"]] }
draw.icu = { bay = 1 }                       # goes to the bay first
draw.direct = {}
draw.down = { ward = 1 }                     # and asks for a ward bed at step-down

[[level]]
when = { vent = false, critical = false }
draw.cover = { nurse = ["facility", "ward_nurse_points"] }
draw.packing = { nurse = [["facility", "ward_nurse_points"], ["facility", "pack_points"]] }
draw.icu = {}
draw.direct = { ward = 1 }                   # the right place: straight to the ward, the bay left free
draw.down = {}

[[bill]]
request = "operate"
units = { table = 1, team = 1, bay = "icu", ward = "direct", vent = "cover" }

[[bill]]
request = "step_down"
units = { ward = "down" }
```

### Facility 3: resuscitation in front

```toml
[facility]
name = "1/1/0 with resuscitation in front"
route = "resus"                              # data/routes/resus.toml

[[facility.module]]
kind = "resus"
places = 1
turnaround_min = 15                          # resus_reset

# theatre, critical_care, policy, platform as facility 1 (one bay)

[[casualty]]
id = "B"
arrives_resuscitated = false
resuscitation_min = 40                       # a casualty field the catalogue lists; no engine line
# the rest as 01_110
```

```toml
[[step]]
name = "entry"
start = ["casualty", "entry"]
ask = "resuscitate"

[[step]]
name = "resuscitate"
hold = [["resus", "working", "front"]]
timer = [{ after = ["casualty", "resus"], then = "resuscitated" }]

[[step]]
name = "resuscitated"                        # the resuscitation bay stands blocked until the table (and bay) are given
ask = "operate"
hold = [["resus", "blocked", "front"]]

[[step]]
name = "operate"                             # the base row, plus the bay turning round
hold = [["resus", "turnaround", "front"], ["table", "working", 1], ["team", "working", 1],
        ["bay", "reserved", 1], ["vent", "reserved", "cover"]]
timer = [{ after = ["casualty", "surgery"], then = "finished" },
         { after = ["facility", "resus_reset"], then = "resus_ready" }]

[[step]]
name = "resus_ready"
hold = [["resus", "free", 0]]

[[bill]]
request = "resuscitate"
units = { resus = "front" }

# each of the three levels is written twice:
#   when = { resuscitated = true,  ... }   draw.front = {}
#   when = { resuscitated = false, ... }   draw.front = { resus = 1 }
```

The base route's three levels gain `resuscitated = true` in their `when`. A casualty who arrives not resuscitated at
a facility whose route has no resuscitation then matches no level and is refused by the route, not by a line of code
(verified: "Casualty B has the figures of 0 levels; it needs exactly one").

---

## 3. Per-turn design

Every delta below is a count of code lines as `gates.code_lines` counts them, measured on a working prototype unless
marked inferred. The prototypes held every E1, E2, E3 and E4 line; they did **not** pass E8, for the reason in
section 0.

### T-a. Two tables, one team, two bays

No engine or data-table change. **Verified**: `s0_110_two_bays` with `places = 2` on the theatre plays and drains at
990. At minute 150 the team comes free and C is operated on at once on the second table while the first is in
turnaround until 180; B then waits on the bay, not the table. Delta **0**.

### T-b. Laws as general rules (R21)

- **Delete** `engine/laws.py` whole: `classify`, `request`, `holds`, `fleet`, `starting`, `done`, `moving_in`,
  `may_move`, `preparing`, `handing_on`, `leaving`, `onward`, `FREED`, `freed`, `LAWS`, `check_action` (98 lines).
- **`readback.py`** (+8):
  - `Roles`: `asks` becomes a map from step to request; `granted` goes; `timers` is added (by step, each timer the
    route gives it, including the two steps of each late pool).
  - `roles()`: three lines to fill `timers`.
  - `read_action()`: refuses an event the route has no step for; what falls due comes from `route.timers` and the
    plan's figures, not from `check_action`.
  - `join()`: the bill is read from the line the event writes (`operate/bay=1,table=1,team=1`); the request must be
    the one the route gives that step, every pool must be a pool of the plan and every amount positive.
  - `change()`: no pool twice in one event; `free` exactly when units are nought.
  - `summed()`: a drained record with any holding left is refused.
- **What is no longer checked**: that a step holds what it should, that a bill asks for what it should, and the
  content of the leaving record. R21 gives those to the pins and hand cases.
- **Net: 1,234 to 1,144 (−90), verified.** Seven tampered records were tried against the new reader: a pool
  overdrawn, a pool twice in one event, a timed event dropped, a holding never released, two grants swapped were all
  refused for the right reason. A bill consistently rewritten without the bay was refused only because the written
  barrier causes no longer matched; in general a consistent wrong bill passes, which is the R21 trade.
- **Risk to pins: none.** The reader does not write events. The risk is E8: `scripts/selfcheck.py` imports
  `check_action` and `request`. Its "timers and bills" check has nothing left to agree with and `scarce` must read
  bills from `flow.route` instead. Owner's edit, same commit.

### T-g. Staff measured, never limiting (R18). Move it here, straight after T-b.

Why here: it is the only turn that moves pins, it is independent of the reshaping turns (the same patch applied
cleanly on T-b alone and on the full stack), and every hand case written after it is simpler because no timeline has
to account for nurse points. Building the ward and two-table pins first and R18 after risks re-pinning them.

- **`data/pools.toml`**: `limits = false` on the nurse and doctor rows.
- **`contract.py`** (+2): `pool_rows` allows `limits`; `Plan.measured`, the pools so marked.
- **`allocation.py`** (0): `Bank` takes `measured`; `change` lets a measured pool go below nought; `reasons` skips it.
- **`engine.py`** (+2): `Prepared.measured`; `dispatch` grants when `bank.reasons(bill)` is empty.
- **`readback.py`** (+13): `feasible`, `held_up` and the overdraw check skip measured pools; `sums` adds `short` to
  each pool's totals; new `short()` (9 lines) integrates what was drawn above what the facility has.
- **Key decision: bills keep their staff units.** The line a casualty joins still reads `admit/doctor=15,nurse=60`;
  it is simply never held up by them. So staff are "recorded as drawn" in the record itself, and a case in which
  staff never limited keeps its events to the byte.
- **Net +17, verified.** `l1_two_bays_one_nurse` now drains at 990 and prints nurse `short = 4,050` point-minutes.
- **Pins: 19 of 41 move, 22 do not** (verified). Moved: `l1` to `l4`, `r_l01` to `r_l04` (seven of the eight
  now drain where the case expects a lock, so they fail E3 until `expect_status` is changed), `r_half`, `r_margin`, `r_w02`, `r_w05`, `r_w07`, `r_w09`,
  `r_w12`, `r_w13`, `r_w17`, `r_w20`, `r_w22`. Had the bills dropped staff, all 41 would move.
- **A consequence to accept knowingly**: after R18 the `admit` request never waits, so the table's `blocked` class
  is nought in every standard run. With R10 the table never stands blocked for a bay either; it stands *free* with a
  casualty queued and the bay named as cause (R8). See section 6 for how the page should say this.

### T-d. Facility figures by name. Do it before T-c.

T-c's "none compulsory" is only clean once a figure is something a kind brings, absent when the kind is absent.

- **`data/facility.toml`**: `turnaround = "..."` becomes `figures = { name = [field, least] }` on each kind; the
  platform and a new `[policy]` table carry theirs the same way.
- **`data/route.toml`**: six draw lines name staff figures singly instead of by index.
- **`contract.py`**: `Plan` loses `table_reset`, `bay_reset`, `settle`, `ready`, `trip`, `pack_points`, `nursing`,
  `medical` and gains `figures`; new `named()` (3 lines); `staffing()` returns a flat map by item name and leaves
  out items the facility does not give; `read_policy()` no longer builds figures; `resolve()` loses `turned`.
- **`flow.py`** (−10): `stated()` reads `world.figures`; `figure()` and `read_units()` lose the index form.
- **`readback.py`**: `figure()` reads `plan.figures`.
- N06's `gone` words (`table_reset`, `bay_reset`, `settle`, `trip`) are absent from the prototype engine. `laws.py`
  drops off N06's file list, since T-b removed it.
- **Risk to pins**: the six renamed draws. A wrong mapping changes nurse points and every pin with a non-ventilated
  casualty moves at once, so it cannot hide. E8: `selfcheck.apart` rebuilds the plan with
  `dataclasses.replace(plan, **figures)` and must follow the new shape.

### T-c. Any kinds, none compulsory, and the route travels with the facility

- **`contract.py`**: `modules()` accepts any subset of the catalogue's kinds, one module of each at most (two
  modules of one kind stay held back, as SCALING says); `count` leaves the catalogue; `pools()` skips a row whose
  module is absent; `read_facility()` reads ratios, figures and stand-ins only from kinds present; `Plan.route`;
  `resolve()` takes the facility's route, or `data/route.toml`.
- **`flow.read_route(raw)`**, **`readback.roles(raw)`**, **`engine.prepare`**: take the plan's route instead of
  opening a file (`readback` loses its own `ROUTE` constant and `Path` import).
- The prototype reads an inline table under a top-level `route` key. For the build I would put it on the facility
  (`facility.route`), accept a name or a table, and resolve a name to `data/routes/<name>.toml` in `resolve`
  (inferred: +3 lines).
- **Net for T-d and T-c together: 1,144 to 1,131 (−13), verified.** I did not prototype them apart; roughly −12 and
  −1.
- **Refusals that change**: "Expected theatre + critical_care modules" disappears. A facility with no theatre played
  by the base route is now refused by the route: "The bill for operate names no such pool: ['table', 'team']". That
  refusal is raised in `prepare`, not `resolve`, so the row in `scripts/refusals.toml` must change and
  `selfcheck.refused` must call `prepare` too.
- **A trap found**: a facility that holds a ward but names no ward route *plays*, with the ward free for the whole
  run (verified). The check "every place of the facility is used by its route" belongs in the seam (section 6).

### T-e. A ward behind the bay, with step-down

**No engine line. Verified** on the T-b + T-d + T-c prototype with the engine untouched: catalogue row, pool row,
`data/routes/ward.toml`, a facility naming it. All 41 pins still match with the ward rows in the global catalogue.
The route and the timeline are in sections 2 and 5.

What it does **not** give: a ward-level casualty taking a free ITU bay because the ward is full. See T-e2.

### T-f. Casualty fields from a table, then resuscitation in front

- **`data/facility.toml`**: `[[field]]` rows; `over` on each `[[need]]`. **`data/pools.toml`**: `ventilated` goes.
  **`data/route.toml`**: `resuscitated = true` added to each level's `when`.
- **`contract.py`**: `Person` becomes `id, type, entry, priority, figures`; new `own()` (9 lines) reads a casualty's
  stated figures from the rows; `read_casualties()` builds its field list from the table.
- **Three refusals leave the code**, because they name `vent`, `critical` and `repeat` (my first prototype tripped
  E7 on `"vent"`, which is how I found this). They become general rules:
  - "needs upstream resuscitation": the route has no level for that casualty.
  - "unsupported ventilation": new rule in `flow.bills`, a request may not ask for more of a pool than the facility
    has in all ("The request operate asks for more than the facility has of ['vent']"). This closes debt R3's
    `ventilated` field as a side effect.
  - "local return unsupported": new rule in `flow.owing`, nothing still owed may be negative. The half of the old
    rule that said a return may not fall due after critical care ends is **dropped**; the owner should say whether
    it matters before return to theatre is built.
- **`flow.py`**, **`readback.py`**: `vars(j)` becomes `j.figures` (three places).
- **Net: 1,131 to 1,127 (−4), verified**; one line needs wrapping, so call it −3.
- **Then resuscitation in front: no engine line. Verified.** B and C arrive not resuscitated; the resuscitation bay
  prints 60 working, 735 blocked, 30 turnaround; C queues for it with B named as the holder, first working then
  blocked.
- **Risk to pins**: none seen. The risk is that refusal wording changes ("ventilation flag" becomes "vent needs true
  or false") and that an unknown casualty field is still refused by `schema` ("unsupported ['transfusion_min']"),
  which is the behaviour wanted.

### T-e2 (new, optional). A better place stands in when the right one is full

Inferred, not built. A casualty may match more than one level, in rung order. The engine compiles one route per
rung, the casualty joins the line of each rung's bill at the first request where they differ, the first that can be
met in rung order is granted, and the casualty is taken off the others and follows that rung's route from then on.
The event's `join` lists the lines; with one rung it is the string written today, so existing pins hold.
Estimate **+35** (flow 6, engine 15, readback 14). It needs its own hand case: ward full, bay free, a ward-level
casualty arrives.

### Order

| As planned | As I would run it | Why |
|---|---|---|
| T-a | T-a | Runs today. |
| T-b | T-b | Frees 90 lines and removes the code that refuses every route edit. |
| T-c | **T-g** | The one pin-moving turn, done once, before any new pin is made. |
| T-d | **T-d** | Figures as a map first. |
| T-e | **T-c**, with the route on the facility | The missing piece; then kinds are optional for free. |
| T-f | T-e | Data only. |
| T-g | T-f, then resus | Data only after the field table. |
| | T-e2 | Only if the owner's ward case needs rung 2 live. |

Do not merge T-d and T-c: they share functions, but T-d is checked by renamed draws and T-c by changed refusals, and
a failure is easier to place when they are apart.

---

## 4. Line budget

| After | Net | Engine lines | Basis |
|---|---:|---:|---|
| R22 (start) | | 1,234 | counted |
| T-a | 0 | 1,234 | verified |
| T-b | −90 | 1,144 | verified |
| T-g | +17 | 1,161 | verified (on T-b alone, and again on the full stack) |
| T-d | −12 | 1,149 | verified together with T-c |
| T-c, route on the facility | −1 | 1,148 | verified together with T-d |
| T-e | 0 | 1,148 | verified |
| T-f | −3 | 1,145 | verified |
| resus | 0 | 1,145 | verified |
| *allowance for a builder less terse than a prototype, and the named-route lookup* | +30 | 1,175 | judgement |
| T-e2, if built | +35 | 1,210 | inferred |

**1,300 holds**, with 155 lines spare after T-f and about 90 after everything I can foresee. Nothing needs cutting
and the ceiling should not be raised.

If it ever does come under pressure, the single cheapest cut is `resume` and `restore`: the two verbs in
`__main__.py`, the saved-state branch of `_Clock.__init__`, the checks in `execute` and the restore loop in `Bank`,
about 50 lines. A case replays from its input in under a second, and HC-5 already promises the same record.

---

## 5. Step-down and "the right place before a better one"

### How it is written

Three ideas, all in the route table of section 2:

1. **The place a casualty is going to is reserved before surgery, whichever place that is.** `operate` holds
   `["bay", "reserved", "icu"]` and `["ward", "reserved", "direct"]`. A casualty's level gives one of those draws a
   unit and the other nothing, and a holding of nought units is left out. So a ward-level casualty reserves a ward
   bed and leaves the bay free (rung 1), and R10 holds for both.
2. **Step-down is a request.** After `step_down_after_min` in the bay the casualty reaches `stable`: the bay goes
   to `blocked` and the casualty asks `step_down`, whose bill is one ward bed. When it is granted the bay goes to
   turnaround, the ward bed to working and the ventilator is given back.
3. **Leaving is from the ward.** `fit`, `package`, `handover` and `exit` name the ward where the base route names
   the bay.

### What blocking looks like when the ward is full (verified)

One table, one bay, one ward bed. W is ward-level and slow to package; A and C need critical care.

| Minute | What the record writes |
|---:|---|
| 0 | W: table and team working, **ward reserved**. The bay is untouched. |
| 60 | W admitted to the ward. |
| 90 | A: table and team working, bay and ventilator reserved. |
| 190 | A admitted to the bay. |
| 200 | C arrives and joins `operate/bay=1,table=1,team=1`. Causes: bay, held by A (working); table in turnaround until 220. |
| 310 | A is fit to step down. **Bay blocked.** A joins `step_down/ward=1`. Cause: ward, held by W (working). C's cause now reads: bay, held by A (**blocked**). |
| 1,035 | W leaves. Ward in turnaround; A's cause reads: ward, held by W (turnaround). |
| 1,055 | Ward free. A steps down: bay to turnaround, ward working, ventilator free. |
| 1,085 | Bay free. C is operated on, 885 minutes after arriving. |

The bay's account for the run: 240 working, 200 reserved, **815 blocked**, 60 turnaround.

Read the chain backwards from C: C waits for the bay; the bay is blocked by A; A waits for the ward; the ward is
held by W. Each link is a `barrier` event with the holder and its class, so the page can print the chain without
reasoning of its own.

**The table does not print as blocked.** From 220 to 1,085 it is free with C waiting. That is R8 and R10 working as
ruled: surgery does not start without a bay, so nothing is ever on the table waiting for one. If the owner's phrase
"a table stands blocked because no ITU bay is free" is meant literally, it contradicts R8; I have designed to R8.

### What this does not do

- **Rung 2 is static only.** Where a facility has no ward at all, `stands_in_for = ["ward"]` puts ward-level
  casualties in the bay, as today. Where it has a ward that is *full*, the ward-level casualty waits for the ward
  even if a bay is free. That is "blocked", which HC-12 allows only after "a better place standing in". Closing it
  is T-e2.
- **No-op events.** The ward-level casualty still passes `stable`, `step_down` and `bay_ready`, each written with no
  changes (and a line named `step_down/`). Harmless to rows and totals; the page should hide events that change
  nothing, and whoever writes the hand case should expect them in the record.
- **The step-down figure is the facility's.** `step_down_after_min` sits on the ward kind because T-e comes before
  T-f. After T-f it could be a casualty's own draw at the door, which is the more honest reading of HC-6.
- **Leaving from the bay before step-down** (a platform ready first) is a race between two timers and cannot be
  written. Not asked for; noted so nobody discovers it mid-turn.

---

## 6. Seam for the UI

### What exists today (all callable, all verified in use by my scratch driver)

| Need | Call | Returns |
|---|---|---|
| Fill unstated settings | `engine.case.fill(raw, assumptions)` | `raw`, completed in place |
| Validate | `engine.contract.resolve(raw)` then `engine.engine.prepare(plan)` | a plan, or `ValueError` with one message |
| Run | `engine.case.play(raw)` | the record: `input`, `until`, `events`, `state` |
| Account | `engine.readback.inspect(record, digest(record))` | `totals` by pool and class, `intervals`, `people`, `waits`, `pressure`, `status` |
| Text | `engine.__main__.summary(report)` | the printed table |

The Streamlit viewer uses none of this: it reads a saved record through `scripts/journal.py` and takes capacities
from `kit.toml`.

### What to add: one thin module outside the engine

Nothing in `engine/`. A module such as `app/laydown.py` (about 80 lines, not counted):

```python
def check(case: dict) -> list[str]:
    """Every reason this laydown cannot be played, in a planner's words; empty when it can."""

def run(case: dict) -> dict:
    """The record of the case, played to its last event and read back."""

def account(record: dict) -> dict:
    """By resource: capacity, minutes working, reserved, blocked, in turnaround, free and short, each as a share;
    minutes free while a casualty waited for it, by cause; and the chain of causes at any minute."""
```

- `check` fills assumptions, calls `resolve` **and** `prepare` (section 1, point 5), and adds the advisory checks
  that do not belong in the engine: every place of the facility is used by its route; every pool the route names is
  given by the facility. It turns the engine's one-at-a-time `ValueError` into a sentence
  ("The route `ward` asks for a ward bed; this facility has no ward"). It needs a casualty list: validate a facility
  with the stream about to be played.
- `account` should add one derived column the engine does not and should not hold: **free while wanted**. For each
  resource, the minutes it stood free while the head of a line that bills it was held up by something else, with
  that something named. Without it, after R18 a planner reads "table 85% free" where the truth is "table idle for
  want of a bay". It is computed from `pressure` and `intervals`, so HC-4 is kept.
- The split of a place's occupied time into "needed exactly this" and "needed less" (SCALING stage 4) is also
  here: `intervals` joined to each casualty's level of care from `record["input"]`.
- A **route composer** (pick kinds, get a route table) belongs here too when it is wanted. Routes for k optional
  places are 2^k files if written by hand.

---

## 7. Three risks I would bet on, and how to falsify the design early

1. **The self-checks, not the engine, stop the build.** `scripts/selfcheck.py` imports `check_action`, `request`,
   `Plan`, `Person`, `Chart`, `read_route` and `route`, and rebuilds plans field by field. T-b, T-d, T-c and T-f
   each break it; the loop may not edit it; two blocked turns write HALT. Verified for T-b (48 of 48 E8 lines fail
   on import; nothing else fails). The prototypes were therefore never held by E8: "rows reversed", "opened",
   "restore" and "arrivals" are **unverified** on them.
2. **The ward case as worded needs a mechanism the route cannot express.** `s3_110_ward` says "the right place is
   taken before a better place". If its timeline has a ward-level casualty going to a free bay because the ward is
   full, T-e is not data-only and costs about 35 lines.
3. **Routes do not compose.** Three facilities are three route files sharing most rows, levels double with each
   independent attribute, and a planner cannot be asked to write holdings. The engine is fine; the claim
   "user-designed" will rest on a composer that does not exist.

### The cheap experiment to run first

Before T-b is started for real, in a throwaway copy:

1. Apply `prototype/Tb_laws_general.engine.diff` and `prototype/Td_Tc_figures_kinds_route.*.diff`.
2. Run `python3 scripts/evaluate.py`. Expect every E1 to E4 line to pass and E8 to fail on import only.
3. Run `prototype/ward2.py`. Expect the table in section 5.

If step 2 moves any pin, or step 3 needs an engine edit, this design is wrong and the plan's original order should
stand. Then ask the owner one question about the ward case: with the ward full and a bay free, where does a
ward-level casualty go? The answer decides whether T-e2 exists.

### What I ran, exactly

| Experiment | Copy | Result |
|---|---|---|
| Baseline evaluator on `engine_after_r22` | `w` | 275 pass, 0 fail, 12 waiting; 1,234 lines |
| Two tables, one team, two bays | `w` | plays, drains at 990 |
| `laws.py` deleted, reader generalised | `wb` | 1,144 lines; 227 pass, 48 fail (all E8, all the import) |
| Seven tampered records against that reader | `wb` | untouched accepted; six refused |
| Ward by data, catalogue hacked globally | `ww` | plays; chain as section 5 |
| Staff measured, on `wb` | `wg` | 1,161 lines; 19 pins move, no E1 fails |
| Figures by name, any kinds, route in the case | `wc` | 1,131 lines; 0 fails outside E8 |
| Ward with its own route and figures | `wc` | plays; 41 pins still match with ward rows in the catalogue |
| Casualty fields from a table, refusals generalised | `wf` | 1,127 lines; 0 fails outside E8 |
| Resuscitation in front by data | `wf` | plays; 41 pins still match |
| Staff measured, on the full stack | `wz` | 1,144 lines; the same 19 pins move; `l1` drains, nurse short 4,050 |

Not run: E8 on any prototype; `facility.route` by name (the prototype passes the table inline); T-e2; the seam
module; T06 and T07, which sit between these turns in `turns.toml` and overlap T-f where `ventilated` goes.
