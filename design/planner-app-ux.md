# HAELU-lite planner application: UX design

*Design document, 24 December 2026. Fresh-eyes review; product only. Wireframes: `planner-app-wireframes.html` (same folder).*

**Grounding.** Every figure quoted here and in the wireframes was read from run records the engine wrote on a copy of
the repository for `cases/01_110.toml` (1/1/0, drained at minute 1,440, 42 events) and `cases/s0_110_two_bays.toml`
(two bays and two nurses, drained at minute 990, 40 events), using `scripts/journal.py` to read them. Where the design
depends on something the engine does not yet do, it says so.

---

## a. Who and what for

One user: a staff officer who has designed a treatment facility on paper and wants to see how its resources spend
their time against a casualty stream of their own choosing. They are numerate, short of time, and suspicious of tools
that give advice.

### Questions the application must answer

| # | The planner asks | Answered by |
|---|---|---|
| 1 | What did each resource spend its time doing? | Lanes; ledger |
| 2 | Where did the facility block, and what was the cause each time? | Block chain, reached from any block in one action |
| 3 | What were waiting casualties short of? | "Short of" table (casualty-minutes by resource) |
| 4 | Which resources stood free while somebody waited, and for want of what? | "Free but wanted" mark and ledger column |
| 5 | How much staff time was drawn, and did the draw exceed those present? | Staff panel: drawn, peak, shortfall |
| 6 | Did this run stay within capacity, or was capacity exceeded? | Status line at the head of the Read screen |
| 7 | I changed one figure. What moved, in minutes? | Compare: design difference list and difference ledger |

Question 3 is the honest form of "which resource is the constraint?". The application never names a constraint as a
verdict; it prints how many of the waited casualty-minutes were short of each resource. In the 1/1/0 run that is
bay 1,320 of 1,320, table 450, surgical team 360. In the two-bay run it is table 450 of 570, team 360, bay 300. The
planner can see the pressure move from the bay to the table without being told what to do about it.

### Questions the application refuses

Each refusal is a fixed sentence in the interface, not an error.

| Asked | Where it would arise | The wording used |
|---|---|---|
| What should I add or change? | Read, Compare | "This tool does not choose or improve the facility. It shows what each design did; the planner decides." |
| Which design is better? | Compare | "Not said here: which design is better, or whether a change is worth having." |
| Is this wait acceptable? Would the casualty survive? | Anywhere a wait is shown | "Waits are shown as flow in a model. They are not a clinical result and are measured against no time standard." |
| What happens once the facility is overwhelmed? | Status line when capacity is exceeded | "Capacity exceeded from minute N. The model shows that capacity is exceeded and does not model what would then be done. Figures after minute N describe a queue that only grows." |
| How many casualties will there be? | Casualties screen | "The stream is written or drawn by the planner. It is an input, not a forecast." |

---

## b. Information architecture

Four screens and nothing else. A persistent bar across the top names the current laydown, the current casualty stream
and whether the run shown is current.

| Order | Screen | Its one job |
|---|---|---|
| 1 | **Read** | Show what each resource did in one run, and why each block happened |
| 2 | **Laydown** | Let the planner set every figure of the facility, and save it as a file |
| 3 | **Casualties** | Show exactly what will be played, written or drawn |
| 4 | **Compare** | Put two or three runs against the same casualties and state the differences |

**Why these and no more.**

- *Read comes first* although it is third in the loop, because the first thing a new reader should meet is a result,
  and because a returning planner spends most of their time there. With zero configuration the application opens on
  Read with the worked 1/1/0 (`01_110`) already run: lanes, ledger, chain and four facts populated.
- *Laydown and Casualties are separate* because they vary independently. Compare depends on holding one still while
  the other changes; one combined form would hide that.
- *Compare is its own screen* because it is the only place where two records are read together, and the rules for what
  may be said there are stricter.
- *No Run screen.* Running is one action in the top bar. Its three states: "Run", "Run is current", "Design changed
  since this run: run again". A stale result is greyed and labelled; it is never silently shown as current.
- *No Settings, no Home, no About.* Assumptions are printed at the foot of Read, where they qualify the result.

Streamlit note: use `st.navigation` with Read as the default page (plain `st.tabs` always opens on the first tab and
loses its place on rerun). Keep the laydown, the stream and the saved runs in `st.session_state`; a run is keyed by
the hash of (laydown, stream, data tables), which is what makes "current" and "stale" cheap to decide.

---

## c. The laydown editor

Four ruled tables, edited in place (`st.data_editor`), each a section of the facility file.

1. **Places.** One row per kind of place: kind (chosen from the kinds `data/facility.toml` lists), the planner's name
   for it, count, turnaround minutes, "also gives care for" (the stand-in list), and the kind's own figures
   (ventilators for a critical care bay). The columns of "own figures" are generated from the kind's `fields` and
   `check` rows, so a new kind added as data appears in the editor with no viewer change.
2. **Teams and staff.** One row per staff group: which place it belongs to, how many are present, patients to each.
   Each row carries a fixed tag: **limits** (a surgical team: surgery cannot start without it) or **measured** (nurses,
   doctors: drawn and printed, never holding a casualty back). The planner cannot change the tag; it is the ruling.
3. **Platforms.** Name, count, ready from, round trip, places carried per trip.
4. **Pathway.** A read-only strip of blocks, generated from the route table, in planner words.

Every figure shows its source mark beside it (P placeholder, M, N), carried through from the file.

### How much of the route the planner edits

**None of the steps. All of the figures and the stand-ins.**

The route table (`data/route.toml`) is a small program: steps, holdings by class, timers, bills, draws. A wrong edit
does not fail loudly; it produces a facility that leaks a hold or reserves nothing, and a result that looks plausible.
Each rule in it (surgery reserves a bay, a reservation stands, most needed first) is an owner's ruling with a hand
case behind it. A form that lets a planner reorder steps invites results no hand case covers, and puts the tool's
honesty in the hands of whoever last touched a dropdown.

So the planner's route decisions are the ones that are really facility decisions:

- which places exist, and how many;
- which place gives which level of care, and which place stands in for which;
- the timers that are facility figures: turnaround, fit to move, round trip;
- which platform place a casualty at each level of care leaves in.

Everything else is a **validated building block**: surgery (holds table and team, reserves the post-operative place
first), post-operative care, packaging and handover, leaving. The pathway strip shows the blocks this laydown uses,
with the planner's own place names filled in, and each fixed rule stated in a sentence. As the engine gains blocks
(resuscitation in front, step-down to a ward, return to theatre) they appear in the strip when the laydown contains
the place that triggers them.

Escape hatch for the owner: a laydown file may carry its own route table. The application will run it, and prints
"custom route, not from the building blocks" in the top bar and on every screen for that run. No form edits it.

### Validation, in planner language

The engine already refuses a facility it cannot play, by field, in fixed words. The editor runs that check on every
change and translates each refusal with one rule: **name the row and field, say what the model needs, repeat what was
written.** Where there is more than one way to satisfy the model, list them all and prefer none.

| Engine says | Planner reads |
|---|---|
| `bays needs an integer >= 1` | ITU bay, count: a critical care module needs at least 1 bay. You wrote 0. |
| `Non-integral points for nurse_not_ventilated` | ITU bay, patients to each nurse (not ventilated): must divide 60 exactly. Use 1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30 or 60. You wrote 7. |
| `no supported post-op place` | Casualty B needs ward care after surgery. This laydown has no ward and no place set to give ward care. |
| `no suitable transport` | Casualty A leaves needing a critical care place. The ambulance carries none. |
| `Duplicate module kind` | Two separately staffed ITUs are not supported yet. Put all bays in one row and raise its count. |

The bad cell is outlined; the message sits directly under its table; Run is disabled with "Nothing runs until this is
put right". The tool never substitutes a legal value. A refusal the translation table does not know is shown verbatim
under "The model refused this laydown:", so nothing is ever swallowed.

Two of these refusals depend on the casualties as well as the laydown. They are shown on both screens.

### Save and load

"Save laydown (.toml)" downloads the `[facility]` table exactly as the engine reads it, with source marks kept as
comments and a header line giving its name and date. "Open laydown (.toml)" reads the same file. "Duplicate as…" makes
a named copy in the session, which is how a comparison starts. The file is the design: it can be emailed, diffed and
put in the repository's `cases/` as a hand case's facility.

---

## d. The casualty stream

Two modes, one display.

- **Written list.** A ruled table, one row per casualty, edited in place: id, type, arrives, priority, surgery minutes,
  ventilated after, care needs, packaging, handover, each with its source mark. This is a hand case's `[[casualty]]`
  rows and saves as such.
- **Generated stream.** Rate (casualties a day), duration, mix by priority, mix by type, seed. "Draw" produces a list,
  which is then shown in exactly the same table and is what gets played and saved. The generator is a convenience for
  writing a long list; the list is the input.

What makes the planner trust what was played:

1. **An arrival strip** above the table: time along, one row per priority, one tick per casualty. Clusters and gaps are
   visible at a glance; a Poisson draw that happened to put four T1s in an hour is seen before it is run.
2. **Asked against drawn**: "asked 30% T1; drew 5 of 18 (28%)". The realised stream is described, never the intended
   one.
3. **The seed and the list are saved with the run.** A run can be repeated from its record without the generator.
4. **A plain disclaimer on type names**: a type labels a row of durations and needs; it carries no clinical meaning in
   this model.
5. **One stream, held still.** Changing the stream marks every saved run stale. Compare will not place runs of
   different streams side by side.

---

## e. The reading view

Top to bottom: honesty line, status line, four facts, lanes, selected block's chain, ledger, short-of table, staff
panel, assumptions. One page, printable.

### Primary graphic: resource lanes over time, state as fill

One lane per unit of each resource (table; surgical team; ITU bay 1, 2; ventilator; each ambulance), time along, a
filled block for each holding, the casualty's id in the block. Above them, a thin lane per waiting casualty; below
them, staff as a stepped profile of what was drawn against those present.

Why this and not a summary chart: the planner's questions are about *when* and *because*. A stacked share bar says the
table was free 69% of the run; the lanes show it was free in two long stretches while two casualties waited, and that
both stretches end the moment the bay resets. Blocking is a relation between lanes at the same minute, and only a
shared time axis shows it. The ledger then gives the totals the eye cannot.

Design points:

- **Per unit, not per pool.** With two bays the reader must see two patients held at once. The record counts units
  held, not which unit, so the assignment of holdings to unit lanes is a drawing convention and the page says so.
- **Waiting is drawn**, as outlined bars above the resources, because the resource lanes alone cannot show it. It is
  kept visually light (outline only, thin) so it reads as context for the blocks, not as the headline.
- **Groups**: "Places and things (these limit)" and "Staff drawn (measured)" are separated by a rule, so the ruling on
  staff is visible in the layout.
- **Cause in one action.** Selecting any block, or any free-but-wanted stretch, fills the chain panel beneath.
- **Plotly in Streamlit**, one trace per state, selection by click event; the standalone page keeps its inline SVG.

### The state that is not a state: "free, but wanted"

The run of `01_110` contains **no blocked holding at all**. The table is recorded as free for 570 minutes while
casualties wait, because surgery reserves a bay before it starts and no bay is free (ruling R8: the table prints as
free and the page names the bay as the cause). A lanes chart drawn only from the six states would therefore show the
single most important fact of the 1/1/0 as blank paper.

The design adds one derived mark, computed from the record alone: a stretch of a lane is **free but wanted** when the
unit is free and some waiting casualty's request asks for it but is short of something else. The record's barrier
lines give this directly. It is drawn as a dotted band with the missing resource named ("idle, wants bay"), counted in
the ledger as a part of Free (not a seventh state, so the identity is untouched), and is selectable like a block.

In the two-bay run the same mark appears on the second bay (150 minutes free while the table was busy), which is
exactly the symmetry a planner needs to see.

### The six states: colour and pattern

Chosen to separate in greyscale by lightness and by texture, and under the common colour-vision deficiencies by not
relying on red against green. Hues follow the palette already used in `viewer/page_template.html`.

| State | Meaning | Fill | In greyscale |
|---|---|---|---|
| Working | Care or work in progress | Solid dark teal `#0b5f5a`, white label | Solid dark |
| Blocked | Occupied, cannot hand on | Orange `#e58a69` with heavy dark diagonal stripes, dark outline | Mid grey, diagonal stripes |
| Reserved | Held ahead for a casualty not yet there | Pale lilac `#e6e8f6`, solid indigo outline, "for A" | Near white with a firm outline |
| Turnaround | Being reset, nobody in it | Pale sand with fine vertical stripes | Light, vertical stripes |
| Off | Not yet open, or closed | Pale grey with cross-hatch | Light, cross-hatch |
| Free | Available, unasked | Blank; the lane's baseline only | Blank |
| *Free but wanted* | *Free; a waiting request asks for it and lacks something else* | *Dots in a dashed outline, cause named* | *Dotted* |

Rules: no state is told apart by hue alone; the legend is always present and always lists all six, with "none in this
run" for those absent; labels on patterned fills sit on a white plate.

### The ledger

One row per resource, one column per state, in unit-minutes, with tabular figures and a double-ruled check line.

| Resource | Have | Working | Blocked | Reserved | Turnaround | Off | Free | Total = have × 1,440 | Free but wanted |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Table | 1 | 360 | 0 | 0 | 90 | 0 | 990 | 1,440 | 570 (wants bay) |
| Surgical team | 1 | 360 | 0 | 0 | 0 | 0 | 1,080 | 1,440 | 630 |
| ITU bay | 1 | 840 | 0 | 360 | 90 | 0 | 150 | 1,440 | 0 |
| Ventilator | 1 | 300 | 0 | 150 | 0 | 0 | 990 | 1,440 | 0 |
| Ambulance | 2 | 540 | 0 | 120 | 0 | 0 | 2,220 | 2,880 | 0 |

*(Figures from the engine's record of `01_110`.)*

- **The identity is printed and checked**: working + blocked + reserved + turnaround + off + free = have × run length,
  for every row. If a row does not balance the page says which, in red, above everything else.
- Minutes first; share as a secondary column. Shares depend on the run length, which is set by the last event (here an
  ambulance returning), so the note beneath says so.
- Zeros are printed, greyed. An empty Blocked column is a finding.
- Staff are **not** in this ledger. Their time is shared out in sixtieths and they do not limit, so they have their own
  panel: present, person-minutes drawn, peak drawn, shortfall.

### The block chain

Three boxes, left to right, for the selected stretch: **the resource that was full and who held it → the resource
that stood blocked or free-but-wanted as a result → who waited**. For the 1/1/0:

> ITU bay: none free (1 of 1 held by A, working to 450, turnaround to 480) → table and team free, unusable (surgery
> does not start until a bay is reserved) → C (T1) and B (T2) wait; at 480 the bay goes to C, the more urgent.

The middle box states the rule that links the two, in the route's own terms. Longer chains (bay full because the
patient is fit but no ambulance is back) extend to the left. This reuses and generalises `lock_chain` in
`viewer/page.py`, which today is printed only for a locked run.

### End facts

Exactly four sentences, each a count from the record, in a fixed order:

1. **Extent**: "The run played 3 casualties and ended at minute 1,440, when the last ambulance returned."
2. **Fullest resource and what waits were short of**: "The ITU bay was held for 1,290 of 1,440 minutes. Every one of
   the 1,320 casualty-minutes waited was short of a bay."
3. **Largest blocked or free-but-wanted figure, with its cause**: "The table worked 360 minutes and stood free for 570
   more while a casualty waited, each time for want of a bay."
4. **Staff**: "Staff drawn peaked at 1.0 nurse of 1 and 0.5 doctor of 1. No shortfall."

No fact is a wait time on its own, none uses "should", "only" or "enough", and none is drawn as a tile with a big
number.

---

## f. Compare

Two or three saved runs, **same casualty stream enforced**: a run of a different stream cannot be added, and the
reason is stated.

1. **What differs between the designs**: a diff of the laydown files, figure by figure. If more than one figure
   differs the page says "N figures differ, so a difference below cannot be put down to one of them alone". The real
   two-bay case differs from the 1/1/0 in two figures (bays 1 to 2, nurses 1 to 2), so this is not hypothetical.
2. **Lanes on one time axis**, stacked, reduced to the lanes that differ plus waiting. Each run's end is marked.
3. **Difference ledger** in unit-minutes: A, B, B − A, for each resource and measure that is not identical.
4. **Three facts**, each stating a difference with both figures.

Minutes are compared, never shares: the runs end at different minutes (1,440 and 990), so a share of one is not a
share of the other.

| May be said | May not be said |
|---|---|
| "With two bays and two nurses the table stood free-but-wanted for 120 minutes instead of 570." | "The second bay fixes the bottleneck." |
| "Casualty-minutes short of a bay fell from 1,320 to 300; short of the table stayed at 450." | "Design B is better." / "Design B is more efficient." |
| "Design B has 150 bay-minutes free while a casualty waited for the table." | "The second bay is under-used." / "A third bay is not needed." |
| "The run ended at minute 990 instead of 1,440." | "Casualties are treated 450 minutes sooner." |

The rule behind the table: a compare sentence has two numbers, both from records, and no adjective.

---

## g. Honesty furniture

| Item | Where | Wording |
|---|---|---|
| Synthetic label | Top of Read and Compare, and in every exported page and image | "Synthetic flow in a model. … says nothing about what happens to patients and is not a forecast." |
| Saturation limit | Same band, always | "Results describe the facility up to saturation. Beyond it the model shows that capacity is exceeded and does not model what would then be done." |
| Capacity exceeded | Status line, replaces "Run complete"; lanes shaded from that minute | "Capacity exceeded from minute N: the number waiting did not return to nought before the stream ended. Figures after minute N describe a queue that only grows." |
| Locked | Status line, above everything | "Locked at minute N. Nothing further is due and M casualties are still waiting." followed by the chain |
| Pending | Status line | "Read to minute N with the run still going. Holdings open then are measured to N and marked open." |
| Stale | Top bar and a grey wash over Read | "Design changed since this run: run again." |
| Custom route | Top bar | "Custom route, not from the building blocks." |
| What was assumed | Foot of Read | Queue rule, reservation rule, fit-to-move, transfer mode; "figures marked P are planner placeholders"; record name, event count, engine version |
| Drawing conventions | Under the lanes | Unit assignment is a convention; free-but-wanted is derived from the record's barrier lines |

"Capacity exceeded" needs a definition that can be computed from one record. Proposed: the run is marked exceeded from
the last minute at which nobody was waiting, if the number waiting at the final arrival is greater than at the
midpoint of the stream. That is a product decision for the owner; the hand cases are too short to exercise it.

---

## h. What to cut from a first version

| Cut | Why |
|---|---|
| Any optimiser, "what if" slider sweep, or suggested change | Ruled out; and a sweep is a recommendation with extra steps |
| KPI tiles, gauges, utilisation dials, traffic lights | A percentage in a tile invites a target; the ledger says the same thing honestly |
| A route editor (drag steps, edit bills) | See section c: unvalidated routes produce plausible wrong results |
| Drag-and-drop facility canvas or floor plan | Costly, and the model has no geography; a ruled table is the truthful picture |
| Animation or playback of the run | The existing page's time slider is enough; the lanes are the whole run at once |
| Wait-time distributions, percentiles, per-priority wait charts | Makes waits the headline and reads as a time standard |
| Many-seed bands and confidence intervals | Stage 8 work; one run must be readable first |
| Per-casualty timeline view | The lanes carry casualty ids; a patient-centred view pulls towards outcomes |
| Multi-node chains | Stage 11 |
| Accounts, sharing, a database of designs | The TOML file is the portable artefact |
| Planned-versus-simulated overlay (the current viewer's main job) | It is a build tool for hand cases; keep it in `viewer/app.py`, not in the planner's application |
| PDF or slide export | The page prints; the standalone HTML page already exists |

---

## i. Build slices

Each is useful alone and ends with something the owner can sit down and use.

| # | Slice | After it the planner can | Needs from the engine |
|---|---|---|---|
| 1 | **One facility, read.** Laydown form for the kinds the engine plays today (table, ITU bay, platform: counts and figures); written casualty list; Run; Read with lanes (six states plus free-but-wanted), ledger with the identity check, four facts, status line, assumptions. Opens on `01_110` already run. | Change a count or a figure of a 1/1/0, run it, and read what each resource did | Nothing new. `engine.case.play` is callable in process; refusals arrive as text; `scripts/journal.py` already yields holdings, waits, barriers and shares |
| 2 | **Why.** Click a block or dotted stretch to get its chain; short-of table; staff panel. | Answer "what caused this?" for any stretch in one action | Nothing new (barrier events carry who held what). The staff panel is complete only once R18 (measured, never limiting) is built; until then a staff-limited run shows as blocked or locked and the panel says so |
| 3 | **Keep and compare.** Save and open laydown and casualty files; named runs in the session; Compare with design diff, shared-axis lanes, difference ledger, three facts. | Design two or three facilities and state what differs, in minutes | Nothing new. Needs a stable hash of laydown and stream to enforce "same casualties" |
| 4 | **Any laydown.** Places, staff and platform tables generated from `data/facility.toml` and `data/pools.toml`; pathway strip generated from the route table; refusal translation table. | Add a ward, a second table, a resuscitation bay, without writing TOML | The any-laydown turns (more than one module of a kind, new kinds). A refusal that carries the field path as data, not only words, so the editor can mark the cell. A plain-language label for each step in the route table |
| 5 | **Generated stream.** Rate, mix, seed; arrival strip; asked against drawn; capacity-exceeded status. | Play a design against a day's or a week's stream and see where it saturates | A stream generator outside the engine (stage 8's runner in miniature); a type catalogue as data; the owner's definition of "capacity exceeded" for one run |
| 6 | **Many streams.** The same design against many seeds: the band of casualty rate at which blocking begins, drawn as small-multiple ledgers, not a single number. | Say "between rates X and Y this laydown stops coping" | Stage 8 runner; a compact per-run summary so hundreds of records need not be held in the browser |

---

## Where the rulings are hard to honour in an interface

1. **"Blocking must be shown" against R8.** In the real 1/1/0 run nothing is ever in the blocked state; the table is
   free while casualties wait on the bay. The free-but-wanted mark closes the gap without inventing a blocked table,
   but it is a seventh visual on a six-state chart and the owner should confirm it is within R8.
2. **"Not time-to-treatment" against showing cause.** The chain, the short-of table and the waiting lanes are all
   built from waits. The design keeps them in casualty-minutes by resource and out of the headline, but a reader who
   wants a wait time can read one off the chart.
3. **"Which resource is the constraint?" against "never recommend".** Naming a constraint is one step from naming a
   remedy. The short-of table stops at the count.
4. **Compare wants one change; the rulings change two.** R9 raises nurses with bays, so the canonical comparison
   differs in two figures and no difference can be attributed to the bay alone. The design says so on the page.
5. **Shares depend on an arbitrary run end.** The run lasts until the last vehicle is back. Minutes are safe; any
   percentage is soft. The ledger leads with minutes for that reason.
6. **Saturation is not in a single record.** SCALING.md treats it as a band over many runs. A one-run "capacity
   exceeded" line needs a rule the owner has not yet written.
7. **Staff measured, never limiting, is not yet how the engine behaves.** Today a lean-staffed laydown locks
   (`l1_two_bays_one_nurse` locks at minute 780). Until R18 is built the editor's "measured" tag is a promise the
   engine does not keep.
8. **Type names and priorities read as clinical.** "D1 blast polytrauma, T1" on a page that disclaims clinical meaning
   is a standing tension; the disclaimer sits beside the table but cannot remove it.
