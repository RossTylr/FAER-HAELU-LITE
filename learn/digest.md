# Review digest

Every review round's F- and U-lines, newest turn first and newest round first within a turn, saying which stand.
Written by the build loop (/build-next step 7).

## N02

Round 1, fresh skeptic: **VERDICT: PASS**. Nothing stands. No U-lines.
Checks run: E-LINE (140 pass, 0 fail; against HEAD only E5 1154 -> 1197 and E7 N02 FAIL -> PASS changed), TAMPER
(diff is data/route.toml, engine/case.py, engine/engine.py, engine/flow.py only; laws.py, readback.py and protected
paths untouched), SPECIAL (no casualty id, case or facility name, hand-case minute or cases/ read in added engine
lines), NAMES (no pool, place, type, intervention or stage name added; gates not armed), MUTATE (19 single changes:
17 fail the evaluator; the 2 survivors, late step written via the calendar at minute 0 and start step taken as the
first row, give the same record on every input the laws accept), GENERAL (r_delay ready_min 450 -> 451 and -> 0,
arrives_min 0 -> 7, handover_min 15 -> 18 each move the record; 1,952 perturbed worlds with cut-and-resume
byte-identical to HEAD; all 44 case files same record or same refusal), LEFTOVER, DODGE (no listed word in any
spelling in engine/engine.py, none moved to flow.py or case.py, comments and f-strings included), CLOSED (late
holder always releases; nothing held at end), ORDER (all route.toml row groups reversed: 140 pass, 0 fail), LOCK
(35 stalled generated runs all reported locked, as at HEAD), OUTCOME, CHOICE, STAFF-BLOCK, TRIAGE.
Note: the second survivor means that code taking the first [[step]] row as the start would go unnoticed while
"entry" is written first; the data marks the start explicitly (start = [...]), and the reversed-rows probe passes
with the code as built. Unarmed M1 rises 882 -> 1074 with the new route-table words.

## N01

Round 1, fresh skeptic: **VERDICT: PASS**. Nothing stands. No U-lines.
Checks run: E-LINE (139 pass, 0 fail, 14 waiting; E7 N01 PASS; working tree identical to HEAD 2a22f84, so every
other line stands as at T05), TAMPER (git diff HEAD empty, nothing untracked outside scratch/; engine/laws.py,
engine/readback.py, scripts/, cases/, turns.toml, kit.toml, .claude/ untouched), SPECIAL (no diff; engine/flow.py
names no casualty id, case or facility name or case minute and reads no cases/), NAMES (token scan of
engine/flow.py names, strings, f-string parts and comments: only route-table structure words, holding class "free"
and figure owners "casualty"/"facility"; gates not armed), MUTATE (no rule added; flow.py's give-back rule changed
to free every pool a step names: 32 fail at the laws' resource contract), GENERAL (01_110 copy: A surgery 150->163
and B arrival 30->1000 move the rows; B arrival 30->47 moves B's entry event), LEFTOVER (nothing moved; no route
left in code beside data/route.toml), DODGE (none of the 21 listed words in flow.py as a name, string, f-string
part, comment, fragment or index; listed-word counts per engine file at T00 to T05 unchanged outside flow.py, which
went 67 -> 0; opaque random renames of 11 steps, 7 pools, 2 draws, 4 fields, 2 words and 2 setting values, rows
reversed, compile the same route for 480 casualty-settings in 32 cases), CLOSED (E3 pass on all 34), ORDER
(route.toml rows and keys reversed: 139 pass; holdings and timers reversed within steps: all 34 row pins hold,
events differ only in the documented order of changes), LOCK (all 32 pinned runs end drained), OUTCOME, CHOICE,
STAFF-BLOCK, TRIAGE (no engine or data change).
Note: no engine change was needed. T04 and T05 had already taken every listed word out of engine/flow.py; this
turn records N01's E7 line, which the evaluator now holds for good.

## T05

Round 1, fresh skeptic: **VERDICT: PASS**. Nothing stands. No U-lines.
Checks run: E-LINE (138 pass, 0 fail, 14 waiting; line for line identical to a HEAD copy run with --building T05
except E5 1115 -> 1154 lines), TAMPER (diff is data/route.toml, engine/flow.py and a docstring in engine/case.py;
engine/laws.py, engine/readback.py, scripts/, cases/, turns.toml, kit.toml, .claude/ untouched, no protected file
modified since T04), SPECIAL (no casualty id, case name or case minute in the 86 added engine lines, only structural
0/1/2; no read of cases/), NAMES (token scan of engine/flow.py: no pool, place, type, stage or leaving-record word
left, only holding class "free" and figure owners "casualty"/"facility"; gates not armed, no ratchet.json), MUTATE
(16 of 18 mutants of owing/leaving/lookup and the [[leave]] rows fail the evaluator with "Onward needs differ" or
figure errors, including less reading trip when settle equals trip in the real figures; the 2 survivors cannot
change a record: the non-critical row's less.repeat_after_care is unreachable under contract.py:194, and the
exactly-one guard over the two disjoint rows), GENERAL (01_110 copies: ward +7, critical +11, repeat -3,
fit_to_move +5 moved the leaving record by exactly those amounts; arrival +1 and surgery +100 left it unchanged),
LEFTOVER (onward() removed, no copy beside the data), DODGE (not applicable, T05 lists no gone), CLOSED (E3 pass;
all 32 pinned runs end with nothing held, nothing taken after exit), ORDER (leave rows swapped and owed keys
reordered: 138 pass, 0 fail), LOCK (all 32 pinned runs drained, nothing waiting or due), OUTCOME, CHOICE,
STAFF-BLOCK, TRIAGE (no queue, allocation or facility change; the leaving record does not move with waiting and no
need rises).
Note: engine/flow.py now names no pool, step, place kind or leaving-record word; N01's E7 line already passes.
The one new general rule (a field read from a figure the casualty does not have is written empty) is reached only
by return_to_theatre_due_min, as before, since contract.py makes the other figures whole numbers.

## T04

Round 1, fresh skeptic: **VERDICT: PASS**. Nothing stands. No U-lines.
Checks run: E-LINE (138 pass, 0 fail, 14 waiting; every line as at HEAD except E5 1071 -> 1115 lines, still PASS),
TAMPER (diff is data/route.toml, engine/case.py, engine/flow.py only; scripts/, cases/, turns.toml, kit.toml,
.claude/, engine/laws.py, engine/readback.py untouched; no ratchet.json), SPECIAL (added engine lines carry no
casualty id, case or facility name, case minute or cases/ read; their integer literals are indexes, nought and one),
NAMES (every pool, request, draw and admission word leaves engine/flow.py; the only new data words are the
route-table fields bill, request, setting, units, less under ruling 1; gates.py not armed), MUTATE (53 mutants of
the bill rows, bills(), settled(), amount() and agree(): every one that changes a bill fails 8 to 34 lines, and the
data mutants still fail on readback's "Wrong queue" with agree()'s bill check removed; the survivors are first or
last match while exactly one bill matches, the missing-pool and stray-bill refusals that no valid input reaches, a
nought-unit no-op, agree()'s bill check itself removed or weakened, and, with that check removed, dropping or
clamping negative units, which no valid input yields), GENERAL (12 one-figure changes to copies of 01_110,
r_margin, r_half and r_supported each move the record, byte-identical to HEAD), LEFTOVER (no bill computation left
in engine code outside laws.py; contract.py:136 is the unchanged facility-file check), DODGE (n/a: T04 lists no
gone), CLOSED (E3 pass on all; no holding by an exited casualty in 2,871 played random worlds), ORDER (step, level
and bill rows and every key reversed: same evaluator output, and identical records on 4,000 random worlds), LOCK
(all 41 random runs ending with requests outstanding and nothing due say locked), OUTCOME, CHOICE, STAFF-BLOCK (no
rule added: the staff-point waits at admit or package in 11 of the 32 pinned cases are byte-identical to HEAD),
TRIAGE (queue order untouched); 4,000 random worlds including invalid ones: records, refusal messages and compiled
routes byte-identical to HEAD; engine CLI run, resume and open identical.
Note: the owner's unattended pack (20b69a1: wider pins with every event, E7, N01 to N07, HC-12) landed while this
turn was being built; the builder re-baselined on it and the skeptic reviewed against it. Not done, by ruling 1:
the facility file does not say which pool gives each role. A bill names the engine's pool, and contract.py's
resolve() still maps the facility's modules to pools; a new facility field would have stopped the turn. Turn N04
moves that map into a data table.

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
