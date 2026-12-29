# Building with the loop

**In one line.** The owner writes what must happen, by hand, before any code; a builder makes it happen; a fixed
evaluator decides whether it did.

**In one paragraph.** Work is cut into turns in `turns.toml`. Each turn is one mechanism, or one thing moved from
code into data. For a turn that changes behaviour the owner first writes a hand case: a small facility, a few
casualties with every draw fixed, and the rows expected. The loop then takes the first unbuilt turn, has a builder
agent build it, runs `scripts/evaluate.py`, has a fresh reviewer attack the result (and another, after a revision),
records one line in `ledger.jsonl`, and commits. BUILT means that the evaluator says so and, for a turn in `planner/`,
the app's own tests; nobody else does. The loop cannot edit the evaluator, the cases, the plan or its own settings. The
rules it works under are in `AGENTS.md`.

A requirement below is met when what checks it says so, not when a document says so.

## Why the loop is shaped as it is

**D-1. Two agents, a builder and a reviewer, and nothing else.** Each further seat is a place for process to begin
producing tasks.

**D-2. The reviewer bounds; it does not block.** PASS, or REVISE with at most three findings on the turn in hand. One
revision round. Findings that remain go in `learn/digest.md` and the commit message.

**D-3. The loop climbs one thing: owner-written hand cases passing.** It never climbs anything the simulated facility
does (utilisation, blocking, queues). An agent rewarded on those would bend the engine until the facility looked good.

**D-4. The owner writes the expected rows first.** `next.py` refuses a turn whose cases are empty. If the expected
timeline for a mechanism cannot be written by hand, that mechanism is not ready to build.

**D-5. The evaluator is fixed.** The loop cannot edit `scripts/`, `cases/`, `turns.toml`, `kit.toml` or `.claude/`
(denied in `.claude/settings.json`). A pin, an ACCEPTED turn and a cleared halt are refused without a terminal, which the
loop does not have.

**D-6. What can be held is held; the rest is reviewed.** The evaluator holds that data is inert and that the reader
stands apart from the scheduler (E6), and that the words a turn lists stay out of the files it lists (E7). Any other
planner's name in engine code is the reviewer's to find. (A ratchet over every word the data names was written, never
armed, and removed on 28 December 2026: it could not tell a table's own field names from a planner's words.)

**D-7. A failed attempt is a result.** BLOCKED is committed and recorded exactly as BUILT is.

**D-8. Recurring findings become one line** in `AGENTS.md` or `builder.md`, decided by the owner after a run, never by
the loop.

## Build

In Claude Code, from the repository root:

```
/build-next          one turn
/build-next 3        three turns, stopping early at a turn that is not ready or moved pins, or at learn/HALT
/skeptic T03         the reviewer alone, on any turn including one edited by hand
```

If a fourth kind of prompt becomes necessary, the need belongs in `turns.toml` or `AGENTS.md`, not in a prompt.

| Req | Requirement | Check |
|---|---|---|
| **L1** | A turn is BUILT only when the evaluator says so | `python3 scripts/evaluate.py --building <id>` shows no FAIL; the turn's lines show PASS |
| **L2** | Behaviour-identical turns do not move the record | E2 lines all PASS |
| **L3** | Every attempt is recorded, including failures | `python3 scripts/ledger.py summary` |
| **L4** | The loop cannot change the evaluator, the cases or the plan | `.claude/settings.json` denies those edits; the skeptic's TAMPER check reads the diff |
| **L5** | The loop stops for the owner | `python3 scripts/next.py` prints `ready: False` and what it is waiting on; after "pins moved" the loop itself says so |

`cp .claude/settings.local.example.json .claude/settings.local.json` lets the loop run most of its own commands without
asking each time; it still asks before it removes or copies a folder. Read it first: it allows `git commit`.

The plan is the owner's. Reorder it, cut it or add to it in `turns.toml`; `scripts/next.py` takes the first turn the
ledger does not show as built, but one that has moved pins before any other. `SCALING.md` gives the order in force and what
each step lets the owner claim.

### The owner's part in a turn

1. **Write the hand case** under `cases/`, with its expected rows `[resource, units, from, to, class]`, before the
   turn is run. A case carries its own facility (R11); one that gives the name of a file is not played.
2. **Add the turn** to `turns.toml`, naming the case, before its rows or with them: a case that no turn names is played at
   once. One that only an unbuilt turn names waits until that turn is in hand, so its rows may be written well ahead. If it
   is pinned, its pin holds meanwhile. Commit both, and any other work of your own, before the loop is run: it commits all
   that it finds in the tree with the turn, and what it commits goes if you refuse the turn (step 4).
3. **Pin what is to stay as it is**: `python3 scripts/evaluate.py --pin <case>` at a terminal, and commit the `.pin.json`
   file. From then on line E2 fails if a row or an event of it moves. (Case files call this step B6.)
4. **After a turn that moves pins** (`moves_pins = true`): the loop records it as BLOCKED, "pins moved", and stops. No other
   turn is started before it is finished. Read what moved, pin those cases again, correct any status a case states that
   moved with them, commit, and run `/build-next` once more, which finishes the turn. If you do not accept what moved, take
   the turn's commits out again, all but what they wrote in the ledger and the digest, and run `/build-next`: it builds the
   turn afresh:
   ```sh
   git diff --stat --exit-code HEAD &&
     git revert --no-commit $(git log --format=%h --grep '^turn(<id>):') &&
     git restore --staged --worktree ledger.jsonl learn &&
     git commit -m "turn(<id>): not accepted"
   ```
   If this lists files and stops, they hold work of yours that is not committed: commit it first, but undo with `git restore`
   any pin or status you had already written for this turn. If it stops later, `git revert --abort` puts all back. After a
   conflict, where another commit has written over what the turn wrote, give `git revert` that commit's hash too, in its place
   among the turn's, newest first, and make its change again afterwards.
5. **Close what the reviewer leaves for the owner**: the U-lines beginning "For the owner:" in `learn/digest.md`.
   Those that bear on the engine or on a ruling are listed as Debt in `SCALING.md`.

## Look at a run

The planner app is the way to read a run and to design one:

```sh
pip install -r planner/requirements.txt
streamlit run planner/app.py
```

`python3 -m engine.case cases/01_110.toml --save run.json` plays one case and writes its record, without the app.

## If something goes wrong

- `learn/HALT` exists: two attempts in a row were BLOCKED. Read `ledger.jsonl` and `learn/digest.md`, deal with it, then
  `python3 scripts/ledger.py clear-halt "what you did"` at a terminal. The loop cannot clear it.
- The loop says a turn is not ready: it names what it is waiting on. It is always something only the owner can supply.
- A pin fails on a turn that was meant to change behaviour: that is expected. Check the new record, then pin the case
  again.
