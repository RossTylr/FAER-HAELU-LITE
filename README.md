# HAELU-lite build kit

22 December 2026.

This kit turns the HAELU-lite design into something a coding agent can build one turn at a time, with a fixed
evaluator deciding what counts as built. It contains the plan, the hand cases, the evaluator and modularity gates, a
builder and a reviewer for Claude Code, a Streamlit viewer, and the data produced by the design work.

**It does not contain the engine.** The 982-line engine built on 18 December was not available when the kit was
assembled. Step 1 of [BUILD.md](BUILD.md) brings it in. Until then the kit runs against a stand-in so that every
part can be seen working. The stand-in plays one casualty alone and proves the kit, not the product.

## What HAELU-lite is

A planner writes a short file describing one treatment facility. HAELU-lite plays it against a stream of casualties
and shows how each resource spent its time: working, blocked, reserved, in turnaround or free. It never chooses the
facility and never says what happens to a patient.

## See it work in two minutes

```sh
python3 scripts/evaluate.py          # the evaluator, on the stand-in
python3 scripts/next.py              # the next turn, and whether the loop may start it
python3 scripts/gates.py --selftest  # the modularity gates passing, then each one failing on a planted break
python3 -m pytest tests -q           # the kit's own tests (needs pytest)
python3 viewer/page.py viewer/records/01_110_A_standin.json --out page.html   # a run record as one page, no server

pip install -r viewer/requirements.txt
streamlit run viewer/app.py          # the run record as a Gantt, with the hand case's plan beneath it
```

Python 3.11 or later. The scripts and the page viewer use the standard library only; the Streamlit viewer needs
Streamlit and Plotly.

## How it is built

Read [BUILD.md](BUILD.md). In short: the owner writes a hand case, the loop builds one turn against it, the evaluator
decides, a fresh reviewer attacks, the ledger records, and the turn is committed. `turns.toml` is the plan.

## What is in the box

| Path | What it is |
|---|---|
| `BUILD.md` | Build instructions: numbered requirements, each with a command that checks it |
| `AGENTS.md`, `CLAUDE.md`, `HARNESS.md` | The rules the agents work under, and why the loop is shaped as it is |
| `turns.toml` | The plan: ten ordered turns |
| `cases/` | Hand cases 01 and 02, and two same-engine stubs for the owner to write |
| `scripts/` | `evaluate.py`, `gates.py`, `journal.py`, `next.py`, `ledger.py`; `selfcheck.py`, the self-checks the evaluator runs as E8, and `refusals.toml`, what they require the engine to refuse; `long_functions.txt`, the functions over 40 lines E9 holds |
| `.claude/` | `builder` and `skeptic` agents; `/build-next` and `/skeptic` |
| `viewer/` | Streamlit viewer (`app.py`) and its two figures (`gantt.py`); the page viewer (`page.py`), which writes a run record as one self-contained page |
| `seed/` | State model, seven deep patient types, the route tables extracted from the hard-coded route, three facility files |
| `reference/` | The stand-in engine and extraction proof, the throwaway benches, and the concept documents. Not product |

## What is and is not established

- The evaluator, gates, ledger, next-turn logic and viewer run and are tested (`tests/`).
- The route extraction in `reference/standin/` reproduces a transcription of the engine's route on 9,216 input
  combinations. The transcription is of one file; the real engine's other files were not seen.
- Nothing here has been run against the real engine. Step 2 of BUILD.md is where that starts.
- Every clinical number in `seed/` and `cases/` is a planning placeholder, marked M (MYRDDIN cell), N (MYRDDIN
  narrative) or P (planner placeholder).
- The gates do not look for locks, do not cover staff that block patients, and do not cover routing between two
  modules of the same kind. With every gate passing, the honest claim is "modular for fully resourced bays".
