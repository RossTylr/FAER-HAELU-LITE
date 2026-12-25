# HAELU-lite: repository clean-up and refinement plan

24 December 2026. Fresh-eyes review of the tracked files at HEAD (257 files, 34,249 lines), with a working
prototype of the uncontroversial part. Nothing under `engine/`, `data/`, `cases/`, `scripts/`, `tests/`, `planner/`,
`viewer/` or `.claude/`, and neither `turns.toml`, `kit.toml` nor `ledger.jsonl`, is changed by the prototype.

## 1. Verdict

The code is in better order than the paper around it. The engine, the app, the evaluator and the tests are small,
consistent and pass; I found no dead module in any of them. The documents have not kept pace with three days of
building. The README describes a kit that "does not contain the engine", which stopped being true on the first
morning, and never mentions the planner app, which is the product. `BUILD.md` still instructs the owner to do a
set-up that is done and quotes a result line (`4 pass, 0 fail, 7 waiting`) that is now `275 pass, 0 fail, 12
waiting`. `SCALING.md` is a first plan with a note on top saying it is superseded. `AGENTS.md` is a rulebook written
as a diary: two numbering schemes, a withdrawn ruling printed in full ahead of the one that withdrew it, five
rulings with no ids, a dropped turn still referred to as pending, and 45 lines of debt that every agent session
loads. None of this is hard to fix, and almost all of it is subtraction. Three things are less comfortable and are
the owner's: the loop is stopped, because `turns.toml` lists parked turns ahead of everything else and the kit's
tests name one of them; the modularity gates were never armed, and their own count of data words in engine code is
1,496 against a target of nought, so the sentence "the engine names nothing a planner names" cannot be claimed as
written; and one ledger line recorded as `by: human` says in its own text that a chat session recorded it. The
repository is otherwise safe to show: no credentials, addresses or personal details, but no licence either.

Tier A as prototyped changes seven text files, moves five, removes three and adds three. It does not make the
repository smaller (257 files before and after; 34,249 lines to 34,201). What it does is make the five root
documents true. The reduction comes in Tier B: 39 files and 3,842 lines of throwaway bench and spike, on the
owner's yes.

## 2. Inventory of every tracked file

Sizes are lines at HEAD. "Read by" is what a search of code, tests, agent files and documents found. Cases and two
folders of like files are grouped; everything else has its own row.

| Path | Files | Lines | Purpose | Read by | State | Tidy |
|---|---:|---:|---|---|---|---|
| `.claude/agents/builder.md` | 1 | 53 | Builder agent prompt | /build-next; tests/test_kit.py:409 | live; two stale lines (17, 24) | B5: owner edits |
| `.claude/agents/skeptic.md` | 1 | 65 | Reviewer agent prompt | /build-next, /skeptic; tests/test_kit.py:410 | live | keep |
| `.claude/settings.json` | 1 | 16 | Denies the loop edits to cases/, scripts/, turns.toml, kit.toml, ratchet.json, .claude/ | Claude Code | live | keep |
| `.claude/settings.local.example.json` | 1 | 19 | Example allow-list for unattended runs | the owner (BUILD.md Part 1) | live | keep |
| `.claude/skills/build-next/SKILL.md` | 1 | 36 | The loop, step by step | Claude Code | live | keep |
| `.claude/skills/skeptic/SKILL.md` | 1 | 13 | The reviewer alone | Claude Code | live | keep |
| `.gitignore` | 1 | 6 | Ignore rules | git | live | A: five entries added |
| `AGENTS.md` | 1 | 265 | Rulebook: HC-1..12, rulings, debt, layout | CLAUDE.md import; both agents; planner/stream.py comment; turns.toml comments | live but layered: see section 4 | B: rewritten in prototype |
| `BUILD.md` | 1 | 124 | Kit set-up and build instructions | scripts/next.py:59 message; turns.toml:28, :269; case headers ("BUILD.md B6") | half historical: Part 1 is done, B1 figure and turn table stale | A: rewritten, HARNESS merged in |
| `CLAUDE.md` | 1 | 7 | Pointer to AGENTS.md | Claude Code | live | keep |
| `HARNESS.md` | 1 | 46 | Why the loop is shaped as it is (D-1..D-8) | README.md:45 only | live content, stale detail (E1 to E6) | A: merged into BUILD.md, file removed |
| `README.md` | 1 | 63 | Describes the kit as delivered on 22 December, before the engine was brought in | a stranger | stale throughout: see section 3 | A: rewritten |
| `SCALING.md` | 1 | 108 | First plan of stages, with the revised order bolted on top | turns.toml:13; BUILD.md; three design papers | body superseded by its own header note | A: rewritten as the order in force; old text archived |
| `cases/0*.toml` | 8 | 1,330 | Hand cases 01 to 08 (8) | evaluate.py E1; next.py; planner (reads cases/) | live. 02_held has no rows; 01 has rows for A only; 08 was written for withdrawn R17 | keep (owner-only) |
| `cases/01_110.pin.json` | 1 | 8 | Pin of hand case 01 | evaluate.py E2 | live | never touch |
| `cases/l*.pin.json` | 4 | 16 | Their pins (4) | evaluate.py E2 | live | never touch |
| `cases/l*.toml` | 4 | 325 | Lock cases l1 to l4 (4) | evaluate.py E3 | live | keep |
| `cases/r_age.pin.json` and the seven other named pins | 8 | 32 | Their pins | evaluate.py E2 | live | never touch |
| `cases/r_age.toml` and the seven other named `r_` inputs | 8 | 684 | The 18 December engine's own examples, and r_o01 | evaluate.py E2 | live; seven carry `name = "01_110"` inside, not their file name | keep |
| `cases/r_l0*.pin.json` | 4 | 16 | Their pins (4) | evaluate.py E2 | live | never touch |
| `cases/r_l0*.toml` | 4 | 593 | Generated inputs that lock, r_l01 to r_l04 (4) | evaluate.py E2, E3 | live; headers cite scratch/owner-pack/PACK.md, not in the repository | keep |
| `cases/r_w*.pin.json` | 24 | 96 | Their pins (24) | evaluate.py E2 | live | never touch |
| `cases/r_w*.toml` | 24 | 3,960 | Generated regression inputs r_w01 to r_w24 (24) | evaluate.py E2; planner identity test | live; not specification | keep in place |
| `cases/s*.toml` | 6 | 264 | Same-engine cases s0 to s5 (6) | evaluate.py; gates.py M4; turns T11 to T16 | s0 live; s1 to s5 are stubs with no rows | keep |
| `data/assumptions.toml` | 1 | 15 | Policy defaults a hand case may leave unstated | engine/case.py | live; header cites examples/three.toml and review/DECISIONS.md, not in this repository | keep (engine data) |
| `data/facility.toml` | 1 | 103 | Module kinds and the fields a facility file may carry | engine/contract.py; planner forms | live | keep |
| `data/pools.toml` | 1 | 84 | Which field of which module gives which pool, at what scale | engine/contract.py; planner | live; `ventilated` is debt (R3) | keep |
| `data/route.toml` | 1 | 214 | The route a casualty follows: steps, timers, holdings, bills | engine/flow.py, readback.py | live | keep |
| `design/README.md` | 1 | 17 | Index of the design papers | turns.toml:215; AGENTS.md | live | A: two sentences added |
| `design/engine-any-laydown.md` | 1 | 734 | Engine design for any laydown, with a line budget per turn | AGENTS.md, SCALING.md | live (the engine line is not started); cites /home/claude/design/prototype/ diffs that are not in the repository | keep |
| `design/planner-app-architecture.md` | 1 | 620 | App module layout, state, charts, tests | turn A1..A4 mechanisms | built from; cites spike files by names that do not exist (test_spike.py, runner.py) | keep |
| `design/planner-app-ux.md` | 1 | 386 | App screens and wording | turn A1..A4 mechanisms | built from; line 3 names wireframes.html (file is planner-app-wireframes.html) | A: link fixed |
| `design/planner-app-wireframes.html` | 1 | 271 | Static wireframes | design/README.md | reference | keep |
| `design/spike/adapter.py` | 1 | 68 | Spike adapter: run the engine in-process on a case file or a raw input dict and return the run record. | design/planner-app-architecture.md (as evidence) | superseded by planner/ | B2 |
| `design/spike/check_spike.py` | 1 | 102 | pytest for the spike. Run from anywhere: python3 -m pytest spike/test_spike.py -q | design/planner-app-architecture.md (as evidence) | superseded by planner/ | B2 |
| `design/spike/edit_roundtrip.py` | 1 | 91 | Spike: edit a facility as a dict, write it to TOML, read it back, run it, and show the ledger moved. | design/planner-app-architecture.md (as evidence) | superseded by planner/ | B2 |
| `design/spike/ledger.py` | 1 | 104 | Spike ledger: a run record -> time by resource by state. Pure: no engine import, no Streamlit, no file access. | design/planner-app-architecture.md (as evidence) | superseded by planner/ | B2 |
| `design/spike/mini_app.py` | 1 | 92 | Spike page: pick a case, set the ITU bay count, run in-process, read the ledger and a lanes chart. | design/planner-app-architecture.md (as evidence) | superseded by planner/ | B2 |
| `design/spike/stream.py` | 1 | 41 | Spike stream generator: seeded, reproducible, written into the case as [[casualty]] rows plus a [stream] note | design/planner-app-architecture.md (as evidence) | superseded by planner/ | B2 |
| `design/spike/tomlout.py` | 1 | 58 | Spike TOML writer for the subset a case uses: str, int, bool, lists, tables, arrays of tables. Standard librar | design/planner-app-architecture.md (as evidence) | superseded by planner/ | B2 |
| `engine/__init__.py` | 1 | 1 | HAELU-lite. No engine side effects when reading saved evidence. | kit.toml run command; scripts/selfcheck.py; planner/run.py | live | never touch in a tidy |
| `engine/__main__.py` | 1 | 137 | Run, reopen, or resume a local experiment. Printing a report never needs the coordinator. | kit.toml run command; scripts/selfcheck.py; planner/run.py | live | never touch in a tidy |
| `engine/allocation.py` | 1 | 50 | Finite pools. Validate the entire replacement before changing any holding. | kit.toml run command; scripts/selfcheck.py; planner/run.py | live | never touch in a tidy |
| `engine/case.py` | 1 | 65 | Run one hand case to its last event and write the record. kit.toml's [engine] run calls this. | kit.toml run command; scripts/selfcheck.py; planner/run.py | live | never touch in a tidy |
| `engine/contract.py` | 1 | 290 | Resolve only the declared post-operative workflow. Reject everything else by field. | kit.toml run command; scripts/selfcheck.py; planner/run.py | live | never touch in a tidy |
| `engine/engine.py` | 1 | 153 | One event calendar. Compare the oldest eligible head of each identical request class. | kit.toml run command; scripts/selfcheck.py; planner/run.py | live | never touch in a tidy |
| `engine/flow.py` | 1 | 372 | The only workflow in this release. A timed action releases or replaces named commitments. | kit.toml run command; scripts/selfcheck.py; planner/run.py | live | never touch in a tidy |
| `engine/laws.py` | 1 | 134 | Check a recorded transition against a separate bill of required end states. | kit.toml run command; scripts/selfcheck.py; planner/run.py | live | never touch in a tidy |
| `engine/readback.py` | 1 | 304 | Read a journal, verify its claims and integrate only the written intervals. | kit.toml run command; scripts/selfcheck.py; planner/run.py | live | never touch in a tidy |
| `kit.toml` | 1 | 30 | Engine command, name map, line ceiling, viewer capacities | scripts/evaluate.py, gates.py, next.py; viewer | live | keep (owner-only) |
| `learn/.gitkeep` | 1 | 0 | Placeholder | nothing | dead (digest.md holds the folder) | A: removed |
| `learn/digest.md` | 1 | 971 | Every review round, newest first | /build-next step 7, /skeptic step 3 (append) | record; the loop appends to it by path | keep; C: split by date when it passes about 2,000 lines |
| `ledger.jsonl` | 1 | 28 | One line per attempt (28 lines) | scripts/ledger.py, next.py, evaluate.py | live, append-only | keep; line 23 noted in section 8 |
| `planner/.streamlit/config.toml` | 1 | 30 | App theme | Streamlit | live | keep |
| `planner/__init__.py` | 1 | 1 | The HAELU-lite planner app. It calls the engine as it stands and adds nothing to it. | planner pages and tests | live | keep |
| `planner/account.py` | 1 | 322 | One run's record, read as a sweep over time: who held what, who waited, and where every unit-minute went. | planner pages and tests | live | keep |
| `planner/app.py` | 1 | 24 | The HAELU-lite planner app. Run it from the repository root: | planner pages and tests | live | keep |
| `planner/catalogue.py` | 1 | 199 | The figures a planner may set, read from the tables the engine checks a facility by. Pure: tables in, forms ou | planner pages and tests | live | keep |
| `planner/chain.py` | 1 | 264 | Why something was held up: the stretches of a run that can be chosen, and the chain of causes behind each. | planner pages and tests | live | keep |
| `planner/charts.py` | 1 | 391 | One run drawn: the lanes of its places and things under the casualties who waited, and the staff drawn. | planner pages and tests | live | keep |
| `planner/compare.py` | 1 | 221 | Two or three designs, each played against the one list of casualties: what differs between their runs, in minu | planner pages and tests | live | keep |
| `planner/design.py` | 1 | 128 | A laydown and a list of casualties as the app holds them, and what may be done to one. Pure: no engine, no Str | planner pages and tests | live | keep |
| `planner/facts.py` | 1 | 161 | What one run says in plain sentences: how it ended, four facts, and what was assumed. | planner pages and tests | live | keep |
| `planner/messages.py` | 1 | 296 | What the engine refuses, told to a planner beside the engine's own words. Pure: words and an input in, words o | planner pages and tests | live | keep |
| `planner/messages.toml` | 1 | 227 | Planner-language wording of engine refusals | planner/messages.py | live | keep |
| `planner/pages/casualties.py` | 1 | 241 | Casualties: the list a laydown is played against, written row by row or drawn from what the planner asks for.  | planner/app.py | live | keep |
| `planner/pages/compare.py` | 1 | 151 | Compare: two or three laydowns against the one list of casualties in hand, and what differs between their runs | planner/app.py | live | keep |
| `planner/pages/laydown.py` | 1 | 114 | Laydown: every figure of a facility, set here by the planner, kept and opened, and whether the engine plays it | planner/app.py | live | keep |
| `planner/pages/read.py` | 1 | 144 | Read: what each resource did in one run, and why each stretch was held up. Widgets and layout only; what is sa | planner/app.py | live | keep |
| `planner/pages/shared.py` | 1 | 192 | What the pages share: widgets and layout. What they show comes from the modules beside this folder. | planner/app.py | live | keep |
| `planner/requirements.txt` | 1 | 3 | streamlit>=1.69, plotly>=7.2 | pip | live | keep |
| `planner/roster.py` | 1 | 128 | A list of casualties as a grid shows it: its columns, its cells, and back to rows. Pure: rows in, cells out. | planner pages and tests | live | keep |
| `planner/run.py` | 1 | 105 | The engine, called in this process. The one module of the app that imports it, so a reshaped engine breaks one | planner pages and tests | live | keep |
| `planner/store.py` | 1 | 388 | What is in hand in one session, and the files kept of it. The one module that touches either. | planner pages and tests | live | keep |
| `planner/stream.py` | 1 | 208 | Casualties drawn from a specification and its seed. Pure: a table in, rows out, as a case file writes them. | planner pages and tests | live | keep |
| `planner/tests/*` | 21 | 3,518 | App tests (21 files) | pytest | live | keep |
| `planner/tomlio.py` | 1 | 98 | Plain data written as TOML, and never a file. Pure: a table in, its text out. | planner pages and tests | live | keep |
| `planner/words.py` | 1 | 200 | What the app calls things. Pure: names and figures in, plain words out. | planner pages and tests | live | keep |
| `reference/bench/README.md` | 1 | 12 | Index of the benches | nothing | historical | B1 |
| `reference/bench/bench_gates.py` | 1 | 140 | Modularity gates. Each returns (passed, detail). python3 -I gates.py   (or called by run_mods.py) | nothing | historical | B1 |
| `reference/bench/chain.py` | 1 | 10 | Driver, outside the engine: the leaving records of one node become the arrivals of the next. | nothing | historical | B1 |
| `reference/bench/engine_frozen.py` | 1 | 499 | Throwaway bench, state-first round. ENGINE ONLY, standard library. It knows no clinical name: | nothing | historical | B1 |
| `reference/bench/engine_v2.py` | 1 | 512 | Throwaway bench, state-first round. ENGINE ONLY, standard library. It knows no clinical name: | nothing | historical | B1 |
| `reference/bench/frozen.sha256` | 1 | 3 | Hash of the bench engine | bench_gates.py | historical | B1 |
| `reference/bench/load_v1.py` | 1 | 36 | Loader: merges data files into one facility, catalogue and stream. Generic; holds no name from the data. | nothing | historical | B1 |
| `reference/bench/load_v2.py` | 1 | 39 | Loader: merges data files into one facility, catalogue and stream. Generic; holds no name from the data. | nothing | historical | B1 |
| `reference/bench/mods/*` | 19 | 189 | Bench additions as JSON (19 files) | reference/bench/run_mods.py | historical | B1 |
| `reference/bench/mods_run.txt` | 1 | 659 | Bench output, 659 lines | reference/docs/M_modularity_ledger.md | historical output file | B1 |
| `reference/bench/run_mods.py` | 1 | 193 | Modularity bench runner: python3 -I run_mods.py  -> mods_run.txt. Generic: it names no pool, kind or type. | nothing | historical | B1 |
| `reference/bench/run_state.py` | 1 | 298 | Runner: reproduces every number of the state-first bench into state_run.txt. python3 -I run_state.py | nothing | historical | B1 |
| `reference/bench/state.py` | 1 | 499 | Throwaway bench, state-first round. ENGINE ONLY, standard library. It knows no clinical name: | nothing | historical | B1 |
| `reference/bench/state_data.py` | 1 | 197 | DATA ONLY for state.py. Every number is a placeholder (P) unless marked M (MYRDDIN cell) or N (narrative). | nothing | historical | B1 |
| `reference/docs/F_real_engine.md` | 1 | 153 | Report: can the route move to data stepwise (19 Dec) | BUILD.md (old), standin README | historical; /home/claude paths | keep |
| `reference/docs/G_modularity_gates.md` | 1 | 141 | Report: design of the gates | nothing | historical | keep |
| `reference/docs/M_modularity_ledger.md` | 1 | 140 | Report: nine additions as data on the bench | bench README | historical; /home/claude paths | keep |
| `reference/docs/haelu-lite-concept-2026-12-15.md` | 1 | 459 | Concept document | BUILD.md:87 (old); cases cite its rulings | historical; the source of the 15 December rulings | keep |
| `reference/docs/haelu-lite-node-2026-12-15.md` | 1 | 202 | Node design | concept document | historical | keep |
| `reference/standin/README.md` | 1 | 16 | Index of the stand-in | nothing | accurate | keep |
| `reference/standin/check.py` | 1 | 46 | Checker that stays independent when the route is data. It reads the RAW data rows and the RECORD only; it neve | reference/standin/run.py only | historical | keep |
| `reference/standin/extract.py` | 1 | 55 | Extraction in five steps. Each step takes ONE more facet from data and leaves the rest to the old route() | reference/standin/run.py only | historical | keep |
| `reference/standin/flow_py_transcribed.py` | 1 | 64 | The only workflow in this release. A timed action releases or replaces named commitments. | tests/test_kit.py via run_case.py | live for the kit tests | keep |
| `reference/standin/harness.py` | 1 | 80 | Harness: makes the transcribed route() runnable and builds the REFERENCE grid. Standard library, python3 -I. | tests/test_kit.py via run_case.py | live for the kit tests | keep |
| `reference/standin/interp.py` | 1 | 40 | Generic route compiler. Reads plain data; knows no pool, no step and no stage by name. | tests/test_kit.py via run_case.py | live for the kit tests | keep |
| `reference/standin/interp_changed.py` | 1 | 47 | Generic route compiler. Reads plain data; knows no pool, no step and no stage by name. | reference/standin/run.py only | historical | keep |
| `reference/standin/route_changed.py` | 1 | 60 | flow.py route() with BOTH rule changes made the hard-coded way. Flags on the plan; OFF = today's behaviour. | reference/standin/run.py only | historical | keep |
| `reference/standin/run.py` | 1 | 182 | Reproduces every claim in F_real_engine.md. Writes run.txt. python3 -I run.py | reference/standin/run.py only | historical | keep |
| `reference/standin/run.txt` | 1 | 84 | Stand-in output | F_real_engine.md | historical output | keep with standin |
| `reference/standin/run_case.py` | 1 | 78 | STAND-IN engine, for proving the kit end to end. It is NOT the product and NOT the 982-line engine. | tests/test_kit.py via run_case.py | live for the kit tests | keep |
| `reference/standin/shapes.py` | 1 | 17 | Record shapes. The two optional fields and Route.clocks are used only by the rule changes. | tests/test_kit.py via run_case.py | live for the kit tests | keep |
| `reference/standin/sim.py` | 1 | 84 | STAND-IN executor for ONE patient (the real engine.py could not be retrieved). Generic: no pool or step names. | reference/standin/run.py only | historical | keep |
| `reference/standin/tables.json` | 1 | 458 | Route tables extracted on the stand-in | tests/test_kit.py:86; run_case.py | live for the kit tests | keep |
| `reference/standin/tables.py` | 1 | 65 | The surgical route of flow.py as plain data (dumped to tables.json by run.py). No code below the facets. | reference/standin/run.py only | historical | keep |
| `reference/standin/tables_changed.py` | 1 | 81 | The surgical route of flow.py as plain data, with both rule changes as rows. No code below the facets. | reference/standin/run.py only | historical | keep |
| `scripts/evaluate.py` | 1 | 350 | The fixed evaluator. One command, one line per check, exit 1 on any FAIL. | the loop; tests/test_kit.py | live | keep (owner-only) |
| `scripts/gates.py` | 1 | 262 | HAELU-lite modularity gates M1..M5 and the ratchet R. Standard library only (Python 3.11+ for tomllib). | the loop; tests/test_kit.py | live | keep (owner-only) |
| `scripts/journal.py` | 1 | 269 | Read a run record (journal) and a hand case; turn both into the same rows; compare them. | the loop; tests/test_kit.py | live | keep (owner-only) |
| `scripts/ledger.py` | 1 | 90 | The build ledger: one line per attempt in ledger.jsonl. A failed attempt is a result and is recorded. | the loop; tests/test_kit.py | live | keep (owner-only) |
| `scripts/long_functions.txt` | 1 | 4 | Functions over 40 lines allowed by E9: now none (comment only) | scripts/evaluate.py:75 | live, empty of entries | keep |
| `scripts/next.py` | 1 | 76 | Which turn is next, and may the loop start it? Deterministic: the first turn in turns.toml that the ledger | the loop; tests/test_kit.py | live | keep (owner-only) |
| `scripts/refusals.toml` | 1 | 98 | What the self-checks require the engine to refuse | scripts/selfcheck.py | live | keep |
| `scripts/selfcheck.py` | 1 | 439 | The self-checks on the engine for one case. One line per check, exit 1 on any FAIL. The evaluator runs this as | the loop; tests/test_kit.py | live | keep (owner-only) |
| `seed/deep-types.json` | 1 | 1,857 | Seven deep patient types | nothing | unused; material for patient types | A: to reference/seed/ |
| `seed/facilities/*` | 3 | 138 | Three facility files from the design work | nothing | unused | A: to reference/seed/ |
| `seed/route-tables-extracted.json` | 1 | 458 | Route tables | nothing | DUPLICATE: byte-identical to reference/standin/tables.json | A: removed |
| `seed/state-model.json` | 1 | 1,245 | Patient state model | nothing (learn/digest.md:697 mentions it) | unused | A: to reference/seed/ |
| `tests/test_kit.py` | 1 | 642 | 33 tests of the scripts, the viewer and the agent files | pytest | live; copies the whole repository per test; runs reference/standin; names T00 and T06 | keep (owner-only) |
| `turns.toml` | 1 | 332 | The plan: 35 turns | scripts/next.py, evaluate.py; tests/test_kit.py (T00, T06 by id) | live; 26 built, 9 not; five stale comments; N07 dropped but present | B3, B4: owner edits |
| `viewer/app.py` | 1 | 176 | HAELU-lite viewer. Reads a run record and, optionally, a hand case; draws the record as a Gantt with the | tests/test_kit.py; BUILD.md | live, frozen | keep |
| `viewer/gantt.py` | 1 | 112 | Figures for the HAELU-lite viewer. Pure functions: rows in, Plotly figure out. No Streamlit here, so the | tests/test_kit.py; BUILD.md | live, frozen | keep |
| `viewer/page.py` | 1 | 120 | Write one self-contained page for a saved run record. No server, no network, no Streamlit, no library. | tests/test_kit.py; BUILD.md | live, frozen | keep |
| `viewer/page_template.html` | 1 | 115 | Template of the one-page viewer | viewer/page.py | live | keep |
| `viewer/records/01_110_A_standin.json` | 1 | 238 | Sample record, from the STAND-IN engine | viewer/app.py glob; old README | misleading: not the engine's record | B6: replace |
| `viewer/requirements.txt` | 1 | 2 | streamlit>=1.36, plotly>=5.20 | pip | live; differs from planner/requirements.txt | keep |

By folder, at HEAD:

| Folder | Files | Lines | One-word state |
|---|---:|---:|---|
| `engine/` | 9 | 1,506 (1,234 counted as code by E5) | live |
| `data/` | 4 | 416 | live |
| `planner/` | 45 | 7,754 | live |
| `viewer/` | 6 | 762 | frozen; driven by the kit's tests |
| `scripts/` | 8 | 1,588 | live |
| `tests/` | 1 | 642 | live |
| `cases/` | 95 | 7,283 | live (54 inputs, 41 pins) |
| `design/` | 12 | 2,584 | papers live; `spike/` (7 files, 556 lines) superseded |
| `reference/` | 53 | 5,837 | `standin/` run by tests; `bench/` (32 files, 3,286 lines) read by nothing |
| `seed/` | 6 | 3,695 | read by nothing; one file a byte-identical duplicate |
| `learn/` | 2 | 971 | record, appended by the loop |
| `.claude/` | 6 | 202 | live |
| root | 10 | 1,009 | six documents, four of them stale |

Findings from the inventory:

- **Dead:** `learn/.gitkeep`; `seed/route-tables-extracted.json` (byte-identical to `reference/standin/tables.json`,
  MD5 `9a022d3e…`); `reference/bench/` whole; `design/spike/` now that `planner/` exists.
- **Not dead though it looks it:** `reference/standin/`. `tests/test_kit.py` lines 30, 43 and 86 run
  `reference/standin/run_case.py` and read `tables.json`, and `kit.toml` line 10 and `viewer/app.py` line 75 name it.
  A folder described as "never imported" is executed by the test suite. It must stay where it is until the owner
  edits that test file.
- **No dead code in the product.** Every module in `engine/`, `planner/`, `scripts/` and `viewer/` is imported or run
  by something.
- **Wrong place:** `seed/` at the root reads as live input; nothing reads it.
- **Should be ignored and is not:** `.pytest_cache/`, `*.zip` (the untracked `haelu-lite-build-kit.zip`), the
  `page.html` and `run.json` that documented commands write at the root, `.DS_Store`. `designs/` and `streams/`, which
  the app writes at the root, are a decision (Tier B).
- **Naming:** turn ids use six schemes (`T`, `N`, `R`, `H`, `A`, and `R17`/`R22` which are ruling numbers reused as
  turn ids, so "R01" is a turn and "R1" would be a ruling). Case prefixes are consistent and self-describing
  (`NN_`, `s`, `l`, `r_w`, `r_l`, `r_<word>`), except that seven `r_` files carry `name = "01_110"` inside. Document
  names are fine. None of this is worth renaming: ids are cited in the ledger, the digest, commits and case headers.
- **Things a stranger cannot resolve:** "instruction 3", "instruction 4, step 4", "instruction 6", "the unattended
  pack" and `scratch/owner-pack/PACK.md` are cited in `AGENTS.md` and 16 case files and exist nowhere in the
  repository; `data/assumptions.toml` cites `examples/three.toml` and `review/DECISIONS.md` of the 18 December
  engine; `design/engine-any-laydown.md` cites prototype diffs under `/home/claude/design/prototype/`;
  `.claude/agents/builder.md` line 24 names `engine/schema.json`, which does not exist; `ratchet.json` is named in
  ten files and has never been recorded.

## 3. Contradictions and stale statements

Line numbers are at HEAD. "True" is what I measured or read on 24 December.

| Where | Says | True |
|---|---|---|
| `README.md:9` | "**It does not contain the engine.**" | `engine/` holds nine files, 1,234 code lines; `kit.toml:6` has `stand_in = false` |
| `README.md:10` | "Until then the kit runs against a stand-in" | The evaluator runs the engine |
| `README.md:46` | "The plan: ten ordered turns" | 35 turns; 26 built |
| `README.md:47` | "Hand cases 01 and 02, and two same-engine stubs" | 54 inputs: 8 hand cases, 6 same-engine, 4 lock, 36 regression; 41 pins |
| `README.md:59` | "Nothing here has been run against the real engine." | 26 BUILT lines in the ledger, all on it |
| `README.md` whole | No mention of `planner/`, `engine/`, `data/` or `design/` | The app is the product |
| `README.md:26` | `viewer/records/01_110_A_standin.json` as the example | Runs, but shows a stand-in record of one casualty |
| `BUILD.md:10` | "ends `4 pass, 0 fail, 7 waiting for the owner`" | `275 pass, 0 fail, 12 waiting for the owner` |
| `BUILD.md:20-21` | "Write the expected rows for casualties B and C in `cases/01_110.toml`" before pinning | Never done: `01_110[B]` and `[C]` still read WAITING; the case was pinned regardless |
| `BUILD.md:40` | "stubs: the six `cases/s*.toml` files" | `s0_110_two_bays` is signed and passes |
| `BUILD.md:44` | "Arm them after turn T05" | T05 was built on 22 December; `ratchet.json` does not exist; the evaluator prints `NOT ARMED E6` |
| `BUILD.md:71-86` | Turn table T00 to T16, with T10 "after your ruling" | Lacks R01, H01 to H04, R17, R22, A1 to A4; T10 is ruled (R16) and built |
| `HARNESS.md:10` | "`evaluate.py`, checks E1 to E6" | E1 to E9 |
| `HARNESS.md:29` | "Modularity is ratcheted, not reviewed." | Not armed |
| `SCALING.md:3` and `:21` | The note: "any module kinds, with the route carried by the facility"; the body: "The engine is frozen before anything is added" | The note is in force; the body contradicts it |
| `SCALING.md:33`, `turns.toml:66` | "All 32 pins", "held by 32 pinned cases" | 41 pins |
| `SCALING.md:66-67` | "T11 (two bays) will, unless… it wants an owner's ruling before T11" | Ruled (R9); T11 built 23 December |
| `SCALING.md:92-101` | Six "open rulings this plan waits on" | All six answered: R16, R13, R14, HC-12, R8, R9 |
| `SCALING.md:108` | "Nothing beyond stage 2 has been built on the real engine." | T08, T09, T10 and T11 are |
| `SCALING.md:85` | After stage 2: "The engine's code names nothing a planner names" | `python3 scripts/gates.py .` reports `clinical_hits: 1496`, target nought, and `FAIL R … no ratchet.json` |
| `AGENTS.md:23` and `:250` | "the engine directory, `data/` \| the builder \| edit"; "An app turn writes only there [`planner/`]" | Both; the table was not updated. `.claude/agents/builder.md:17` has the same gap |
| `AGENTS.md:58` and `:110-111` | HC-8 "No rule lets a staff shortage block a patient"; R9 keeps "a run that is meant to lock" | Today nurse points do limit and seven pinned runs lock on them (`l1` to `l3`, `r_l01` to `r_l04`); R18, not built, is the cure. A reader has to assemble this |
| `AGENTS.md:80`, `:89`, `:158-159` and `:146` | "Turns N01 to N07", "`laws.py` only in N06 and N07", "that N06 and N07 would reshape"; then "N07 is dropped" | N07 is dropped and is still the last turn in `turns.toml` |
| `AGENTS.md:92` | Rulings begin at "R3" | R1 and R2 are the unlabelled list at `:72-78`; the five at `:82-90` have no ids at all |
| `AGENTS.md:120` | "rulings of 24 December (R13 to R21)" | The section also holds R22, printed between R17 and R18 |
| `AGENTS.md:127-131` | R17 printed in full after "WITHDRAWN" | Five lines of a rule that is not in force, ahead of the rule that is |
| `AGENTS.md:139-140`, `:152` | "NOT built under instruction 6"; "Closed (instruction 3, 5.1)" | No such instructions in the repository |
| `AGENTS.md:154` | "`staffing()` at `:180` and `:181`, the cap at `:206`" | `staffing()` begins at `engine/contract.py:184`; `:206` is the single-patient-mission refusal. The other ten line references in the debt list are correct |
| `AGENTS.md:163-165` | "Needs the owner's rulings and `02_held`'s rows" | The rulings are given (R13, R14, at `:122-123`); the rows are not |
| `AGENTS.md:200-202` | "`data/` … facility, types, tables"; "`engine/` (the owner brings the existing one in at turn T00)"; "E1 to E8" | No types file; the engine is in; E1 to E9. The layout omits `planner/`, `design/`, `tests/` |
| `AGENTS.md:248` | "The planner app (turns A1 to A6)" | `turns.toml` holds A1 to A4, all built |
| `turns.toml:12` | T10 among "turns still waiting for the owner's rows or rulings" | Built 24 December |
| `turns.toml:212` | "Stage 3, the rest: waiting for the owner's rows (case 02, case 07) and rulings." | It heads turn R22, which is built; case 07 is signed |
| `turns.toml:269` | "the engine is FROZEN (gates armed, BUILD.md Part 2)" | Not armed |
| `turns.toml:28` | "BUILD.md, steps 1 to 6" | B1 to B7 |
| `cases/01_110.toml:30` | "TO CONFIRM: surgery does not start until the bay is reserved" | Confirmed by R10 on 23 December |
| `cases/r_age.toml` and six others | `name = "01_110"` | The file is not case 01 |
| `design/planner-app-ux.md:3` | "Wireframes: `wireframes.html` (same folder)" | `planner-app-wireframes.html` |
| `design/planner-app-architecture.md:5`, `:556`; `design/engine-any-laydown.md:6-7` | Evidence under `/home/claude/design/…`, `/home/claude/arch_scratch` | Session scratch folders; not in the repository |
| `planner/app.py:3` | "`.venv/bin/streamlit run planner/app.py`" | Assumes a `.venv`; `streamlit run planner/app.py` is the command |
| `viewer/app.py:75` | Hint: "`python3 -I reference/standin/run_case.py …`" | The engine's command is `python3 -m engine.case <case> --save <file>` |
| `planner/requirements.txt`, `viewer/requirements.txt` | `streamlit>=1.69, plotly>=7.2`; `streamlit>=1.36, plotly>=5.20` | Two floors for one environment; both satisfied by 1.69.0 and 7.2.0 |
| `ledger.jsonl:23` | `"by": "human"` | Its own text: "Recorded by Claude (chat session) for the owner." |

Commands checked by running them in the prototype: `python3 scripts/evaluate.py`, `python3 scripts/next.py`,
`python3 scripts/gates.py .`, `python3 scripts/ledger.py summary`, `python3 scripts/evaluate.py --cases 01_110`,
`python3 -m engine.case cases/01_110.toml --save run.json`, `python3 viewer/page.py run.json --case
cases/01_110.toml --out page.html`, `streamlit run planner/app.py` (started headless; health endpoint answered
`ok`), and both pytest commands. One command a stranger would try does not work and the new README avoids it:
`python3 -m engine run cases/01_110.toml --until 1440` refuses a hand case with "world: missing [], unsupported
['expected']"; a case is played with `python3 -m engine.case`.

## 4. AGENTS.md

**Is it still usable?** By its author, yes. By a new reader or a fresh agent session, only with effort. The hard
constraints are clear. The rulings are not: they are in the order they were made, under headings that name dates
and turn ranges, with two numbering schemes and five rulings that have no id. To learn what is in force a reader
must read all 265 lines and hold in mind that R17 is withdrawn, that N07 is dropped, that R12 and the T01 to T05
rulings are spent, that R18 is not built so HC-8 is not yet what the engine does, and that the debt list's two
struck-through items are closed. Every agent session loads all of it through `CLAUDE.md`.

**What the prototype does.** `AGENTS.md` goes from 265 lines to 221 and holds only what is in force: the constraints
verbatim; the rulings as six subject tables (who is treated next; the care clock and leaving; staff; what the record
says; names, data and cases; review and checks), each one line with its reason and whether it is built or only
ruled; the planner rules verbatim; a corrected layout; and a ten-row history naming every id no longer in force. The
debt list moves to `SCALING.md` section 6. The old file is kept whole, byte for byte, as
`reference/docs/AGENTS-as-of-2026-12-24.md`. Ids are unchanged. The seven rulings that had none take the ids their
position implies: R1 and R2 (the series already starts at R3) and NR1 to NR5.

**This is Tier B.** It is the owner's rulebook and I have restated some of it. He should read these in particular:

- *Restated, not verbatim:* R1 (the standing half only); NR4 (generalised from a list of turn ids to "only when the
  owner's ruling or the turn's own entry names that file", which is what R12, the R17 note and R21 had made of it);
  R9 (adds `r_l01` to `r_l04`, from R18's text); R10, R11, R18, R19, R22 (shortened; nothing added).
- *Reasons.* The task was one line and a reason each. Nine rulings were given with no reason in the file (R10, R11,
  R13, R14, R15, R16, R19, R20, R25). I have written "Not recorded" against each and have not
  invented one. Six reasons are my paraphrase of text elsewhere in the repository and want his eye: R4, R8, R9, R18,
  R21, NR2.
- *Dropped from the live file, kept in the archive:* the list of eight field names signed under R3; the full text of
  R17; the two closed debt items.

### Mapping: old place to new place

| Old id or section (line at HEAD) | New place | Change |
|---|---|---|
| What this repository is (3-7) | `AGENTS.md`, same heading | none |
| The one rule (9-13) | same | none |
| Who owns what (15-27) | same | rows added for `planner/`, `viewer/`, `tests/`, the documents; `ratchet.json` marked not yet recorded |
| The build loop (29-39) | same | pointer to `BUILD.md` added |
| What a turn is (41-46) | same | NR5 folded in |
| HC-1 to HC-12 (48-68) | Hard constraints | verbatim; HC-8 points to R9 and R18; HC-10 absorbs R7 |
| T01 to T05 ruling 1 (72-76) | **R1**, Names, data and cases; History "R1, second half"; the signature is `SCALING.md` section 6, first item | restated |
| T01 to T05 ruling 2 (77-78) | History, **R2** | spent |
| N-turn ruling 1 (82-83) | History, **NR1** | spent |
| N-turn ruling 2 (84-85) | **NR2**, Names, data and cases | verbatim |
| N-turn ruling 3 (86-87) | History, **NR3** (folded into R1) | spent |
| N-turn ruling 4 (88-89) | **NR4**, Review and checks; first form in History | restated |
| N-turn ruling 5 (90) | **NR5**, in What a turn is | one sentence |
| R3 (94-98) | Names, data and cases | list of signed names to archive |
| R4, R5, R6 (99-105) | Review and checks | verbatim or near |
| R7 (106) | HC-10; History | folded |
| R8 (107-109) | What the record says | near verbatim |
| R9 (110-111) | Staff | restated |
| R10 (112) | Who is treated next | shortened |
| R11 (113-114) | Names, data and cases | shortened |
| R12 (115-118) | History | discharged by H01 to H04 |
| R13, R14, R15 (122-125) | The care clock and leaving | verbatim |
| R16 (126) | Who is treated next | verbatim |
| R17 (127-131) | History | withdrawn; full text in the archive |
| R22 (132-136) | Who is treated next | shortened |
| R18 (137-141) | Staff | shortened |
| R19, R20 (142-144) | The care clock and leaving | near verbatim |
| R21 (145-146) | Review and checks; N07 in History | verbatim |
| Debt (148-192) | `SCALING.md` section 6 | 15 open items carried (N04 U2 loses its stale line numbers; the held-care item notes R13 is given); 2 closed items become one line; 2 facts added (ratchet not recorded; case 01 B and C, case 08) |
| Layout (194-212) | Layout | corrected and completed |
| Conventions (214-217) | same | none |
| Two words that must not be mixed (223-229) | moved up, after the constraints | verbatim |
| R23 (233-236) | What the record says | near verbatim |
| R24 (237-241), R25 (242-246) | Who is treated next | near verbatim |
| The planner app (248-264) | The planner app | verbatim; heading loses "(turns A1 to A6)"; one sentence of state added |

## 5. The documents

The smallest coherent set is five at the root (six today) and the papers:

| Document | For | Register | Change |
|---|---|---|---|
| `README.md` | A stranger: what this is, what works, how to run it, what it will not do | one line, one paragraph, full | Rewritten (63 to 119 lines). Every command run |
| `AGENTS.md` (`CLAUDE.md` points to it) | The agents and the owner: what is in force | tables | Restructured (265 to 221). Tier B |
| `BUILD.md` | How a turn is built with the loop and why the loop is so shaped | one line, one paragraph, full | Rewritten (124 to 140); absorbs `HARNESS.md` (D-1 to D-8 verbatim); Part 1 kept short as the record because cases and `turns.toml` cite it; the turn table and "what not to build" leave |
| `SCALING.md` | The order in force, what is built, what is parked, what may be claimed, the debt | one line, one paragraph, full | Rewritten (108 to 139). The first plan is archived whole. I kept the file name: `turns.toml:13` and three design papers cite it, and "PLAN.md" would contradict "`turns.toml` is the plan" |
| `design/` | The papers the app was built from and the engine line will be | as written | `README.md` gains two sentences; one broken file name fixed |
| `reference/README.md` | What the archive holds and what still depends on it | table | New, 13 lines |

Gone: `HARNESS.md` (merged). Archived whole under `reference/docs/`: the old `AGENTS.md` and `SCALING.md`. The old
`README.md` and `BUILD.md` are in git history only; they described a delivery, not a decision.

`learn/digest.md` (971 lines) is a record, not landfill, and the loop appends to it by path. It is the only place
the reviewer's reasoning survives. Leave it. It will want splitting by date eventually (Tier C).

## 6. Structure

### Target tree

```
README.md  AGENTS.md  CLAUDE.md  BUILD.md  SCALING.md
turns.toml  kit.toml  ledger.jsonl
.claude/            agents, skills, settings                       unchanged
engine/  data/                                                     unchanged
cases/              flat, as now; the prefix is the index          unchanged
planner/            the app                                        unchanged
viewer/             the kit's viewer, until the tests let it go    unchanged (sample record replaced: B)
scripts/  tests/                                                   unchanged
learn/digest.md                                                    .gitkeep removed
design/             four papers and README                         spike/ removed: B
reference/
  README.md         new
  standin/          run by tests/test_kit.py                       unchanged
  docs/             concept papers, seat reports, old rulebook, first plan
  seed/             moved from /seed
  bench/            removed: B
```

### Decisions, candidly

- **`reference/` (53 files).** Three different things under one name. `standin/` is a test fixture and must stay
  put: moving it means editing `tests/test_kit.py` (lines 30, 43, 86), `kit.toml` (line 10, a comment) and
  `viewer/app.py` (line 75), the first two of which only the owner may edit. `docs/` is the design record and is
  cited by case files; keep it. `bench/` is 3,286 lines of a different engine that the README already calls
  throwaway, read by nothing; delete it and let git history hold it (Tier B). I have not created a separate
  `archive/` folder: `reference/` already is one, and says so.
- **`seed/`.** Unused and at the root, where it looks like input. Moved under `reference/seed/` (Tier A, done). Its
  only inbound references were in `README.md`, `BUILD.md` and `AGENTS.md`, all rewritten; `learn/digest.md:697`
  mentions the old path in a finding and is left as the record.
- **`viewer/` and `planner/`.** Two Streamlit apps and two requirements files look like duplication and are not:
  `tests/test_kit.py` drives `viewer/app.py` and `viewer/page.py` to prove the kit, and `AGENTS.md` forbids app turns
  to touch it. Keep both and say which is which, which the new README and `BUILD.md` do. Retire `viewer/` only when
  the owner next rewrites those tests (Tier C).
- **`design/spike/`.** Seven files that proved the app could be built on the engine. The app is built. Delete on the
  owner's yes (Tier B); until then `design/README.md` now says it predates `planner/`.
- **`learn/digest.md`.** Keep, in place.
- **The generated cases among the hand cases.** Sub-folders would break `scripts/next.py:28`, the evaluator's and
  the planner's listing of `cases/`, the pin beside each case, and 16 headers that cite paths; and the build session
  may not edit `cases/` at all. A manifest file would be a second list to keep in step with the folder. The prefixes
  already sort and name the six kinds, so the index is one table in the README (done). Nothing moves.
- **Parked turns in `turns.toml`.** `scripts/next.py` has no notion of "parked": it takes the first unbuilt turn,
  which is T06, and stops. The clean fix is to cut the nine unbuilt blocks out to a file under `reference/`, but
  `tests/test_kit.py` (lines 115-119 and 148-156) finds T06 by id in the real `turns.toml` and requires it to wait on
  `02_held`, so removing or re-ordering it fails two tests. I therefore propose only the removal of N07, which R21
  dropped and no test names (Tier B), and leave the rest until the owner writes the engine-line turns and edits
  that test in the same sitting (Tier C).
- **`viewer/records/`.** The one tracked record is from the stand-in engine. Replace it with the engine's record of
  case 01 (Tier B, one command). The untracked `01_110_engine_N04.json` then has no purpose.

### Every path reference a move changes

| Move | References that change | In | Who may edit |
|---|---|---|---|
| `seed/*` to `reference/seed/*` | "`seed/`" rows and sentences | `README.md`, `BUILD.md`, `AGENTS.md` (all rewritten) | build session |
| | "`seed/state-model.json`" in a recorded finding | `learn/digest.md:697` | leave as the record |
| `seed/route-tables-extracted.json` removed | "`seed/route-tables-extracted.json` is the table it ended with" | `BUILD.md:90` (sentence removed) | build session |
| `HARNESS.md` removed | table row | `README.md:45` (rewritten) | build session |
| `SCALING.md` rewritten in place | none: the name is kept | `turns.toml:13`, `BUILD.md`, three design papers still resolve | none needed |
| `BUILD.md` rewritten in place | "follow BUILD.md"; "BUILD.md, steps 1 to 6"; "BUILD.md Part 2"; "BUILD.md B6" | `scripts/next.py:59`, `turns.toml:28` and `:269`, `cases/r_*.toml` headers: all still resolve, because Parts 1 and 2 and B1 to B7 keep their numbers | none needed |
| `learn/.gitkeep` removed | none | | |
| (B) `reference/bench/` removed | the bench row; "`reference/bench/`" in section 7; "throwaway benches" | `reference/README.md`, `SCALING.md`, `README.md`, `AGENTS.md` layout; `reference/docs/M_modularity_ledger.md` becomes a report without its bench | build session |
| (B) `design/spike/` removed | the spike row | `design/README.md`; `design/planner-app-architecture.md` cites it as evidence | build session |
| (B) N07 block removed | "(N06, N07)" in the header comment | `turns.toml:13` | **owner only** |
| (B) sample record replaced | the hint string | `viewer/app.py:75` | owner (app turns may not edit `viewer/`) |
| (C) `reference/standin/` moved or dropped | three test lines, one comment, one hint | `tests/test_kit.py:30`, `:43`, `:86`; `kit.toml:10`; `viewer/app.py:75`; `.claude/agents/builder.md:32` | **owner only** |

## 7. The plan in three tiers

### Tier A: safe now, no judgement needed (prototyped in `/home/claude/rev/w_tidy`)

| # | Operation |
|---|---|
| A1 | Rewrite `README.md` for a stranger, in three registers, with every command run |
| A2 | Rewrite `BUILD.md`; fold `HARNESS.md` into it; `git rm HARNESS.md` |
| A3 | Rewrite `SCALING.md` as the order in force; keep the first plan as `reference/docs/SCALING-first-plan-2026-12-22.md` |
| A4 | `git mv seed/deep-types.json seed/state-model.json seed/facilities` to `reference/seed/` |
| A5 | `git rm seed/route-tables-extracted.json` (duplicate; the script checks with `cmp` first) |
| A6 | `git rm learn/.gitkeep` |
| A7 | Add `reference/README.md`; two sentences in `design/README.md`; fix the wireframes file name in `design/planner-app-ux.md:3` |
| A8 | `.gitignore`: add `.pytest_cache/`, `.DS_Store`, `*.zip`, `/page.html`, `/run.json` |

A1 to A3 are safe in the sense that they break nothing and state only what I measured. They are still the owner's
voice, and he should read them before committing.

### Tier B: needs the owner's yes

| # | Operation | Why it needs him |
|---|---|---|
| B0 | Accept the restructured `AGENTS.md` (in the patch) and its archive copy | It is the rulebook; see the reading list in section 4 |
| B1 | `git rm -r reference/bench` (32 files, 3,286 lines) | Deletes history from HEAD |
| B2 | `git rm -r design/spike` (7 files, 556 lines) | Deletes evidence a paper cites |
| B3 | Delete the N07 block from `turns.toml` | Owner's file; R21 dropped the turn |
| B4 | Correct five stale comments in `turns.toml` (lines 12, 28, 66, 212, 269) | Owner's file |
| B5 | `.claude/agents/builder.md`: line 17 (app turns write in `planner/`), line 24 (`engine/schema.json`) | Owner's file; changes what the builder is told |
| B6 | Replace `viewer/records/01_110_A_standin.json` with the engine's record of case 01; fix the hint at `viewer/app.py:75` | Changes what the kit's viewer shows first |
| B7 | Decide whether `designs/` and `streams/` are committed or ignored | They are a planner's work |
| B8 | Delete the untracked `haelu-lite-build-kit.zip` and `haelu-lite-build-instructions-2026-12-22.md` | His disk |
| B9 | Add a licence, or leave the README's line that none is granted | Ownership of the work is his to state |
| B10 | Before the repository is shown more widely, confirm the figures marked M in `cases/` (cited by workbook cell, for example "'Table min' BT-03") may be published | I cannot judge the source |

### Tier C: later, each with its trigger

| # | Operation | Trigger |
|---|---|---|
| C1 | Take the parked turns (T06, T07, T12 to T16, N06) out of the head of the queue | When the owner writes the first engine-line turn. It needs `tests/test_kit.py` lines 115-119 and 148-156 changed in the same commit, because they find T06 by id |
| C2 | Drop the stand-in from the kit's tests, then delete `reference/standin/` and fix `kit.toml:10` | When the owner next edits `tests/test_kit.py`. The engine has been in since T00; the stand-in proves nothing the engine does not |
| C3 | Retire `viewer/` and its requirements file | When C2 is done and the two viewer tests are dropped or pointed at `planner/` |
| C4 | Split `learn/digest.md` by date | When it passes about 2,000 lines, or a session first fails to read it whole |
| C5 | Give the seven `r_` example files their own `name` | With the turn that builds R19, which moves every pin anyway |
| C6 | Clear the "TO CONFIRM" at `cases/01_110.toml:30` and write rows for 01 B and C, or say they will not be written | When the owner next opens `cases/` |

None of these is a task for the loop, and none needs a tracker: each sits on something the owner will be doing
anyway.

## 8. What I would not touch, and why

- **`engine/`, `data/`.** Out of scope for a tidy, and I found nothing to tidy.
- **`cases/`, every `.pin.json`.** The specification and its pins. Stale comments in case headers (the "TO
  CONFIRM", the "instruction 4" citations) are the owner's and are harmless.
- **`scripts/`, `tests/`, `kit.toml`, `.claude/`.** The loop reads them by path and the build session may not edit
  them. `tests/test_kit.py` copies the whole repository for most of its 33 tests, which is why it took 19 minutes
  here on a loaded machine; shrinking `reference/` helps a little, and I would not restructure the test for it.
- **`turns.toml` order.** Two tests depend on T06's position.
- **`ledger.jsonl`.** Append-only. Line 23 should not be edited; if the owner wants the record straight, the honest
  repair is one further line by him confirming the re-pin, not a change to the old one.
- **`learn/digest.md`.** The loop's record.
- **`planner/` and `viewer/` code.** Two stale strings (`planner/app.py:3`, `viewer/app.py:75`) are listed above and
  are not worth a code change in a tidy that claims to change no code.
- **The design papers' bodies.** They are dated documents. A note in `design/README.md` now says what postdates them.
- **Turn and ruling ids.** Inconsistent, and cited everywhere. Stable beats tidy.
- **The `/home/claude/…` paths** in three papers. They are honest statements of where the evidence was; the two
  READMEs now say those folders were not kept.

## 9. Proof that the prototype is safe

Before is HEAD (`/home/claude/rev/snap`); after is the prototype (`/home/claude/rev/w_tidy`). The machine was shared
with other reviews, so the times are long and are not comparable between runs.

| Command | Before: last line | After: last line |
|---|---|---|
| `python3 scripts/evaluate.py` | `275 pass, 0 fail, 12 waiting for the owner` | `275 pass, 0 fail, 12 waiting for the owner` |
| `python3 -m pytest tests -q` | `33 passed in 1170.36s (0:19:30)` | `33 passed in 933.37s (0:15:33)` |
| `python3 -m pytest planner/tests -q` | `1793 passed, 2 skipped in 292.90s (0:04:52)` | `1793 passed, 2 skipped in 196.25s (0:03:16)` |

`diff -rq` between HEAD and the prototype reports no difference under `engine/`, `data/`, `cases/`, `scripts/`,
`tests/`, `planner/`, `viewer/` or `.claude/`, nor in `turns.toml`, `kit.toml` or `ledger.jsonl`. Applying
`tidy_moves.sh` and then `tidy_content.patch` to a fresh git copy of HEAD reproduces the prototype exactly (`diff
-rq` empty; `git status` shows 3 added, 3 deleted, 7 modified, 5 renamed).

## 10. Files

| File | What it is |
|---|---|
| `/home/claude/rev/out/repo_cleanup.md` | This report |
| `/home/claude/rev/out/tidy.patch` | `diff -ruN snap w_tidy`, the whole of Tier A and B0, for reading (8,469 lines, most of it the moved seed files) |
| `/home/claude/rev/out/tidy_moves.sh` | The moves and deletions as `git mv` and `git rm`, Tier A live and Tier B commented |
| `/home/claude/rev/out/tidy_content.patch` | The content changes only (1,043 lines), to `git apply` after the moves script. To hold `AGENTS.md` back, `git checkout AGENTS.md` after applying and delete the archive copy |
| `/home/claude/rev/w_tidy/` | The prototype tree |
