# Harness

How turns get built. Modelled on the ml-algorithms-labs harness (builder, reviewer, gates, ledger, halt), with three
differences that follow from building a simulator instead of notebooks.

| | ml-algorithms-labs | HAELU-lite |
|---|---|---|
| The plan | `curriculum.yaml` | `turns.toml` |
| The unit | one notebook | one turn: one mechanism, or one thing moved into data |
| The verdict | `validate.py`, gates G1 to G16 | `evaluate.py`, checks E1 to E6; `gates.py`, M1 to M5 and the ratchet |
| The specification | the manifest's pre-registered experiments | hand cases the owner writes before any code |
| What stops a run | `learn/HALT` after two BLOCKED | the same, and a turn that is not ready |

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
without a one-line waiver from the owner in `ratchet.json`.

**D-7. A failed attempt is a result.** BLOCKED is committed and recorded exactly as BUILT is.

**D-8. Recurring findings become one line** in AGENTS.md or `builder.md`, decided by the owner after a run, never by
the loop.

## Prompts

| Prompt | Effect |
|---|---|
| `/build-next` | one turn through the full loop |
| `/build-next N` | N turns; stops at a turn that is not ready, or at `learn/HALT` |
| `/skeptic T03` | the reviewer alone, on any turn including one edited by hand |

If a fourth kind of prompt becomes necessary, the need belongs in `turns.toml` or AGENTS.md, not in a prompt.
