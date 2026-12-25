# Building with the loop

**In one line.** The owner writes what must happen, by hand, before any code; a builder makes it happen; a fixed
evaluator decides whether it did.

**In one paragraph.** Work is cut into turns in `turns.toml`. Each turn is one mechanism, or one thing moved from
code into data. For a turn that changes behaviour the owner first writes a hand case: a small facility, a few
casualties with every draw fixed, and the rows expected. The loop then takes the first unbuilt turn, has a builder
agent build it, runs `scripts/evaluate.py`, has a fresh reviewer attack the result once, records one line in
`ledger.jsonl`, and commits. BUILT means the evaluator says so and nothing else does. The loop cannot edit the
evaluator, the cases, the plan or its own settings. The rules it works under are in `AGENTS.md`.

Each requirement below has one command that checks it. A requirement is met when the command says so, not when a
document says so.

## Why the loop is shaped as it is

**D-1. Two agents, a builder and a reviewer, and nothing else.** Each further seat is a place for process to begin
producing tasks.

**D-2. The reviewer bounds; it does not block.** PASS, or REVISE with at most three findings on the turn in hand. One
revision round. Findings that remain go in `learn/digest.md` and the commit message.

**D-3. The loop climbs one thing: owner-written hand cases passing.** It never climbs anything the simulated facility
does (utilisation, blocking, queues). An agent rewarded on those would bend the engine until the facility looked good.

**D-4. The owner writes the expected rows first.** `next.py` refuses a turn whose cases are empty. If the expected
timeline for a mechanism cannot be written by hand, that mechanism is not ready to build.

**D-5. The evaluator is fixed.** The loop cannot edit `scripts/`, `cases/`, `turns.toml`, `kit.toml`, `ratchet.json`
or `.claude/` (denied in `.claude/settings.json`). Pins and the ratchet are recorded by the owner only.

**D-6. Modularity is ratcheted, not reviewed.** `gates.py` fails any change that puts a planner's name into engine
code, lands a data file together with an engine edit, or breaks a same-engine case. The figures may only improve
without a one-line waiver from the owner in `ratchet.json`. (The ratchet is not yet recorded: see Part 2.)

**D-7. A failed attempt is a result.** BLOCKED is committed and recorded exactly as BUILT is.

**D-8. Recurring findings become one line** in `AGENTS.md` or `builder.md`, decided by the owner after a run, never by
the loop.

## Part 1. Set up (the owner, once; done on 22 December 2026)

Kept because case files and `turns.toml` cite these steps by number. Turn T00 is this part.

| Req | Requirement | Check |
|---|---|---|
| **B1** | The kit runs | `python3 scripts/evaluate.py` ends with `0 fail` |
| **B2** | The kit is a git repository | `git status` is clean |
| **B3** | The engine is under `engine/` | `ls engine/*.py` lists its files |
| **B4** | `kit.toml` runs the engine | `[engine] run` is the command that plays one case and writes its record; `stand_in = false`; `[names]` maps the hand cases' resource names to the engine's pool names |
| **B5** | The record is readable | `python3 scripts/evaluate.py --cases 01_110` shows `01_110[A]` with 13 of 13 planned rows found |
| **B6** | Today's behaviour is pinned | `python3 scripts/evaluate.py --pin <case>`; commit the `.pin.json` file. From then on E2 fails if behaviour moves |
| **B7** | Turn T00 is recorded | `python3 scripts/ledger.py add --turn T00 --verdict ACCEPTED --by human` |

`cp .claude/settings.local.example.json .claude/settings.local.json` lets the loop run its own commands without asking
each time. Read it first; it allows `git commit`.

## Part 2. Arm the modularity gates (the owner; not yet done)

The gates expect `engine/`, `data/`, `cases/` and an owner-written `ratchet.json`. Until that file exists the
evaluator prints `NOT ARMED E6` and the gates hold nothing.

| Req | Requirement | Check |
|---|---|---|
| **M0** | The gates themselves work | `python3 scripts/gates.py --selftest` ends `SELFTEST PASSED` |
| **M1** | Engine code contains no word the data names | `python3 scripts/gates.py .` line M1 |
| **M2** | Data is inert TOML or JSON | line M2 |
| **M3** | A new data file lands with the engine untouched | line M3 |
| **M4** | The same engine gives the owner's expected figures for a facility it was not built around | line M4; needs a case with `kind = "same_engine"` (the six `cases/s*.toml` files; `s0` has rows) |
| **M5** | The checker imports nothing from the scheduler | line M5 |
| **R** | Modularity may not get worse | line R; figures in `ratchet.json` |

Arm them with `python3 scripts/gates.py . --record`. That writes today's figures to `ratchet.json`; from then on
`evaluate.py` runs the gates as check E6 and a change that worsens a figure fails. The only way through is a one-line
waiver the owner adds to `ratchet.json`. The loop is denied `--record`.

## Part 3. Build (the loop)

In Claude Code, from the repository root:

```
/build-next          one turn
/build-next 3        three turns, stopping early at a turn that is not ready or at learn/HALT
/skeptic T03         the reviewer alone, on any turn including one edited by hand
```

If a fourth kind of prompt becomes necessary, the need belongs in `turns.toml` or `AGENTS.md`, not in a prompt.

| Req | Requirement | Check |
|---|---|---|
| **L1** | A turn is BUILT only when the evaluator says so | `python3 scripts/evaluate.py --building <id>` shows no FAIL; the turn's lines show PASS |
| **L2** | Behaviour-identical turns do not move the record | E2 lines all PASS |
| **L3** | Every attempt is recorded, including failures | `python3 scripts/ledger.py summary` |
| **L4** | The loop cannot change the evaluator, the cases or the plan | `.claude/settings.json` denies those edits; the skeptic's TAMPER check reads the diff |
| **L5** | The loop stops for the owner | `python3 scripts/next.py` prints `ready: False` and what it is waiting on |

The plan is the owner's. Reorder it, cut it or add to it in `turns.toml`; `scripts/next.py` takes the first turn the
ledger does not show as built. `SCALING.md` gives the order in force and what each step lets the owner claim.

### The owner's part in a turn

1. **Write the hand case** under `cases/`, with its expected rows `[resource, units, from, to, class]`, before the
   turn is run. A case may carry its own facility (R11).
2. **Add the turn** to `turns.toml`, naming the case.
3. **After a turn that moves pins** (`moves_pins = true`): read what moved, re-pin with
   `python3 scripts/evaluate.py --pin <case>`, then record it with
   `python3 scripts/ledger.py add --turn <id> --verdict REPINNED --by human`. No later turn starts before then.
4. **Close what the reviewer leaves for the owner**: the U-lines beginning "For the owner:" in `learn/digest.md`.
   The standing ones are listed as Debt in `SCALING.md`.

## Part 4. Look at a run

The planner app is the way to read a run and to design one:

```sh
pip install -r planner/requirements.txt
streamlit run planner/app.py
```

The kit's own viewer is older and smaller. It draws one run record as a Gantt with the hand case's plan beneath it,
reads files only and never runs the engine. It is kept because `tests/test_kit.py` drives it.

```sh
python3 -m engine.case cases/01_110.toml --save viewer/records/01_110.json    # play a case, save its record
python3 viewer/page.py viewer/records/01_110.json --case cases/01_110.toml --out page.html   # one page, no server
pip install -r viewer/requirements.txt
streamlit run viewer/app.py
```

Filled bars are as simulated; outlined bars are as planned; a planned row with no exact match in the record is
outlined in red.

## If something goes wrong

- `learn/HALT` exists: two turns in a row were BLOCKED. Read `ledger.jsonl` and `learn/digest.md`, deal with it, then
  `python3 scripts/ledger.py clear-halt "what you did"` at a terminal. The loop cannot clear it.
- The loop says a turn is not ready: it names what it is waiting on. It is always something only the owner can supply.
- A pin fails on a turn that was meant to change behaviour: that is expected. Check the new record, then re-pin the
  case with `--pin`.
