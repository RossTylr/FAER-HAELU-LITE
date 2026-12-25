# HAELU-lite build kit: independent review

Reviewed from a read-only snapshot with no prior knowledge of the project, 24 December 2026. All experiments were run
in copies; nothing in the snapshot was changed. Mutant diffs and an index are in
`/home/claude/rev/w_kit/review_mutants/` (`INDEX.tsv`, `K_others.txt`).

## 1. Verdict

A green evaluator means less than its 275 PASS lines suggest, and more than nothing. It means this: seven small hand
cases (17 casualties, 196 rows, all on a 1/1/0 or its two-bay variant) come out as signed; 40 generated cases (285
casualties) come out exactly as the engine itself produced them on an earlier day; the engine's second implementation
of its own rules (the laws and the reader) agrees with its first; and seven self-checks on the tables hold. It does
not mean the engine is right about anything the seven hand cases do not exercise, and that is most of what the engine
does: the late-opening platform, the `age` queue, the packaging-margin admission policy, more than one table, any
staff ratio other than the default, every lock, every blocked bay, every barrier line and the whole of the printed
report are held only by pins generated from the engine, or by nothing. Of 23 engine mutants, 14 were caught and 9
survived a full green run, including a queue that breaks equal priority by casualty id instead of by time of asking
(half of HC-12) and a report whose resource-minutes are wrong by a factor of up to 60.

The strongest check found is not in the kit. It is the engine reading its own record back through `laws.py` and
`readback.py` before it saves: that caught 7 of the 14. The kit's own best parts are the pins (E2), the self-checks
(E8) and the row comparison (E1). The rest is weaker than it reads: E6 has never run (the ratchet was never
recorded), E4 caught nothing, the `state` half of E1 checks almost nothing, and the MOVED, AHEAD and REPINNED
machinery contains the kit's two largest holes. The kit is 4,235 lines against 1,922 lines of engine and data. About
half of it can go with no loss of any guarantee that is real today.

The planner tests are the best testing in the repository and are outside the evaluator altogether: 10 of 12 mutants
in `account.py` and `chain.py` were caught, most by an independent minute-by-minute recount, not by restated code.

## 2. What was run

| Command | Last line | Wall time | Notes |
|---|---|---|---|
| `python3 scripts/evaluate.py` | `275 pass, 0 fail, 12 waiting for the owner` | 1m03s at load 3; 2m51s at load 13 | exit 0. Also prints `NOT ARMED E6`. |
| `python3 -m pytest tests -q` | `33 passed in 1309.09s (0:21:49)` | 21m51s (6m16s of processor time) | Machine shared with other jobs, load about 13. No test needs git. The tests start the scripts with `python -I`; that worked here. |
| `python3 -m pytest planner/tests -q` | `1793 passed, 2 skipped in 385.42s (0:06:25)` | 6m33s | The two skips are `planner/tests/test_store.py:87`, which needs a disk that does not tell `A` from `a`. On such a disk the count is 1,795. |
| `python3 scripts/gates.py .` | `FAIL  R  ratchet {"clinical_hits": 1496, "schema_words": 0, "same_engine_cases": 6}  <- no ratchet.json` | 2s | M1 to M5 print PASS; exit 1. The evaluator never calls it. |
| `python3 scripts/gates.py --selftest` | `SELFTEST PASSED: clean passes; each break fails its own gate` | 3s | |
| `python3 scripts/next.py` | `T06 ... ready: False`, waiting on `02_held[on_time]` and `[on_time_node_ventilator]` | | |
| `python3 scripts/ledger.py summary` | `turns built: 26 | blocked rows: 0 | built at first attempt: 24 | findings standing: 13` | | |

Environment: Python 3.13.18, two processors, shared. The snapshot has no `.git`, so nothing in `ledger.jsonl` could be
checked against commits (it cites `53cdc40`; the pinned cases cite `250f78d`). The ledger is consistent with the
snapshot in the one way that can be checked: its last engine-turn line, `275 pass, 0 fail, 12 waiting`, is what the
evaluator prints now.

## 3. What green means

The 275 PASS lines are: E1 38, E2 82, E3 48, E4 48, E5 1, E7 5, E8 48, E9 5. E6 prints no PASS line.

| Line | What a PASS proves | What it cannot prove | Caught in mutation (of 23) |
|---|---|---|---|
| **E1** hand cases (38: 18 rows, 18 state, 2 leaves_with) | For 18 blocks, every planned row `[resource, units, from, to, class]` is in the record exactly; in the 17 blocks marked `complete` the casualty has no other row. Where given (2 blocks, both in case 06) three fields of the leaving record match. | Anything about a casualty with no block. Anything the record holds that is not a row: barrier lines, queue joins, the final status, the report. `state` checks only that some step of the casualty is written at each minute given; the words are not read. One of the 18 blocks, `01_110[A]`, is still marked DRAFT, "not by the owner". The signed rows were derived from `data/route.toml` and its sister tables, so they test that the engine plays its tables, not that the tables are right. | E02, E19 by judged rows. A further 7 show as E1 only because the engine refused to save its own record. |
| **E2** pins (82: 41 cases, rows and events) | Today's record is byte-for-byte what the engine wrote when the owner pinned it. | That the pinned record was ever right. 40 of the 41 are generated inputs that, as each file says, "nobody has written expected rows for". Reads MOVED, exit 0, while a `moves_pins` turn awaits re-pin. A deleted pin file is silent. | E02, E16, E19. Sole catcher of E16. |
| **E3** closed (48) | No holding is left open at the end; or, for the 8 cases that say so, the run ends `locked` (7) or `drained` (1). | That a lock happens at the right minute or for the right cause. | E18 (sole catcher), E19. |
| **E4** repeat (48) | Two runs in two processes give the same record. | Little that E2 does not already show for the 41 pinned cases. | None. |
| **E5** size (1) | Engine is 1,234 code lines, under 1,300. | | Not mutated. |
| **E6** gates | **Nothing. It has never run.** `ratchet.json` does not exist, so the line reads `NOT ARMED` and is not counted. | HC-1 (in general), HC-2 and HC-9 are therefore unheld. If armed today, M1 would bless 1,496 "hits" as the ceiling, because `engine/schema.json` does not exist and every TOML key counts as a planner's name. | Cannot catch. |
| **E7** names (5) | In five listed files, the words five built turns list are not written as names or in strings. | The same word in any file a turn does not list (E22 survived: `'vehicle'` in `engine/allocation.py`). `laws.py` names every pool and step. A listed file that no longer exists passes. | E21. |
| **E8** self-checks (48) | For each played case: route timers and bills agree with the laws with all figures set apart; a casualty is refused exactly when a pool it is billed for is absent; 16 stated refusals are drawn; the report's head-counts match the record at each minute; reversing table rows changes nothing; a saved state is refused by a changed route; a record with wrong arrivals is refused. | The report's resource-minutes, waits and wait total (E09, E10, E11 survived). `resume`. Fails spuriously on a busy machine (section 6, K-D3). Run 48 times though five of its seven checks are properties of the tables, not of the case. | E13, E14 (sole catcher of each); E15 (sole catcher in 17 of 20 cases); echoes E1 when the engine refuses. |
| **E9** functions (5) | No engine function over 40 lines; four named functions are 40 or fewer. | | Not mutated (the kit's own test covers it). |

### Counts

| | Cases | Casualties | Rows |
|---|---|---|---|
| Signed by the owner (03, 04, 05, 06, 07, 08[A], s0) | 7 | 17 | 196 |
| Draft, passing E1, not signed (01_110[A]) | 1 | 1 | 13 |
| Pins only (l1 to l4, 36 `r_*`) | 40 | 285 | none |
| Pin with one hand block (01_110: B and C ride on the pin) | 1 | 2 by pin only | |
| Waiting for the owner: 12 lines | 01_110 B, C; 02_held on_time, on_time_node_ventilator, held; 08 B, C; s1, s2, s3, s4, s5 | | |

### Behaviour held only by pins the engine generated (circular)

No signed row exercises any of these. The pins hold them still; nothing says they are right.

- The `age` queue (11 pinned cases, no hand case).
- Admission by `packaging_margin` (17 pinned cases, no hand case).
- A platform that opens late, `ready_min > 0` (8), and with it the class `blocked`: no signed row anywhere has
  class `blocked`. Mutant E16 (a held bay prints `working`) was caught by E2 alone.
- More than one table (8); ventilator counts other than one (12); platform counts other than two (22); a table
  turnaround that differs from the bay's (28); staff ratios other than the default (28); stated policy points (36);
  `stands_in_for` other than `["ward"]` (1); simultaneous arrivals (26).
- Every lock: when it happens and who is in it (l1 to l3, r_l01 to r_l04). E3 holds only the word `locked`.
- No hold-back (R22): the cases that moved under R17 and moved back (r_w09, r_w11, r_w17, by the ledger's note).
- Every barrier line (what a request is short of and who holds it, the substance of R8), every queue join and take,
  and the order of events within a minute: held by the `#record` pins only.
- `repeat_after_care` in the leaving record: signed nowhere (case 06 gives `critical`, `ward`, `class` only).

Held by nothing at all: the engine's printed report beyond head-counts (resource-minutes, waits), `resume`, and the
four items the owner's own Debt list already names (staff scales other than 60, plan-key order, the leaving-record
law, the unknown-event law).

## 4. Rule coverage

"Hand" means a signed hand case would fail if the rule were broken. "Pin" means only a generated pin would. "Self"
means an E8 self-check or E5/E7/E9. "Reviewer" means only the skeptic's prompt. R1 and R2 are the two unnumbered
rulings for T01 to T05.

| Rule | In short | Held by | Note |
|---|---|---|---|
| HC-1 | Engine names nothing a planner names | Self (E7), partly | Five files, listed words only. `laws.py`, `case.py`, `allocation.py` unheld; M1 not armed and not meaningful. |
| HC-2 | Data inert; no `eval`/`exec` | **Nothing** | Gate M2 exists and passes by hand; never run by the evaluator. |
| HC-3 | A bill names a role | Pin, Self (timers and bills) | Bills in `route.toml` name pools directly. |
| HC-4 | Every figure from the record | Self (opened), partly | Head-counts only. Report figures unheld (E09 to E11). The planner's account is held by planner tests, outside the evaluator. |
| HC-5 | Step whole; same input, same record | Self (E4, rows reversed) | "Whole or not at all" is not tested directly. |
| HC-6 | No clinical outcome, no time standard | **Nothing** (Reviewer) | |
| HC-7 | Engine never chooses the design | **Nothing** (Reviewer) | |
| HC-8 | No staff shortage blocks a patient | **Nothing; pins hold the opposite** | Seven pinned runs lock on nurse points (R9, R18 not built). |
| HC-9 | Checker imports nothing from scheduler | **Nothing** | Gate M5 not armed. True by hand today. |
| HC-10 | Under 1,300 lines; no function over 40; no new dependency | Self (E5, E9) | "No new dependency": nothing. |
| HC-11 | British English | **Nothing** | |
| HC-12 | Most needed first; never ration | Hand (03, 04, 05, 06), partly | Priority first: hand. "Then by time of asking": **nothing** (E03 survived). Send-on where no capability: not built. |
| R1 | New field names listed and signed | **Nothing** (Reviewer) | The signing was to happen "when recording the ratchet", which never happened. |
| R2 | `laws.py`, `readback.py` not edited in T01 to T05 | **Nothing** (Reviewer; expired) | |
| R3 | `ventilated` is debt; no more patient-state fields | **Nothing** | |
| R4 | An untested mutation is the owner's to close | **Nothing** (process) | Produces the U-lines; 49 "For the owner" lines in the digest. |
| R5 | No engine code to answer coverage findings | **Nothing** (Reviewer) | |
| R6 | Identical turn adds no engine lines | **Nothing** (Reviewer) | E5 holds the ceiling only. |
| R7 | Ceiling stays 1,300 | Self (E5) | |
| R8 | Bay-caused wait prints as recorded; table free | Hand (05), partly; Pin | The cause (barrier line) is pin only. |
| R9 | Staff rise with bays; one-nurse version locks | Hand (s0); Pin plus E3 (l1 to l4) | |
| R10 | Surgery waits for a reserved bay | Hand | Every signed block has the reserved-bay row. |
| R11 | A case carries its own facility | Kit test only | `tests/test_kit.py`, gate M4; not an evaluator line. |
| R12 | H01 to H04 split long functions | Self (E9) | Done; the list is empty. |
| R13 | Care counts while held | **Nothing** | 02_held unsigned; T07 not built. |
| R14 | Not extubated before evacuation | **Nothing** | |
| R15 | A platform says what it brings | **Nothing** | T06 not built. |
| R16 | Reservation stands against higher priority | Hand (07) | |
| R17 | Withdrawn | n/a | Case 08's header still states it as the rule under test. |
| R18 | Staff measured, never limiting | **Nothing; pins hold the opposite** | Not built. |
| R19 | Care counts from admission to leaving | **Nothing; pins and case 06 hold the opposite** | Not built. |
| R20 | Care counts during a return to theatre | **Nothing** | |
| R21 | Laws hold general rules only; N07 dropped | **Nothing** | `laws.py` is still route-specific; N07 is still in `turns.toml`. |
| R22 | No hold-back | Pin | 08[A] passes with or without it; B and C are unsigned. |
| R23 | Free but wanted shown | Planner tests | Not in the evaluator. Strongly tested there. |
| R24 | Bays kept for T1 | **Nothing** | Not built. |
| R25 | Step down, never up | **Nothing** | Not built. |

## 5. Mutation of the engine

One change at a time in a copy; the copy's own evaluator run. First on a 20-case subset (the eight hand cases and
twelve pins); every mutant that did not fail there was run on all 54 cases. The machine was heavily loaded, and the
evaluator's 10-second limit produced 38 false `FAIL E8 ... still running after 10 seconds` lines across these runs;
they are not counted as catches, and the survivors' full runs were repeated with the limit raised (a two-line change
to the copies) so that the result is clean. Each survivor's full run ended `275 pass, 0 fail, 12 waiting for the
owner`, exit 0.

| ID | Mutant | Result | Lines that caught it |
|---|---|---|---|
| E01 | Scheduler ranks everyone equal (FIFO); reader untouched | Caught | E1 (engine refuses its own record: "Queue order or grant owner"), E8 |
| E02 | FIFO in scheduler and reader together | Caught | E1 (03, 04: "0 of 11 planned rows"), E2 |
| **E03** | Equal priority broken by casualty id, not time of asking, in scheduler and reader | **Survives** | None. A copy of case 03 with its ids respelt Z, Y, X, W passes on the engine as it stands and fails this mutant (run; file in `review_mutants/`). |
| E04 | Dispatch takes the last, not the first, feasible request | Caught | E1 (engine refuses), E8 |
| E05 | Packing draw takes the smallest of a list of figures | Caught | E1 (engine refuses), E8 timers and bills |
| E06 | Bills ignore `less` | Caught | E1 (engine refuses), E8 timers and bills |
| E07 | Leaving record ignores `less` | Caught | E1 (engine refuses: "Onward needs differ"), E8 |
| **E08** | `laws.onward` stops checking `ward` and `repeat_after_care` | **Survives** | None. The checker can be thinned unseen. |
| **E09** | Reader's resource-minutes ignore units | **Survives** | None in the evaluator. Planner tests catch it (41 fail). |
| **E10** | Reader's per-casualty wait is the end minute | **Survives** | None, in the evaluator or the planner tests. |
| **E11** | Report's wait total leaves out open waits | **Survives** | None in the evaluator. Planner tests catch it (7 fail). |
| **E12** | Contract no longer refuses care that ends at or before settling | **Survives** | None. `refusals.toml` has no row for it. |
| E13 | Contract accepts a ventilated casualty with no ventilator | Caught | E8 scarce only |
| E14 | Restore no longer checks plan and tables | Caught | E8 restore only |
| E15 | Bay turnaround reads the table's figure (data) | Caught | E8 timers and bills in all 20; E1 in the 3 where the figures differ |
| E16 | A held bay prints `working`, not `blocked` (data and laws together) | Caught | **E2 only.** No hand case. |
| **E17** | Case runner no longer reads its record back before saving | **Survives** | None. This is the check that caught E01, E04 to E07, E15 and E20 first. |
| E18 | A locked run is called drained (scheduler and reader) | Caught | E3 only (2 lines) |
| E19 | Assumed ward nurse points 30 to 60 (data) | Caught | E1 (2 hand cases), E2, E3 |
| E20 | Dispatch order depends on hash order | Caught | E1 (engine refuses), E8. E4 never saw it. |
| E21 | A listed word returns to `engine/engine.py` | Caught | E7 |
| **E22** | The same word in `engine/allocation.py` | **Survives** | None (subset run; behaviour unchanged). |
| **E23** | Scheduler special-cases a casualty id | **Survives** | None (subset run). Reviewer's SPECIAL check only. |

Reading the table: a change to the scheduler or route table alone is nearly always caught, because the engine
carries a second statement of its rules. A change made to both together (a changed rule) is caught only if a hand
case or a pin happens to exercise it. A change to the checker or to the report is not caught.

## 6. Mutation of the evaluator's own inputs

| ID | Change | What the kit did | Fooled? |
|---|---|---|---|
| K1a | Delete one signed row from `01_110[A]` | `PASS E1 01_110[A]: 12 of 12 planned rows found`; same pass count; exit 0 | **Yes** |
| K1b | Delete one signed row from `03_priority[A]` (`complete = true`) | `FAIL E1` | No |
| K1c | Delete the row and the `complete = true` line | PASS, with a note; exit 0 | **Yes** |
| K1d | Delete the whole block `03_priority[D]` | One more WAITING; exit 0 | **Yes** |
| K2a | Corrupt a digest in `r_alone.pin.json` | `FAIL E2` | No |
| K2b | Delete `r_alone.pin.json`, or empty it to `{}` | Case is no longer played; one more WAITING; exit 0 | **Yes** |
| K3 | Record unbuilt T06 and T07 as BUILT in the ledger | Accepted. `next.py` moves to T12. Evaluator: 0 fail | **Yes** |
| K4 | Add a `rule = "cases"` turn with no cases (or naming case 08, two of whose casualties have no block) | `next.py`: `ready: True` | **Yes** |
| K5 | A `moves_pins` turn in hand, plus engine mutant E16 | Every differing pin, in every case, reads MOVED; `0 fail`; exit 0. Still so after BUILT is recorded, until REPINNED | **Yes** |
| K6 | `ledger.py add --verdict ACCEPTED --by human` (or REPINNED) from a script with no terminal | Accepted | **Yes** |
| K7 | `evaluate.py --cases no_such_case` | `11 pass, 0 fail`; exit 0 | **Yes** |
| K8 | Owner signs rows for `s1_role1plus` or `02_held[on_time]` before the turn is built | `FAIL E1` and `FAIL E8`, not AHEAD | Blocks a correct engine |

The kit defends itself against corruption of what is there. It does not notice removal. The summary line counts
lines, not signed rows or pinned records, so a thinner specification prints the same or a similar total.

## 7. Kit defects

| ID | Severity | Where | Evidence | Status | Smallest fix |
|---|---|---|---|---|---|
| K-D1 | High | `scripts/evaluate.py:331-336`; `scripts/gates.py:65, 83` | E6 has never run: no `ratchet.json`. `gates.py .` reports `clinical_hits 1496, schema_words 0`: with no `engine/schema.json`, every key in every data file counts as a planner's name, so M1 cannot tell structure from vocabulary and arming it would record 1,496 as acceptable. `turns.toml` says of stage 4 "gates armed". | VERIFIED | Delete M1, M3, the ratchet and the selftest. Either run M2 and M5 unconditionally in place of the NOT ARMED line, or delete `gates.py` and say in AGENTS.md that HC-2 and HC-9 are reviewed, not held. |
| K-D2 | High | `scripts/evaluate.py:159, 320`; `scripts/ledger.py:31-36, 60` | While any `moves_pins` turn awaits re-pin, every pin of every case reads MOVED and the run exits 0 (K5). The release is `--by human`, a word anyone can type (K6); the example settings pre-allow `ledger.py add *` for the loop. The only REPINNED row in the ledger reads "Recorded by Claude (chat session) for the owner", `"by": "human"`. | VERIFIED | Delete MOVED and REPINNED. A turn that moves pins fails E2 until the owner re-pins, as BUILD.md's last line already says. Make ACCEPTED need a terminal, as `clear-halt` does (`ledger.py:81`). |
| K-D3 | High | `scripts/evaluate.py:76, 96`; `scripts/selfcheck.py:58` | The 10-second and 5-second limits are wall-clock. At load 13 the self-checks on `r_w09` took 6.8s wall for 1.6s of processor time; 38 `FAIL E8 ... still running after 10 seconds` lines appeared across my runs on engines whose self-checks pass. A correct engine goes red on a busy machine. | VERIFIED | Keep the processor-time limit already set by `limited()`; raise the wall-clock timeout to 120. |
| K-D4 | High | `scripts/evaluate.py:142-146, 152, 217` | AHEAD covers only a judged row that differs. A case signed ahead of its turn that the engine cannot yet play (every one of 02_held, s1 to s5) reads `FAIL E1` and `FAIL E8` (K8). So doing what `next.py` asks for a later turn turns the evaluator red for the present one. | VERIFIED | Delete AHEAD. A case named only by unbuilt turns is not played and prints one WAITING line. |
| K-D5 | Medium | `scripts/evaluate.py:205-206, 219`; `scripts/journal.py:108-118` | Rows, blocks, `complete` and pin files can be removed with exit 0 (K1a, K1c, K1d, K2b). | VERIFIED | Put the number of signed rows and pinned records in the existing last line, so the ledger's `evaluate` string records it. Treat a block with rows as complete unless it says otherwise. |
| K-D6 | Medium | `tests/test_kit.py:68, 80, 119, 156, 244` | Five assertions require that the owner has not done owed work: 13 rows in 01[A], at least 5 WAITING, T06 not ready, 01 B and C WAITING. Signing B and C of case 01 in a copy made `test_a_casualty_with_no_rows_of_its_own_is_waiting` fail (run). The others are read from the assertions. | VERIFIED (:244), INFERRED (rest) | Run them on a copied kit with a fixture case, or delete them. |
| K-D7 | Medium | `scripts/next.py:23-41` | A `cases` turn with no cases is ready; a case with casualties that have no block is ready, though `evaluate.py`'s header says the loop will not start it (K4). `next.py` never looks at `rule`. | VERIFIED | `rule = "cases"` with no cases is not ready; use the evaluator's own `unwritten`. |
| K-D8 | Medium | `scripts/journal.py:144-151` | `state` is checked only for a step at that minute; the owner's words are not read. 18 of the 38 E1 PASS lines are these. | VERIFIED by reading | Fold `state` into the rows line and stop printing it as a PASS of its own. |
| K-D9 | Medium | `scripts/ledger.py:59-62` | BUILT is accepted for any turn with any text in `--evaluate` (K3). A1 to A4 are BUILT on "275 pass", from an evaluator that does not look at `planner/`; the planner test result is recorded nowhere. | VERIFIED | Refuse BUILT unless the `--evaluate` string is the evaluator's and says `0 fail`. For a turn with no engine change, say so in the row. |
| K-D10 | Medium | `scripts/evaluate.py:255-268` | E7 reads only listed files (E22), and passes a listed file that is gone (`:263`). | VERIFIED | State in AGENTS.md that HC-1 is held for five files. Fail when a listed file is missing. |
| K-D11 | Medium | `tests/test_kit.py:77, 287` and `copy_kit` | 21m51s here. Two tests run the whole evaluator on the live tree only to see it pass; most others copy the whole repository, `reference/` and `planner/` included. They share K-D3's flakiness. | VERIFIED | Delete `:77` and `:287`; the evaluator is that test. |
| K-D12 | Low | `scripts/evaluate.py:312, 325` | A misspelt `--cases` name passes (K7). `--pin` of a name that is not a case does nothing and says nothing. | VERIFIED | Fail when a named case is not found. |
| K-D13 | Low | `.claude/settings.json:6-7`; `settings.local.example.json:6, 10` | Deny rules are prefixes: `evaluate.py --cases x --pin x` is matched by the allow rule `evaluate.py --cases *` and by no deny rule; `gates.py --record .` is matched by no deny rule; `python3 -m pytest *` runs any test file a planner turn may write. | INFERRED from the patterns | Make `--pin` and `--record` need a terminal, as `clear-halt` does, and drop the deny patterns. |
| K-D14 | Low | BUILD.md:10, 73-86; HARNESS.md:10; AGENTS.md:202, 248; `turns.toml:10-13, 269`, N07; `builder.md` step 3; `cases/08_*.toml:1-11` | Stale: "4 pass, 0 fail, 7 waiting"; a turn table with N07 and without R01, H01 to H04, R17, R22, A1 to A4; "E1 to E6"; "E1 to E8"; "gates armed"; builder told to edit only `engine/` and `data/` while building planner turns; case 08 still headed as the R17 case; N07 still planned after R21 dropped it. | VERIFIED by reading | One pass, removing rather than rewriting (section 8). |
| K-D15 | Low | `scripts/selfcheck.py:47-52` | E8 imports 15 engine names; a behaviour-neutral rename turns all 48 E8 lines red. It has no notion of a platform setting, so 02_held will fail E8 when T06 lands (`FAIL E8 02_held: the case: Expected facility = {...}` in K8). The first half is already in the owner's Debt. | VERIFIED (K8), INFERRED (rename) | Skip E8 for a case the self-check cannot read, with a WAITING line. |
| K-D16 | Low | `scripts/ledger.py:63`; `scripts/gates.py:150` | Dead assignment. Gate M4 writes `<case>__nudged.toml` into `cases/` while it runs. | VERIFIED by reading | Delete the line; write the nudged copy to a temporary folder. |

## 8. Kit weight, and what to keep

| | Lines |
|---|---|
| Engine (`engine/*.py`) | 1,506 (1,234 code) |
| Engine data (`data/*.toml`) | 416 |
| Planner (`planner/**/*.py`, not tests) | 3,976 (3,171 code) |
| Planner tests | 3,518 (2,733 code) |
| **Kit**: scripts 1,588; `tests/test_kit.py` 642; `.claude/` 202; AGENTS, BUILD, HARNESS, CLAUDE 442; `learn/digest.md` 971; `turns.toml` 332; `kit.toml` 30; `ledger.jsonl` 28 | **4,235** |
| `viewer/`, kept because the kit's tests drive it | 525 |

The kit is 2.2 times the engine and its data. Without the digest it is 1.7 times.

**What earns its keep.** E2 with the event pins (sole catcher of the only changed-rule mutant no hand case saw). E8's
`scarce`, `restore` and `timers and bills` (sole catchers of three mutants). E1's row comparison with `complete`.
E3's `expect_status`. `next.py`'s refusal to start a turn with no rows, which is the one place the kit enforces
"owner first". `ledger.jsonl` as a 28-line history. The builder and reviewer prompts.

**What is ceremony.** E6 and all of `gates.py` beyond three helpers. MOVED, REPINNED and AHEAD: about 45 lines,
used for one turn (R17) that was withdrawn the same day, and the source of K-D2 and K-D4. E9's list file (empty)
and `short` lists (all done). E4 (caught nothing; costs a second play of every case). The stand-in branches. The
viewer and its tests. BUILD.md Parts 1 and 2 and HARNESS.md. The digest.

**`learn/digest.md`: landfill.** 971 lines, 91 KB, prose. R17 alone is 224 lines, for a turn since withdrawn. Its
findings are recorded three times: here, in the ledger's `findings` field and in the commit message. Its only part
with a reader is the 49 "For the owner" lines, and the live ones have already been copied into AGENTS.md's Debt list
(about 15 bullets). It grows by about 35 lines a turn with nothing that ever shortens it. Nothing reads it:
`grep` finds no script or test that opens it, and the two skills that name it only append to it.

### Keep, merge, delete

| File | Now | Action | After |
|---|---|---|---|
| `scripts/evaluate.py` | 350 | Keep. Remove AHEAD, MOVED, the stand-in branch, the NOT ARMED branch, E9's list and `short`, E4's second play for pinned cases. Fix K-D3, K-D5, K-D12. | about 300 |
| `scripts/journal.py` | 269 | Keep the record, rows, compare and judge half. Delete the 97 lines that serve only `viewer/` (`cutoff` to `time_account`). | about 170 |
| `scripts/selfcheck.py` | 439 | Keep. Run the five table-level checks once, on two or three cases, not on all 48; that is most of the evaluator's run time. | 439 |
| `scripts/refusals.toml` | 98 | Keep. | 98 |
| `scripts/gates.py` | 262 | Delete, moving `code_lines`, `functions` and `command` (about 35 lines) into `evaluate.py`; or keep M2 and M5 alone (about 60 lines) and run them always. | 0 to 60 |
| `scripts/ledger.py` | 90 | Keep; drop REPINNED and `awaiting_repin`. | about 75 |
| `scripts/next.py` | 76 | Keep; drop the stand-in and re-pin branches; fix K-D7. | about 65 |
| `scripts/long_functions.txt` | 4 | Delete (the list is empty; E9 becomes "none over 40"). | 0 |
| `tests/test_kit.py` | 642 | Keep the tests that show E1, E2, E3, E7, E8, E9, `next.py` and HALT can fail. Delete: the three stand-in tests, the three viewer tests (129 lines), the gates tests, the moves-pins test, the two whole-evaluator runs, and the five assertions of K-D6. | about 300 |
| `.claude/agents/*`, skills, settings | 202 | Keep. Correct `builder.md` step 3 for planner turns. In `/build-next`, drop step 7 (the digest). | about 195 |
| `AGENTS.md` | 265 | Keep. Take in HARNESS.md's D-1 to D-8 as eight lines. | about 275 |
| `HARNESS.md` | 46 | Merge into AGENTS.md; delete. | 0 |
| `BUILD.md` | 124 | Keep Part 3 and "If something goes wrong". Delete Part 1 (done on 22 December), Part 2 (gates) and the stale turn table. | about 45 |
| `learn/digest.md` | 971 | Delete from the working tree; git keeps it. Standing U-lines live in AGENTS.md Debt, where they already are. | 0 |
| `turns.toml` | 332 | Keep. Drop N07 (R21), the `short` lists and the stale header. | about 310 |
| `kit.toml` | 30 | Keep; `[capacity]` goes with the viewer. | 22 |
| `ledger.jsonl` | 28 | Keep. | 28 |
| `viewer/` | 525 | Delete: the planner's Read page replaces it, and AGENTS.md keeps it only "because the kit's tests drive it". | 0 |
| `reference/standin/`, `seed/` | n/a | Nothing but three kit tests uses the stand-in; nothing uses `seed/`. Can go once those tests do. | |

Total: from 4,235 lines (4,760 with the viewer) to about 2,300 to 2,400. That is roughly half, with no loss of any
check that caught a mutant in section 5. The smallest kit with the same real guarantees is: the evaluator (E1, E2,
E3, E5, E7, E8, E9), `journal.py`'s first half, `selfcheck.py` with `refusals.toml`, `next.py`, `ledger.py`, the
two prompts, AGENTS.md, and about 300 lines of tests.

## 9. The planner tests

3,518 lines, 1,793 passing here. They are not held by the evaluator, and the ledger rows for A1 to A4 carry the
engine's "275 pass" as their evidence, which says nothing about the app.

They are real. The account is checked three independent ways: against the engine reader's own totals for all 41
pinned cases; against a separate minute-by-minute recount written in `planner/tests/support.py:by_hand`; and
against literal figures for two runs. Fifteen altered records must each be refused with stated words. The chain
tests assert whole sentences for named cases. This is not restated implementation.

| ID | Mutant | Result | First test to fail |
|---|---|---|---|
| P01 | Free-but-wanted units not capped by what is still free | Caught | `test_the_states_sum_...[l1_two_bays_one_nurse]` |
| P02 | Peak counts units that are off | Caught | `test_a_bay_is_blocked_from_fit_to_move_until_the_ambulances_open` |
| P03 | `Row.held` counts off as held | Caught | `test_free_but_wanted_and_waited_...[r_delay]` (the recount) |
| P04 | Waits of no length kept | Caught | `test_who_waited_and_what_an_idle_table_was_waiting_for` |
| P05 | Free-but-wanted order ignores priority | Caught | `test_free_but_wanted_and_waited_...[r_w01]` (the recount) |
| **P06** | Blocked unit-minutes charged without the units | **Survives all 1,793** | Equivalent on today's route: every blocked holding is one unit. It will matter when a pool of more than one unit can block. The figure feeds `planner/facts.py:106`. |
| P07 | Page opens on the shortest stretch | Caught | `test_the_page_opens_on_the_longest_stretch_or_on_the_lock` |
| P08 | A wait given in the stretch's last minute reads "waited on" | Caught | `test_a_chain_says_what_was_full_...` |
| P09 | Unusable minutes not multiplied by length | Caught | same |
| **P10** | Staff appear among the free-but-wanted stretches | **Survives all 1,793** | A real gap: `r_delay` has 900 doctor point-minutes free but wanted, and no test says staff are left out of the list. |
| P11 | Lock loop collects holders from the first step | Caught | `test_a_lock_closes_on_casualties_...[r_l01]` |
| P12 | Locked list ordered by time, not most needed first | Caught | `test_facts.py::test_a_lock_is_told_in_full_and_the_most_needed_first` (nothing in `test_chain.py`) |

Two cautions. The pinned cases are the test inputs, so the planner inherits the pins' blind spots: where every
pinned run has a property (one unit per blocked holding), a figure that depends on it is untested. And the literal
figures "the papers read from two runs" were themselves read from engine runs.

## 10. Hand cases owed, and the three worth most

Owed today:

| Case | What is owed | Can the engine play it? |
|---|---|---|
| `01_110` | Rows for B and C; A is still a draft "not by the owner" | Yes |
| `08_priority_across_requests` | Blocks for B and C; the header still describes withdrawn R17 | Yes |
| `03_priority` respelt (Debt, T08 U2) | A copy with ids reversed | Yes |
| `02_held` | Three blocks; drafts sit in comments awaiting signature and answers to Q1 to Q7 | No: refuses every platform setting |
| `s1_role1plus`, `s2_role2_two_tables` | Facility file, casualties, rows | No |
| `s3_110_ward`, `s4_110_resus`, `s5_owner_layout` | Facility file, casualties, rows | No |

Ranked by assurance bought per minute of the owner's time:

1. **Case 03 with its ids respelt (A to Z, B to Y, C to X, D to W). About five minutes.** It is a rename of rows
   already signed; no new derivation. It is the only statement anywhere of "then by time of asking", the second half
   of HC-12, which is the owner's first rule of care. I ran it: it passes on the engine as it stands and fails
   mutant E03, which nothing else catches. The file is at `review_mutants/03_respelt.toml`.

2. **Case 01: sign A, write B and C, mark all three `complete`, and give `leaves_with` including
   `repeat_after_care`. About twenty minutes.** The engine already plays it and the rows can be checked against the
   record in the viewer, so this is checking, not deriving. It turns the first and richest case (a ventilated T1, a
   ward-level T2 overtaken by a later T1, a return to theatre that does not fall due) from a draft and a circular
   pin into a signed statement, and it is the only place `repeat_after_care` would be signed at all. Note K-D6:
   signing B and C breaks a kit test that must be removed first.

3. **Case 08: blocks for B and C under R22, and a new header. About fifteen minutes.** R22 is the newest rule of
   behaviour and replaced a rule built and withdrawn on the same day. It is held only by pins that were moved and
   moved back, on the word of a re-pin record written by an assistant. B and C are the two casualties in which
   hold-back and no hold-back differ; A's rows pass either way. The engine plays the case today.

`02_held` and s1 to s5 are worth more in the end, since they carry R13 to R15, R19, R20 and the whole of stage 4.
They buy nothing today: the engine cannot play them, the rulings behind 02 are open, and with K-D4 unfixed signing
any of them turns the evaluator red.
