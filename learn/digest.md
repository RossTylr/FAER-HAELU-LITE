# Review digest

Every review round's F- and U-lines, newest turn first and newest round first within a turn, saying which stand.
Written by the build loop (/build-next step 7).

## W2

Round 2, fresh skeptic, on the revised tree: **VERDICT: REVISE**. There is no second revision, so both findings stand. The
sentence that F1 shows to be untrue, at the head of `data/facility.toml`, was put right after the review, and the head of
`data/route.toml` now says the same limit (comments only).
- (stands) F1: SIZE — `engine/flow.py:317-318` — The lines that tell which kinds of place a route takes nobody to do not tell
  it of a route on which casualties part by `when`: every step is paired with every level of care, and whether casualties at
  that level come to that step is not asked. So a route can take nobody to a place, whoever comes, and still be played with
  nothing said. — Hand case 12's facility, by the standard route and a stay in the ward for casualties who are not ventilated.
  With that timer's `when = { vent = false }`, 5 of 9 casualties are in the ward. With that one word changed to `true` it is
  still played: drained at 3535, the ward free from first to last and nobody ever in it, and the app's Read page does not say
  that the route goes past it. Only a route written out in a file can be like this: the app writes none, and neither route in
  `data/` is.
- (stands) F2: SIZE — `engine/flow.py:320` — `held` is worked out from the pools, so a kind of place that gives no pool is
  never seen. — In a copy whose `data/facility.toml` lists a kind "tent" that no row of `data/pools.toml` counts, hand case
  01_110 holding one is played, drained at 1440, and nothing is said. The tables list no such kind, so no facility file
  reaches it now.
- U1: CLOSED — Unknown — Whether a fault of a route that shows only when it is played is still to be refused in the words it
  was before. A facility with a ward, by the standard route without the row that gives the bay back, was refused with "A
  holding is never released", and is now refused in the new words.
- U2: For the owner: MUTATE — `engine/engine.py:29-30`. The refusal taken out: 335 pass, 0 fail. — The kinds of place a
  facility holds and the kinds its route takes somebody to: they are the same in every case the evaluator plays.
- U3: For the owner: MUTATE — `engine/flow.py:317-321`. Four rules broken one at a time, each 335 pass, 0 fail, each caught by
  the app's tests. — A pool the route only gives back and one it takes; a draw of nought and a draw of some; the platform
  every facility has and a route that uses no vehicle; the pools one kind gives and those of them its route uses.

Round 1, fresh skeptic: **VERDICT: REVISE**. F1 and F2 went back to the builder, with S1 and S2 from checkers run beside it on
copies. All four had one cause, a mark that kept a name from being parted at its hyphens, and it was taken out.
- (fixed) F1: GENERAL — `planner/ui/blocks.py:92` — A laydown name joined by hyphens is never parted, even where it does not
  fit, so long names of that kind still push figures off the edge of Compare, which the turn says it cures. — Three saved
  laydowns on the app's own Compare page in Chromium. In a 1,440 window (tables shown 1,200 wide) with names of 30 and 31
  letters the widest table is 1,232 px: of its 110 figures 5 are off the page and 17 are cut through, and under "Staff drawn"
  -512 shows as "-5". With names of 39 and 40 letters it is 1,531 px, with 44 of 110 off the page, as many as before the turn.
  In a 1,100 window with names of 28 letters it is 1,160 px of 1,020, with 22 of 110 off. With line 92 taken out all of these
  fit.
- (withdrawn) F2: GENERAL — `planner/ui/blocks.py:92` — A name with no space in it is still parted where it would have fitted,
  at `)(`, `,(`, `?` and `…`, which the turn's entry says it must not be. No figure is cut by this. — `1/1/0(two-bays)(ward)`
  and two like it stand on two lines in three of the four tables. The sentence in the entry was the loop's own and not the
  owner's. It cannot be kept together with "no figure is cut off", so it went, and a head may now wrap at any joint in a name.
- (fixed) S1: a name copied out of the head of a table carried the mark with it, and "Name for a copy" then refused it.
- (fixed) S2: a name joined by a dash other than a hyphen was parted where one joined by hyphens was not.
- U1: For the owner: MUTATE — `engine/flow.py:317-318`. Counted as taken, one at a time: a place the route only gives back,
  only asks for, only opens late, takes at nought units, or takes by a draw that gives none of it. Each still gives 335 pass,
  0 fail with the drafted row for `scripts/refusals.toml` in place. That row does catch the refusal itself taken out (53 lines
  fail). The app's tests catch every change in U1 to U5; no evaluator line does. — A kind of place the route takes somebody
  to, and one it names only in that way.
- U2: For the owner: MUTATE — `engine/flow.py:321`. A kind counted as used only if every pool it gives is taken: 335 pass, 0
  fail with the drafted row. — Two pools of one kind, one the route takes and one it does not.
- U3: For the owner: MUTATE — `engine/flow.py:317`. Only the levels of care of the casualties who come are looked at, or only
  the last level written: 335 pass, 0 fail with the drafted row. — For the first, the levels of care on the list and those the
  route writes. For the second, the kinds of place the last level takes and those another level takes.
- U4: For the owner: MUTATE — `engine/flow.py:321`. `kinds &` taken out, so that the platform counts as a kind of place: 335
  pass, 0 fail with the drafted row. — The platform a facility must have, and a route that uses no vehicle.
- U5: For the owner: MUTATE — `engine/engine.py:29-30`. The check made before the casualties are read, or only the first
  unused kind named: 335 pass, 0 fail with the drafted row. — For the first, two faults in one facility: an unused kind of
  place, and a casualty with no place for its care, who is to be named first. For the second, two unused kinds in one
  facility.
- U6: GENERAL — Unknown — Whether `data/facility.toml` may list a kind of place that no row of `data/pools.toml` counts. If it
  may, the engine never finds that kind unused, because `held` (`engine/flow.py:320`) is read from the pools. The tables list
  no such kind today.
- From the checkers, known and left: units written as a figure or a list that comes to nought for everybody are not seen to be
  nought (`engine/flow.py:318`); a fault of a route that shows only when it is played or read back is named after this
  refusal, not before it; and `run`, `resume` and `restore` given a wrong minute, pin or plan for such a facility now answer
  with this refusal first (`engine/engine.py:30`).

## A13

Round 2, fresh skeptic, after the one revision: **VERDICT: PASS**, no finding; 23 rules broken one at a time, 20 caught. F1 to
F3 and S1 to S10 of round 1 are closed: each was done again on the revised tree, with all the tests, 565 recorded pages and
some 400 random runs. This review was begun twice: the first had reported nothing when S10 was seen, and was stopped for it.
U1 and U2 are round 1's again.
- U1: For the owner: MUTATE — I took out `hand().taken += 1` at `planner/store.py:231`, which starts the boxes afresh when a
  place is added or taken away. The copy's evaluator (335 pass, 0 fail) and all 2,482 of the app's tests still pass. But after
  "Take the ward away" on a file that writes its ward before its bay, the bay's boxes show the ward's turnaround (45, where 20
  is in hand) and the ward's name. — The ward's turnaround and the bay's, in a laydown that writes its ward first, with the
  bay's turnaround box read after the ward is taken away. Both are 30 in the test that has such a laydown
  (`planner/tests/test_laydown_page.py:664`).
- U2: For the owner: MUTATE — I took `side.reading.beds.get(r)` out of what `alike` compares at `planner/compare.py:161`. All
  2,482 of the app's tests still pass, and the evaluator reads nothing under planner/. But Compare, on one bed and one surge
  place against two beds, then leaves the ward undrawn as having done "the same in every design", though surge is 375 and 0
  unit-minutes. — How two wards with the same number of places in all divide them between beds and surge places (one and one
  against two and none).
- U3: For the owner: MUTATE — I took out the half of `Catalogue.uses` that reads what a route's requests ask for, at
  `planner/catalogue.py:213`, leaving only what its steps hold. All 2,482 of the app's tests still pass, and the evaluator
  reads nothing under planner/. A probe showed that the engine does play a route that asks for a place none of its steps
  holds. — The kinds of place a route in data/ asks for and the kinds its steps hold; they are the same in both routes there.

Round 1, fresh skeptic: **VERDICT: REVISE**. F1 to F3 went back to the builder, with S1 to S9 from checkers run beside it on
copies, and S10, seen in a real browser once those were fixed.
- (fixed) F1: GENERAL — `planner/catalogue.py:242-246`, shown by `planner/pages/laydown.py:91-92` — For a hand case's own
  laydown, the line saying which route plays it names the route the app would choose, not the one the file goes by. Laydown
  then contradicts itself. — I took the `route = "ward"` line out of a scratch copy of hand case 13, opened it from Read and
  looked at Laydown. The notice says "The route ward plays the kinds of place this laydown holds, and its file goes by the
  standard route." Places says "This laydown goes by the route ward because it has a theatre, a critical care place and a
  ward." The engine plays that file without ever holding the ward. It fails the other way round too: with `route = "ward"`
  written into 01_110, Places says "goes by the standard route". No file in cases/ is like this today.
- (fixed) F2: GENERAL — `planner/pages/laydown.py:87-88` and `:97`, with `planner/catalogue.py:258` — Laydown stops with an
  exception on a file that holds two wards, a fault the app has its own sentence for ("This laydown writes one kind of place
  twice: ward."). Each ward gets a "Take the ward away" row, and both rows have the key `place/ward`. — I saved hand case 13's
  laydown with a second ward in a temporary designs folder and opened it with the page's own "Open it". The page raises "There
  are multiple elements with the same `key='ui-row-place/ward'`", draws only Places (17 boxes), and raises it again on redraw.
  HEAD draws the same file whole: Places, Staff, Platforms and Policy, 33 boxes, no exception. Only a file edited by hand can
  hold two wards; the app cannot make one.
- (fixed) F3: GENERAL — `planner/store.py:401` — The warning shown before a file is opened counts the app's own route as one
  of the planner's figures whenever the file and the laydown in hand differ in having a ward. The comment above it (399-400)
  says the route is no figure. — I saved a laydown "mine" with a ward, took the ward away, and chose the file under Open. The
  page says "7 figures of it are not what the file holds". The seven counted are the ward's kind, name, beds, surge places,
  turnaround and step-down time, and `route`. Without the route it is 6.
- (fixed) S1: this turn's own, and it lost work — a copy taken while an added ward was blank or half filled in could never be
  saved ("planner.copied.facility.module.2.beds: a NoneType (None) cannot be written"). Older, of the same cause: a copy taken
  while a box held 1.5.
- (fixed) S2, with F3: of the seven only four are the planner's figures.
- (fixed) S3: on Compare, a critical care place that goes by the name of another laydown's ward was not told apart from it
  (`planner/words.py`, `together`).
- (fixed) S4: on Compare, a third laydown with a ward hid that the two others differ in the levels of care their critical care
  place gives ("B differs from A in none of them").
- (fixed) S5: older, and with a ward it reached the bay — in a chain, a casualty who had left a place that was being reset was
  said to have held it, and so to have kept others from it (`planner/chain.py`, `behind` and `full`).
- (fixed) S6: a file whose list of what is assumed names no figure stopped "Take the ward away" (`planner/design.py`,
  `moved`).
- (fixed) S7: a chain left out that the casualty in the ward was itself held up by the ambulance, and by whom, where the names
  of what was short had been told already for other minutes: 82 of 8,103 stretches in 400 random runs with a ward, none of
  7,605 without one.
- (fixed) S8: two refusals said that the model needs care "to be more than the minutes until a casualty is fit to move". With
  a ward that is untrue: it holds the care against the figure itself.
- (fixed) S9: of a file that names a route that there is not, Laydown said that "a run of this laydown goes by" it.
- (fixed) S10: this turn's own — with three of the app's own worked examples on Compare, the fourth's longer name made some
  tables wider than the 1,000 pixels each was given, on a page of 1,200: the last column stood out of sight, or its figures
  were cut through, so that "-206" could be read as another number (`planner/ui/blocks.py`, `ledger`).
- U1: For the owner: MUTATE — I took out `planner/store.py:231`, so the boxes are not begun anew when a place is added or
  taken away. The copy's evaluator (335 pass; it reads nothing in planner/) and all 2,431 app tests still pass, although the
  bay's boxes then show the ward's name and turnaround. — The ward's turnaround and the bay's would have to differ, in a
  laydown that writes the ward before the critical care place, with the bay's boxes read after the ward is taken away.
- U2: For the owner: MUTATE — I left the beds out of what makes two lanes alike (`planner/compare.py:160`). All 2,431 app
  tests pass, although Compare then draws no lane for a ward whose surge differs. — Two laydowns whose wards have the same
  number of places in all would have to differ in how many are beds: 1 bed and 1 surge place against 2 beds.
- U3: For the owner: MUTATE — I stopped cutting the surge strip to the minutes viewed (`planner/charts.py:398`). All 2,431 app
  tests pass. — The minutes viewed and the minutes of surge would have to differ: one stretch shown by itself, with surge that
  begins before it or goes on after it.
- U4: For the owner: MUTATE — I worked out the side margin without the surge places (`planner/charts.py:187`). All 2,431 app
  tests pass, although the margin is then 105 pixels where the label needs 133. — The length of the ward's line of beds and
  surge places would have to differ from every other name at the side by being longer, as "10 beds, 10 surge" is.
- U5: For the owner: MUTATE — I made `due < until` into `due <= until` (`planner/messages.py:125`). All 2,431 app tests pass.
  — The cause of the refusal would have to differ while the two times are equal: a casualty due back in theatre in the very
  minute it is fit to step down, refused with "care still owed needs an integer >= 0" by a route its file writes out.

Small, and left:
- on Compare, of figures that tie, the minutes a place stood blocked now come before the minutes it was free but wanted, for
  laydowns with and without a ward (`planner/compare.py`, `idle`). Both are true, and the worked examples read as they did.
- older: in one laydown, a critical care place named "ward" and the ward itself give two figures one name in "What has
  changed" and in refusals.
- older: "1 minutes after", where a figure is 1.
- with a ward's name of more than about 25 letters and figures of five digits, the account's surge column falls off the right
  of the table and has to be scrolled to.
- a chain on Read does not tell again of a casualty it has told of once: older, where a second wait of its own holds up the
  same stretch (150 of 7,605 stretches in 400 random runs without a ward, 217 of 8,103 with one); and rarely where one wait
  goes on while others come to ask (7 of 6,522 chains with a ward, 118 before the revision). What is said is true, and the
  casualty's own stretch says the rest.
- a file written by hand that holds one kind of place twice, which the engine refuses: with its ward anywhere but last, taking
  the ward away or putting it back makes the warning count more figures than were changed (`planner/design.py`, `paired`). It
  never says too few.
- older: on Compare a row's name is cut at 350 pixels, and names of laydowns longer than the worked ones can still make a
  table wider than the page; it then scrolls under its names.
- closed by this turn: A12's first small line (a third kind of place in `data/facility.toml` made the app refuse every laydown
  without one).

## W1

Attempt 2: **BUILT**. The owner corrected the four checks in `scripts/` (be6441e) and accepted both capabilities (R42), so the
attempt was brought back as it stood: 335 pass, 0 fail, 8 waiting for the owner. Attempt 1's E8 line stands no longer, and the
patch it names is applied; its U3 is U1 here.

Round 1, fresh skeptic: **VERDICT: PASS**, no finding. Four checkers ran beside it on copies, and a second agent tried to
refute each thing they found. What they found in sentences went to the builder as S1 to S8; no line of `engine/` and no row of
a table changed after the PASS.
- U1: TRIAGE — Unknown — whether a facility that has a ward and names no route may be played at all. R36 gives it the standard
  route; HC-12 and R37 put a ward-care casualty in the ward first. Case 12 without its `route` line now plays to 1275 (HEAD
  refused it: "Unsupported module kind"). W, ward care only, is in the ITU bay from 435 to 720, though that bay has
  `stands_in_for = []`. The ward is free for all 1,275 minutes, 5 beds change nothing for W, and the record does not say so.
  Only the comment at data/facility.toml:7 tells the writer to name the route. — The checkers found the same. For the owner: a
  refusal, in general words, when the route takes nobody to a kind of place the facility holds, is two or three lines of
  `engine/`; it was tried on a copy, 335 pass.
- U2: GENERAL — Unknown — whether minutes in the ward count towards a return to theatre. data/routes/ward.toml:171 and :180
  say they do not; no ruling says either. With B alone and a return due at 1440, moving fit_to_move_min from 240 to 480 keeps
  B 240 minutes longer in the ward. Ward care owed moves from 4080 to 3840, but repeat_after_care stays at 1200 (on the
  standard route it moves from 1200 to 960). If they do count, a return due at 300 falls due while B is in the ward, and
  engine/contract.py:320, which compares it with settling alone, lets it through: B leaves 525 minutes after admission with 60
  "still to come".
- U3: For the owner: MUTATE — made a casualty fit to step down after fit_to_move_min (R39), then made the two waits of R41 run
  for step_down_after_min; 335 pass, 0 fail each time — step_down_after_min and fit_to_move_min (both 240 in cases 12 and 13).
- U4: For the owner: MUTATE — made a ventilated casualty step down to the ward (R40), then gave it no ventilator; 335 pass, 0
  fail each time — a ventilated casualty beside one who is not, in a facility with a ward (cases 12 and 13 have none).
- U5: For the owner: MUTATE — took `ward` out of the `operate` bill (data/routes/ward.toml:136), so surgery no longer waits
  for a ward place (R38); 335 pass, 0 fail — a ward-care casualty who asks while the ward is full and the table is free,
  beside one who asks while a ward place is free (a second W arriving at 160 in case 12 shows it).
- U6: For the owner: MUTATE — changed what a stepped-down casualty leaves with: fit_to_move_min instead of step_down_after_min
  taken off critical care; nothing taken off critical care, ward care or the return to theatre; class "stretcher". 335 pass, 0
  fail each time — step_down_after_min and fit_to_move_min, with a leaves_with for B and a return_to_theatre_due_min (neither
  case gives a leaves_with).
- U7: For the owner: MUTATE — turned the ward place round in the bay's minutes, then the bay in the ward's at step-down; 335
  pass, 0 fail each time — the ward's and the bay's turnaround_min (both 30).
- U8: For the owner: MUTATE — drew 60 nurse points instead of 30 for a stepped-down casualty in the ward, then drew none for
  anyone in the ward; 335 pass, 0 fail each time — nurse rows for the ward stays (neither case has any), with
  ward_nurse_points and 60 / nurse_not_ventilated apart (both 30).
- U9: For the owner: MUTATE — on the ward's route, let packaging start without an ambulance; left the ward place "working"
  while its casualty waits for one; left out the ambulances that open late. 335 pass, 0 fail each time — the ambulances'
  ready_min and the minute a casualty in the ward is fit to move (ready_min = 500 in case 12 shows all three; one ambulance
  instead of two does not).
- U10: For the owner: MUTATE — in `way` (engine/flow.py:261), kept the steps a casualty never comes to, then dropped the
  refusal "never comes to the step it leaves at"; 335 pass, 0 fail each time, and no route in data/ shows either — for the
  first, the steps two casualties come to, where one step takes by number a pool the facility lacks; for the second, a
  casualty whose timers reach the leaving step beside one whose do not, with that refusal's words expected (without it the
  reader still refuses, as "A holding is never released").
- U11 (checkers): `engine/contract.py:313` and `:320` hold a casualty's critical care, and its return to theatre, against
  fit_to_move_min, also where the ward's route gives it step_down_after_min in the bay. Critical care of 200 with a step-down
  after 120 is refused though 80 would still be owed; a return due at 300 with a step-down after 480 is refused as "B care
  still owed needs an integer >= 0", which names no figure a planner wrote; one due at 480 is played, with 0 still to come.
- U12 (checkers): a route in which some casualties come to a step by a timer and others by a request of its name is played by
  the scheduler and refused by the reader ("Dispatch before due items", `engine/readback.py`, `read_action`). No route in
  data/ has one.
- U13 (checkers): `plus` in `data/pools.toml` may name the pool's own field, which is then counted twice; a wrong row there is
  caught by the pins, and by nothing else.
- U14 (the builder): out of date before this turn, and left: README.md's table of hand cases stops at `08_`; SCALING.md lists
  T08 U2 as open, which case 09 closed, and says that B and C of case 01 wait for rows.
- (fixed) S1 to S8 (R35), sentences: what a facility with a ward and no route is played as; when a figure the facility lacks
  is refused; the nurse points of a casualty being packaged in the ward; why a route that comes round is refused; the words a
  second way to the leaving step is refused in; and what README.md and SCALING.md said of the ward, the counts and the app.

Attempt 1: **BLOCKED** at the evaluator (333 pass, 2 fail, 8 waiting for the owner). No skeptic has read it. The two are line
E8 on cases 12 and 13, and the reason is inside `scripts/`, which the loop may not edit, so the turn stopped there
(instruction 16). The attempt is kept in the commit `turn(W1): A ward with surge places — BLOCKED attempt 1`; the commit after
it puts `engine/` and `data/` back.
- (stands) E8 `12_ward_one_bed`, and `13_ward_surge` the same but for its name: "scarce: With no bay, W is refused; refusals:
  {'facility': {'module': {'stands_in_for': []}, 'policy': {'fit_to_move_min': 1}}, 'casualty': {'ventilated_after_surgery':
  False, 'critical_care_need_min': 0, 'ward_need_min': 2}} put in place: 'nothing: 12_ward_one_bed is played', not ['no
  supported post-op place']; restore: the state saved at minute 180 is played on by a copy of the engine whose route runs its
  first timer for entry, not surgery; arrivals: no other figure the route reads can start each casualty, play the case and
  move an arrival". The same four fail with the ward in data alone and the engine as it was.
  - refusals: `scripts/refusals.toml:85` takes away only what stands in for a ward place, and a facility with a ward still
    takes a casualty who needs ward care (R37).
  - restore, arrivals: `scripts/selfcheck.py:340`, `:370` and `:391` alter `data/route.toml`, which a facility that names its
    own route never reads.
  - scarce: `scripts/selfcheck.py:170` wants W played with no bay, and `data/pools.toml` refuses a facility with no bay
    whoever comes (`least = 1`).
- For the owner: `scratch/ward_selfchecks.patch`, not applied, corrects the four. On a copy with it, E8 passes on cases 12 and
  13 and on every other case, and the kit's tests pass. It loosens one check: `scarce` no longer asks for a casualty to be
  played without a pool that every facility must have.
- U1: `scripts/selfcheck.py:304` (`rows_reversed`) reverses `data/*.toml` only, so no line holds that the order of the rows in
  a file under `data/routes/` changes no run.
- U2: `scripts/journal.py:222` (`capacities`) counts a pool by its `field` alone, so with the attempt `viewer/` counts the
  ward of case 13 as 1 place, not 2.
- U3: with the attempt, case 12 without its `route` line is played by the standard route: its ward is never used, and nothing
  says so.

## A12

Round 2, fresh skeptic, after the one revision: **VERDICT: REVISE**. F1 to F3 and S1 to S5 of round 1 are closed. One finding,
and it stands: the loop has no second revision. It changes no figure.
- (stands) F1: GENERAL — `planner/words.py:61` (`OWN_ROUTE`, on Laydown and on Read) — for a laydown with a route of its own,
  the line says that the route "may do otherwise in all but who goes first and how many casualties a platform takes". Nothing
  holds a route to one casualty on each platform trip: `engine/contract.py:244` only checks that the setting reads "single",
  and the one vehicle for each casualty is in the standard route's own bill and holds. — With a route that asks for no
  vehicle, 2 of 2 casualties leave and the ambulance works for 0 of 870 unit-minutes; with one that frees the ambulance as its
  casualty leaves, B leaves at 105 on a trip that ends at 285, and C is packaged on the same ambulance at 240. Both pages
  say "each platform takes one casualty on each trip".
- U1: ORDER — For the owner: older, the same at HEAD, and it can lose work: on Laydown, a figure given just after "Open it" is
  pressed, before the page is drawn again, is written by its place's position in the file just opened
  (`planner/pages/laydown.py:34`). If that file holds the laydown in hand under the same name with its places in another
  order, a 7 typed for bays can land in theatre, tables; and there, or if the file lacks a place, Laydown can stop with
  "'NoneType' object does not support item assignment" and nothing left to press. The key R brings it back; loading the page
  again loses what is not saved. — Seen in a real browser too, on both trees, with the figure given 0.02 to 0.2 seconds
  after "Open it"; given before it, the figure is kept and the tick asked for.
- U2: older: a list file with `ventilated_after_surgery = "no"` is told `"no" is written there, and the grid takes yes or no`,
  where a file has to write true or false.
- U3: not reached by the reviewer: a real browser, and "Draw it" in one step with "Open it". The three faults and the hand
  case were driven in a real browser beside the review, and are closed.

Round 1, fresh skeptic: **VERDICT: REVISE**. F1 to F3 went back to the builder, with S1 to S5 from checkers run beside it.
- (fixed) F1: GENERAL — `planner/words.py:61` — for a laydown with a route of its own, the line that says which of the lines
  below it tell the standard route left out the nurse points. — With every nurse draw at 60, ward casualty B holds 60 in the
  record, and Read said 30.
- (fixed) F2: GENERAL — `planner/words.py:208` (`filed`) — a text that holds a character which does not print was not told as
  TOML writes it: a no-break space as `\xa0`, a backslash beside one doubled.
- (fixed) F3: GENERAL — `planner/messages.py:58`, `planner/README.md:104` — "This app does not show a laydown without one of
  each": Laydown shows it, in boxes that take changes. What the app does not do is play it.
- (fixed) S1: this turn's own — a hand case with the very figures of the laydown in hand of its name was refused on Read, and
  one changed figure was told as 2: what the facility itself is called was counted as a figure (`planner/store.py`, `lost`).
- (fixed) S2: this turn's own — Read told of the route of the run that was kept, not of the laydown in hand: the standard
  route written out and no route at all have one plan key.
- (fixed) S3: the refusal of an unknown kind of place offered "critical care place", where a file has to write
  "critical_care".
- (fixed) S4: a docstring said that the engine names an unknown kind of place; it only refuses it.
- (fixed) S5: older — with a place taken out of a copy's file, "What has changed since it was copied" gave its figures under
  the name of the place now in its position ("itu bay, bays: was 2, now nothing").
- U1: MUTATE — For the owner: `unasked`'s guard for a facility without the shape of one (`planner/messages.py:56`) is held by
  no test. What would have to differ: what is told of `module = 3` and of `module = []`.
- U2: MUTATE — For the owner: the line for a laydown with a route of its own, given only where the route is written out and
  not where it is named, fails no test. What would have to differ: a facility that names a route, beside one that writes it.
- U3: ORDER — older: "Copy it" and "Open it" in one step, "Open it" sent first: the copy is made of the one just opened, not
  of the one shown. Nothing in hand is lost. It would need to be decided which one "Copy it" is for.
- U4: older: "Save it", once a hand case has come to have the name of a changed laydown in hand, writes the file, and the page
  says only that it cannot be opened, not that it was saved. It would need to be decided what "Save it" does there.

Closed before the first review, found by checkers beside the builder; each has a test that fails without its fix:
- (fixed) older: a hand case that comes to stand in `cases/` under the name of a laydown or a list in hand, changed and not
  saved, took its place when it was opened on Read, with no word (`planner/store.py`, `open_case`).
- (fixed) older: a text that spells the value the engine plays was told as that value: `send_on_when_fit = "true"` gave "The
  file says true." What a file says is now told as TOML writes it, a text in quotes.
- (fixed) E3's: for a laydown that carries a route of its own, Laydown and Read told the standard route's rules as its own;
  Compare spoke of "laydowns that the engine plays" where it plays one that the app does not; and a fault in a route
  written out was told by sentences meant for the laydown's other tables, or for the casualties.
- (fixed) older: a third place with `kind = "platform"` or "policy" was refused as "a kind of place the engine does not play:
  nothing".

Small, and left:
- once `data/facility.toml` lists a third kind of place, this app refuses every laydown without one, the worked ones among
  them, until an app turn follows (tried with a ward in a copy). Before this turn it stopped with a traceback.
- older: what a laydown was copied from, and so "What has changed since it was copied", is dropped without a word when a file
  with the same figures is opened.
- older: a setting whose name holds an apostrophe, or is blank, is told as "policy: ." above the engine's own words.
- older: a laydown with nan in a setting, just opened, is told as not the same as its own file.
- older: web and mail addresses in a file's text are drawn as links.
- older: settings the engine refuses stand in the list under "What the engine plays today, and no box sets".
- E3's: for a laydown with a route of its own, the box "fit to move (minutes after admission from surgery)" and the refusals
  of `send_on_when_fit` and `surgery_reserves_itu_bay` still tell the standard route, and Compare counts each part of a
  written-out route as a figure that differs.
- older: after "Open it" is pressed without the tick, the sentence of what would be lost stands beside the tick and again in
  the refusal below it.
- older: long values of a route written out in a file are cut off in Compare's table of what differs.
- a key inside a table in the policy that holds a character which does not print is shown as it stands: it reads back equal,
  but the character is not seen.

## E3

Round 2, fresh skeptic, after the one revision: **VERDICT: REVISE**. F1 to F3 of round 1 are closed. Two findings, and they
stand: the loop has no second revision. Neither changes a figure of any run that was played before.
- (stands) F1: GENERAL — `engine/flow.py:264` (`amount`), `:202` (`read_route`) — a route whose draw reads a figure that nobody
  gives is no longer refused, if no holding and no bill takes that pool by that draw; HEAD refused it by name. — In case 01
  with `vent = ["facility", "nursng", 2]` added to `draw.packing` in each level, HEAD says "No such figure: facility nursng";
  this tree plays the unchanged case's events, and does so with `data/route.toml` itself changed. The same for an item that
  does not exist, `["facility", "nursing", 3]`: 13 of 5,000 random routes.
- (stands) F2: GENERAL — `engine/flow.py:267`, against the head of `data/route.toml` ("A pool that comes to nought units, or to
  less, is not asked for") — the facility must have the pool before the units are worked out, so a casualty who comes to
  nought of it is refused as asking for it. — The theatre alone, with a bill of `bay = 1` less 1, or with a bay drawn by
  `["casualty", "critical"]`, which is 0 for A: "A asks for bay, which the facility does not have". With the 1/1/0's modules
  both play and no bay is held. Both routes are contrived; the reviewer found no natural one.
- U1: ORDER — older than this turn, met only by a facility's own route: when two steps of one casualty fall due in one minute
  and write the same pool, the step names' place in the alphabet decides the result. In a route for the theatre alone,
  `wiped` renamed `cleaned` turns the table's blocked 60 and turnaround 60 into blocked 120 and turnaround 0.
- U2: CLOSED — older than this turn: a casualty who has left can still join a request and be granted a table; only leaving
  twice is refused.
- U3: MUTATE — For the owner: seven of the turn's rules broken at once fail no line: `plan.route` read from
  `data/route.toml`, the send-on rule off, the refusals of unlisted pools, unstarted steps and endless routes taken out, a
  fall written as a request, "leaves twice" taken out. A pinned case would have to carry a route that gives other events than
  `data/route.toml`; another have no critical care and a casualty who needs only the ward; and `scripts/refusals.toml` have a
  row for each refusal.
- U4: older than this turn: SCALING.md says that hand case 01 has expected rows for casualty A only; it has them for A, B and
  C.

Round 1, fresh skeptic: **VERDICT: REVISE**. F1 to F3 went back to the builder, with S1 to S7 from checkers run beside it.
- (fixed) F1: GENERAL — `engine/flow.py:324` (`bills`), `:264` (`amount`) — a bill that names a pool no table gives was no
  longer refused when its units are a draw; HEAD refused it by name. — The 1/1/0 with the standard route written out and
  `vent = "cover"` spelt `vnet` in the bill for operate played to drained 1440, and A, who is ventilated, asked for no
  ventilator; `nusre` in admit's bill played too, with no nurse asked for. Worked out from 3,900 random changes to the
  standard route on both engines. Now every pool a route names must be one `data/pools.toml` lists.
- (fixed) F2: GENERAL — `engine/contract.py:256` — a facility with the platform alone, written as TOML writes no modules, was
  refused: "facility: missing ['module']". Closed in the words: `data/facility.toml` says that a facility that holds none
  writes `module = []`, because `scripts/journal.py` and `scripts/selfcheck.py` read the field.
- (fixed) F3: TRIAGE — `data/facility.toml:84`, `engine/contract.py:276` against `:295` — both comments said that a facility
  giving no level of care sends every casualty on. It still refuses a ventilated casualty, one with no need at all, and one
  whose route asks for a place it lacks. The comments now say so.
- (fixed) S1: F1, and wider: a pool misspelt only in a hold or a draw was lost in the same way. With "ventilator" for "vent",
  two ventilated casualties were in the bays at once on one ventilator.
- (fixed) S2: this turn's own — a facility that sends every casualty on still refused one due back in theatre, "local return
  unsupported".
- (fixed) S3: this turn's own — without critical care the policy's `ward_nurse_points` was not looked at: "lots" played.
- (fixed) S4: older, met only by a facility's own route: a timer of nought minutes from a granted step was played and then
  refused, and could let a T3 go before a T1 (E2's U1 is closed with it); a casualty who asks for one thing twice had only its
  last wait on its own line of the report; a draw that falls was asked for as minus so many units; a step that nothing starts
  was not refused.
- (fixed) S5: the head of `data/facility.toml` said that nobody settles in a facility that gives no care, whatever its route:
  what is done there is what the route says.
- (fixed) S6: older, met only by a facility's own route: a route by which each casualty leaves twice was played as sound. With
  ask = "package" at operate too, to call the ambulance early, A left at 60, on the table, and again at 450, and three
  casualties cost six trips. The reader now holds that a casualty leaves once: "A leaves twice". A run cut short before the
  second leaving still reads.
- (fixed) S7: older: a request with no bill for the facility's settings was refused without naming the request, and as if the
  route had none.
- U1: MUTATE — For the owner: with `sent` set to False in `read_casualties` (`engine/contract.py`) every line passes and the
  theatre alone is refused, "A no supported post-op place". A pinned case would have to have no critical care place and a
  route of its own.
- U2: MUTATE — For the owner: a facility's own route left out of account, and the refusal of a casualty whose route asks for
  a pool the facility lacks taken out, each fail no line. That draft would have to be pinned, and `scripts/refusals.toml`
  have a row whose facility lacks a kind.
- U3: MUTATE — For the owner: the refusal of a route that comes round to itself taken out, and a key that follows the order
  of the route's rows, each fail no line. Such a route would have to be held to its words, and one case with its route's rows
  the other way round to the same key.
- U4: For the owner: `scripts/selfcheck.py` changes `data/route.toml` in a copy, which a facility with a route of its own does
  not read, so `restore` and `arrivals` fail on both drafts, and `refusals` too on the theatre alone.
- U5: TRIAGE — not settled: whether a facility's route may take settling off the care a casualty is owed where nobody
  settled. For the owner to say.
- U6: GENERAL — not settled: whether "comes to nought" is as written or as worked out. At the theatre alone a bay held by a
  figure that is nought, or a bill of 1 less 1, is refused.
- U7: LOCK — older: a leaving step that nothing starts played to "drained" with nobody leaving. Closed with S4.
- From the checkers, the reviewer and the builder, small and not mended:
  - a casualty with two requests open at once is counted once for each in the report's patient-minutes, and one of the two
    is explained;
  - refused in words that do not say what is wrong: a late row for a pool of nought units, a step both a timer and a request
    start, a step named "barrier", a start other than arrival ("Missing or mistimed event"), a step that names one pool
    twice ("Invalid pool edit"); and refused without a name: a holding never given back (its pool), a step that takes a pool
    its bill does not ask for (the casualty), a timer on a figure a casualty lacks (the casualty), a broken file in
    `data/routes/` (the file);
  - a third `[[need]]` row, or a need's figure renamed, stops in a bare Python word: this turn does not close debt HC-1 in
    `engine/contract.py`;
  - the report keeps one minute for each step, so a casualty who takes one step twice shows the later minute only; the record
    has both;
  - a facility without a stand-in whose `[[need]]` kind is misspelt in the table sends everybody on in silence;
  - a facility that gives one level of care and not the casualty's refuses the casualty, as `scripts/refusals.toml` requires;
    HC-12's last rung reads "package and send on";
  - an own route without a `[[late]]` row does not read the platform's `ready_min`; `surgery_reserves_itu_bay` must be
    stated by a facility with no bay;
  - the app plays a laydown that carries its own route and says nothing of the route (the any-laydown page's work);
  - a record or a state saved before this turn no longer opens, as after E2: a plan's key covers its rules;
  - `AGENTS.md`'s debt line on N03 still names `data/route.toml`, where the reader now takes the plan's route.
- Found clean by the checkers: five facilities without a kind of place, worked out by hand first; 15,750 single casualties
  and 2,081 streams on every set of kinds, against rules written down first; 3,150 random facilities and routes, and 9,509
  random changes to routes, against two simulators written apart from the engine; every playable case with the standard route
  written out, turned, and by name; 3,540 changes to a saved record's route; 4,528 changes to the pool and facility tables;
  every changed sentence of the tables, driven.
- New names, listed for the owner to sign: `route` in `[facility]`, a name or a table, with `step`, `level`, `bill`,
  `leave` and `late` under it; the folder `data/routes/`; `plan.route`. No data table has a new field: `count` now says the
  most modules of a kind.

## E2

Round 2, fresh skeptic, after the one revision: **VERDICT: REVISE**. F1 and F2 of round 1 are closed. Two findings, and they
stand: the loop has no second revision. Both are slips in `data/facility.toml` itself, which no facility file can make and
no row there makes today. Turn E3 rewrites the same function and is given both.
- (stands) F1: ORDER — `engine/contract.py:168` — a kind of place spelt "policy" or "platform" takes no part in the checks of
  its figures, because the platform's and the policy's own forms stand under those names in the same table. — A third row
  with `kind = "policy"` that gives `settle` plays, and A is fit to move at 170 where the policy's own figure makes it
  390; with `kind = "rest"` the same row is refused, "Figures given twice: ['settle']". HEAD refused both.
- (stands) F2: GENERAL — `engine/contract.py:172`, `:214` — the values of `least` and `drawn` in a figure's row are not checked.
  — `least = "1"` is refused by Python's own words, which name no figure; `drawn = "no"` is taken as true. No wrong figure
  came of either.
- U1: GENERAL — older than this turn: a step whose timer is nought minutes is played by the scheduler and refused by the
  reader ("Late action"). A figure with `least = 0` now lets a new kind reach it, as `ready` did before.
- U2: MUTATE — For the owner: no line holds the four refusals the revision added: that the two tables agree on what is
  drawn, that a figure's field is one its kind has, that the policy gives settle, that `figures` is a table. A data table
  would have to differ, held to the words of its refusal; `scripts/refusals.toml` changes only a case's world.
- U3: GENERAL — older than this turn: an item of a `[[figure]]` row that is neither a staff ratio nor a field of the policy
  is refused by its bare name.

Round 1, fresh skeptic: **VERDICT: REVISE**. F1 and F2 went back to the builder, with S1 and S2 from checkers run beside
it.
- (fixed) F1: GENERAL — `engine/contract.py:210` — a slip in the pool table that HEAD refuses was played in silence, and
  the cap on that figure was lost: with nonvent_packaging_points misspelt in, or taken out of, the nurse pool's `drawn`,
  case 01 with 240 points for packaging played, and C drew four nurses' worth at minute 870. Now a figure's own row says
  `drawn = true`, and the two tables must agree on what is drawn in a pool.
- (fixed) F2: GENERAL — `engine/contract.py:209`, `:304` — a figure whose field its kind does not carry, and a `[policy]`
  that leaves out settle, were refused by the bare word alone, and `figures` written as a list ended in a traceback.
- (fixed) S1: the head of `data/facility.toml` said that the self-checks catch a wrong edit to any of its refusals; they
  state none for the label or the least of a figure.
- (fixed) S2: `data/route.toml` said that a timer may name each figure the facility file gives, and then listed five of
  eight; the other three are staff points.
- U1: ORDER — older than this turn: two kinds that give a staff ratio of one name are not refused. The later row of
  `data/facility.toml` silently takes the other's place, so the order of the rows changes a run. Given to turn E3.
- U2: ORDER — older than this turn: `data/facility.toml` says of a `[[figure]]` row that the order of its items decides
  only which refusal is given. The draws read the items by their place, so it changes what a casualty draws. Given to E3.
- U3: MUTATE — For the owner: no line holds that a third kind of place brings its own figures. Two runs by tables with a
  third kind, whose figure a timer reads, would have to differ in that figure alone.
- U4: MUTATE — For the owner: no line holds the refusal of a figure given twice, nor that a figure nobody brings is
  refused and not read as nought. A data table would have to differ; `scripts/refusals.toml` changes only a case's world.
- U5: MUTATE — For the owner: no line holds a figure's least, its cap, or that a fault in a casualty is named before one in
  a turnaround. The facility would have to differ: turnaround_min = 0; nonvent_packaging_points = 61; a wrong turnaround
  beside a wrong casualty.
- U6: `planner/catalogue.py` says that the policy is in neither table; since this turn `data/facility.toml` has it. Given to
  turn A12.
- From the checkers, older than this turn: SCALING.md on where the loop stands, on what is still unbuilt, and on gate M1's
  count (given to E3); the reader refuses a timer of nought minutes started by a granted step when anything else is
  written in that minute, which only `least = 1` keeps out of reach.
- Found clean by a checker: 69,283 single changes to the three data tables, every one that both engines play giving the
  same events, state and report; 17 stops partway resumed, restored and opened as the unbroken run.
- New names in `data/facility.toml`, listed for the owner to sign: `figures` (of a module kind, `[platform]` or `[policy]`),
  with `field`, `label`, `least` and `drawn`; the table `[policy]` with `fields` and `check`. Gone: `turnaround`.

## A11

Round 2, fresh skeptic, after the one revision: **VERDICT: REVISE**. One finding, and it stands: the loop has no second
revision.
- (stands) F1: MUTATE — `planner/tests/test_chain.py:88` — two earlier tests of the chain, changed by this turn, hold less
  than they did. Where staff limit, no test now holds how much of a nurse's or a doctor's time a chain says stood free, or
  that it is told in person-minutes: the count a minute at a time leaves out measured staff and is run only by
  `data/pools.toml` as it stands, where both kinds are measured, and the sentence "nurse: free and unusable for 2.5
  person-minutes" went. `planner/tests/test_facts.py:118` says that the chain's tests hold this; for staff they do not. —
  Three changes, each alone: points in place of persons, or "unit-minutes" for staff (`planner/words.py:234`); points
  written as unit-minutes in the chain (`planner/chain.py:209`). All 2,004 planner tests pass with each, and HEAD's fail.
  Case 10 played where staff limit then says 2,700 person-minutes for 45. The gap is in the tests alone: the reviewer ran
  the same count where staff limit, and where one kind does, and found no fault in any of the 51 cases that play; and by
  the pool table as it stands no page shows such a sentence. The seat that ran the loop made the three changes again on
  both trees, here against the 1,451 tests that touch a chain, and found the same.
- U1: MUTATE — For the owner, older than this turn: no test holds that staff are left out of "Place or thing whose units
  were held for the largest part of the run" (`planner/facts.py:172`). The part of the run that a nurse is held for would
  have to be larger than that of any place or thing: 01_110's casualties with two tables, two teams, three bays, three
  ventilators, three ambulances and one nurse is one such run.
- U2: MUTATE — For the owner: no test holds that a measured kind of staff is shown as written in the key
  (`planner/pages/shared.py:48`, new in this turn). Its name in the pool table would have to hold & or <.
- U3: R31 — Unknown, older than this turn: for a laydown whose theatre leaves out the table that holds its surgical team,
  `planner/messages.py:154` gives "theatre: the file leaves out staff." The reviewer found no page that can reach it: such a
  design file and such a hand case are both declined at opening first, in the surgical team's own name.

Round 1, fresh skeptic: **VERDICT: REVISE**. F1 to F3 went back to the builder, with S1 to S3 from checkers run beside
it.
- (fixed) F1: GENERAL — `planner/compare.py:155` — "figures that can change a run" counted the nurses and doctors present,
  which change no event of any run while they are measured (124 of 124 runs for nurses and 114 of 114 for doctors,
  played with other numbers present). Two laydowns that differ in nurses alone were told "1 figure that can change a run
  differs".
- (fixed) F2: MUTATE — `planner/app.py:25`, `planner/pages/shared.py:114` — a refused Save could be made silent with no
  test failing, in two ways: the sentence dropped before the page is drawn, and the sentence told only where the Save box
  stands (a list named 日本, which can name no file). All 1,985 planner tests passed both times.
- (fixed) F3: GENERAL — `planner/words.py:97`, `planner/README.md:81` — the key's meaning of "free but wanted" still covered
  a measured nurse or doctor, who is no longer counted: r_delay, minutes 390 to 450, 45 of the doctor's 60 points free and
  A waiting for the ambulance alone, beside "(none in this run)".
- (fixed) S1: Read said of measured staff that "any asked for is drawn, whether present or not". A request can draw less
  than it asks for, and later.
- (fixed) S2: a refused admission setting spoke of what "the form takes", where the form has no such box, and never said
  what a file writes.
- (fixed) S3: the opening list, changed and saved under its own name, did not come back when the app was next opened, as a
  worked laydown does.
- U1: GENERAL — older than this turn: *mine* is saved, then changed, and its own file is picked under Open; both ticks are
  given, and Save and Open pressed in one step. If Open runs first, the change is gone from hand and file, and the page
  says "Saved". For the owner: does the tick "Throw away what is in hand under that name" count as saying so?
- U2: GENERAL — older than this turn: a refused Save in the same step as a successful "Draw it" is not told. Back on *mine*,
  the page does say that its file is there and holds something else.
- Older than this turn, from the checkers: *Open it* pressed in the step that chooses another file opens the one chosen
  before, and by the tick given for that file can throw away unsaved work; the tick given for one name serves for another
  if the file has come to hold that name; a policy value that is a list or a table stops Laydown with a traceback;
  `planner/README.md` says "a draw makes up to 300 casualties", where 300 is the most it may ask for and it can make more.
- Not reached: the pages in a real browser (the seat that ran the loop did that, before the revision and after it).
- Found clean: every figure in the README's "What it opens with", counted from the raw events; the fall back on case 01 for
  each of eight ways of spoiling a file; 120 random steps of two to four acts, and 24 with a grid edit beside Save, in
  both orders; the admission setting under four staff worlds; no sentence puts the surgical team under staff.

## E1

Round 1, fresh skeptic: **VERDICT: PASS**. No findings; none stand. This turn moves pins on purpose: 19 of them, and the stated
status of seven cases. The owner reviews them.
- U1: MUTATE — For the owner: no evaluator line holds that the doctor is measured. With `limits = false` taken off the doctor
  row alone, nothing changes, because every record that moves waited for nurse points at HEAD. The minute a casualty is
  admitted would have to differ. Case 11 with C ventilated too, two ventilators, `doctor_cover = 1` and
  `doctor_packaging = 1` tells the two apart: C is admitted at 330 as built and at 450 with the doctor limiting.
- U2: MUTATE — For the owner: no line reads the printed figures. The shortfall, or those present, written as 0 in the
  report changes nothing (the builder found the same of the peak). A case would have to state them: case 11 prints nurse 60
  present, peak 90, shortfall 4,050 (30 over for 330 to 450 and 570 to 585), and doctor 60, 30 and 0.
- U3: E-LINE — For the owner: five of the kit's own tests in `tests/test_kit.py` now fail. Four expect a run to lock that now
  drains: `test_page_measures_to_the_cutoff_and_shares_against_the_records_facility`,
  `test_app_measures_to_the_cutoff_and_shares_against_the_records_facility`,
  `test_both_viewers_name_the_chain_of_a_lock_and_only_of_a_lock` and `test_e3_holds_a_case_to_the_status_it_expects`. The
  fifth, `test_pin_then_drift_is_caught`, meets the moved pins. The seat that ran the loop finds the same five, 28 pass,
  and all 33 passing at HEAD.
- U4: GENERAL — For the owner: the `admission` setting no longer changes who waits (40 of 40 random worlds the same under both
  of its values, 16 of 40 at HEAD). The comments at `data/assumptions.toml:9` and `data/route.toml:57` to `:58` still say that
  admission checks staff cover; this turn may edit neither file.
- U5: MUTATE — For the owner: two small rules that no line holds. What is off counted as drawn (`engine/readback.py:133`): a
  pool that opens late would have to be a measured one. The order of `Plan.measured` (`engine/contract.py:288`): the nurse
  and doctor rows written the other way round would have to give the same plan key.
- U6: MUTATE — For the owner, older than this turn: no line holds the refusal to overdraw a pool that limits
  (`engine/allocation.py:36`, `engine/readback.py:121`). A record with a place overdrawn would have to be handed to the
  reader, which does refuse it: 3 of 2 bays and 2 of 1 team both give "Resource overdraw".
- For the owner, from the builder: no line holds the refusal of a `limits` that is not true or false; and no case in
  `cases/` ends locked any more, so none exercises what the kit and the app say of a lock.
- Found clean: 150 worlds of the reviewer's own with one nurse and one doctor give HEAD's events with fifty of each; all 20
  records that move part from HEAD at a minute when HEAD's barrier names nurse points; no printed figure is wrong against
  a count minute by minute, at the end and at random cuts; case 11 resumed and restored from minute 400, with nurse points
  overdrawn, is the unbroken run; with no pool marked, HEAD's lines.

## A10

Round 1, fresh skeptic: **VERDICT: PASS**. No findings; none stand.
- U1: SIZE — Unknown — whether 2,711 working lines is accepted against "2,600 or fewer" in the turn's entry: 111 short of it.
  The reviewer can name no cuts that keep every page, guard and test, and so does not count it as a finding. It needs the
  owner's decision. Those who built it name what about 84 more lines would cost: the key drawn by hand beside the charts
  (20), choosing a stretch by clicking the chart (15), the protection when a second session changes a file between the tick
  and the save (15), the separate `pages/` folder (13), headings that stay distinct when a laydown's name matches one (8),
  matching lanes drawn once in Compare (7), naming the settings a hand case leaves unstated (6).
- U2: MUTATE — For the owner: no test holds what is said of a saved file that cannot be read at all (`planner/store.py`,
  `kept`: with `except (OSError, Declined)` cut to `except Declined`, `test_store.py` and `test_streams_kept.py` pass).
  Two files would have to differ: one under the design's name that cannot be read, and one that can but holds no laydown.
  Older than this turn.
- Not reached: `scripts/gates.py`; pages on E1's engine, the full planner tests and HEAD's tests against this code, for which
  the reviewer rests on the runs made before; a file that changes between two sessions.
- Found clean: 303 steps of the reviewer's own through all four pages against HEAD's, 0 differ (41 laydown files and 21 lists
  edited by hand, a crowd on four laydowns, two and three designs compared); six rules broken in copies, a test failed for
  five, and the sixth is U2; the count, and that no line was packed.

## A9

Round 1, fresh skeptic: **VERDICT: PASS**. No findings; none stand. "E1's engine" is a scratch copy with turn E1 as tried: the
nurse and doctor rows of `data/pools.toml` say `limits = false` there.
- U1: MUTATE — For the owner: the alternative text of the staff table on Read is held by no test (`planner/pages/read.py:122`:
  fixed as "Staff present, drawn, and waited for", all 2,281 planner tests pass on E1's engine). It would have to be
  required to differ between a page where staff are measured and one where they limit.
- U2: MUTATE — For the owner: "are" or "is" in "takes none until … are free" is held by no test (`planner/chain.py:227`).
  Two records would have to differ in whether a request that asks for a measured resource waits for one other thing or
  for two; every one played waits for one, the ambulance.
- U3: STAFF-BLOCK — Unknown — whether "staff" on these pages includes the surgical team. On E1's engine Read says of
  `l1_two_bays_one_nurse` "360 short of surgical team" and, two lines on, "Staff never held a casualty back"; Laydown puts
  surgical teams under the heading "Staff". Older than this turn: today's engine has "390 short of surgical team" beside
  "No casualty waited for staff".
- U4: GENERAL — Unknown — whether a draw that begins in the last minute read counts towards the most drawn at once. The app
  counts it (as before this turn) and the engine's report, as tried, does not: 141 pool figures differ over 3,171 runs cut
  short (`01_110` cut at 150: nurse 60 points against 0). No whole run differs, and no page was found to show it.
- U5: LOCK — older than this turn, not a finding — the app itself accepts a barrier that names a measured resource on a line
  nobody waits in any longer. It takes no figure from it, and the engine's own reader refuses the record.
- Not reached: a browser; Compare on E1's engine for more than one set of three laydowns.
- Found clean: states, shortfall and waits counted from the raw events on all 49 cases that play and 47 drawn runs, on both
  engines, with 6,410 cuts partway; the shortfall against the engine's own report on three cases; a place or a thing
  beyond what the facility has, and a barrier that names a nurse or a doctor, refused; every staff sentence of the 49
  cases and three worked examples; the README's figures on both engines.

## A8

Round 2, fresh skeptic, after the one revision: **VERDICT: REVISE**. One finding, and it stands: the loop has no second
revision.
- (stands) F1: ORDER — `planner/pages/shared.py:158` to `:160` (`save` in `kept`, new in the revision) — if another list or
  laydown is chosen in the "in hand" box and Save it is pressed before the page has been drawn again, the one shown before
  is lost from the hand, and nothing is said. The save takes the one just chosen, and puts what is read back under the name
  of the one last shown. — "mine" and "other" are two unsaved copies of *three days*, "mine" shown; "other" is chosen and
  Save it pressed in one step: the hand is then `mine: other, other: other` and only `other.toml` is written, where HEAD and
  the first round's tree keep `mine: mine`. Laydown does the same. In a real browser it happened with no pause between the
  two clicks; one trial each at 0.05 s and 0.25 s lost nothing. What is lost is the whole unsaved list or laydown. The seat
  that ran the loop has read the lines and agrees.
- U1: GENERAL — Unknown — whether a weight that its cell does not take (letters, `1_5`, `1,500`) must be refused in words.
  The browser drops it, the old weight stands in the cell and is what is drawn by, and nothing is said. For the owner: does
  "refused in words" reach what the browser itself will not take?
- U2: SIZE — Unknown — the diff adds lines to `planner/`. By the builder's report, 2,923 working lines before and 2,943
  after; E5 counts the engine, which has not moved (1,159).
- U3: MUTATE — Unknown — this reviewer broke no rule in a copy. Round 1's broke nine and a test failed for each; the
  builder showed each of the revision's new tests to fail without its fix.
- U4: not reached — typing in the grid of kinds and the reasons given for files edited by hand (round 1's F1 and F3; the
  seat that ran the loop ran round 1's own probes again, and both are put right); a click on the Weight header; the planner
  tests (the builder ran them: 2,264 passed); clicks on chart marks in the page itself.
- Found clean: the evaluator, 280 pass, 0 fail, 12 waiting; round 1's F2 by its own probe; what is filled in for a draw, a
  declined save, a save over another file and a laydown read back, after a save; 7,715 chart marks from half the hand cases
  and 9 drawn runs.

Round 1, fresh skeptic: **VERDICT: REVISE**. F1 to F3 went back to the builder.
- (fixed) F1: GENERAL — `planner/pages/casualties.py:158` to `:163` (`kinds`) — a figure typed in the grid of kinds straight after
  a weight is lost, and nothing is said. — In a real browser: 10 typed as the weight of kind 1; then 7 as the weight of
  kind 2, Tab twice, and `30 to 60` under Surgery. At 0.12 s and at 0.2 s a key, kind 2 reads weight 7 and surgery `60`;
  HEAD keeps `30 to 60`. 7 beside 10 is out of text order, so the grid was begun again while the next cell was being
  written; with 12 in place of 7 it is not, and nothing is lost.
- (fixed) F2: GENERAL — `planner/pages/casualties.py:30`, `planner/design.py:70` (`copied`) — the sentence on what of its file is
  left out stands when the file no longer says it, and on a copy whose file never did. — *three days* saved with
  `seed = -1`, opened, one surgery changed, written over: "Seed: -1 is written there" stands, beside "Saved: … holds it as
  it is now", and the file's `[planner]` table is empty. A copy says the same before it has any file.
- (fixed) F3: GENERAL — `planner/roster.py:110` to `:132` (`unshown`) — for some files edited by hand the reason given is not the
  reason, or names something the file does not hold. — `seed = "3"` prints "Seed: 3 is written there, and a whole number …
  is asked for"; `ventilated_after_surgery = "yes"` prints "yes is written there, and yes or no is asked for"; in both the
  value is text in quotes, which is not said. `type = {least = 1, greatest = 2}` prints "2 is written there".
- U1: SIZE — Unknown — whether the count of lines and what they buy are named. The reviewer had not seen the builder's
  report, which gives 2,923 working lines before and 2,942 after.
- U2: GENERAL — older than this turn, not a finding — a casualty row with `surgery_min = "150"` is refused with "150 is
  written there, and the grid takes a whole number from 0 to 1,000,000,000", the same fault of wording as F3.
- U3: GENERAL — older than this turn, not a finding — a file that keeps `drawn` but has no `[planner.asked]` opens with
  "Opened from a file." and the digest is dropped without a word.
- U4: Not reached — sorting by a click on the Weight header; clicks on chart marks in a browser; the chart's head and
  Compare on a run whose capacity was exceeded, by eye; the README's "four times" for *two bays, one ambulance* (its 315
  minutes are right).
- Found clean: ruling R26 counted from the raw events on every case that plays, 643 drawn runs of 1 to 5 days against
  several laydowns, and 160 lists at the edges; none of 409 runs cut short was judged; the README's three worked examples;
  98 lists drawn, saved and opened draw the same again; nine rules broken in a copy, a test failed for each.

## L1

Round 1, fresh skeptic: **VERDICT: PASS**. No findings. The reviewer planted 23 kinds of single fault in a scheduler over
the 48 cases that play; every kind is refused in words, but for some releases left out in a locked run (U2). It drew 102
facilities with lists of 20 to 60 and read them whole, cut short and opened at a minute, 3,656 readings: none refused, and
report and state are HEAD's. No case's record differs from HEAD's by a byte. Planted in the reader, m11 fails 55 lines of
the evaluator, m12 90 and m26 none (U1).
- U1: For the owner: MUTATE — nine changes made to `engine/readback.py` at once left the evaluator at 276 pass, 0 fail, and
  m26 alone the same. Taken out were "A holding is never released", "Resource named twice in one event", the two checks on
  resource, state and units (`:104`, `:105`), the two on a request's line (`:170`, `:171`), "Wrong owner on release",
  "Resource overdraw", "Feasible request left waiting", "Missing cause or wrong blocking holder", and the casualty's name in
  "Queue order or grant owner" (m26). — What would have to differ: a sound record and the same record with one of these
  rules broken, with a check under E8 that requires the reader to refuse the second. The gap is not new: with five of them
  taken out of HEAD's reader before this turn, the evaluator had no FAIL either.
- U2: Unknown — whether "every hold released by its holder" is meant to reach a casualty still waiting when a run locks.
  With one release left out, 538 of 566 records are refused and 28 are read, all of locked runs. In
  `l1_two_bays_one_nurse`, B's `admit` at 540 without `["team", "free", 0]` gives the team 360 minutes blocked and 60 free,
  where the sound record gives 120 and 300. The laws that are gone refused it. It is what a step takes, which R21 gives up,
  and so no finding: the pins hold it for the pinned cases, and nothing would see it in a planner's own run.
- U3: Unknown — whether two pools that open late may share the names of their steps. The scheduler (`read_route`) and the
  comment in `data/route.toml` do not forbid it; the reader refuses it, "A step is written twice" (`:66`, `:67`). Read by the
  reviewer, and run by the builder before that: so it is. The table has one late pool today, and the old laws knew only `@fleet`.
- U4: not reached — one figure of a hand case changed and played. Since then the seat that ran the loop moved six figures of
  `01_110` one at a time (each arrival, two surgeries, one packaging): the record moves each time, and to the same record at
  HEAD.

## A7

Round 1, fresh skeptic: **VERDICT: PASS**. No findings. The reviewer counted who waits, by priority, and every state's
unit-minutes from the raw events, minute by minute, for every played case and 12 drawn runs of 95 to 327 casualties: no
difference. 48 cases drawn against HEAD differ only in the note of the 7 that lock. 76 stretches of one run of 200
casualties showed the right waits, in the right order, with the right count. The page took 1.15 s for 216 casualties,
and the slowest of 720 chains 0.096 s. A6's F1 to F3, given to this turn as its first work, are fixed, each held by a
test; the reviewer tried F1 and F2 again and read F3 in the code.
- U1: SIZE — 2,915 working lines against 2,739 at HEAD, 176 more. The reviewer had not seen the builder's report, which
  gives the count by file and the reason: a long run needs a second way of being drawn beside the one small cases keep.
  It made none of the cuts of `app-code.md` section 6.
- U2: Unknown — whether "there" in the page's "Nobody was held up there" (`planner/pages/read.py:52`) means the free
  share that was clicked or its whole interval, in which somebody may have been short of the thing at another minute.
- U3: not reached — a real browser (cells, the opened list, a window 390 pixels wide, labels by eye); A6's F3 tried and
  not only read; three designs on the Compare page; the words "N min in all"; the page's time at 300 casualties. Since
  then the seat that ran the loop typed `1_5`, `0,500`, `59.99999999999999999`, `1234,567` and `.5` in a real browser
  (each refused as it was typed), and looked at Compare 390 pixels wide.
- U4: not reached — any mutation beyond the three tried (each failed a test). The whole suite was run by the builder and
  not by the reviewer.

## A6

Round 2, fresh skeptic, on the revised build: **VERDICT: REVISE**. F1 to F3 STAND: there is no second revision. They are
the first work given to A7, which edits the same files.
- (stands) F1: GENERAL — `planner/catalogue.py:202` and `:203` (`read`) — text that is no whole number is played as one,
  without a word, where the turn says it is refused in words and not cut. — A copy of 01_110's list: `1_5` typed under
  arrives (minute) stays `1_5` in the cell and the page says "The engine plays try"; so do `30_60`,
  `59.99999999999999999`, `1.00000000000000001` and `0,500`. As casualty A's surgery the figure in hand is 15 for `1_5`
  and 60 for `59.99999999999999999`; as a weight in the grid of kinds the list is drawn with it, and nothing is said.
  Python's `float()` takes underscores, and rounds a long decimal to a whole number before it is asked whether it is
  one. The same line misquotes the planner: `1e23` is refused with "You wrote 99,999,999,999,999,991,611,392".
- (stands) F2: GENERAL — `planner/words.py:188` and `:193` (`together`), used by `called` in `planner/compare.py` —
  where one design calls its bay and its platform alike, Compare prints what the thing is twice, and gives a bay named
  the same in both designs two names. — "first" (bay Pod, platform Truck) beside "second" (bay Pod, platform Pod):
  "short of Pod or Pod (bay) (bay)", and the rows "Pod or Pod (bay) (bay), how many" and "Truck or Pod (vehicle)
  (vehicle), free". Right: "Pod (bay)" and "Truck or Pod (vehicle)". `words.names` has already said what the thing is
  inside the second design, so `together` takes "Pod" and "Pod (bay)" for two names. At HEAD it was said once.
- (stands) F3: GENERAL — `planner/store.py:389` to `:393` (`undrawn`) and `:401` — opening a saved list throws away what
  was filled in for a draw without saying so, if a row was changed after it was filled in. — A copy of 01_110's list
  saved as mine.toml; kind 2 given weight 5 and surgery "30 to 60"; A's surgery changed from 150 to 151; mine.toml
  opened again: the page says only that 1 figure of the list is not what the file holds, and after the tick kind 2 reads
  weight 1 and surgery 60. `undrawn` looks only at the cells of the kinds now in hand. A name filled in for the next
  list goes the same way.
- U1: For the owner: MUTATE — `last.wanted.get(r)` taken out of `alike` (`planner/compare.py:147`): `test_compare.py`
  and `test_compare_page.py` still pass. What would have to differ: two designs the same in every block and in what is
  held at the end, a place free in the last minute asked for in one and not in the other.
- U2: For the owner: MUTATE — `stood` (`planner/compare.py:194`) made to add "Free but wanted is counted for every
  waiting casualty together" always: the same tests pass. What would have to differ: a pair whose furthest difference is
  only in blocked, and a pair whose furthest difference is in free but wanted.
- U3: For the owner: MUTATE — `if not out and` cut to `if` before the limit of 200 casualties in `faults`
  (`planner/stream.py`): `test_stream.py` and `test_casualties_page.py` still pass. What would have to differ: a draw
  over 200 that also has a figure refused by itself, and one that has none.
- U4: For the owner: MUTATE — `v not in (None, "")` made `v is not None` in `rows` (`planner/roster.py`):
  `test_roster.py` and `test_casualties_page.py` still pass. What would have to differ: an id or a type emptied to "" in
  the grid, and one that is None.
- U5: not reached — weights typed in a real browser; three designs on the Compare page itself; Compare's labels by eye;
  the four mutations above against the whole planner suite (only the files named were run).

Round 1, fresh skeptic: **VERDICT: REVISE**. F1 is fixed, held by a test. The reviewer counted the figures of 1,123 chains from
the raw events, minute by minute: none was wrong (r_l03, A from 623 to 1,102, is 479), 353 of them for several casualties
together. 5,570 broken inputs were refused in the words HEAD has for them. U3 to U7 say what it had no time for, and were the
work of round 2.
- (fixed) F1: GENERAL — `planner/pages/casualties.py:45` and `:53` — a figure of 9,007,199,254,740,992 or more typed in the
  casualties grid was dropped without a word, and the old figure was still played. — 01_110's list copied as "try", casualty A,
  arrives (minute): 80 stayed 80 after 12345678901234567890, and the page said "The engine plays try"; one less than the first
  figure is refused in words. At HEAD such a figure was cut to 9007199254740991 and played.
- (closed with F1) U1: older — `1e5`, `1,500` and `12abc` typed in the casualties grid were dropped without a word too, at HEAD
  as here. The first two are now taken as 100,000 and 1,500, and the third is refused in words.
- U2: Unknown — after Delete on a cell that held 5000000000 the page rightly said that nothing is written there, but the cell's
  accessible text still read 5000000000. No picture of the painted cell was taken.
- U3 to U7: not reached — Compare with swapped, shared and half shared names; the draw form and saved lists; labels before and
  after a click; what A5 said and may be lost, beyond the refusals; mutations.
- U8: SIZE — 2,726 working lines against 2,697 at HEAD; the builder's report names what the 29 buy.

## A5

Round 2, fresh skeptic, on the revised build: **VERDICT: REVISE**. F1 STANDS: there is no second revision. It is the first
work given to A6, which edits the same file. The reviewer played 2,769 random pairs of small designs: "Nobody waited", the
counts of those who had left, the number still waiting, and the first two facts never contradicted the raw events.
- (stands) F1: ORDER, record truth (round 1's F1, still open in one place) — `planner/compare.py:141` to `:149` (`alike`),
  printed by `planner/pages/compare.py:103` — Compare says that a resource "did the same in every design" when one design
  ends with it blocked and the other with it free, if it came to stand so in the last minute, for a block of no length is
  not looked at. — 01_110 with its B four times (two at minute 0, two at 240), two tables and teams, four bays, one nurse
  beside three: "surgical team and ventilator" are left out as alike, while the first fact on the page says that the team is
  blocked still in the first design, 2 units, and in the second 0. Only the ventilator is alike. 8 of the 2,769 pairs.
- U1: MUTATE — Unknown — the reviewer had no time to undo the pieces the revision added. The builder had: ten, one at a time,
  and a test failed for each (`scratch/A5/undo_round2.txt`, not kept).
- U2: Unknown — two oddly named laydowns that both play, on Compare in a real browser, were not seen. Read with one odd name
  of each sort, and Compare's status box and chart, were seen at 390 pixels, and nothing in them was untrue.
- U3: older — on Compare at 390 pixels, "still waiting, from minute 2,834" runs 8 pixels past the chart's left edge, over the
  casualty's name. — 01_110 with two bays, a list drawn with seed 3, 12 a day for 2 days.

Round 1, fresh skeptic: **VERDICT: REVISE**. F1 to F3 are fixed, each held by a test. The reviewer played 354 runs of ten or
more casualties and judged each by R26 from the raw events: the app gave the same verdict, and the same minute, in every one.
U3 to U6 are given to A6, a test to each, and U7 to A7.
- (fixed) F1: LOCK — `planner/compare.py:181` to `:192` — Compare told a design that locks in the minute its first waits begin
  as no different, in what its waits were short of, from one in which nobody waits. — 01_110's B twice at minute 0, with two
  tables, teams and bays, and one nurse beside two: "The casualty-minutes waited short of each resource are the same in
  every design", every figure being nought, while the red box says two still wait.
- (fixed) F2: R29 — `planner/compare.py:85` — the first row of "Where the time went" gave a length, and a difference in
  length, to a run that was cut short. — 01_110 beside a copy with its ambulances ready from minute 1,000,000,001: 1,440, 390
  and -1,050.
- (fixed) F3: R26 — `planner/pages/read.py:60` to `:66` — the chain under "Why was it held up?" gave figures from after the
  exceeded minute with no label. — r_w14, exceeded from minute 24: the stretch from 207 to 4,196.
- U1: For the owner: R26 — whether a run that locks is also judged. r_l01 (3 waiting at minute 370, 10 at 734) and r_l02 (7 at
  410, 11 at 799) meet the test and lock; the page says only that they locked.
- U2: For the owner: R26 — which midpoint is meant. Built as the minute halfway between the first arrival and the last; on
  r_w14 only 3 of 12 had arrived by then (minute 156). At the arrival of the middle casualty the verdict is different in 11 of
  354 runs. — 01_110's laydown against its own kinds, seed 22, 12 a day for one day: 8 waiting at the last arrival (1,355) and 8
  at minute 705, so not exceeded; at minute 320, the sixth arrival, 5 were waiting.
- U3: For the owner: MUTATE — `planner/account.py:290`, `!= "drained"` made `== "locked"`, so that a run cut short is judged; all
  1,870 planner tests pass. — A run of ten or more read to its end, and the same run cut after its last arrival.
- U4: For the owner: MUTATE — `planner/compare.py:132`, "free but wanted" left out as well as "free" when deciding which lanes
  did the same; all pass. — Two designs that hold a thing alike and have it free but wanted for different minutes.
- U5: For the owner: MUTATE — `planner/charts.py:261`, `marked()` given the axis's end and not the run's own; all pass. — Two
  runs of different length, the shorter with a pool of more than eight units.
- U6: For the owner: MUTATE — `planner/pages/shared.py:50`, the lines under the status of a design that did not lock dropped,
  so that Compare no longer says "too short to judge" or gives the two counts; all pass. — Compare's box for a design that
  drained, with and without them.
- U7: older — `planner/pages/read.py:84` — "What waiting casualties were short of" is 340 pixels wide, and on r_w14 its figures
  need 351, so the last digit of each is cut through.
- U8: older — `planner/charts.py:207` — the hover on a wait still open in a run that was cut short says "still so at the end".
- U9: Unknown — both pages at a phone's width, and odd names in a real browser, were not reached.

## A4

Round 2, fresh skeptic, on the revised build: **VERDICT: REVISE**, for one narrow labelling fault; no figure it checked was
lost or wrong. F1 STANDS: there is no second revision, and `turns.toml` has no planner turn after A4. The reviewer drove the
first round's faults through the app again and found each closed (the unfinished row in a list by its test alone);
recounted the states of 192 designs from the events, and all agreed. A3's two standing findings were fixed in this turn.
- (stands) F1: a label shared by two rows — `planner/catalogue.py` (`beside`) and `planner/compare.py` (`called`) — two
  resources given the same pair of names in opposite order by two designs are told apart by the order of the words alone,
  and the page does not say what the order means. — In "base" the bay is called "north" and the ambulance "south", and in
  "next" the other way round: "Where the time went" has the rows "north or south, free" and "south or north, free", and
  nothing says which is the bay. A planner has to swap two names between designs to meet it.

Round 1, fresh skeptic: **VERDICT: REVISE**. F1 to F3 are fixed, each held by a test. The reviewer counted 60 random sets
of three designs over five lists minute by minute from the events, held to the shared window, and found no figure that
differed; found Read's lanes drawn as before in all 48 playable cases; and found A3's draw form kept its figures. This seat
compared 28,152 statements over 235 random sets of designs, 59 of them with a lock, with its own count: none was false.
- (fixed) F1: HC-4 — `planner/compare.py:135` and `:140`, `planner/catalogue.py:107` — a place's new name was counted as a
  figure that differs, so the page said a difference could not be put down to one figure when it could. — 01_110 beside a
  copy with two bays, the bay also renamed "High care": "2 figures differ".
- (fixed) F2: HC-4 — `planner/pages/compare.py:72` — two places of one name shared a row in the table of what differs, and
  one row was lost, unsaid. — The bay named "theatre", and the turnaround of both changed.
- (fixed) F3: HC-4 — `planner/pages/compare.py:87-88` — a design whose name is also the heading of a difference had its own
  figures written over. — Designs called "base", "two" and "two less base".
- (fixed) S1, from this seat: ruling R23 — the page set "free" beside "free but wanted" and did not say that the second is
  part of the first.
- (fixed) S2, from this seat: with an unfinished row in the list in hand, every laydown was refused for the list's fault, and
  the page then said to copy a laydown.
- U1: For the owner: MUTATE — `Catalogue.beside`, `reversed(alike)` made `alike` (`planner/catalogue.py:108`), so a row goes by
  the last design's name for a place and not the first's; all 1,784 planner tests pass. — Two designs that name a place
  apart, with the row's label checked.
- U2: For the owner: MUTATE — `Hand.compared`, `self.laydown` taken out of the default pair (`planner/store.py:68`); all pass. —
  Three laydowns in hand, none picked, and the third the one spoken of.
- U3: For the owner: MUTATE — `charts.beside`, `if reading.have[r]` removed (`planner/charts.py:308`), which draws a lane for a
  thing a design has none of; all pass. — One design with no ventilator beside one with one, and nobody ventilated.
- U4: For the owner: MUTATE — `charts.beside`, `noted(...)` made its headings alone (`planner/charts.py:309`), which loses "still
  waiting, from minute N"; all pass. — Two runs, the one read last locking in its last minute.

## A3

Round 2, fresh skeptic, on the revised build: **VERDICT: REVISE**. F1 and F2 STAND: there is no second revision. They are
the first work given to A4, which edits the same files. The reviewer drove the first round's three faults through the app
again: F1 and F3 are closed; F2 is closed for leaving the page and coming back, and not for what F1 below says.
- (stands) F1: lost work (round 1's F2, not closed in full) — `planner/pages/casualties.py:186`, with `planner/store.py:61`
  and `:69` — what is filled in on the draw form is lost, untold, as soon as any laydown or list is put in hand: the form
  is kept under a count that goes up for either. — `mine` in hand, seed 42 and 12 a day filled in; on Laydown "Copy it"
  as `my pod`, and back: seed 1, 3 a day. The same after copying the list and choosing `mine` again, and after a draw.
  What is lost is the form's seed, rate and weights; the list in hand and what is saved are not touched.
- (stands) F2: an untrue sentence — `planner/pages/shared.py:122` — "Saving this one replaces it" is untrue when what
  stands at that name is a folder. — With a folder `streams/mine.toml/`, ticked and saved, the page says "mine was not
  saved: Is a directory", and nothing is written over.
- U1: For the owner: MUTATE — `filled.pop("name", None)` taken out of `drawing` (`planner/pages/casualties.py`); all 79 tests
  of the page and of the lists kept pass. — The name box of a list come back to after a draw from its form, which F1
  makes a new form today.
- U2: STALE FORM — Unknown — whether the count and mix boxes are meant to follow the list, as the kinds grid does. After a
  T3 row was added to a list that was not drawn, the grid showed four kinds and the boxes still 3 a day and T3 weight 0,
  until the page was left and come back to.

Round 1, fresh skeptic: **VERDICT: REVISE**. F1 to F3 are fixed, each held by a test that fails on the code reviewed. The
reviewer broke 16 rules one at a time and a test failed for each; drew 300 seeds, each twice, and found every row the
same, in range and in order; and found A2's standing finding closed: for lists and laydowns alike the page now says whose
file a save would write over.
- (fixed) F1: lost work and an untrue sentence — `planner/store.py:248`, shown by `planner/pages/shared.py:107-124` — a
  file was known only by the name inside it, so a different list or laydown of the same name was called an earlier save
  of the one in hand; and a tick to write over a file outlived a change of the file by another session. — `day` drawn from
  seed 1 and saved; in a new session another `day` drawn from seed 2 and never saved: the page said the file held "day as
  it was saved before". The page now says that the file holds one of the same name that is not the same as this one, and
  the tick is for what the file held when it was given.
- (fixed) F2: lost work — `planner/pages/casualties.py:180-188` — what was filled in on the draw form was lost when the
  page was left, and nothing said so. — Seed 7, 20 a day and 2 days, then Read and back: seed 1, 3 a day, 1 day.
- (fixed) F3: the page fails on a file it accepted — `planner/stream.py:146`, `planner/store.py:345` — a seed or weight
  above the 2^53-1 that the boxes take was opened, and then the page raised. — `seed = 9007199254740992` in a saved list
  edited outside the app.
- U1: HC-10 — Unknown — whether the ceiling of 1,300 lines, written for the engine, holds for `planner/` as well. By the
  reviewer's count `planner/` has 2,344 code lines without its tests, and had 1,831 before this turn. No function in it is
  over 40 lines.

## A2

Round 2, fresh skeptic, on the revised build: **VERDICT: REVISE**. F1 STANDS: there is no second revision. It is the
first work given to A3, which edits the same files. The reviewer drove the first round's three faults through the app
again and found each closed; checked 409,235 lines on who waited and 11,182 lock closings, over 6,834 random runs,
against the record; and tried 3,975 refusals. None of those was false.
- (stands) F1: GENERAL — `planner/pages/laydown.py:57`, `:59`, `planner/store.py:169-179`, `:192` — the page does not say
  when saving will write over a different design. Two laydowns whose names differ only in case, spaces, punctuation or
  non-Latin letters go to one file, and the words are the same whether that file holds an older state of this laydown or
  another laydown altogether. — "Pod 3" with 7 bays was saved; in a new session "Pod-3" was begun with 2 bays, ticked
  and saved, and "Pod 3" was then in no file. Its name was never shown. The planner does have to tick a box, so the loss
  is not silent; what is untold is that the file holds a different design.
- U1: For the owner: MUTATE — `planner/catalogue.py:45`, the carriage return dropped from what a text box cannot hold; all
  1,014 planner tests pass. — A name with a carriage return and no line feed, against the same name without it.
- U2: For the owner: MUTATE — `planner/chain.py:242`, the lock's closing told of everyone waiting at the end, not of those
  in the stretch; all 1,014 planner tests pass. — A locked run with two separate rings of casualties. The reviewer found
  none: the two agreed on all 11,466 open stretches of 987 random locked runs.
- U3: ORDER — Unknown — whether a browser can send a changed figure and a change of laydown in one step. In a test step
  carrying both, 7 bays typed in a box of "one" were written to "two", and nothing said so
  (`planner/pages/laydown.py:98-100`). It would need a real browser to decide.

Round 1, fresh skeptic: **VERDICT: REVISE**. F1 to F3 are fixed, each held by a test that failed before the fix. A1's
three standing findings were checked and are closed. This seat then checked the page's words against its own reading of
the record: 18,082 statements over the hand cases and 18,952 over 57 edited designs, none false.
- (fixed) F1: GENERAL — `planner/words.py:39` and `:62` — the pages said the packaging figure is what is drawn. The engine
  draws the larger of that figure and what the casualty already draws (`engine/flow.py:268`), so the sentence was false
  whenever the box is set below the casualty's care draw. — With the box at 10, the record draws 30.
- (fixed) F2: lost work — `planner/store.py:182` against `:232` and `planner/catalogue.py:45` — the app saved a laydown
  that it would not open again. — A bay or platform named with a no-break space (U+00A0) or a U+200B.
- (fixed) F3: GENERAL — `planner/chain.py:234` and `:243` — in a locked run, choosing a "free but wanted, still so at the
  end" stretch could stop Read with a KeyError: `loop` was given casualties served before the end. The code was A1's. —
  `r_w02` copied, tables 2 to 1 and bays 2 to 3, did it.
- U1: lost work — Unknown — the same as U3 above.
- U2: For the owner: MUTATE — the names of the two doctor ratios swapped in `planner/words.py`; all 991 planner tests
  pass. — The label expected for each of those two boxes, written in a test and not read from `words.py`.
- U3: For the owner: MUTATE — `kept` (`planner/store.py:179`) made to compare the facility alone, not the notes saved with
  it; all 991 planner tests pass. — A saved file and the laydown in hand that share a facility and differ in their list
  of unstated settings.

## A1

Round 2, fresh skeptic, on the revised build: **VERDICT: REVISE**. F1 to F3 STAND: there is no second revision. All three
are in what the Read page says beside its minutes. The minutes by resource and state are not touched by them: they
balance, and equal the engine's own totals on every pinned case. They are the first work given to A2, which edits the
same files.
- (stands) F1: LOCK — `planner/facts.py:64-67`, `:92-93`, `:100-102` and `planner/charts.py:174`, `:178` — when every wait
  in a locked run begins in the minute it locks, the page says nobody waited: these sentences are chosen on summed
  minutes, which are nought, and not on who is still waiting. — `l1_two_bays_one_nurse` with two tables, two teams and B
  played twice from minute 0 locks at 300. The red box says two casualties are still waiting, short of a nurse; the
  facts below it say "Nobody waited for anything" and "No casualty waited for staff", and the chart is headed "Nobody
  waited". No case in `cases/` does this; a planner's own design can.
- (stands) F2: GENERAL — `planner/account.py:62-67` and `:173-175` — "for want of X (n)", and the cause written on a
  dotted block, are right where one unit stands free and wrong where two do: every wanted unit is charged with all that
  any asking casualty lacks. — `r_o01`, minutes 168 to 328: two bays free, D short of the team alone, E of the team and
  the ventilator. The page prints 416 bay unit-minutes for want of a ventilator; those asked for by a casualty short of
  one are 256. So too in `r_w03`, `r_w16`, `r_w24`, `r_w15` and `r_w02`.
- (stands) F3: GENERAL — `planner/facts.py:78` and `:88-91` — "Blocked for longest" and "Free but wanted for longest" name
  the resource with the most unit-minutes, which with more than one unit in a pool is not the one that stood so longest.
  — Untrue in 8 of the 41 pinned cases. `r_o01` names the itu bay (559 unit-minutes, in 399 minutes of the run); the
  table stood so in 486.
- U1: For the owner: MUTATE — `planner/chain.py:186`, "free and unusable for N unit-minutes" made to count minutes and not
  units; all 658 planner tests pass. — A chain read where two units of a resource stand free but wanted (`r_o01`, D's
  wait from 168 to 328: 320 for the itu bay over 160 minutes).

Round 1, fresh skeptic: **VERDICT: REVISE**. F1 to F3 are fixed, each held by a test over all 48 cases that play. This
seat then checked the page's words against its own reading of the record: 7,667 holders' minutes, 6,557 other claims of
the chains and the figures of the four facts, in every case that plays, and found none false.
- (fixed) F1: GENERAL — `planner/chain.py:160` — where a resource had more than three holders, the chain gave each holder
  the minute its last overlapping state ended, not the minute it gave the resource up. — `r_o01`, A's wait from 519 to
  792, read "held by C to 588, B to 846, D to 683 and E to 792"; the record gives B's bay back at 866 and E's at 1,066.
  157 such minutes were false, in 15 cases.
- (fixed) F2: GENERAL — `planner/facts.py:59-60` and `:94-95` — two of the four facts were untrue of `r_delay`. — "Held
  for the largest part of the run" counted 900 unit-minutes in which the ambulances were off, and named them in place of
  the itu bay; "Nothing stood free while a waiting casualty asked for it" left staff out, when a quarter of a doctor did
  from 390 to 450.
- (fixed) F3: GENERAL — `planner/words.py:36` — "fit to move 240 minutes after surgery" is false whenever admission
  waits: the engine starts that timer at admission. — `r_half`, C: 360 minutes after surgery. False for 60 casualties in
  15 cases.
- (closed by F1's test) U1: For the owner: MUTATE — `planner/chain.py:160` made to print the end of each holder's first
  state instead of its last; all planner tests passed. — A line naming more than three holders, one of whose first and
  last states end at different minutes (B in `r_o01`: 622 against 846).
- U2: For the owner: MUTATE — `planner/chain.py:218`, "never given it" changed to "given it"; all pass. — The last box of
  a chain read for a wait that never ends (C in `l2_c_at_539`) and for one that does (C in `01_110`).
- U3: For the owner: MUTATE — `planner/pages/read.py:122`, the staff table's "casualty-minutes waited for them" set to 0;
  all pass. — The page's staff table read in a run where a casualty waited for staff (`r_half`, 120 for the nurse) and in
  one where nobody did.
- U4: GENERAL — Unknown — whose idle units the middle box of a chain is meant to count: it counts the units wanted by
  every waiting casualty. In `r_l03`, A waits 479 minutes for one ambulance and is told "free and unusable for 710
  unit-minutes", B's included.
- U5: NAMES — Unknown — whether HC-1, which speaks of the engine, binds the app's own word tables.
  `planner/words.py:14-39` writes two pool names, three request names and eight policy settings into Python; a name in
  none of the tables is shown as written.

## R22

Round 1, fresh skeptic: **VERDICT: PASS**. No F-line stands. U1 is the owner's; a signed block for B or C in case 08
closes it. R17 is withdrawn: engine/ and data/ read as they did at bcd9705, the commit before R17, byte for byte. Engine
1,262 → 1,234 code lines. Only E5's count differs in the evaluator's lines, no pin moves, and all 33 kit tests pass. The
plan key is again the one bcd9705 gives, so a run saved while R17 was in cannot be resumed; no tracked file holds one.
The open lines of R17, below, go with the rule they were about.
- (the owner's, under R4) U1: For the owner: MUTATE — I put the hold-back back whole, in scheduler and reader alike (a
  scratch copy of the kit with HEAD's `engine/` and `data/`). Its own evaluator prints 275 pass, 0 fail, 12 waiting, and
  only E5's count differs from the turn's run. — What would have to differ: a signed row for B or C in
  `cases/08_priority_across_requests.toml`, and the row the hold-back gives that casualty. The two engines already write
  different rows there for both B and C (none of either casualty's rows now survives with the hold-back in). A's 14 rows
  are the same under both, and only A has a signed block, so a signed block for either B or C would tell them apart.

## R17

The owner's ruling, 24 December 2026, made after the build of a99bb20 was committed: "R17 covers places and things only
(tables, teams, bays, vehicles). It does not cover nurse or doctor points. The exemption stands until R18 is built: a
request short only of staff points holds nobody back. R17 may edit engine/readback.py." The turn was revised once more
to match: one condition in the scheduler, the same one in the reader, and comments. No pin moves. Of the cases that
play, only case 08, which has no pin, writes other events than the engine before R17 (bcd9705). The engine stays at
1,262 code lines, 1,234 before the turn. Ventilators are covered too: the ruling does not name them, but they are
things, and nobody can be held back over one on today's bills. All 33 kit tests pass.

Round 3, fresh skeptic, on the build revised to the ruling: **VERDICT: PASS**. No F-line. U1 to U10 are the owner's
under R4: rules of the turn that no case tells apart. This seat replayed U1 to U5 on the build and on the changed
copies, and every minute given is right. Two copies, those for the ambulances of U10 and the table of U6, read 1 FAIL at
first, while the machine was overloaded, and 0 FAIL in two later runs.
Every copy in U1 to U10 gives 279 pass, 0 fail. The scheduler and the reader were changed alike. "Case 08 with" means
only the named figures change.
- (the owner's, under R4) U1: For the owner: MUTATE — I removed the exemption, so a request short of nothing but points
  holds others back (`engine.py:99`, `readback.py:143`).
  - To differ: who is packaged while a T1 lacks only nurse points.
  - Case 08 with three bays, and B arriving at 0 and not ventilated (critical care 0, ward 4320). As built, A (T2) is
    packaged at 390, B (T1) at 420 and C at 600. Under the change nobody is packaged and the run locks at 480.
  - One figure of a pinned case also tells: `r_w12` with two nurses drains at 3121 as built and locks at 1115.
  - The exemption does decide who gets an ambulance. In the last round's facility `ambulance`, Y (T3) is packaged at 272
    and X (T1) at 482 as built; without it, Y at 485 and X at 290.
- (the owner's, under R4) U2: For the owner: MUTATE — I exempted only a shortage of nurse points, so one short of doctor
  points alone holds others back (same lines).
  - To differ: whether a T3 is packaged while a T1 lacks only doctor points. U1's case does not tell this.
  - Case 08 with three bays, two ventilators, three nurses and `doctor_packaging = 1`. C is packaged at 480 and leaves
    at 510 as built, and never under the change. Both runs lock, at 690 and 480.
- (the owner's, under R4) U3: For the owner: MUTATE — I brought doctor points under R17 and left nurse points out
  (`engine.py:100`, `readback.py:144`). Not counting the doctor pool as points at all (`contract.py:286`) goes equally
  unseen.
  - To differ: the minute a T3 is admitted while a T1 waits for an ambulance.
  - Case 08 with two ventilators, one ambulance and C ventilated (critical care 5760, ward 8640). C is admitted at 420
    as built and at 510 under the change.
  - One figure of a pinned case also tells: in `r_w02` with two nurses, E is admitted at 2403 as built and at 2450.
- (the owner's, under R4) U4: For the owner: MUTATE — I held a casualty back only when too few units would be left for
  the one ahead, so by unit and not by resource (`engine.py:98`, `readback.py:146`).
  - To differ: the minute C operates when there is enough for both.
  - Case 08 with two tables, two teams and three bays. C operates at 330 as built and at 90 under the change.
- (the owner's, under R4) U5: For the owner: MUTATE — I let only a T1 hold back a T3, so T1 no longer holds back T2, nor
  T2 a T3 (`engine.py:98`, `readback.py:140`).
  - To differ: the minute C operates, in two cases, since neither tells both.
  - Case 08 with C at T2 tells T1 over T2. Case 08 with B at T2 tells T2 over T3. In each, C operates at 420 as built
    and at 90 under the change.
- (the owner's, under R4) U6: For the owner: MUTATE — I made C's cause name nobody and, in separate copies, made R17
  cover only the table, only the team or only the bay (`engine.py:97-100`, `readback.py:144-146`).
  - To differ: the words of C's cause line at minute 90 of case 08. As built it gives the bay, the table and the team,
    each free, each with B waiting. No minute moves.
  - Case 08 has no pin and E1 does not read cause lines. A pin of case 08 as it stands would tell all four.
- (the owner's, under R4) U7: For the owner: MUTATE — someone held back but short of nothing no longer holds others back
  (`engine.py:99`, `readback.py:143`).
  - To differ: the minute a T3 starts behind a T2 who is only held back by a T1. No case or data file can make this
    today, and none of 3,400 random facilities did.
  - It needs three different requests for places, and operations have two (with and without a ventilator). The reader
    refuses a bill changed in `data/route.toml` ("Wrong queue"), because `laws.py` states the bills too.
- (the owner's, under R4) U8: For the owner: MUTATE — someone short of points and of something else as well holds nobody
  back (same lines).
  - To differ: a T1 short of both, and a T3 behind who has all it asks for. No case can make this today (none in 3,400).
  - Only packaging asks for both, and the other thing is the one ambulance every packaging request needs, so anyone
    behind lacks it too.
- (the owner's, under R4) U9: For the owner: MUTATE — I left ventilators out of R17's cover (`engine.py:100`,
  `readback.py:144`). The owner's list does not name ventilators; the turn covers them.
  - To differ: two different requests that both ask for a ventilator. No case can make this today (none in 3,400),
    because everyone who asks for one waits in the same line. The builder is right that it changes nothing today.
- (the owner's, under R4) U10: For the owner: MUTATE — I left ambulances out of R17's cover (same lines). The owner's
  list names them.
  - To differ: a T3 held back over a free ambulance. No case can make this while the exemption stands (none in 3,400).
  - Someone more urgent who lacks an ambulance leaves none free, and one who lacks only points is exempt.

Everything from here to T10 was written before the ruling, about the builds up to a99bb20, and is left as it was. The
ruling settles round 2's U1 (readback.py may be edited), U2 (staff points are not covered) and U3 (the exemption stands
until R18), and so the first point under "For the owner to confirm". The ruling does not speak to the second, by
resource and not by unit: that stands as built, as R17 is worded. The three pins listed under "What moved" no longer
move, so there is nothing to pin again and test_pin_then_drift_is_caught passes. Round 3's lines replace every open line
of rounds 1 and 2, the three marked as closing with new pins included.

Round 2, fresh skeptic, on the revised build: **VERDICT: PASS**. No F-line stands. U1 to U3 need the owner's word; U4 to
U8 are the owner's under R4. Engine 1,234 → 1,262 code lines: contract.py +2, engine.py +11, readback.py +15. They buy
one capability: a request can be held back by a more urgent one on another line, with a cause that names who. This seat
replayed U3's three grants and every facility below, on the build and on the changed copies; each minute given is right.
U4 to U8 would still go unseen once the pins are recorded again, as no case's events change under them.
- (the owner's word) U1: TAMPER — Unknown — the owner has to say whether R17 may edit readback.py. AGENTS.md allows that
  only in turns it names (ruling 4 of the N turns, and R12). R17 is not one, and ruling 4 says such a diff fails TAMPER.
  The path list in my own TAMPER check does not name the file. The signed case cannot pass without the edit: with HEAD's
  reader put back, case 08 is refused ("Feasible request left waiting"), and so are r_w09, r_w11 and r_w17. The edited
  reader is still a check: I broke the rule six ways in the scheduler alone, and it refused records from every one.
- (the owner's word) U2: STAFF-BLOCK — Unknown — the owner has to say whether R17 should hold a casualty back over nurse
  or doctor points at all and, if so, whether also when enough is free for both. The turn's mechanism says "a resource",
  with no exception for staff. HC-8 says no rule lets a staff shortage block a patient. Staff never run short in case
  08. All four holds in the moved pins are over nurse points, and each keeps the casualty on the operating table with
  the team blocked:
  - r_w09, A (T3), 3416 to 3554: needs 20, 40 free; H has asked for 10.
  - r_w11, B (T2), 1055 to 1133: needs 45, 90 free; J has asked for 15.
  - r_w11, F (T3), 2479 to 2558: needs 60, 90 free; K has asked for 15.
  - r_w17, I (T2), 2302 to 2944: needs 30, 30 free; G has asked for 15. From 2548, 45 free; H has asked for 15.
  The first three had enough free for both throughout, and I had from 2548. The account of the report I was given does
  not mention this. No step in the three runs falls earlier than at HEAD. With staff points left out of R17 (copy
  m_points_out), case 08 still passes and no pin moves: 279 pass, 0 fail.
- (the owner's word) U3: TRIAGE — Unknown — the owner has to say whether the exemption stands (a request short of
  nothing but staff points holds nobody back). R17 and the turn's mechanism have no exemption.
  - The report's ground is true: without the exemption, r_w05, r_w09 and r_w17 lock.
  - With it, three grants in the pins still give nurse points to someone less urgent than a waiting T1 who had asked for
    them: r_w05 at 314 (A, T3, ahead of C), r_w09 at 842 (C, T2, ahead of G), r_w17 at 526 (A, T2, ahead of C).
  - It also lets an ambulance go. In my facility `ambulance`, X (T1) asks for one at 261 and lacks only nurse points,
    until 290. Y (T3) asks at 272 and takes the last one, so X is packaged at 482. With no exemption X is packaged at
    290, and that run does not lock.
  - An exemption that gives up only the staff points plays every case the same (U5). Over 12,000 random facilities in my
    simulator it locks more often: 1,034 against 871. [Each of the three grants lets the less urgent casualty leave,
    over a T1 who waits to be admitted and is short of nurse points alone. On this seat's own 6,000 random facilities
    the narrower exemption locks 493 runs against 418, and never saves one.]
- (the owner's, under R4) U4: For the owner: MUTATE — someone held back but short of nothing no longer holds others back
  (engine.py line 99, readback.py line 143; copy m_no_chain). The copy's evaluator gives exactly the turn's result, 273
  pass, 0 fail, 6 pins moved, and no case's record changes. — To differ: the minute a T3 is admitted behind a T2 who is
  only held back by a T1. Facility `chain` (two tables and teams, three bays, two ventilators, three nurses, one doctor,
  one ambulance shut until 1000; P T1 and Q T2 ventilated, R T3 ward need): R is admitted at 1000 on the turn, 410 on
  the copy.
- (the owner's, under R4) U5: For the owner: MUTATE — someone short of nothing but staff points keeps their claim on
  everything else they asked for (copy m_exempt_points_only). Evaluator and records as in U4. — To differ: who gets the
  last ambulance, a T3 or a T1 who lacks only nurse points. Facility `ambulance` (one table, three bays, two nurses at
  two ventilated patients each, two ambulances; W T2 and X T1 ward need, Y T3 ventilated): Y is packaged at 272 and X at
  482 on the turn; 485 and 290 on the copy.
- (the owner's, under R4) U6: For the owner: MUTATE — someone short of staff points and of something else as well holds
  nobody back (copy m_exempt_any). Evaluator and records as in U4. — To differ: the minute a T3 gets free nurse points
  while a T1 lacks both an ambulance and nurse points. Facility `both` (one nurse, ward_nurse_points = 20, one ambulance
  shut until 1000; X T1, W T2, Z T3, all ward need): Z is admitted at 1000 on the turn, 300 on the copy.
- (the owner's, under R4) U7: For the owner: MUTATE — the exemption covers nurse points only, not doctor points
  (contract.py line 286; copy m_exempt_nurse_only). Evaluator and records as in U4. — To differ: whether a T3 gets an
  ambulance while a T1 lacks only doctor points. Facility `doctor` (one doctor, doctor_packaging = 1, three nurses, two
  ambulances; V T2 and X T1 ventilated, Y T3 ward need): Y leaves at 302 on the turn; on the copy Y never leaves and the
  run locks at 272. [On the turn that run locks too, at 482.]
- (the owner's, under R4) U8: For the owner: MUTATE — someone short of nothing but staff points, and held back over
  another pool too, holds others back (copy m_corner). Evaluator and records as in U4. — To differ: the minute a T3 is
  admitted behind a T2 who lacks nurse points and is also held back over doctor points. Facility `corner` (two tables
  and teams, four bays, two ventilators, two nurses, one ambulance shut until 1000; P T1 and Q T2 ventilated, S T2 and R
  T3 ward need): R is admitted at 411 on the turn, 1225 on the copy.

The facilities' other figures, so that each can be written as a case. Each casualty is given as arrival/surgery minutes.
In all: table turnaround 1, bay turnaround 30, fit to move after 240, round trip 180, packaging and handover 15, ward
need 4320, critical care 5760 if ventilated and 0 if not, patients per nurse 1 ventilated and 2 not, patients per doctor
4 for cover and 2 for packaging, ward_nurse_points 30, nonvent_packaging_points 60, ambulance places critical_care 1 and
stretcher 2, unless said.
- `ambulance`: one team, one ventilator, one doctor. W 0/10 with packaging 40, X 1/10, Y 2/10.
- `chain`: P 0/60, Q 100/300, R 100/310.
- `both`: one table and team, three bays, one ventilator, one doctor. X 0/10, W 1/10, Z 100/200.
- `doctor`: one table and team, three bays, two ventilators. V 0/10 with packaging 40, X 1/10, Y 2/10.
- `corner`: one doctor. P 0/60, S 0/350, Q 100/300, R 101/60.

Round 1, fresh skeptic, on the first build: **VERDICT: PASS**, no F-line. That build exempted nurse and doctor points
from R17 in both directions, as this seat's brief had wrongly told the builder. U2 showed that only half of that is
needed, so this seat spent the loop's one revision round on narrowing it, although the verdict was PASS. What became of
each line on the revised build is in brackets.
- (the owner's word) U1: TAMPER — Unknown — The diff edits engine/readback.py (:132-153, :185, :233). Deciding needs the
  owner to say whether ruling 4 for turns N01 to N07 (AGENTS.md:88) also covers R17.
  - By its words, a diff touching that file in any turn but N03 and N06 fails TAMPER. R12 adds only H03 and H04, and
    R17's entry in turns.toml does not mention the reader.
  - Against that, the turn cannot be built without the edit: the new scheduler with HEAD's reader is refused on case 08
    ("Feasible request left waiting").
  - The edited reader still refuses HEAD's record of case 08 ("Unfunded grant"). [Round 2's U1.]
- (acted on in the revision) U2: TRIAGE — Unknown — engine/engine.py:100-101, data/pools.toml:24-28. Deciding needs the
  owner's word on whether R17 covers nurse and doctor points.
  - R17's sentence exempts nothing, and the engine departs from it in three pinned cases. At r_w09 3416, r_w11 1055 and
    2479, and r_w17 2302, 2642 and 3090, a lower priority is given nurse points that a higher priority, waiting only for
    an ambulance, has asked for.
  - The lock ground supports only half of the exemption. Applying the ruling to every pool alike does lock r_w05, r_w09
    and r_w17. Keeping only "a request that waits for points alone holds nobody back" locks nothing: that copy's
    evaluator gives 273 pass, 0 fail, and the pins of r_w09, r_w11 and r_w17 move.
  - The other half, "nobody is held back over points", can leave the higher priority stuck. In points_taken.py (two
    bays, one nurse, ambulances from 600), X (T1) asks at 300 for an ambulance and 30 nurse points. Y (T3) is given the
    last 30 at 310, and the run locks at 600, as it does at HEAD. Without that half it drains at 1065.
  - For the exemption: HC-8, R18 and STAFF-BLOCK. Without that half, casualties wait over free nurse points (r_w11's B
    from 1055 to 1133, with 90 free). In the three pinned cases nobody passed over would leave any sooner. [The half
    that is left is round 2's U3.]
- (closes when the pins are recorded again) U3: For the owner: MUTATE — I held a lower priority back only when taking
  its units would leave fewer free than the one ahead asked for. As built, one waiting casualty holds back every unit of
  each resource it asked for. — What would have to differ: case 08 with two tables, two teams and three bays, where C
  operates at 330 as built and at 90 under the change. [By unit, r_w09 and r_w11 would not move, and r_w17 would move
  otherwise.]
- (closes when the pins are recorded again) U4: For the owner: MUTATE — I let only T1 hold back T3, so T1 no longer
  holds back T2, nor T2 T3. — What would have to differ: case 08 with C at T2, where C operates at 420 as built and at
  90 under the change. [In r_w09 a T2 holds back a T3, and in r_w11 a T1 holds back a T2.]
- (the owner's, under R4) U5: For the owner: MUTATE — I let a request that waits for points alone hold others back over
  its other resources. — What would have to differ: case 08 with three bays, one ambulance, all three arriving at 0, A
  at T3, B and C at T1, and B not ventilated (critical care 0, ward 4320). As built, A takes the only ambulance at 480
  while B and C wait for nurse points, and the run drains at 1110. Under the change it locks at 480. [Round 2's U5,
  which has a smaller facility for it.]
- (the owner's, under R4) U6: For the owner: MUTATE — I brought doctor points inside the ruling and left nurse points
  outside (engine/contract.py:286). — What would have to differ: case 08 with two ventilators, one ambulance and C
  ventilated (critical care 5760), where C is admitted at 420 as built and at 510 under the change. [On the revised
  build both are inside. Nothing holds that doctor points are: a copy that leaves them out gives the same evaluator
  result and the same events in every case. The same variant tells: C is admitted at 510 as built and at 420 with doctor
  points left out.]
- (closes when the pins are recorded again) U7: For the owner: MUTATE — I made the cause of a hold name nobody. — What
  would have to differ: C's cause line at minute 90 of case 08, naming B or naming no one. Case 08 has no pin, and E1
  does not read cause lines. As built, the summary prints it as "operate waits for table  needs 1  free 1  held by B
  waiting 1", though B holds no table. [The pins cover every cause. The summary's wording, "held by B waiting 1",
  stands.]
- (the owner's, under R4) U8: For the owner: MUTATE — I stopped a request that is itself only held back from holding
  back others. — What would have to differ: a run where a second casualty is held back by a first, and a third shares a
  resource with the second but none with the first. Today's bills cannot make one, because every operate bill asks for
  table, team and bay, and every package bill for an ambulance. 1,405 random runs came out identical, so it needs a data
  variant. [Round 2's U4: today's bills can make one, as its facility `chain` shows.]

What moved, read from the records alone. Each of the three pinned cases first differs at a grant that R17 withholds,
and no record differs for another reason. Every wait is over nurse points, for someone more urgent who is waiting for
an ambulance. In all three, everyone leaves at the same minute as before; the table and team stay blocked for longer.
- r_w09: A (T3) was admitted at 3416 and now waits to 3554 for H (T2). Table and team blocked 138 minutes more.
- r_w11: B (T2) was admitted at 1055 and now waits to 1133 for J (T1); F (T3) was admitted at 2479 and now waits to
  2558 for K (T2). Table and team blocked 157 minutes more.
- r_w17: I (T2) was admitted at 2302 and now waits to 2944: for G (T1) to 2500, short of nurse points itself to 2542,
  then for H (T1). B and D, admitted at 2642 and 3090, follow at 3058 and 3172 with nobody holding them back. Table and
  team blocked 642 minutes more.
- Case 08, which has no pin, moves as signed: C operates at 420 (it was 90) and B at 330 (it was 360).

For the owner to confirm. Both were settled by this seat in the owner's absence:
- The exemption. R17 covers every pool, nurse and doctor points included, except that a request short of nothing but
  points holds nobody back (HC-8). Without it r_w05, r_w09 and r_w17 lock. data/pools.toml says it is to be confirmed.
- By resource, as R17 is worded, not by unit. In r_w09 and r_w11 there were enough nurse points for both casualties
  every time, so by unit neither would move, and I in r_w17 would be admitted at 2548. Case 08 is the same either way.

Until the owner records the pins again, tests/test_kit.py::test_pin_then_drift_is_caught fails (the other 32 pass): its
copy of the kit leaves out ledger.jsonl and scratch/, so the six moved lines read FAIL there.


## T10

Round 1, fresh skeptic: **VERDICT: PASS**. No F-line stands. U1 is the owner's. No file under engine/ or data/ changed:
case 07 passed at HEAD, and the engine is 1,234 code lines before and after. The skeptic checked 51 single-figure
changes to case 07 and 3,000 random 1/1/0 facilities against rows worked out by hand rules, and 1,857 swept contests
and 5,000 random facilities for a reservation that left its holder: none did. The builder, asked separately, found the
same gap as U1.
- (the owner's, under R4) U1: For the owner: MUTATE — In a scratch copy the test at engine/engine.py:92 was changed so
  that a bay or ventilator reserved for a less urgent casualty goes to a more urgent arrival whenever that reservation
  is all the arrival is short of. The copy's evaluator still gives 275 pass, 0 fail. In case 07, B is also short of A's
  table and team for the whole time A's bay is reserved (30 to 150), so the reservation alone never decides anything,
  and no other case or pin that plays has a more urgent arrival short of only a reserved bay or ventilator. (The same
  change for a reserved ambulance is caught, by r_w20 alone.) The two things that would have to differ are the minute
  B's operation starts when the reservation stands and the minute it starts when the reservation passes. Case 07 with
  a second table and team (theatre places = 2, surgical_team = 2) separates them: 450 when it stands, 30 when it
  passes. The signed rows for A and B do not change; that variant passes on the engine and fails on the changed copy
  ("Over-allocation bay").

## H04

Round 1, fresh skeptic: **VERDICT: PASS**. No F-line stands. U1 to U3 are the owner's. observe 193 → 18 lines; the reader
is split into Holdings (summing spans), Queues (keeping queues) and Reading (reading events), no function over 24
lines; engine 1224 → 1234 code lines, +10 of R12's 15. Its line left scripts/long_functions.txt in this commit (R12),
which now lists no function. The builder compared old and new observe on 73,149 inputs and the skeptic on 29,687: all
identical. Two kit tests in tests/test_kit.py (the owner's) fail, neither an evaluator line:
test_e9_fails_a_new_or_longer_long_function expects one E9 line and uses observe as its long function (failing since
H01 added a second E9 line), and test_e9_holds_a_turn_to_its_short_list takes the last listed long function as its
long example (failing since H04 shortened it).
- (answered by the builder's report; the rest is the owner's) U1: SIZE — Unknown — I need the builder's H04 report to
  decide this, and I do not have it. The engine grows from 1224 to 1234 code lines as E5 counts them, so +10, all in
  engine/readback.py (245 to 255). That is within R12's cap of 15. The check passes only if the report names "function
  headers and calls from splitting" and the count 10. [The builder's report names them so, count 10: 9 function headers,
  12 one-line docstrings, the calls between the parts, 28 lines for the three records that hold the shared state and 1
  import, against 40 lines saved in the body. Whether the 28 record lines count under R12 is the owner's to judge.]
- (the owner's, under R4) U2: For the owner: MUTATE — In a scratch copy of the kit I turned off the joining of
  back-to-back spans in `close` (engine/readback.py:78, `if spans and spans[-1][1] == start and spans[-1][2:] == old:`
  replaced by `if False:`). The copy's evaluator still gives 218 pass, 0 fail. Yet the reader's `intervals` change in
  43 full runs, for example 01_110, and at 1,633 earlier cutoffs. Two things would have to differ: the reader's
  `intervals` for 01_110 with back-to-back same-mode spans joined, and the same with them split. Today no line compares
  the reader's intervals with an expected or pinned value.
- (the owner's, under R4) U3: For the owner: MUTATE — In a scratch copy of the kit I stopped `sums`
  (engine/readback.py:107) from closing holdings still open at the cutoff. The copy's evaluator still gives 218 pass, 0
  fail. Yet the reader's `totals` and `intervals` change for the runs that end with holdings open: l1_two_bays_one_nurse,
  l2_c_at_539, l3_c_at_540, r_l01 to r_l04. They also change at 1,718 earlier cutoffs, for example 01_110 cut at minute
  30. Two things would have to differ: the reader's totals for l1_two_bays_one_nurse (the run meant to lock) with the
  open holdings counted to the cutoff, and the same without them. l1 has no expected rows (WAITING), and no line
  compares the reader's totals.

## H03

Round 1, fresh skeptic: **VERDICT: PASS**. No F-line stands. U1 and U2 are the owner's; both rules have the same form at
HEAD. check_action 78 → 12 lines (one function per kind of event, chosen from the table LAWS); laws.py 102 → 98 code
lines, engine 1228 → 1224, so none of R12's 15 lines is used. Its line left scripts/long_functions.txt in this commit
(R12). The builder's probe compared old and new check_action on 248,670 events, people and plans: all identical.
Probes in scratch/H03/ and scratch/m1/ to scratch/m6/ (gitignored, kept).
- (the owner's, under R4) U1: For the owner: MUTATE — in scratch/m2/engine/laws.py I deleted the `onward(e["onward"],
  j, w)` call from `leaving`, so the leaving record is no longer checked. scratch/m2/scripts/evaluate.py still gave 216
  pass, 0 fail. To tell the two apart, a record whose leaving record gives class, critical or ward differently from the
  casualty's needs less settling would have to be accepted by the mutated laws and refused by the turn's laws. No
  case, pin or self-check gives the reader such a record. HEAD has this rule in the same form.
- (the owner's, under R4) U2: For the owner: MUTATE — in scratch/m1/engine/laws.py I deleted `require(a in LAWS or a ==
  "entry", "Unknown event")` from `check_action`. Unknown events then fall through to `([], [])`. The copy's evaluator
  still gave 216 pass, 0 fail. To tell the two apart, a route table (a data variant of data/route.toml) would have to
  grant a step that the laws have no law for. The turn's laws would refuse that step and the mutated laws would accept
  it. Through the reader as it stands, any other unknown event is refused earlier at readback.py:139 ("Missing or
  mistimed event"). HEAD has this rule in the same form.

## H02

Round 1, fresh skeptic: **VERDICT: PASS**. No F-line stands. U1 to U3 are the owner's. resolve 68 → 14 lines (split
into read_facility 20, read_policy 13, read_casualties 34); engine 1215 → 1228 code lines, +13 of R12's 15. Its line left
scripts/long_functions.txt in this commit (R12). The builder's scratch probe compared old and new resolve over every
case with 23 faults alone and in pairs: 12,833 outcomes, all identical.
- (answered in part by the builder's report; the rest is the owner's) U1: SIZE — Unknown — I would need H02's builder
  report to see whether it names R12's capability, "function headers and calls from splitting", and the count. As E5
  counts them, the engine went from 1215 lines at HEAD (a42e4a9) to 1228 now, so the turn adds 13. That is within
  R12's limit of 15. Of the 13, 5 are docstring lines, and 2 are not headers or calls: `figures["capacities"] = ...`
  (contract.py:231) and `v = found["platform"]` (contract.py:278). [The builder's report names the 13 as "function
  headers and calls from splitting": 3 headers, 3 docstrings, 3 returns, 2 calls and 1 line making the platform a local
  name in resolve. Whether the two lines the skeptic names count as such under R12 is the owner's to judge.]
- (the owner's, under R4) U2: For the owner: MUTATE — In scratch/m1, in engine/contract.py:279, I passed `0` to
  read_casualties in place of `figures["settle"]`. The copy's evaluator gave 215 pass, 0 fail. Two things would have to
  differ: a casualty whose care at its placed level lasts no longer than fit_to_move_min (or whose
  return_to_theatre_due_min is at or under it) must be refused with "next transition would occur before or at
  settling" (or "local return unsupported"), and the same casualty is played instead. No row in scripts/refusals.toml
  makes care ≤ fit_to_move_min.
- (the owner's, under R4) U3: For the owner: MUTATE — In scratch/m3, in engine/contract.py:231, I removed `sorted()`
  from `figures["capacities"] = tuple(sorted(capacities.items()))`. The copy's evaluator gave 215 pass, 0 fail. Two
  things would have to differ: the plan key written into the record (`world=plan.key()`, readback.py:231) for a case
  played with data/pools.toml rows in written order, and for the same case played with those rows reversed.

## H01

Round 1, fresh skeptic: **VERDICT: PASS**. No F-line stands. U1 is the owner's. main 73 → 7 lines (split into
arguments 20, opened 9, starting 9, keep 5, shown 2, played 18); engine 1218 → 1215 code lines, so none of R12's 15
lines is used. Its line left scripts/long_functions.txt in this commit (R12). Every `python3 -m engine` command gave the
same return codes, output and files before and after (the builder's scratch/H01/ and the skeptic's scratch/h01_*).
- (the owner's, under R4) U1: For the owner: MUTATE — in a scratch copy of the whole kit (scratch/m/), in
  engine/__main__.py starting(), the resume branch's carried events were replaced: `return prior["input"],
  prior["events"], dict(...)` became `return prior["input"], [], dict(...)`. This throws away the saved record's events
  on `resume`. The copy's own evaluator gave "214 pass, 0 fail, 20 waiting for the owner". No line fails because nothing
  in the evaluator or in scripts/selfcheck.py runs `python3 -m engine resume`. To tell the two apart, two records would
  have to differ: one written by `resume` from a saved record, whose events begin with that record's events, and one
  whose events begin with only the newly played segment.

## T11

Round 1, fresh skeptic: **VERDICT: PASS**. No F-line and no U-line. No engine change (`git diff --stat 4703373 --
engine` empty; engine 1218 lines before and after): s0_110_two_bays, with its own facility (R11), already passed.
Capping places at 1, and nurses at 1, each fails s0[B] and s0[C], so the case tests the count it claims. Probes in
scratch/sk11/ (gitignored, kept).

## T09

Round 1, fresh skeptic: **VERDICT: PASS**. No F-line and no U-line. No engine change: both signed cases already passed
(engine 1218 lines before and after). Three mutations of the rules the turn claims (ward need drawing the wrong level,
the fit step holding the bay as working, the ward need given without stands_in_for) are each caught (44, 74 and 37
FAIL). Probes in scratch/sk09m1/ to sk09m3/ and scratch/sk09g/ (gitignored, kept). The builder's report notes, for the
owner under R4: neither case puts a patient who already holds a place where they cannot move on, so "stays where they
are and that place prints as blocked" is held by no row of T09's cases.

## T08

Round 1, fresh skeptic: **VERDICT: PASS**. No F-line stands. U1 and U2 are the owner's. No engine change: the builder
found both signed cases already passing and edited nothing under engine/ or data/ (engine 1218 lines before and after).
The skeptic's probes are in scratch/sk08g/ and scratch/sk08b/ (gitignored, kept).
- (the owner's) U1: TRIAGE — Unknown — Deciding this needs the owner's ruling on what "every queue" covers when
  casualties ask for the same step with different bills. The engine orders each line of request plus bill by priority
  and then by minute asked (engine/engine.py:71, :96). It does not order everyone asking for one step that way. Probe
  scratch/sk08g/xline.toml uses two bays and one ventilator. B is T1, ventilated, and asks to operate at 10. B waits on
  the ventilator while C (T3, asks at 20) operates at 90 and takes the second bay. B then operates at 360. With C
  removed (scratch/sk08g/xline_noC.toml), B operates at 330.
- (the owner's, under R4) U2: For the owner: MUTATE — In a full copy (scratch/sk08b), casualty id breaks ties ahead
  of the minute asked: the queue entry became (rank, who, when, what) in engine/engine.py:71, :96, :116 and
  engine/readback.py:131, :169, :198. The copy's evaluator gives 214 pass, 0 fail. No case or pin tells "then by time
  of asking" apart from "then by casualty id". What would have to differ: two casualties of equal priority waiting for
  the same request, where the one who asked first has the id that sorts later. A variant of 03_priority with the ids
  respelt A→Z, B→Y, C→X, D→W fails 4 E1 lines under this mutant (Y and W swap at 720) and passes on the real engine.

## R01

Round 2, fresh skeptic after the revision: **VERDICT: PASS**. No F-line stands. U1 to U4 are the owner's. On U2: the
builder's revision report names the capability the six lines buy and their count ("the six new code lines buy this one
capability: a saved run's identity ignores the order of table rows, as the tables say"). The skeptic's probes are in
scratch/skr01/ and scratch/sk/ (gitignored, kept).
- (the owner's) U1: TAMPER — Unknown — The diff edits engine/readback.py at :3-5, :24, :51 and :66. AGENTS.md ruling 4
  (in the section for turns N01 to N07) lets that file be edited only in the two turns it names, and says any other
  edit fails TAMPER. R01's mechanism, though, asks for this change: "The reader checks each arrival against the case's
  own arrival minute". Deciding needs the owner to say whether ruling 4 applies to R01.
- (answered by the builder's report) U2: SIZE — Unknown — This is a rule-identical turn, and E5 now reads "engine is
  1218 lines of Python" against 1212 at HEAD: 6 more code lines. engine/contract.py gains 8 (TABLES :17, the 6-line
  unordered() :35-40, Plan.rules :106), and engine/flow.py and engine/readback.py lose 1 each. The 6 lines are
  unordered(), added since the first review round, which counted 1212. R6 lets them stand only if the builder's report
  names the capability they buy and the count 6. Deciding needs that report, and this review was not given it.
- (the owner's, under R4) U3: For the owner: MUTATE — I made two separate changes, each in its own copy, and the copy's
  own evaluator read 169 pass, 0 fail for both. First, engine/contract.py:17 `TABLES = (ROUTE, POOLS, FACILITY)` became
  `TABLES = (ROUTE,)`. Second, :266 became `rules=digest([unordered(read(ROUTE)['step'])])`. To tell them apart, the
  owner needs a state saved at minute 180 and restored by a copy whose data differ only outside the route's [[step]]
  rows. With data/route.toml's package [[bill]] asking `vehicle = 2`, the turn's engine refuses the restore ("Different
  plan or data tables") and the [[step]]-only copy plays it on, though that copy's scheduler writes different events for
  01_110. With data/pools.toml's table row `least` changed from 1 to 0, the turn's engine refuses and the route-only copy
  plays on.
- (the owner's, under R4) U4: For the owner: MUTATE — I made two separate changes, each in its own copy, and the copy's
  own evaluator read 169 pass, 0 fail for both. First, engine/contract.py:266 `unordered(read(path))` became
  `read(path)`. Second, :39 became `items = list(v) if isinstance(v, list) else v`, so only top-level lists are sorted.
  To tell them apart, the owner needs a state saved at minute 180 and restored by a copy whose data tables have every
  list of tables in reverse order (the events are the same). The turn's engine plays it on; both mutants refuse it with
  "Different plan or data tables" (probe on 01_110).

Revision: F1: each data file is put into one fixed row order before it is digested (unordered() in engine/contract.py
  sorts every list of tables at any depth, the lists the rows-reversed self-check flips; other lists keep their order).
  The builder reports both probes of F1 now match HEAD, records unchanged for all 45 case files apart from `world`, and
  E5 1212 -> 1218 (R6, above).

Round 1, fresh skeptic: **VERDICT: REVISE**. F1 fixed in the revision round. U1 and U2 are the owner's.
- (fixed) F1: ORDER — engine/contract.py:257 (`rules=digest([read(path) for path in TABLES])`) — The identity a saved
  state carries is a digest of each data table with its rows in the order written. So the written record, and whether a
  saved state is played on or a saved record is opened, now depend on the order of rows in data/route.toml. That file
  says the order of its rows changes nothing (lines 6, 36, 52–53, 69, 84). — Probe scratch/sk/probe/swap.py: I made a
  copy whose only difference is that data/route.toml has its `operate` and `package` [[bill]] rows swapped (parsed
  content otherwise equal, checked). On 01_110 that copy writes the same events but a different `state.world`. It
  refuses the state the engine as it is saved at minute 180, with "Different plan or data tables". At HEAD the same copy
  plays that state on. Probe scratch/sk/probe/order.py reverses every table's rows, as the rows-reversed self-check
  does. It gives the same events and a different state, the restore is refused, and the copy's reader refuses the
  engine's saved record with "Checkpoint disagrees with written events". At HEAD the state is identical, the restore
  plays on with identical events, and the record opens.
- (the owner's) U1: TAMPER — Unknown — The diff edits engine/readback.py. AGENTS.md ("Turns N01 to N07", ruling 4)
  allows that file to be edited only in N03 and N06, and says an edit in any other turn fails TAMPER. But R01's
  mechanism ("The reader checks each arrival…") and the arrivals self-check can only be met in the reader. My TAMPER
  list does not name engine/readback.py. Deciding needs the owner's word on whether ruling 4 binds R01.
- (the owner's, under R4) U2: For the owner: MUTATE — In whole-kit copies I made two cuts, and each copy's own evaluator
  gave 169 pass, 0 fail. In scratch/m_steps, engine/contract.py:257 became `rules=digest(read(ROUTE)["step"])`, so the
  identity covers only the route's [[step]] rows. In scratch/m, `TABLES = (ROUTE, POOLS, FACILITY)` became `TABLES =
  (ROUTE,)`. For contrast, three other cuts each failed E8 on all 32 cases: `rules=""` (restore), TABLES without ROUTE
  (restore), and the reader taking the start figure from the route (arrivals). — Two things would have to differ. One
  is a state saved at minute 180 by the engine as it is. The other is the same state played on by a copy whose tables
  differ somewhere other than a step: a [[level]], [[bill]], [[leave]] or [[late]] row of data/route.toml, or any row
  of data/pools.toml or data/facility.toml. The restore self-check changes only a step's first timer.

## N05

Round 2, fresh skeptic after the revision: **VERDICT: REVISE**. F1 to F3 stand: the loop allows one revision round, so
they travel with the commit. Under the owner's ruling R4 (22 December; not yet in skeptic.md when this turn ran) F1 is
an untested rule, the owner's to close, and not an F-line. The scratch/N05 files cited are cleared after the commit
(/build-next step 9); each line says how to remake its probe.
- (stands; the owner's under R4) F1: MUTATE — engine/contract.py:147, :150, :179, :183 — four refusal rules this turn
  wrote into written() and staffing() are held by no line: each broken alone in a scratch copy leaves the evaluator at
  "143 pass, 0 fail, 14 waiting for the owner", and that copy then plays a facility file that HEAD and this build both
  refuse — removing written()'s schema(row, form["fields"], name) (:147) plays 01_110 with an extra theatre field colour
  = "red" (42 events) instead of refusing "theatre: missing [], unsupported ['colour']"; replacing its keys check (:150)
  with pass plays theatre staff { surgical_team = 1, anaesthetist = 1 } instead of "theatre.staff: missing [],
  unsupported ['anaesthetist']"; reducing :183 to require(rises, ...) plays ward_nurse_points = 90 (35 events) instead
  of "Unsupported staff ratio"; deleting the divides-scale require at :179 plays nurse_not_ventilated = 7 instead of
  "Non-integral points for nurse_not_ventilated" (scratch/N05/probe/sk2/mutate.py, badrun.py)
- (stands) F2: LEFTOVER — engine/contract.py:222 — the casualty schema still names critical_care_need_min and
  ward_need_min, the fields this turn moved into data/facility.toml [[need]] field (lines 92, 99), so the engine code,
  not the table, decides them — in a scratch copy with the ward row's field = "ward_min" and 01_110 written with
  ward_min, the engine refuses "casualty: missing ['ward_need_min'], unsupported ['ward_min']"; with the table alone
  changed, the unchanged 01_110 stops on KeyError 'ward_min' (scratch/N05/probe/sk2/mut/leftover_field)
- (stands) F3: DODGE — engine/contract.py:241 — the listed word theatre is still written in the turn's file, as a whole
  word in the f-string f"{pid} local return to theatre unsupported", a form E7 does not read — under Python 3.15.2
  tokenize yields that text as FSTRING_MIDDLE and scripts/evaluate.py:82 inspects only NAME and STRING tokens, so
  left("engine/contract.py", {"theatre"}, set()) returns [] and "PASS E7 N05: none of its 14 listed words is written in
  engine/contract.py" is printed while :241 still holds the word

Round 1, fresh skeptic: **VERDICT: REVISE**. F1 to F3 fixed in the revision round.
- (fixed) F1: MUTATE — engine/contract.py:239, data/facility.toml:99 — the stand-in rule carried by the new [[need]]
  table is held by no line — I deleted `and need[0]["kind"] in placed` from contract.py:239
  (scratch/N05/probe/sk_mut/sk_c_placed_off) and, separately, set the ward [[need]] row to kind = "critical_care"
  (scratch/N05/probe/sk_mut/sk_d_ward_kind_cc): each copy's evaluator prints 143 pass, 0 fail, 14 waiting, as unmutated;
  on a copy of r_w01 (stands_in_for = []) with casualty B made ward-only
  (scratch/N05/probe/sk_inputs/p1_ward_no_standin.toml) both mutants admit B to the critical care bay at minute 94 and
  play the case (140 events), where the turn's engine and HEAD refuse "B no supported post-op place".
- (fixed) F2: MUTATE — engine/contract.py:243 — the transport rule is held by no line — I changed
  `v["places"][need[0]["place"]] > 0` to `>= 0` (scratch/N05/probe/sk_mut/sk_c_transport_off): 143 pass, 0 fail, 14
  waiting; on a copy of r_w06 (platform places critical_care = 0) with casualty A given critical_care_need_min = 2000
  (scratch/N05/probe/sk_inputs/p4_cc_no_cc_place.toml) the mutant plays and writes A leaving at minute 523 with onward
  class "critical_care" on a platform that has no such place, where the turn's engine and HEAD refuse "A no suitable
  transport".
- (fixed) F3: MUTATE — engine/contract.py:152, 154, 161, 163, 165, 183; data/facility.toml:68, 86 — none of the six
  refusals of the facility's form I removed is held by a line, though the turn's mechanism says such a facility is
  "still refused, by field, with the same message" — each one-rule mutant prints 143 pass, 0 fail, 14 waiting: among
  require replaced by pass (sk_c_among_off) or among widened in data (sk_d_among_wide), and 01_110 with stands_in_for =
  ["ward", "resus"] plays instead of "Unsupported stands_in_for"; label check replaced by pass (sk_c_label_off), and
  critical care name " " plays instead of "Invalid critical_care.name"; rises dropped from the require (sk_c_rises_off)
  or rising = true removed (sk_d_rising_off), and doctor_cover = 2, doctor_packaging = 4 plays instead of "Unsupported
  staff ratio"; total, kind and duplicate checks each removed (sk_c_total_off, sk_c_kind_off, sk_c_dup_off), and a
  theatre alone, an unknown second kind, or two theatres are refused "'critical_care'" instead of "Expected theatre +
  critical_care modules", "Unsupported module kind", "Duplicate module kind".

Revision: F1 to F3: new data/refusals.toml (11 rows) restates what must be refused: a change to put into the case's own
  world, and the words the refusal must end with. engine/case.py's new refused() requires each before a case plays;
  contract.py never reads the table. fill() gained an `over` mode for it. The builder reports all 12 mutants of F1 to F3
  now fail 34 lines each, and that two over-long field lists in contract.py were rewrapped to stay under the ceiling (E5
  1294 -> 1299 of 1300). This answers coverage findings with engine code, which the owner's ruling R5 (22 December) now
  rules out: the owner's change that moves the self-checks out of engine/case.py moves refused() with them.

The loop's own checks (not the skeptic's): evaluator 143 pass, 0 fail, 14 waiting; E7 N01 to N05 PASS; E5 1294 -> 1299
  lines. The diff is engine/contract.py, engine/case.py, data/facility.toml (new), data/refusals.toml (new) and comments
  in data/route.toml: laws.py, readback.py, __main__.py, engine.py, flow.py and every owner path untouched. 15 kit tests
  pass. No new function over 40 lines (resolve 125 -> 69; it, main at 73, check_action at 78 and observe at 193 were all
  over 40 at T00); no eval or exec; standard library only. HEAD against N05 on 57 inputs (cases, examples, locks): 57
  identical, records and printed output. CLI run, resume and open with --json on 5 examples at 2 cuts: 80 of 80 files
  identical. A token scan that also reads f-string text finds the one listed word F3 names, `theatre` at
  contract.py:241, and no other in the files of N01 to N05.

New field names (ruling 1, carried by N-rule 3): in data/facility.toml module, platform, figure, need, kind, count,
  fields, check, label, keys, among, turnaround, ratios, also, name, items, rising, field, when, place; in
  data/refusals.toml refusal, put, says. The owner's ruling R3 allows no new patient-state field; [[need]], the care a
  casualty may need here by its own figures, is the one to look at when they are signed.

## N04

Round 2, fresh skeptic after the revision: **VERDICT: REVISE**. F1 stands: the loop allows one revision round, so it
travels with the commit. U1 and U2 need the owner's ruling. The scratch/N04 files cited are cleared after the commit
(/build-next step 9); each line says how to remake its probe.
- (stands) F1: LEFTOVER — engine/__main__.py:25 — the staff scale this turn moved into data/pools.toml (scale = 60 on
  the nurse and doctor rows) is still written in the engine, in the summary heading a planner reads: "Resource-minutes
  (staff in point-minutes, 60 points per person)" — probe scratch/N04/skr/leftover: both staff scales set to 120 in a
  copy of data/pools.toml and 01_110 played; the plan gives nurse = 120 and doctor = 120 for one nurse and one doctor,
  and the nurse row prints 60750 working + 112050 free = 172800 point-minutes over 1440 minutes (120 a person), but
  the heading still says 60 points per person
- (owner) U1: NAMES — Unknown — needs the owner's ruling on whether `ventilated` is a table field signed in advance
  under ruling 1 or a planner's name for a patient state. It is the new pools-table field read at
  engine/contract.py:104, 108 and 126 to say which pools a ventilated casualty needs, and seed/state-model.json calls
  dependency 3 "ventilated". gates.py cannot decide it because M1 is unarmed with no ratchet.json (clinical_hits 1124
  at HEAD, 1230 now)
- (owner) U2: MUTATE — Unknown — needs a ruling on whether a mutant that no case can tell apart counts as an untested
  rule. With both staff scales 60, writing 60 back into points() and both caps (engine/contract.py:158, 159, 174, 181)
  fails no line (142 pass, 0 fail). So does moving ward_nurse_points from the nurse row's drawn to the doctor row's.
  The pinned cases cannot vary data/pools.toml

Round 1, fresh skeptic: **VERDICT: REVISE**. F1 to F3 fixed in the revision round. U1 is asked again in round 2.
- (fixed) F1: MUTATE — engine/contract.py:117, :202; data/pools.toml:50, :67 — the rule this turn added that refuses a
  ventilated casualty unless every pool marked `ventilated` gives at least one unit is held by no evaluator line — in
  scratch/N04/probe each of these edits left `142 pass, 0 fail`: :117 → `ventilation += []`; :202 `all(` → `any(`;
  both `ventilated = true` lines deleted; the flag moved from the vent row to the nurse row. Under the :117 edit and
  under the moved flag, cases/r_w05.toml with casualty A made ventilated (ventilators = 0), which the turn as built
  refuses ("A unsupported ventilation"), plays and ends with state status "locked".
- (fixed) F2: MUTATE — engine/contract.py:115; data/pools.toml:24, :32, :40, :57, :74 — the `least` floor this turn
  moved into data is held by no evaluator line for the five pools whose floor is 1 — each of these edits left `142
  pass, 0 fail`: the floor at :115 replaced by 0; table least = 0; vehicle least = 0; team, bay and nurse least = 0.
  Under the :115 edit and under table least = 0, cases/01_110.toml with theatre places = 0, which the turn as built
  refuses ("tables needs an integer >= 1"), plays and ends "locked" with A, B and C waiting for operate.
- (fixed) F3: LEFTOVER — engine/contract.py:148-149, :164, :171 — "a member of staff is 60 points", which this turn
  moved into data/pools.toml:58 and :66 (scale = 60), is still written in the engine beside it: points() gives each
  casualty 60 // n and the guards cap a draw at 60, so the data's scale governs capacity only — probe: 01_110 with 2
  bays, 2 ventilators, 1 nurse, 2 doctors, B removed and C ventilated; as built C is admitted at minute 450, after A
  leaves; with nurse scale = 120 in a copy of pools.toml C is admitted at 330 drawing 60 points while A still holds
  60, so one nurse covers two ventilated casualties against patients_per.nurse_ventilated = 1.
- (asked again in round 2) U1: NAMES — Unknown — whether `ventilated`, the pools-table field read by name at
  engine/contract.py:106-107 (an intervention's name, standing for the casualty's ventilated_after_surgery), is a
  table-structure field signed in advance under ruling 1 or an intervention name in engine code; ratchet.json is not
  recorded, so gates.py M1 cannot decide it.

Revision: F1, F2: before a case plays, engine/case.py takes each casualty alone in its facility with none of one pool
  (resolve() gained an optional `without` that counts that pool as nought); it must be refused exactly when the
  unchanged laws.py bills it for that pool. The builder reports all 10 listed mutants now fail 30 to 34 lines. F3:
  pool rows list the facility figures drawn in their units (new field `drawn`); points() and both caps read the scale
  there, so contract.py no longer writes 60.

The loop's own checks (not the skeptic's): evaluator 142 pass, 0 fail, 14 waiting; E7 N01 to N04 PASS; E5 1261 -> 1294
  lines. The diff is engine/contract.py, engine/case.py, data/pools.toml (new) and comments in data/route.toml:
  laws.py, readback.py, __main__.py, engine.py, flow.py and every owner path untouched. 15 kit tests pass. No new
  function over 40 lines (resolve 131 -> 125, pre-existing); no eval or exec. HEAD against N04 on 57 inputs: 56
  identical; cases/02_held (an owner stub, refused at HEAD too) is refused "Expected facility = {...}" where HEAD said
  "Expected table facility". CLI run, resume and open with --json on 5 examples at 2 cuts: 80 of 80 files identical.
  Plan sorts capacities and people itself, so the order of the pool rows cannot reach a record, and scarce() pairs
  each casualty with its own row. Doctor and ventilator units are drawn only at the route's vent = true level, which
  is what the two `ventilated` flags say. Gate M5 still passes.

New field names (ruling 1, carried by N-rule 3), all in data/pools.toml: pool, name, module, field, counts, least,
  scale, ventilated, drawn. U1 asks whether `ventilated` is one of these or a planner's name.

Notes: (1) 6 lines remain under the 1,300 ceiling for N05 to N07 (E5 counts docstrings, not blank or # comment lines);
  N05 must take 13 facility words and "ward" out of contract.py. (2) Refusals of malformed facility files that used a
  pool word to name a facility section now name the section by its kind ("critical_care.name", "theatre turnaround",
  "Expected one platform"); the builder counts 42 such rewordings over generated malformed inputs; no input that plays
  changes. (3) The evaluator takes about 9.7 s, up from 6.5 s, because case.py resolves each casualty alone once per
  pool. (4) Unarmed M1 rises 1124 -> 1230.

## N03

Round 2, fresh skeptic after the revision: **VERDICT: REVISE**. F1 and F2 stand: the loop allows one revision round,
so they travel with the commit. No U-lines. The scratch/N03 files they cite are cleared after the commit
(/build-next step 9); each finding says how to remake its probe.
- (stands) F1: MUTATE — engine/__main__.py:31 — the turn's cases do not test the order of casualties in the summary.
  The turn rewrote it as first written minute, then id. — In a scratch copy I changed the sort key
  `(min(x[1]["times"].values()), x[0])` to `x[0]` (id alone). Its evaluator still gives 141 pass, 0 fail
  (scratch/N03/sk/eval_mut_sortid.txt), because every one of the 32 runnable cases has its ids in arrival order. On
  scratch/N03/sk/gen/g3_ids.toml (01_110 with ids Z, Y, X arriving at 0, 30, 60) the unmutated tree plays and prints
  Z, Y, X, while the mutant is refused: "Summary at 30 differs from the record for Y".
- (stands) F2: MUTATE — engine/readback.py:44 — the turn's cases do not test the reader's rule that the first step is
  the route row with `start`. — In a scratch copy I changed `first = [s for s in steps if "start" in s]` to `first =
  steps[:1]` (the first [[step]] row). Its evaluator still gives 141 pass, 0 fail
  (scratch/N03/sk/eval_mut_first_by_position.txt), because the first row of data/route.toml is the start step. With
  every row group of route.toml reversed, the unmutated tree still gives 141 pass, 0 fail
  (scratch/N03/sk/eval_ord.txt), and the same mutant gives 4 pass, 34 fail (scratch/N03/sk/eval_ord_mut.txt).

Round 1, fresh skeptic: **VERDICT: REVISE**. Both fixed in the revision round, which changed engine/case.py only.
No U-lines.
- (fixed) F1: MUTATE — engine/readback.py:223 — the reader's use of the leaving step (route.last) for the report's
  departed and in-system counts is held by no line — I changed only `exited = sum(route.last in p["times"] for p in
  people.values())` to read `route.first` (scratch/N03/probe_mutants/m07_exited_counts_first): that copy's own
  evaluator prints 141 pass, 0 fail, 14 waiting, byte-identical to the unmutated copy, because all 32 runnable pinned
  cases end drained and there the first and the leaving step count the same casualties; yet `python3 -m engine run` in
  the mutant refuses every report with a casualty still inside: "error: Person balance" on r_delay's world at --until
  200 and on scratch/owner-pack/locks/c0124.toml (stub removed: scratch/N03/skeptic/w_lock124.toml) at --until 2000,
  where the unmutated copy prints "Minute 2000  locked  12 entered  1 departed  11 in system"; m08 (active counted on
  the first step), m09 (balance taken over every casualty, not those started by the cut: same error at --until 22 on
  c0124) and m13 (leaving record not kept in the report: `onward` missing from the --json report) also leave every
  evaluator line byte-identical
- (fixed) F2: MUTATE — engine/__main__.py:32 — "engine/__main__.py prints whatever steps the report holds" is held by
  no line: no evaluator line runs engine/__main__.py (kit.toml's command is engine.case, which never imports it; E6 is
  not armed) — I changed only `steps = sorted(p["times"].items(), key=lambda s: s[1])` to end in `[:1]`
  (scratch/N03/probe_mutants/m14_report_prints_first_step_only): evaluator output byte-identical to the unmutated copy
  (141 pass, 0 fail, 14 waiting), while the printed line for r_delay's world (scratch/N03/skeptic/w_delay.toml)
  becomes "A  entry 0  waiting 60" instead of "A  entry 0  operate 0  finished 150  admit 150  table_ready 180  fit
  390  package 450  handover 495  exit 510  bay_ready 540  returned 690  waiting 60"; steps sorted by name instead of
  minute (m15) and casualties sorted by their last step (m16) also change no line

Revision: engine/case.py, which the evaluator runs, now opens the record at every minute an event is written, as `open
  --minute` does, and requires each report's entered, departed and in-system counts and its leaving records, and the
  summary engine/__main__.py prints from it, to say what the record has written by then. The builder reports that
  mutants m07, m08, m09, m13, m14, m15 and m16 now fail 4 to 34 evaluator lines each.

The loop's own checks (not the skeptic's): evaluator 141 pass, 0 fail, 14 waiting; E7 N01, N02 and N03 PASS; E5 1197
  -> 1261 lines. The diff is engine/readback.py, engine/__main__.py and engine/case.py only: laws.py, contract.py,
  engine.py, flow.py, data/ and every owner path untouched. 15 kit tests pass. No new function over 40 lines (observe
  194 -> 193, pre-existing); no eval or exec. HEAD against N03 on 57 inputs (44 case files, 9 examples, 4 owner-pack
  locks): every record, log and refusal identical. CLI run, resume and open with --json on 5 examples at 2 cuts: 80 of
  80 files identical. Gate M5 still passes with case.py importing engine/__main__.py. No new field names: the reader
  reads only route fields flow.py already reads.

Notes: (1) The plain-text summary of `python3 -m engine run` and `open` now lists every step written for a casualty,
  in minute order, as the turn's mechanism asks, in place of fixed entry, operation and departure columns; a step not
  yet reached is left out where it used to show a dash. The JSON report is unchanged. (2) 39 lines remain under the
  1,300 ceiling for N04 to N07; the revision spent 24 of them on the check in engine/case.py. (3) The evaluator takes
  about 6.5 s instead of 3 s, because case.py reads the record back once per event minute. (4) Unarmed M1 rises 1074
  -> 1124 with the reader's route words.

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
