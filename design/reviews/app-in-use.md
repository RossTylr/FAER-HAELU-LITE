# HAELU-lite planner app in use: a fresh-eyes review

*Reviewed 24 December 2026 on a copy of the snapshot (`/home/claude/rev/w_use`), in headless Chromium at 1280 x 900 and 390 wide. Streamlit 1.69. Screenshots are in `/home/claude/rev/out/shots/`; the contact sheet is `shots/contact_sheet.png`. Product review only; no code was reviewed.*

## Verdict

The app starts, all four pages render, and nothing threw a traceback in about forty page states. For the three-casualty hand cases it does what was asked of it: it opens on a finished run of the 1/1/0, the account sums on every run I checked, "free but wanted" is visible and explained, a lock is stated at the head of the page in plain words with its chain, refusals name the field and repeat what was written, and Compare states differences with both figures and no preference. The wording is disciplined; I found no sentence that recommends, ranks facilities, claims an outcome or sets a time standard, and none that mixes priority with level of care. It falls down at scale and in its one unkept promise. A generated stream that takes thirty-six days to clear is reported as "Run complete ... nobody was waiting at the end" while the band above still says the model "shows that capacity is exceeded"; with 121 casualties the lanes chart is 3,900 pixels of per-casualty wait bars above a barcode. A planner could brief from it today for a handful of casualties and a 1/1/0 variant, and not for a day's stream or any facility with a ward, a second table or a resuscitation bay.

## What was seen and what was inferred

Seen: everything in the findings table, in the browser, with a screenshot. Inferred, and marked so below: why 1.5 became 1 (the number box, not the app's own check); that negative and non-numeric cells in the casualty grid are dropped by the grid itself. Not established: whether a negative arrival time can be committed in the casualty grid, because the grid was awkward to drive by script and three attempts left the old value in place with no message.

## The first ten minutes

**Cold open (about 3 seconds to first paint, grey placeholders for the first 2).** Read comes up with the 1/1/0 already run (`01_read_cold_1280_full.png`). The status line and four sentences answer "what happened" before the eye reaches the chart. At 1280 x 900 the chart itself is below the fold (`01_read_cold_1280_fold.png`); the first screen is prose. Within twenty seconds I could say: the bay was held 1,290 of 1,440 minutes, the table and team stood free and unusable for want of it, nothing was blocked, staff never held anyone back. That is the right first impression.

**First hesitations.** "itu bay" in lower case throughout, and later "Itu bay" at the head of a Compare sentence. "unit-minutes" took a moment. The dotted "wants itu bay" labels are printed straight over the dots and the "for A" labels are struck through by the reserved hatching (`01b_read_cold_lanes_zoom.png`); I could read them, with effort. "ambulance (2)" has two rows; "itu bay" one; the note under the chart explains that rows are a drawing convention, which settled it.

**The chain.** "Why was it held up?" opens on a sensible default and reads left to right as cause, effect, who waited. Clicking a dotted stretch or a wait bar changes it. Clicking a working or reserved block does nothing and says nothing, although the prompt says "click a block". After any click the chart's letters fade almost to nothing (`27_read_hover_tooltip.png`), and hovering brings up Plotly's camera, zoom and pan buttons.

**The account.** Every row summed: 1/1/0, two bays, the locked case and an absurd laydown (`12_read_absurd_100000_bays.png`: 83,998,680 free + the rest = 84,000,000). The "= have x run" column makes the check visible. "Free but wanted" sits outside the sum as its own column with the sentence "Free but wanted is part of free". Good.

**Two bays (`02_read_s0_110_two_bays_1280.png`).** The dotted band appears on the second bay (150 minutes, for want of the table and team). This is the symmetry the design promised and it reads at once.

**The lock (`02_read_l1_two_bays_one_nurse_1280.png`).** "Locked at minute 780. Nothing further is due, and 2 casualties are still waiting." in a red band above everything, then who waits for what, then "The chain closes on itself". Plain and complete. Blocked shows as orange with heavy diagonals and a lettered white plate.

**Laydown.** Boxes are greyed until the hand case is copied; the note says so. Copy needs a name ("A laydown needs a name, and this one is blank."). Bays 1 to 2 and nurses 1 to 2 took four keystrokes; "What has changed since it was copied" lists both. Bad edits were refused in planner words (below). Save wrote `designs/two-bays.toml`; a fresh session listed it; choosing it does nothing until a second "Open it" button, which only appears after choosing, is pressed.

**Casualties.** The arrival strip (rows by priority, mark shape by level of care, and a sentence saying neither is worked out from the other) is the best single piece of the app. The list is a stock grid twelve columns wide; five columns, including "Due back in theatre" which I did not know existed, are off the right edge at 1280. An unfinished row is refused by name ("Casualty D: nothing is written for arrives (minute), ..."). Draw with seed 7, 12 a day for 2 days gave 20 casualties, and an "Asked for, and drawn" table set 24 against 20 and each share asked against drawn. Same seed drew the same list. Saved, reopened, identical.

**Compare.** Came up with the two laydowns in hand already picked. Design difference table, "2 figures differ ... cannot be put down to one of them alone", three facts each with both figures, lanes on one axis with each run's end marked, difference tables, and "Not said here: which design is better, whether a difference is worth having, or what any casualty's wait means. The planner decides." Three designs worked; a fourth is refused by the stock message "You can only select up to 3 options."

**Stress.** 40 a day for 3 days drew 121. Draw took 2 seconds; Read took 9 seconds to show the chart and 11 to settle. The run "completed" at minute 52,508.

## Findings

| ID | Severity | Page | What happened | Screenshot | Smallest change |
|---|---|---|---|---|---|
| F1 | High | Read, Compare | Three days of arrivals (121 casualties) on a 1/1/0 took 52,508 minutes to clear, 2,855,928 casualty-minutes waited, and the status is the same green "Run complete at minute 52,508. 121 of 121 casualties have left, and nobody was waiting at the end." The band above says "Beyond it the model shows that capacity is exceeded". Nothing on the page shows that. Same for the 20-casualty draw (ended minute 8,979 for a 2,880-minute stream). | `21_read_stress_1280.png`, `19_read_drawn_24.png` | Add to the status line when the last arrival and the end of the run are far apart: "The last casualty arrived at minute N; the run went on to minute M." Either state exceeded capacity or remove the sentence that promises it. |
| F2 | High | Read | With 121 casualties the lanes chart is 3,862 px tall: 119 waiting bars sorted by priority, each labelled with its wait ("surgery: 47,561 min"), then five resource lanes as a barcode with unreadable labels. The resources, which are the point, are four screens down. | `21_read_stress_1280.png`, `21b_read_stress_lanes_crop.png` | Above some number of waiters, replace the per-casualty rows with one stepped "number waiting" lane and put resources first. |
| F3 | High | Laydown | The facility is fixed at one theatre, one critical care place and one platform. There is no way to add a ward, a second place or a resuscitation bay, and the six hand cases that have them (02_held, s1 to s5) are offered in the list and then refused: "The hand case s3_110_ward writes no laydown: it names a file for it ...". | text captured in sweep; no exception | Leave cases that cannot open out of the list, or mark them "not opened here". Say at the head of Laydown which kinds can be set today. |
| F4 | Medium | Read | Wait bars carry bare wait times per casualty, grouped by priority ("C · T1 surgery: 420 min"). No standard is stated and the disclaimer is on the page, but it is by the short-of table, not by the chart, and in a long run the chart becomes the per-priority wait chart the design said to cut. | `01b_read_cold_lanes_zoom.png`, `21_read_stress_1280.png` | Label the bar with what was waited for only ("surgery"), leave minutes to hover; or move the "Waits are flow in a model" sentence under the chart. |
| F5 | Medium | Compare | The same locked design shows itu bay blocked 90 unit-minutes on Read and 1,410 on Compare, because Compare extends it to the other run's end (stated: "those minutes are counted"). Waits are drawn past the lock as "packaging to leave: 750 min". Likewise "itu bay, free 150 / 1,590" for two bays is mostly idle tail after its run ended. The figures depend on which other design is picked. | `26b_compare_locked_crop.png`, `23_compare_110_vs_two_bays_1280.png` | Print each run's own figure and the extended one side by side, or shade the tail after the dotted line and exclude it from the difference tables. |
| F6 | Medium | Read | Labels on patterned fills are not on plates: "wants itu bay" over dots, "for A" struck through by hatching. After a click all block letters fade to near-invisible. | `01b_read_cold_lanes_zoom.png`, `27_read_hover_tooltip.png` | White plate behind every label on a patterned fill (blocked already has one); stop the selection dimming. |
| F7 | Medium | Laydown | Typing 1.5 into Bays left 1 in the box with no message, and the run went on with 1 bay. The design says the tool never substitutes a value. (Inferred: the number box truncates.) | `09_laydown_bad_bays1p5.png` | Refuse it in the app's own words: "itu bay, bays: the model needs a whole number. You wrote 1.5." |
| F8 | Medium | Casualties | The list grid is wider than the page: five of twelve columns need sideways scrolling at 1280 and nearly all at 390. Entering one casualty means eleven cells. | `14_casualties_copied.png`, `16_casualties_row_added.png` | Shorter headings (units in a note); or a "copy row" action so a new casualty starts from an existing one. |
| F9 | Medium | Read | At 1280 x 900 the first screen has no chart; it starts at about y = 700. | `01_read_cold_1280_fold.png` | Collapse the honesty paragraph to one line with the rest behind "more", or put the four facts beside the chart. |
| F10 | Medium | Read, Compare | Opening a hand case on Read changed what Compare had picked (two bays dropped, the hand case put in) without saying so. | `25_compare_after_open_l1.png` | Keep the picked set until the planner changes it. |
| F11 | Low | Laydown | A negative count shows Streamlit's own English ("Number is below the allowed range ...") and the old laydown goes on playing; "abc" is silently ignored. 100,000 bays and 3 tables with 1 team are accepted and run (correctly, and the chart copes: "99,997 more, free throughout"). | `09_laydown_bad_bays_neg.png`, `12_read_absurd_100000_bays.png` | None needed for absurd counts; for negatives, the app's own sentence. |
| F12 | Low | Laydown | The critical care place can be renamed "table", the same word as the theatre's table; accepted silently. A blank name is refused properly. | none | Refuse a name already used by another resource. |
| F13 | Low | Laydown, Casualties | Opening a saved file is two steps, and the second button only appears after the first. A list with an unfinished row can be saved. | `13_laydown_reopened.png` | Open on choosing. |
| F14 | Low | Read | The sentence under the account lists "nurse, 15 person-minutes, for want of ambulance" as free but wanted, but the staff table has no such column. Selection outline on a multi-row pool spans rows and sits over a label. | `12_read_absurd_100000_bays.png` | Add the column to the staff table or drop staff from the sentence. |
| F15 | Low | Compare | The "left out" paragraphs list every identical figure (35 items for two designs). The run-end dotted line runs through the run's title. Signed differences have no plus sign ("1,440", "-450"). | `23_compare_110_vs_two_bays_1280.png` | "35 figures are the same in every design" with the list behind a disclosure; "+1,440". |
| F16 | Low | all, 390 wide | The page menu collapses to ">>" and the drawer stays open over the page after a page is chosen. Compare's difference columns are cut off. The wait label and "still waiting, from minute 780" collide. Otherwise the pages stack and read. | `29a_compare_390_drawer_stays_open.png`, `29_compare_390.png`, `02_read_l1_two_bays_one_nurse_390.png` | Not worth much; this is a desk tool. |
| F17 | Low | Read | Clicking a working or reserved block gives no chain and no message. Plotly's toolbar appears on hover. Error boxes are white rather than tinted, so a refusal is quieter than the green "plays" band it replaces. | `27_read_hover_tooltip.png`, `09_laydown_bad_bays0.png` | "Nothing was held up here." Hide the toolbar. Tint the refusal. |
| F18 | Low | Casualties | "3 casualties drawn, a mark to each" is said of a written list. The mark at minute 0 is clipped by the axis. | `04_casualties_cold_1280.png` | "3 casualties shown". |

## Rule breaches, with the exact words

**Recommends, ranks or chooses a facility: none found.** The nearest wording is superlatives over resources within one run: "Place or thing whose units were held for the largest part of the run: itu bay", "Blocked most: ...", "Free but wanted most: ...". These rank resources, not designs, and stop at the count. Compare's three facts carry two figures and no adjective.

**Clinical outcome: none found.**

**Time standard: none stated.** But see F4: "surgery: 420 min", "surgery: 47,561 min", "packaging to leave: 750 min" are waits on their own, printed on the chart, by priority. This is within the letter of the rule and against the design's own line that no fact is a wait time on its own.

**Priority mixed with level of care: none found.** The casualty strip states the distinction in words: "Priority says who goes first; level of care says which kind of place. Neither is worked out from the other."

**Synthetic label.** Present as a band on Read and Compare ("Every figure on this page is synthetic model output") and inside every chart ("Synthetic model output, not a forecast"; "Synthetic input to a model, not a forecast"). The tables and the chain boxes carry no label of their own, so a table cut out of the page is unlabelled. Laydown has no synthetic label; it holds inputs only.

**Lock and waiting at the end.** The lock is stated plainly. The letter of "ends with casualties waiting" is met because a saturated run is played until it drains; the spirit is not (F1). The one sentence on the page that is not true of the app as built is: "Beyond it the model shows that capacity is exceeded".

**Colour alone: none.** Both greyscale checks pass (`01c_read_cold_lanes_grey.png`, `02c_read_l1_lanes_grey.png`): working solid dark, blocked diagonal, reserved horizontal lines, turnaround vertical lines, free but wanted dotted, free blank. The legend always lists all seven with "none in this run".

**Pools, not beds.** Said under every lanes chart: "A lane is a pool, not a bed or a vehicle ... the row a block sits on is a drawing convention."

## A planner's five questions

| # | Question | Answered? |
|---|---|---|
| 1 | Where does this facility jam, and on what? | Yes, for short lists: free but wanted, the chain and the short-of table together. |
| 2 | I added a bay; what moved? | Yes, in minutes, with the warning that two figures changed. |
| 3 | At what casualty rate does this laydown stop coping? | No. One run at a time, and a run that plainly did not cope is labelled complete. |
| 4 | Do I run short of nurses before I run short of bays? | Partly. Staff drawn against present is clear, and a lock for want of a nurse is explained; there is no way to see how close to the limit staff ran except the peak figure. |
| 5 | What does a ward, or a second table, do to the bay? | No. Cannot be set in Laydown; the hand cases that have them will not open. |

**What would stop me briefing from it.** No statement of when the facility fell behind the stream (F1). Nothing printable or exportable; the page is long and the chart is interactive. No source marks on any figure, so I cannot tell the owner's placeholders from sourced numbers ("care times, shares and staff ratios are planner placeholders" is one line at the foot). Run length is set by the last ambulance returning, which changes every "free" figure, and only Compare says so.

**Clutter I would remove.** The "left out" lists in Compare. The engine hash and plan hash line and "digest 672d72099550" (keep them, smaller, at the very foot). "The engine's own words: bays needs an integer >= 1" under every refusal that has already been translated. The Plotly toolbar. The sentence "the hand case this laydown is from does not state queue = priority_age, admission = coverage, ..." in What was assumed.

## Against the wireframes

| Intended | Built | Does it matter? |
|---|---|---|
| Top bar naming laydown, stream and whether the run is current; a Run button; stale state | No bar and no Run; every change runs at once; selectors at the head of Read | No. Running at once is simpler, and there is no stale state to mislabel. |
| Four facts as four ruled columns | Four bullets, longer sentences | Slightly. The bullets are dense; the columns scanned faster. |
| One lane per unit ("Ambulance unit 1 of 2") | One labelled pool with a row per unit | No; the pool is the more honest drawing. |
| Arrivals row above the waiting lanes | Absent on Read; on Casualties only | A little; arrival clusters cannot be seen against the lanes. |
| Account with "held share" column and a ruled check line | Minutes only; identity shown per row as "= 1 x 1,440" | No; better. |
| Short-of table with percentages | Minutes only, "of 1,320 waited" in the heading | No. |
| Staff table including the surgical team, headed "measured, never limiting" | Nurse and doctor only; note says staff can still hold a casualty back | No; the built wording is the true one. |
| Laydown as ruled tables with add and remove place, source marks (P), and a pathway strip | Fixed form of number boxes; no add or remove; no marks; rules listed as bullets | Yes (F3). It is the largest gap between design and build. |
| Refusal outlined on the cell, under its table | Message at the head and again under the field | No; met. |
| Save and open as downloads | Saved to `designs/` and `streams/` beside the app | No, for one user on one machine. |
| "Capacity exceeded from minute N" status | Absent | Yes (F1). |
| Compare lanes reduced to those that differ | Built, and says which lane was left out and why | Met. |
| Financial-ledger look | Ruled tables with right-aligned figures, restrained teal, serif headings, no tiles or dials | Largely met. The tables are narrow and float left with thin rules; there is no double-ruled check line. |

## Top ten changes, in order

1. Say on the status line when a run fell behind its stream, or delete the sentence that promises it (F1).
2. Make the lanes readable for a long list: resources first, waiting as one stepped lane above a set number of casualties (F2).
3. Stop offering hand cases that cannot open, and say on Laydown what can be set today (F3).
4. Put every label on a patterned fill on a white plate and stop the fade after a click (F6).
5. Take minutes off the wait bars, or put the "no time standard" sentence under the chart (F4).
6. On Compare, separate each run's own minutes from the tail read to the latest end (F5).
7. Refuse a non-whole number in the app's own words instead of rounding it (F7).
8. Bring the chart onto the first screen at 1280 x 900 (F9).
9. Narrow the casualty grid so a row can be seen whole, and let a row be copied (F8).
10. Cut the "left out" lists and the engine's raw words from the main flow (F15, clutter).
