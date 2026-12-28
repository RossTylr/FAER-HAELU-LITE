# HAELU-lite

**In one line.** A planner describes one medical treatment facility; HAELU-lite plays it against a stream of
casualties and shows how every table, bay, ventilator, vehicle and member of staff spent its time.

**In one paragraph.** HAELU-lite is a small discrete-event simulation of a single treatment facility of the
planner's own design. The planner writes a short file: how many tables and critical care bays, how many staff, what
evacuates patients and how long things take. The engine plays that facility against a list of casualties and writes
a record of every event. Everything shown afterwards is computed from that record: for each resource, the minutes it
spent working, blocked, reserved, in turnaround or free, and for each wait, what the casualty was short of. It deals
in flow and capacity only. It never chooses or improves the facility, and it never says what happens to a patient.
Every number in it is a planning placeholder and every figure it prints is synthetic model output.

The rest of this file is the full account: what works today, how to run it, how the repository is laid out and how
it is built.

## What works today (28 December 2026)

| Part | State |
|---|---|
| The engine (`engine/`, 1,216 lines of Python, standard library only) | Plays one facility: one platform pool, and at most one theatre, one critical care module and one ward, none of these three compulsory. A casualty whose route asks for what the facility does not have is refused by name. A facility may carry its own route, written in its file or named from `data/routes/`, as one with a ward must; with none it is played by `data/route.toml`, which never uses a ward. One that holds a kind of place its route takes nobody to is refused, and the kind is named. Which modules it has, how many places and staff, and its route are changed by data alone. Every queue is ordered by clinical priority, then by time of asking. Nurses and doctors are measured: what is drawn of them is recorded, beyond those present if it comes to that, and nobody waits for them. Lean staff no longer lock a run, and the app says how far short of staff it was |
| The planner app (`planner/`, Streamlit) | Four screens: read a run; design a facility by counts; write or draw a casualty stream; compare two or three designs against the same casualties. A design has a theatre and critical care, with a ward or without; the app chooses the route that plays it from the places it has, and says which |
| The checks (`scripts/`, `tests/`) | 335 evaluator lines pass, none fail, 8 wait for cases I have not yet written. 41 inputs are pinned event by event |
| Not yet built | A facility with resuscitation in front; a route in `data/` for a facility without a theatre or critical care, which is played, by the engine and in the app, only if its own file writes a route out; patient types; many runs; a second node |

## Run it

Python 3.11 or later. The engine and the scripts need nothing beyond the standard library. The app and the tests need
Streamlit, Plotly and pytest.

```sh
# the planner app
pip install -r planner/requirements.txt
streamlit run planner/app.py

# play one case from the command line and read it as a single page, no server
python3 -m engine.case cases/01_110.toml --save run.json
python3 viewer/page.py run.json --case cases/01_110.toml --out page.html

# check everything
python3 scripts/evaluate.py          # ends: 335 pass, 0 fail, 8 waiting for the owner
python3 -m pytest tests -q           # the build kit's own tests (several minutes)
python3 -m pytest planner/tests -q   # the app's tests
```

## How it works

1. **A case** (`cases/*.toml`) holds a facility, a policy and a list of casualties with every draw fixed. A hand case
   also holds the rows I expect, written before any code.
2. **The engine** (`engine/`) reads the case and the tables in `data/` (the route a casualty follows where the
   facility carries none of its own, any it may name, the pools it gives, the fields its file may carry) and writes a
   record: a list of events, each with its minute, its casualty and what it took or released. The engine's code is meant to name no pool, place or step, those being data; `contract.py` still carries some such names, which is a known debt.
3. **The reader** (`engine/readback.py`, `scripts/journal.py`) turns the record into rows: resource, units, from, to,
   state. Nothing a planner sees comes from inside the engine.
4. **The app** (`planner/`) runs the engine in-process, draws the rows as lanes, sums them into an account in
   unit-minutes that must balance for every resource, and names the chain of causes behind any block.

## What it will not do

- Choose, rank or recommend a facility.
- State a clinical outcome, a survival figure or a time standard. A wait is flow in a model, not a clinical result.
- Ration care. There is no expectant category and no patient is moved out of a place for another. When the facility
  is overwhelmed the model shows blocking and waiting and says capacity is exceeded; it does not model what would
  then be done.

## Layout

| Path | What it is |
|---|---|
| `engine/` | The engine. Standard library only |
| `data/` | What the engine reads besides the case: `facility.toml`, `pools.toml`, `route.toml`, `assumptions.toml`, and the routes a facility may name, in `routes/` (one so far, `ward.toml`) |
| `cases/` | The inputs, and for most of them a pin of the record they must give (see below) |
| `planner/` | The planner app and its tests |
| `viewer/` | An older, smaller viewer of one run record. Kept because the kit's tests drive it |
| `scripts/` | The fixed evaluator (`evaluate.py`), the modularity gates, the ledger and the next-turn logic |
| `tests/` | The tests of those scripts |
| `turns.toml`, `kit.toml`, `ledger.jsonl`, `learn/digest.md` | The plan, the kit's settings, one line per build attempt, and every reviewer finding |
| `.claude/` | The builder and reviewer agents and the two prompts that run them |
| `AGENTS.md` | The rulebook: the hard constraints and my rulings in force, by subject |
| `BUILD.md` | How a turn is built, and why the loop is shaped as it is |
| `SCALING.md` | The order of work, what is built, what is parked, what may be claimed, and the debt |
| `design/` | Design papers of 24 December 2026 for the app and for opening the engine to any laydown |
| `reference/` | Not product and never imported: a stand-in engine the kit's tests run, throwaway benches, seed data from the design work, the concept documents, and the superseded rulebook and plan |

### The cases, by name

| Prefix | Count | What they are | Held by |
|---|---|---|---|
| `01_` to `13_` | 13 | Hand cases: the specification. `02_held` has no expected rows yet; `12_` and `13_`, the ward, are signed in principle | expected rows; `01_110` is also pinned |
| `s0_` to `s5_` | 6 | The 1/1/0 modified by data alone. Only `s0_110_two_bays` has rows | expected rows |
| `l1_` to `l4_` | 4 | Two bays and one nurse, the last arrival on either side of the minute that decided whether the run locked while staff limited. Since staff are measured (R18) all four drain | final status and pin |
| `r_w01` to `r_w24` | 24 | Generated inputs, pinned to widen what "behaviour did not change" means. Not specification | pin |
| `r_l01` to `r_l04` | 4 | Generated inputs that locked on nurse points while staff limited, and drain now | final status and pin |
| `r_age`, `r_alone`, `r_delay`, `r_half`, `r_longer`, `r_margin`, `r_supported`, `r_o01` | 8 | The engine's own first examples and one reordering, pinned | pin |

## How it is built

I am the only developer. The engine was first built on 18 December 2026 and brought in unchanged; since 22 December
it has been built one turn at a time by a coding agent under a loop that I do not let mark its own work. I write the expected timeline by hand, the
agent builds, a fixed evaluator decides, a second agent that has not seen the build attacks it once, and every
attempt, passed or failed, is one line in `ledger.jsonl`. The agents cannot edit the evaluator, the cases or the
plan. `BUILD.md` is the full account and `AGENTS.md` the rules.

## What is and is not established

- The evaluator, gates, ledger, next-turn logic and viewer run and are tested. The app has its own tests, one of
  which holds the account's balance on every case the engine plays.
- The pins show that behaviour has not moved since the engine was brought in, except where a turn moved it on
  purpose. They do not show that the behaviour is right; only the hand cases speak to that, and there are few.
- The modularity gates are written and tested but not armed, and their own count of data words still written in
  engine code is not nought (`SCALING.md`, sections 3 and 6).
- Every clinical number in `cases/` and `reference/seed/` is a planning placeholder, marked M (a cell of a planning
  workbook), N (its narrative) or P (planner placeholder). None is a clinical standard.
- Nothing here has been validated against a real facility, exercise or casualty data.

## Status

Work in progress by one person; not for operational use. No licence file is included yet, so no permission to reuse
is granted beyond reading.
