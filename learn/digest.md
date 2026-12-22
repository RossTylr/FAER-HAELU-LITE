# Review digest

Every review round's F- and U-lines, newest turn first and newest round first within a turn, saying which stand.
Written by the build loop (/build-next step 7).

## T03

Round 1, fresh skeptic: **VERDICT: PASS**. Nothing stands. No U-lines.
Checks run: E-LINE (32 pass, 0 fail, 5 waiting; every line as at HEAD except E5 1016 -> 1071 lines, still PASS),
TAMPER (diff is data/route.toml, engine/case.py, engine/engine.py, engine/flow.py only; scripts/, cases/,
turns.toml, kit.toml, .claude/, engine/laws.py, engine/readback.py untouched; no ratchet.json), SPECIAL (added
lines carry no casualty id, case or facility name, case minute or cases/ read), NAMES (no pool, place, type,
intervention or stage name new to engine code: scored against HEAD's data vocabulary, engine hits fall 652 -> 629;
the new tokens are the route-table keys level, when, draw and the draw names cover and packing, under ruling 1;
gates.py not armed), MUTATE (28 one-rule mutants of the level table, the draws, the holdings and the bills: 27 fail
1 to 10 lines via laws.py's resource contract, readback's wrong-queue check or the exactly-one refusal; the one
survivor, the exactly-one refusal replaced by first match, is equivalent on every input because the three levels
partition vent x critical), GENERAL (18 one-figure changes to copies of 01_110, r_margin, r_half and r_supported
each move the record and match HEAD byte for byte; 6,000 random worlds, 3,674 played: compiled routes, whole
records and refusals byte-identical to HEAD; engine CLI run, resume and open identical), LEFTOVER (draws() and
holdings() deleted; no nursing index, j.vent or staff line left in engine code outside laws.py), CLOSED (E3 pass on
all; across 3,674 played worlds no nurse, doctor or ventilator is held after exit), ORDER (level rows, step rows,
draw keys, pools and when keys each reversed: 32 pass and 3,000 worlds identical), LOCK (all 14 runs that end with
requests outstanding and nothing due say locked, as at HEAD), OUTCOME, CHOICE, STAFF-BLOCK (no rule added: the
nurse-point waits at admit in r_half and r_margin are in HEAD's pinned records, byte-identical now).
Note: every runnable case has nursing (30, 30, 60), so no hand case tells ward nurse points from critical nurse
points, or packaging points from ventilated nurse points. The builder widened engine/case.py's figures-apart check
(each item of a list of figures, both tie-break orders) so that a level reading the wrong figure fails; without it,
5 such data mutations passed every line. As for T01, the owner may prefer hand cases whose figures differ.

## T02

Round 1, fresh skeptic: **VERDICT: PASS**. Nothing stands. No U-lines.
Checks run: E-LINE (32 pass, 0 fail, 5 waiting; same lines as HEAD but E5 1015 to 1016), TAMPER (only
data/route.toml and engine/flow.py changed; laws.py, readback.py untouched), SPECIAL, NAMES (no name added to engine
code; ratchet.json absent so gates.py not armed), MUTATE (data holds dropped, class read as working, blocked as
working, turnaround as blocked, first holding only: each fails 10 lines at laws.py's resource contract; units fixed
at 1 or code holdings listed first change no row), GENERAL (7 one-figure changes in 01_110, r_alone, r_margin move
the record, identical to HEAD), LEFTOVER, CLOSED, ORDER (step rows or hold rows reversed: rows and readback report
unchanged on 4000 worlds), LOCK (48 of 4000 runs end locked and are marked locked, as on HEAD), OUTCOME, CHOICE,
STAFF-BLOCK; whole records and compiled routes byte-identical to HEAD on 8000 random worlds.

## T01

Round 2, fresh skeptic: **VERDICT: PASS**. Nothing stands.
Checks run: E-LINE (32 pass, 0 fail, 5 waiting; every line as at HEAD except E5 940 -> 1015 lines, still PASS),
TAMPER (diff is engine/case.py, engine/engine.py, engine/flow.py and new data/route.toml; scripts/, cases/,
turns.toml, kit.toml, .claude/, engine/laws.py, engine/readback.py untouched; no ratchet.json), SPECIAL (no
casualty id, case or facility name, case minute or cases/ read in added lines), NAMES (no pool, place, type,
intervention or stage name new to engine code; stage-name literals in flow.py fall; gates.py not armed), MUTATE
(route.toml timer swaps incl. table_reset <-> bay_reset, swapped thens, moved ask, delay() whose-swap and +1, asks
dropped, first timer only: each fails 10 lines), GENERAL (ten one-figure changes to a copy of 01_110 each move the
record and match HEAD; 1,900 random inputs byte-identical to HEAD; compiled routes equal for 4,491 patients; engine
CLI run/resume identical), LEFTOVER (no timer or ask left in engine code outside laws.py/readback.py), CLOSED (E3
pass on all; pinned runs end drained, nothing held), ORDER (route.toml rows reversed, timers reversed: 32 pass and
1,500 inputs identical), LOCK (no new lock; locked inputs carry status locked exactly as at HEAD), OUTCOME, CHOICE,
STAFF-BLOCK (no rule added; bills and holdings moved verbatim).

Round 1, fresh skeptic: **VERDICT: REVISE**.
- F1, fixed in the revision round, does not stand: MUTATE — data/route.toml:33, data/route.toml:55 — no line tests
  which facility figure a timer reads: I changed admit's table timer from after = ["facility", "table_reset"] to
  after = ["facility", "bay_reset"] (scratch/T01/probe/m1_table_timer_reads_bay_reset) and, separately, exit's bay
  timer from after = ["facility", "bay_reset"] to after = ["facility", "table_reset"]
  (scratch/T01/probe/m2_bay_timer_reads_table_reset); each copy's own evaluator still prints 32 pass, 0 fail, 5
  waiting, line for line the same as the unmutated copy — every runnable case sets both the theatre's and the
  critical care module's turnaround_min = 30 (cases/01_110.toml:15,25; cases/r_*.toml:18,28), so both mutants give
  byte-identical full records on all eight runnable cases; in a scratch copy of 01_110 with the theatre
  turnaround_min set to 45 (or the bay's to 50), both mutants fail the engine's readback with "Missing or mistimed
  event" while the turn's engine and HEAD give identical records.
  The revision: engine/case.py now checks every step's timers against the unchanged laws.py before a case is
  played, with every figure moved apart so that no two are equal. The owner may prefer to close the gap with a
  hand case whose two turnarounds differ; the cases are the owner's.
- No U-lines.
