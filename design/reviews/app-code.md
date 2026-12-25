# Planner app: independent code review

Reviewed: `planner/` as it stands in `/home/claude/rev/snap` (copied to `/home/claude/rev/w_app`), 24 December 2026.
Reviewer had not seen the project before. Python 3.13, Streamlit 1.69.0, Plotly 7.2.0, pandas 3.0.5.
Scripts used are in `/home/claude/rev/w_app/review_scripts/`.

## 1. Verdict

The numbers are right. An account recomputed from the raw engine record by a 60-line script that imports nothing
from `planner/` agrees with the app on every state, every free-but-wanted figure and every waited figure, for all 48
cases the engine plays (41 pinned, 7 not), for a 220-casualty drawn list, and for runs cut short. The identity holds
on every one. The disputed figure is settled: in `01_110` the surgical team (630) and not the table (570) has the most
free-but-wanted unit-minutes, because the team also stands free and wanted during the two 30-minute table
turnarounds.

The app is robust. Several hundred driven page runs (every laydown box at six extreme values, empty and malformed
casualty lists, awkward names, three-way compares with a lock, refused designs) raised no exception. The cache is
keyed correctly; no stale result was produced. The TOML writer round-trips 16,252 fuzzed documents and refuses the
rest by name. The binding rules hold, with small exceptions listed in section 7.

The cost is size and density. The build is 2,686 executable lines against an estimate of 1,360 (1.97 times; the
quoted 3,171 includes about 500 docstring lines). About 640 of the excess is five modules the estimate did not
contain; most of the rest is prose generation and file-safety machinery that four review rounds each made larger.
About a quarter can go without losing a feature. The code is also written at 120 columns in nested comprehensions
with a deliberately archaic vocabulary (`told`, `stood`, `kept`, `asked`, `listed` each mean several things in
several modules), which makes it slower to read than its line count suggests.

Three things are wrong on the page today and should be fixed: the middle box of a chain overstates idle
unit-minutes for the stretch it describes; every Read and Compare page promises that "the model shows that capacity
is exceeded", which nothing in the app ever shows; and a run on a larger list makes Read slow because the reading
and the chain are recomputed on every interaction. The larger risk is ahead: `account.py` is written to refuse any
record it cannot fully re-derive, so the first engine turn that lets staff be overdrawn (R18) or keeps bays for T1
(R24) will blank the Read page until the sweep is changed.

## 2. What was run

| Check | Result |
|---|---|
| `python3 -m pytest planner/tests -q` | `1793 passed, 2 skipped in 208.64s (0:03:28)` (first run, machine quiet). Repeats under load from other jobs: 343 s and 436 s. |
| The builder's claim | "1,795 tests passed" is 1,793 passed and 2 skipped. Both skips are `test_store.py:87`, which only runs on a disk that does not tell `Pod 3` from `pod 3` apart. |
| Test functions | 347. The count of 1,793 comes from parametrising over cases; one function (`test_compare.py:183`) is 496 of them. |
| Slowest | `test_read_page.py::test_every_case_that_writes_both_opens...` 44.6 s; about 110 `AppTest` tests at 3 to 6 s each are most of the rest. |

## 3. Module map

Lines are executable code: not blank, not comment, not docstring.

| Module | Code | Responsibility | Depends on |
|---|---:|---|---|
| `run.py` | 52 | The only engine import. Load a case, key, play, capacities, the two data tables, `Refused`. | `engine.case`, `engine.contract` |
| `account.py` | 220 | Record to intervals (sweep), unit-minutes by resource and state, free but wanted, waits, holdings, `Reading`. Refuses a record it cannot re-derive. | none |
| `chain.py` | 188 | Stretches that can be chosen, the chain of causes behind one, lock closing, all as sentences. | `account`, `words` |
| `facts.py` | 110 | Status line, four facts, what was assumed. | `account`, `chain`, `words` |
| `charts.py` | 276 | Lanes, compare lanes, staff load, arrival strip, key swatches. Plotly only. | `account`, `chain`, `stream`, `words` |
| `compare.py` | 134 | Two or three readings on one window; lines, differences, three facts. | `account`, `charts`, `design`, `words` |
| `design.py` | 76 | `Laydown`, `Casualties`, copy, edit, diff. | `tomlio` |
| `catalogue.py` | 134 | Forms generated from `data/facility.toml` and `data/pools.toml`; what differs between facilities. | `design`, `tomlio`, `words` |
| `messages.py` + `messages.toml` | 199 + 136 data | 33 engine refusals matched by regex and retold; a slot language with about 40 slot methods. | `catalogue`, `design`, `words` |
| `stream.py` | 134 | Seeded generator, specification checks, asked against drawn. | `catalogue`, `words` |
| `roster.py` | 79 | Casualty list to grid cells and back; kinds grid. | `catalogue`, `stream`, `words` |
| `tomlio.py` | 63 | TOML emitter with read-back guard. | none |
| `words.py` | 128 | Name tables, Markdown escaping, `Names`. | none |
| `store.py` | 254 | Session state, cache, save, open, overwrite protection. | Streamlit, most modules |
| `pages/shared.py` | 133 | Widgets shared by pages. | Streamlit, pandas |
| `pages/read.py`, `laydown.py`, `casualties.py`, `compare.py` | 116, 87, 169, 118 | Pages. | Streamlit |
| `app.py` | 16 | Navigation. | Streamlit |
| **Total** | **2,686** (+136 data) | | |
| `tests/` | 2,610 | 18 test files and `support.py`. | `engine` directly, in three files |

## 4. Findings

Severity: High = wrong figure or lost work today; Medium = misleading on the page today, or will stop a page at a
known engine turn; Low = edge, label or upkeep.

| ID | Sev | Where | What | Evidence | Status | Smallest fix |
|---|---|---|---|---|---|---|
| F1 | Medium | `planner/chain.py:186` | The middle box of a chain counts the idle units wanted by every waiting casualty, not by those the chosen stretch is about. | `r_l03`, A's wait 623 to 1,102: page says "ambulance: free and unusable for 710 unit-minutes"; the units A itself asked for and could not use are 479. | VERIFIED (`open_items.py`) | In `stood`, sum per interval `min(i.free[r], sum of bill(i.asks[w])[r] for w in group if r in i.unusable(w))` instead of `sum(i.wanted[r].values())`. Three lines. |
| F2 | Medium | `planner/words.py:83`, used at `pages/read.py:119`, `pages/compare.py:118` | "Beyond it the model shows that capacity is exceeded" is printed on every Read and Compare page. Nothing in the app shows it; "exceeded" appears nowhere else in `planner/`. A 220-casualty list drawn over two days against the `r_w14` facility runs to minute 100,365 and is headed "Run complete". | Grep; run of drawn list (status `drained`, until 100,365). The specification made the status depend on an owner's definition that was never given. | VERIFIED | Reword to what is shown: "When a facility is overwhelmed the model shows blocking and waiting. It does not model what would then be done." One line. The status itself waits for the owner's definition. |
| F3 | Medium | `planner/pages/read.py:126`, `planner/store.py:118`, `planner/chain.py` | Only the record is cached. Every interaction on Read re-reads the record, rebuilds the chain and redraws. On a 220-casualty list: read 0.76 s, one chain 1.47 s, lanes 0.43 s; 300 chains take 44 s, so the chain code is quadratic in holdings. | Timed in the pure modules. | VERIFIED | Wrap `account.read` in `st.cache_data` keyed by plan key and window, as `played` is. In `Teller.held` index holds by resource once instead of scanning all per call. |
| F4 | Medium (ahead) | `planner/account.py:109`, `:113`, `:86` | The sweep refuses a record where a resource is held beyond capacity (`:109`), and requires what each waiting request lacks to equal exactly what free units imply, keyed by request line (`:113`, `:86`). R18 breaks the first; R24 breaks the second, because a T2 will be short of a bay that the count shows free and two casualties on one line will lack different things. The page then shows "does not add up" and nothing else. | Read of the code against R18 and R24 in `AGENTS.md`. | INFERRED | When those turns come: `free = max(0, ...)`, add `short`; key `short` by casualty, taken from the barrier. Until then no change. See section 9. |
| F5 | Low | `planner/compare.py:70`, `planner/catalogue.py:114` | Two designs that give two resources the same pair of names in opposite order produce rows "north or south" and "south or north", and nothing says which is the bay. | UI run: base (bay "north", platform "south") beside next (swapped): row "south or north, how many" is the ambulance. | VERIFIED (`s5_compare.py`) | Where names disagree, append the engine's own word: `f"{names} ({RESOURCES.get(q, q)})"`. `told_apart` already does this for clashes; apply it whenever a row has more than one name. |
| F6 | Low | `planner/compare.py:36` | A run cut short is said to have "ended". | Platform ready at minute 10^9: Read says "read to minute 1,000,000,000 with the run still going"; Compare says "mine ended at minute 1,000,000,000" with 0 of 3 left. | VERIFIED (`s2b_far.py`) | Add the third case to `Side.stop`: "was read to minute N, still going". |
| F7 | Low | `planner/pages/compare.py:122`, `planner/account.py:138` | When a cut-short run is not the longest, Compare prints only "the run is cut at minute 390, still going" and does not say which design. | Platform ready at 10^9 + 1 against `01_110`. | VERIFIED | Catch per design in `compare.beside` and put the name in the sentence. |
| F8 | Low | `planner/pages/laydown.py:37`, `planner/catalogue.py:19` | Boxes take figures to 2^53 - 1; the engine plays to minute 10^9 and silently stops there. A turnaround, round trip or ready minute above 10^9 gives a run "still going" at a small minute, not a refusal. This is the only way the app reaches the `pending` code. | Five figures tried. | VERIFIED | Cap minute boxes at the engine's horizon, or say in the status line that the engine plays to minute 10^9. |
| F9 | Low | `planner/pages/casualties.py:186`, `:193` | The count and mix boxes of the draw form do not follow rows added by hand; the kinds grid does. | Copy of `01_110`, a T3 row of a new kind added: kinds grid 4 rows, boxes still "3 a day", "T3 weight 0"; correct after leaving the page and returning. | VERIFIED (`s4_draw.py`) | Put `design.digest(begin)` in the key of those boxes when the list was not drawn, as the kinds grid's key already has. |
| F10 | Low | `planner/store.py:369-380`, `planner/pages/casualties.py:187` | Opening a saved list of the same name and the same rows gives no warning, and resets the draw form to the file's specification; what was filled in is gone. | Drawn with seed 42 and saved; form refilled with seed 99 and 5 a day; file opened: no warning, form back to 42 and 12. | VERIFIED (`s4_draw.py`) | In `lost`, compare `asked` as well as rows, or leave `since` unchanged when the rows are equal. |
| F11 | Low | `planner/chain.py:216`, `:259`, `planner/charts.py:221` | Waiting casualties are listed by priority whatever the facility's queue rule. `account.ranks` honours `queue = "age"`; these three do not. Nine pinned cases use the `age` queue. The page does not claim an order, so nothing is untrue; the docstrings say "most needed first". | Read of the code. | INFERRED | Sort by `Standing.turn`'s key, or leave and correct the docstrings. |
| F12 | Low | `planner/tests/support.py:9-10`, `planner/tests/test_account.py:6-7`, `planner/tests/test_run.py:8` | Tests import `engine.contract`, `engine.engine` and `engine.readback` directly. The rule that only `run.py` imports the engine is tested for non-test modules only. The identity test depends on `readback.inspect`'s `totals`, `intervals` and `wait_total`, which the engine paper says will be reshaped. | Grep. | VERIFIED | Route through `run.py` (add `run.cut` and `run.inspected`), so a reshaped engine still breaks one file. |
| F13 | Low | `planner/store.py:21`, `:86-125` | `store.py` mixes file logic with `st.session_state` and `st.cache_data`. `free`, `lost`, `whole`, `listed` reach `hand()` or `catalogue()`, so save and open cannot be tested without Streamlit present. The architecture paper allowed this; it is still the reason the store tests monkeypatch `hand`. | Read of the code. | VERIFIED | None needed now. If the store is cut (section 5), pass the names in hand as an argument. |
| F14 | Low | tests | Six of the seven mutations the reviewers left standing still survive the tests that could see them (1,701 of the 1,793). One is now caught. | `mutate_out.txt`; table in section 7. | VERIFIED | One assertion each; listed in section 7. |
| F15 | Low | `planner/requirements.txt` | pandas is imported by two pages and not listed; it arrives with Streamlit. | Read. | VERIFIED | Add the line or leave. |

Checked and found sound, so not findings: cache keying (the plan key changes with the world name, facility name,
module and platform names, casualty id, type label and order; `review_scripts` session), widget keys across copy,
open and edit, a figure typed and a laydown switched in one step (the edit goes to the named laydown), an empty
list, a blank added row, duplicate and malformed ids, a type with a newline, three designs with one locking, a
refused design among those compared, names containing Markdown and HTML, saving and reopening an empty list,
same seed giving the same list in two sessions, a saved list replayed with the generator called nought times.

## 5. Independent recompute

`review_scripts/recompute.py` imports `engine` only. It walks the events once, keeps who holds what and who waits,
and for each interval adds unit-minutes by state; free but wanted is, for each resource a waiting request asks for
and is not short of while short of something else, the units asked for, capped by the units free.

| Case | Resource | Have | Working | Blocked | Reserved | Turnaround | Off | Free | Sum = have x run | Free but wanted (mine) | (planner) | Waited short of it |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|
| `01_110`, drained 1,440 | table | 1 | 360 | 0 | 0 | 90 | 0 | 990 | 1,440 yes | **570** | 570 | 450 |
| | team | 1 | 360 | 0 | 0 | 0 | 0 | 1,080 | 1,440 yes | **630** | 630 | 360 |
| | bay | 1 | 840 | 0 | 360 | 90 | 0 | 150 | 1,440 yes | 0 | 0 | 1,320 |
| | vent | 1 | 300 | 0 | 150 | 0 | 0 | 990 | 1,440 yes | 0 | 0 | 0 |
| | nurse | 60 | 35,100 | 0 | 0 | 0 | 0 | 51,300 | 86,400 yes | 0 | 0 | 0 |
| | doctor | 60 | 5,175 | 0 | 0 | 0 | 0 | 81,225 | 86,400 yes | 0 | 0 | 0 |
| | vehicle | 2 | 540 | 0 | 120 | 0 | 0 | 2,220 | 2,880 yes | 0 | 0 | 0 |
| `s0_110_two_bays`, drained 990 | table | 1 | 360 | 0 | 0 | 90 | 0 | 540 | 990 yes | **120** | 120 | 450 |
| | team | 1 | 360 | 0 | 0 | 0 | 0 | 630 | 990 yes | **180** | 180 | 360 |
| | bay | 2 | 840 | 0 | 360 | 90 | 0 | 690 | 1,980 yes | **150** | 150 | 300 |
| | vent | 1 | 300 | 0 | 150 | 0 | 0 | 540 | 990 yes | 0 | 0 | 0 |
| | vehicle | 2 | 540 | 0 | 120 | 0 | 0 | 1,320 | 1,980 yes | 0 | 0 | 0 |
| `l1_two_bays_one_nurse`, locked 780, B and C waiting | table | 1 | 360 | 120 | 0 | 90 | 0 | 210 | 780 yes | 0 | 0 | 570 |
| | team | 1 | 360 | 120 | 0 | 0 | 0 | 300 | 780 yes | 60 | 60 | 480 |
| | bay | 2 | 780 | 90 | 480 | 30 | 0 | 180 | 1,560 yes | 150 | 150 | 300 |
| | nurse | 60 | 35,100 | 0 | 0 | 0 | 0 | 11,700 | 46,800 yes | 0 | 0 | 210 |
| | vehicle | 2 | 180 | 0 | 60 | 0 | 0 | 1,320 | 1,560 yes | 90 | 90 | 0 |

- The earlier designer's figures stand: `01_110` table 570 and team 630; two bays, table 120 and team 180. The two-bay
  run also has 150 for the bay, which that report did not give. The builder is right that the team is highest.
- Why the team exceeds the table by 60: in minutes 150 to 180 and 630 to 660 the table is in turnaround while the team
  is already free and the waiting casualty asks for both.
- The page prints the same tables (read back through `AppTest`).
- All cases: 48 of the 54 files in `cases/` play; all 41 with a pin play. Identity holds for every resource in all 48,
  and states, free but wanted and waited agree with the planner in all 48 (`all_cases.py`). The six that do not play
  are refused by the engine (`02_held`, `s1` to `s5`) and the app says so in the engine's words.
- Locked run: the page opens with a red box naming C (T1, since 690) and B (T2, since 780), each short of half a
  nurse held by B and C, and the closing sentence. The account is to minute 780. In Compare the locked run is held to
  the shared window and the page says so ("what was held then stays held ... and those minutes are counted").
- Cut-off run: produced with `engine.engine.execute(plan, until)` for five cuts (`cutoff.py`). The account agrees with
  the recompute and the identity holds at each. The status reads "Read to minute N with the run still going". A window
  longer than a cut-off run is refused. The app itself reaches this state only through F8.
- Per-cause breakdowns (`wants`, `blocks`) are attributions and do not sum to the total by design: team 630 is "for
  want of itu bay (630) and table (60)". The page says the same of waits ("the rows do not sum") but not of this line.

## 6. Size

### Why 2.3 times

1. **The counts are not like for like.** The estimate was code lines. 3,171 is non-blank, non-comment lines including
   docstrings (503 of them). Executable code is 2,686, which is 1.97 times 1,360.
2. **Five modules were not in the estimate: 638 lines.** `chain.py` 188 and `facts.py` 110 (the estimate put causes and
   the lock chain inside `account.py`, as tables, not as generated sentences), `words.py` 128, `roster.py` 79,
   `pages/shared.py` 133.
3. **Two modules came in at about three times their allowance.** `messages.py` is 199 lines plus 136 of table for 33
   refusals, where the paper said "table driven". `store.py` is 254 where designs and streams on disk were a small
   part of slice 2.
4. **Review rounds added, and never removed.** Fourteen fixed findings across A1 to A4 each added an edge case:
   waits that begin in the minute a run locks (17 mentions across four modules), files that share a stem, a folder
   where a file should be, names that collide with difference headings.

By slice, estimated against built (code lines, shared modules apportioned by eye):

| Slice | Estimate | Built | Ratio |
|---|---:|---:|---:|
| 1 Read a run | 380 | about 1,180 | 3.1 |
| 2 Design by counts | 400 | about 770 (+136 data) | 1.9 |
| 3 Streams | 280 | about 450 | 1.6 |
| 4 Compare | 300 | about 290 | 1.0 |

Slice 1 is where the estimate failed: it priced an account, a chart and a table, and the build delivered a narrator.

### What can go, by module

| Module | Now | Tight | What goes | Lost |
|---|---:|---:|---|---|
| `account.py` | 220 | 195 | 14 of the 16 `require` calls. They re-verify the engine's record (barrier holders, ending holdings, event shape), which `engine.case.play` has already inspected before returning it. Keep the identity and the window checks. | A second opinion on the engine that no case has ever triggered. |
| `chain.py` | 188 | 135 | `picked` (click on a block to choose a stretch; the select box does the same), `rule`, the "this held up" half of `full`, the two narrations in `held` made one. | Clicking the chart. |
| `facts.py` | 110 | 75 | `ending` and the four "from the run's last minute" branches; tie grouping in `largest`. | Wording for a lock in the minute waits begin, which the red box already states. |
| `charts.py` | 276 | 215 | `swatch` (hand-drawn SVG key: use the Plotly legend, which draws the same patterns), `margin`/`folded`/`side`/`lane`/`laid_out` folded into `framed`, stacking of same-minute marks in `arrivals`. | Nothing a planner would miss. |
| `compare.py` | 134 | 100 | `alike` (draw every lane), `less` collision loop, `apart` three-design wording, half of `short`. | A shorter chart when lanes match. |
| `catalogue.py` | 134 | 100 | `beside` merged into `changes`; `unfit` (exists to place one refusal under two boxes); `misshapen` to four lines. | The staff-ratio refusal shows at the head of the page only. |
| `messages.py` | 199 | 100 | The `Slots` class with about 40 methods and a format-spec trick becomes about a dozen functions taking the match. `messages.toml` stays. | Nothing. |
| `store.py` | 254 | 160 | `There`/`kept`/`mark` reduced to "a different file is there: tick to replace"; `write` to `write_text`; `noted`; half of `lost`/`take`. | Protection against a second browser session changing a file between tick and save. |
| `stream.py` | 134 | 100 | `sound` (re-validates a specification read from a file edited by hand); half of `against`. | A hand-edited file with a bad specification opens as a plain list either way. |
| `roster.py` | 79 | 60 | Half of `gaps`: the engine refuses these and `messages` retells it. | Nothing. |
| `design.py` | 76 | 62 | `paired` by kind. | Diff of two facilities whose modules are in different order. |
| `run.py` | 52 | 40 | `assumed`/`added`. | Naming which settings a hand case left unstated; say once that unstated settings come from `data/assumptions.toml`. |
| `tomlio.py`, `words.py`, `app.py` | 207 | 186 | Small. | |
| Pages | 623 | 493 | `shared.kept` and `shared.opened` follow the store; the grid restart machinery in `casualties.py` (`BASE`, `AGAIN`, `standing`, `begun`) shrinks if level of care is shown under the grid, not as a computed column. | |
| **Total** | **2,686** | **about 2,020** | | |

About 2,020 executable lines, or about 2,400 on the builder's count, keeps every screen and every figure. That is 1.5
times the estimate; the estimate was low for what was specified. Going to about 1,650 means dropping features, in
this order of value for lines: the kinds grid with written distributions ("30 to 60, likeliest 45"), the retelling
of refusals (show the engine's words and mark the box), the chain as sentences (show it as a table of who held
what), the compare lanes chart.

### Tests

2,610 lines, 347 functions. The pure-module tests are good: the account is checked against a separate
minute-by-minute count in `support.py` and against the engine's own reader; import discipline, patterns, labels and
the `cases/` guard are each held by a test that fails when the rule is broken (section 7).

- Restating: `test_compare.py:183` runs 496 times over pairs of facilities to apply two regular expressions to three
  sentence templates. One loop in one test holds the same.
- Trivial: `test_account.py:14` (`len(PINNED) >= 41`), `test_compare.py:178` (`len(pairs()) > 20`).
- Page tests are 866 lines across four files and much of each re-proves logic already held in the pure tests,
  through `AppTest` at 3 to 6 s a test. About 550 lines would hold the widgets.
- A tight suite is about 1,900 lines and about 100 s. No test was found that cannot fail in principle; no test
  function lacks an assertion.

## 7. Rules

| Rule | Held? | How checked |
|---|---|---|
| Never chooses, ranks or recommends a facility | Yes | Grep for 40 advice and ranking words: none in a sentence shown. Compare ends "Not said here: which design is better ...". Superlatives ("Blocked most", "differ most") rank resources, not designs. Adding "is the better design" to `compare.facts` fails a test. |
| No clinical outcome, no time standard | Yes | Grep. The two mentions of "standard" are denials (`pages/read.py:96`, `pages/compare.py:145`). |
| Every figure labelled synthetic | Yes | Banner on Read and Compare; every Plotly figure carries the label in its title, so a saved picture has it; arrivals carry "Synthetic input". Removing the label fails a test. Tables carry no label of their own; the banner covers them. |
| Says plainly when a run locks or ends with casualties waiting | Yes for a lock. See F2 for "capacity exceeded", and F6 for a cut-short run in Compare. | Driven. |
| State by fill and pattern | Yes | `charts.py:45-53`: five states patterned; working is solid dark and free is plain light. Removing one pattern fails a test. Greyed noughts in tables are decoration. Differences in Compare are signed numbers with no colour. |
| Lanes are pools, and the page says so | Yes | `pages/read.py:62`, `pages/compare.py:110`. Removing it fails a test. |
| Staff as load, not lanes | Yes for nurse and doctor. | The surgical team is a lane; the UX paper asks for that. Staff is recognised as "scale above 1" (`words.py:160`), a proxy that section 9 returns to. |
| Never writes into `cases/` | Yes | One writer, `store.py:294`. Guarded at `store.py:271` on the resolved folder; file names are reduced to letters, digits, hyphen and underscore; a symlink at the target is replaced, not followed. Removing the guard fails a test. |
| Only `run.py` imports the engine | Yes in the app; no in three test files (F12). | Grep; a test holds the app. |
| No module named `ledger` or `journal` | Yes | Find; a test holds it. |
| Logic testable without Streamlit | Yes, except `store.py` (F13). | Imports. |
| Account as a sweep with the identity | Yes | `account.py:130-200`; identity refused at `:197`; held on 48 cases. |
| Free but wanted inside Free (R23) | Yes | `Row.wanted` is a part of `states["free"]`; the table prints it beside the identity and says "part of free". Removing the cap fails the identity test. |
| Priority and level of care not mixed | Yes | Priority appears only as order and as the row of the arrival strip; level of care is derived from needs (`catalogue.py:179`), shown as the mark's shape and a separate column; the page says "Neither is worked out from the other". |

### The standing mutations

Run against the pure-module tests and the page file that could see each (1,701 to 1,714 tests), not the whole
suite, because the machine was shared.

| Mutation | Result | One assertion that would hold it |
|---|---|---|
| `catalogue.beside`: `reversed(alike)` to `alike` | Survives | The label of a row when two designs name a place differently. |
| `Hand.compared` without `self.laydown` | Survives | Three in hand, third spoken of, none picked. |
| `charts.beside` draws a lane for a thing a design has none of | Survives | Lane count with a design with no ventilator. |
| `charts.beside` loses "still waiting, from minute N" | Survives | Annotation text for a run locking in its last minute. |
| Draw name not cleared after a draw | **Caught** (`test_casualties_page.py`, added in A4) | |
| A text box holds a carriage return | Survives | `Box.holds("a\rb")` is false. |
| Lock closing told of everyone waiting | Survives | No case has two rings; needs a made record. |

So six stand, not seven. All six are presentation rules; none touches a figure. Eight further mutations of this
review, each breaking one binding rule, were all caught.

## 8. The builder's open items

| Item | Reproduced | Rating | Smallest fix |
|---|---|---|---|
| Compare mislabels when two designs swap names | Yes (F5) | Low. It needs a planner to swap two names. | Append the engine's word when names disagree. |
| "Capacity exceeded" undefined | Yes (F2) | Medium. The page promises it on every run. | Reword the sentence now; build the status when the owner defines it. |
| Chain counts units wanted by every waiting casualty | Yes (F1), 710 against 479 | Medium. It is a figure on the page attached to the wrong subject. | Three lines in `chain.stood`. |
| Draw form not following hand-added rows | Yes (F9) | Low. | Digest in the key. |
| Seven rules breakable with all tests passing | Six (section 7) | Low. | One assertion each. |
| Saved list silently replacing a draw specification | Yes (F10) | Low. Rows are not lost; the form's figures are. | Compare `asked` in `lost`. |

## 9. Readiness for the engine changes

| Change | Breaks or needs rewriting | Insulated |
|---|---|---|
| **Any module kinds** | `words.names` (`words.py:175-178`): one module per kind, exactly one platform, and the test `field in (["places"], ["count"])` for "the resource is the place". `compare.py:70-80`, `:96`: every design is assumed to have the first design's resources; a ward in one design and not the other is a `KeyError`. `catalogue.beside` and `design.paired` match modules by kind and fall back to position. `messages.Slots.table`. `tests/test_account.py:61` names `platform[0]` and `vehicle`. | `catalogue.parts` and `boxes` (driven by the table; an unknown kind shows "no form"), `tomlio`, `store`, `chain`, `charts.lanes`. |
| **Figures by name** | `catalogue.boxes` and `unfit` read `check.keys`, `ratios`, `also`, `[[figure]].items`, `rising` and pool `drawn` directly: a rewrite of about 40 lines. `words.FIGURES` keys. `catalogue.POLICY` and `words.SETTINGS` hold eight policy names in code. `messages.toml`: 33 regular expressions on the engine's exact refusal words; a changed wording falls back to the engine's words (safe) and fails `test_messages.py`. | `design`, `tomlio`, `account`, `chain`, `charts`. |
| **Route carried by the facility** | Little. The facility dict gains tables the forms do not know: they are kept, saved and diffed by path, and shown nowhere. `words.REQUESTS` falls back to the raw request name. `account.bill` parses the line format `name/a=1,b=2`; if that changes, one function. | Everything else. |
| **Staff measured, never limiting (R18)** | `account.py:109` refuses the record outright. Needed: `free = max(0, ...)`, a `short` figure per interval, `Row.short`, identity `sum(states) - short`; about 15 lines, and the sweep is shaped for it. Then `pages/read.py:84` (table), `compare.things`, and four sentences that say staff can hold a casualty back (`facts.py:138`, `pages/read.py:112-113`, `pages/laydown.py:70-72`). `Names.staff` as "scale above 1" should become a flag from the pool row. `LOCKED` in `tests/support.py:27` and every lock test change with the pins. `charts.staff` already scales to a peak above those present, and Read already has a "drawn beyond those present" column. | `chain`, `charts.lanes`, `design`, `store`. |
| **Ward with surge (R25)** | A pool counted by two fields does not fit `catalogue.py:125` (one field per pool). `account.Row` needs unit-minutes above the bed count; `charts.blocks` needs a mark for rows above it. Additive, about 30 lines. | The sweep, `chain`. |
| **Bays kept for T1 (R24)** | `account.py:113` and `:86` (F4): what a request lacks is keyed by line and re-derived from free units. A T2 short of a kept bay fails both unless the engine records kept bays as held. Free but wanted (`account.py:58-68`) and `chain.lacking` inherit the same assumption. This is the one structural change: `short` keyed by casualty. About 25 lines in `account.py`, and `support.by_hand` to match. The new count appears in the form by itself once it is in the table. | Pages, `charts`, `store`. |

In short: `account.py` and `words.names` need real work at R18, R24 and any-kinds; `catalogue.boxes` and
`messages.toml` at figures-by-name; `compare.py` at any-kinds. `tomlio`, `design`, `store`, `stream`, `charts` and
`run.py` should ride through. The strictness that makes `account.py` trustworthy today is what makes it brittle
next; removing the re-verification of the engine's record (section 6) reduces both the lines and the exposure.

## 10. Scripts

All under `/home/claude/rev/w_app/review_scripts/`; run from `/home/claude/rev/w_app` with `PYTHONPATH=.`.

| Script | What it does |
|---|---|
| `recompute.py` | The independent account. Imports `engine` only. |
| `all_cases.py` | Identity and agreement with the planner on every case. |
| `cutoff.py` | Runs cut short at five minutes. |
| `loc.py` | Code, docstring and comment lines by file. |
| `drive.py` | `AppTest` helpers. |
| `s2_extremes.py`, `s2b_far.py` | Every laydown box at six values; figures beyond the engine's horizon. |
| `s3_casualties.py` | Empty, blank, duplicate and malformed lists through every page. |
| `s4_draw.py` | Seed reproducibility, replay from file, F9 and F10. |
| `s5_compare.py` | Three designs with a lock, swapped and awkward names, a refused design, edit and switch in one step. |
| `open_items.py` | F1 and F5 in the pure modules. |
| `toml_fuzz.py` | 20,000 documents through the writer. |
| `mutate.py`, `mutate_out.txt` | Fifteen mutations and their results. Works in `/home/claude/rev/w_app/_mut`. |
