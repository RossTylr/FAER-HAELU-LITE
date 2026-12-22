# Build instructions

Each requirement below has one command that checks it. A requirement is met when the command says so, not when a
document says so. Requirements B1 to B7 are the owner's, done once. After that the loop builds turns.

## Part 1. Set up (the owner, once)

| Req | Requirement | Check |
|---|---|---|
| **B1** | The kit runs as delivered | `python3 scripts/evaluate.py` ends `4 pass, 0 fail, 7 waiting for the owner` |
| **B2** | The kit is a git repository | `git init && git add -A && git commit -m "kit as delivered"`; `git status` is clean |
| **B3** | The real engine is under `engine/` | `ls engine/*.py` lists its files. Copy the package in (for the 18 December engine: the contents of `haelu_lite/`). If it must keep its own folder name, make `engine` a symbolic link to it |
| **B4** | `kit.toml` runs the real engine | Set `[engine] run` to the command that runs one case and writes its record, set `stand_in = false`, and check `[names]` maps your hand-case resource names to the engine's pool names. `python3 scripts/evaluate.py` then prints no `NOTE` about the stand-in |
| **B5** | The record is readable | `python3 scripts/evaluate.py --cases 01_110` shows `01_110[A]` with 13 of 13 planned rows found. If it cannot read the record, the engine wraps its events differently: change `load_events` in `scripts/journal.py` only |
| **B6** | Today's behaviour is pinned | `python3 scripts/evaluate.py --pin 01_110` (and any other case that passes). Commit the `.pin.json` files. From now on E2 fails if behaviour moves |
| **B7** | Turn T00 is recorded | `python3 scripts/ledger.py add --turn T00 --verdict ACCEPTED --by human`; `python3 scripts/next.py` now shows T01 |

Two things to do before B6, because they change what gets pinned:

1. **Write the expected rows** for casualties B and C in `cases/01_110.toml` and the three blocks of
   `cases/02_held.toml`. Rows are `[resource, units, from, to, class]`.
2. **Rule on the open decisions** that change those rows: whether time held on the table after surgery counts as care
   received, and whether both anaesthetists are inside the surgical team. They are listed in
   `reference/docs/haelu-lite-concept-2026-12-15.md`, sections 9, 13 and 14.

`cp .claude/settings.local.example.json .claude/settings.local.json` lets the loop run its own commands without asking
each time. Read it first; it allows `git commit`.

## Part 2. Arm the modularity gates (the owner, when the route is data)

The gates expect `engine/`, `data/`, `cases/` and an owner-written `ratchet.json`. They are not armed as delivered,
because on today's engine they would fail: the route names its resources in code and no same-engine case exists.

| Req | Requirement | Check |
|---|---|---|
| **M0** | The gates themselves work | `python3 scripts/gates.py --selftest` ends `SELFTEST PASSED` |
| **M1** | Engine code contains no word the data names | `python3 scripts/gates.py .` line M1 |
| **M2** | Data is inert TOML or JSON | line M2 |
| **M3** | A new data file lands with the engine untouched | line M3 |
| **M4** | The same engine gives the owner's expected figures for a facility it was not built around | line M4; needs a case with `kind = "same_engine"` (stubs: the six `cases/s*.toml` files) |
| **M5** | The checker imports nothing from the scheduler | line M5 |
| **R** | Modularity may not get worse | line R; figures in `ratchet.json` |

Arm them after turn T05 with `python3 scripts/gates.py . --record`. That writes today's figures to `ratchet.json`;
from then on `evaluate.py` runs the gates as check E6 and a change that worsens a figure fails. The only way through is
a one-line waiver you add to `ratchet.json`. The loop is denied `--record`.

Earlier is fine if you want the tripwire sooner: recording on the unextracted engine fixes the current count of names
in code as the ceiling, and each extraction turn then has to bring it down.

## Part 3. Build (the loop)

In Claude Code, from the repository root:

```
/build-next          one turn
/build-next 3        three turns, stopping early at a turn that is not ready or at learn/HALT
/skeptic T03         the reviewer alone
```

| Req | Requirement | Check |
|---|---|---|
| **L1** | A turn is BUILT only when the evaluator says so | `python3 scripts/evaluate.py --building <id>` shows no FAIL; the turn's lines show PASS |
| **L2** | Behaviour-identical turns do not move the record | E2 lines all PASS |
| **L3** | Every attempt is recorded, including failures | `python3 scripts/ledger.py summary` |
| **L4** | The loop cannot change the evaluator, the cases or the plan | `.claude/settings.json` denies those edits; the skeptic's TAMPER check reads the diff |
| **L5** | The loop stops for the owner | `python3 scripts/next.py` prints `ready: False` and what it is waiting on |

The order in `turns.toml`:

| Turn | What it does | Rule |
|---|---|---|
| T00 | Bring the engine in and pin it (the owner, Part 1) | identical |
| T01 to T05 | Move the hard-coded route into data: sequence and timers; place holdings; staff draws; bills; leaving record | identical |
| N01 to N07 | Take every pool, step, module kind and facility figure out of the rest of the engine: route code, scheduler, reader and report, input contract, laws | identical, and line E7 |
| T06 | A platform says what it brings | case 02, on-time blocks |
| T07 | Care keeps counting while a patient waits to leave | case 02, held block |
| T08 | Most needed first | cases 03, 04 |
| T09 | A place once given is kept | cases 05, 06 |
| T10 | Reservation against priority | case 07, after your ruling |
| T11 | Same engine: the 1/1/0 with two ITU bays | case S0 |
| T12 | Same engine: a ward added | case S3 |
| T13 | Same engine: two tables, one team | case S2 |
| T14 | Same engine: the table removed (Role 1+) | case S1 |
| T15 | Same engine: resuscitation in front | case S4 |
| T16 | Same engine: your own layout | case S5 |

T01 to T05 were done once on a transcription of the route (`reference/standin/extract.py`, `tables.json`): five
steps, each identical on 9,216 input combinations. That is a worked example for the builder, not a substitute for
doing it on the real engine against the pins. `seed/route-tables-extracted.json` is the table it ended with.

The plan is yours. Reorder it, cut it or add to it in `turns.toml`.

## Part 4. Look at a run

```sh
pip install -r viewer/requirements.txt
streamlit run viewer/app.py
```

Put run records in `viewer/records/`, or upload one in the sidebar. Choose a hand case and an expected block to draw
the owner's plan beneath the record. Filled bars are as simulated; outlined bars are as planned; a planned row with no
exact match in the record is outlined in red. The second tab shows each pool's time by class. The viewer reads files
and nothing else; it never runs the engine.

## After the turns in this kit

`SCALING.md` gives the full order of stages, what each lets you claim, and the rulings it waits on. Write the turns
for a later stage when the one before passes.

## What not to build yet

- **Staff that block patients.** Every rule tried locked when staff were lean. Run with staff assumed present, print
  what the run drew, and leave blocking by staff until the lock is closed.
- **Routing between two modules of the same kind** ("whichever ward is free"). Write a fixed split in the facility file.
- **A second node.** The leaving record is designed to become another node's arrival; nothing here joins two.

## If something goes wrong

- `learn/HALT` exists: two turns in a row were BLOCKED. Read `ledger.jsonl` and `learn/digest.md`, deal with it, then
  `python3 scripts/ledger.py clear-halt "what you did"` at a terminal. The loop cannot clear it.
- The loop says a turn is not ready: it names what it is waiting on. It is always something only you can supply.
- A pin fails on a turn that was meant to change behaviour: that is expected. Check the new record in the viewer, then
  re-pin the case yourself with `--pin`.
