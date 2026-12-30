# HAELU-lite planner app: a zoomed-out product review

*Reviewed 29 December 2026 on a copy of HEAD (`/home/claude/fin/w_ux`), Streamlit 1.69, headless Chromium at 1280, 1440 and 390 wide. Product review from the planner's chair; no code was judged. Screenshots are in `/home/claude/fin/out/ux_shots/`; the contact sheet is `ux_shots/contact_sheet.png`.*

## Verdict

This is a finished, honest and unusually well-drawn reading instrument for **one run of one facility**, with a competent difference table bolted on. The app started first time, all four pages rendered in about forty states, and nothing threw a traceback. Nearly everything the 24 December review found has been fixed: capacity exceeded is now said, long runs are binned instead of becoming a barcode, a ward can be added, a non-whole number is refused in the app's own words, and Compare reads each run to its own end. The look is the best I have seen come out of Streamlit, and it holds in greyscale. What it is not yet is a planning tool. A planner's real questions are about a design under a range of load, and the app answers about a design under one list of casualties, one seed at a time, with eight to twenty actions between a question and its answer. It will pass the owner's planner test because he wrote the vocabulary. A second planner would get a true picture in ten minutes and would not be able to say what to do with it.

## What was seen, and what was inferred

**Seen**, in the browser, with a screenshot: everything in the narrative below and every figure quoted.

**Inferred**, and marked so where it appears: that the "ward, free" difference in Compare is an artefact of counting surge places as units (from "ward, how many 2 / 4" beside it); that "unit-minutes short" in the staff table is person-minutes multiplied by 60 points (105 and 6,300; 614 and 36,840); that the capacity-exceeded label is fragile on short lists (from the wording of R26 and the two counts it compares, not from many draws).

**Not tried**: editing the casualty grid by hand; four or more laydowns in Compare; any list over 42 casualties; a real printer (print was judged from Chromium's A4 PDF).

## The planner test, cold

**(a) The opening run** (`01_read_cold_1280.png`, `01b_read_cold_fold.png`). First paint in about three seconds. The masthead says "one bay against three days, seed 18 · Capacity exceeded from minute 2,305". The headline is "Surgical team stood free but wanted for 2,636 unit-minutes, for want of itu bay (2,636) and table (240)." I read that sentence three times. It is exact, and it is the answer to "what is the constraint", but it is written from the idle resource's side. A planner thinks "the bay is the constraint"; the page says "the team was idle for want of the bay" and leaves me to turn it round. The four figures beneath are clear. The status line is good: it says capacity was exceeded, when, and that the run was still played out.

First hesitation: "capacity exceeded" on twelve casualties in three days, with "3 waiting just before the last arrival and 1 at the halfway minute". That is a verdict hung on a difference of two casualties in one draw. I believed it less the longer I looked at it.

Second hesitation: at 1280 x 900 the lanes start at the fold. The first screen is still mostly words.

The lanes themselves are excellent. Within a minute I could see the bay full from end to end, the table and team dotted red beneath it, and the ambulances idle. The chain under the chart ("none free → free, unusable → 05 (T1) waited") is the single most useful explanatory device in the app.

**(b) "One bay and a ward"** (`02_read_bay_and_ward_1280.png`). First dead end: I looked for it under "Open a hand case", because that is the only control that says "open". It is not there; that list holds twelve raw file names ("01_110", "10_blocked_bay"). The worked example is in the Laydown drop-down. Once open it reads well: the ward lane with "1 bed, 1 surge", a separate surge strip with "1 over", and "Surge is part of working and blocked: ward, 375 unit-minutes beyond its 1 bed." The fourth figure says "2 nurse drawn at the most, of 1 present": the shipped worked example is short of a nurse and the page says so quietly. The staff table then gives "person-minutes short 105" and "unit-minutes short 6,300" side by side, and I could not tell what the second meant.

**(c) Laydown** (`04_`, `05a_`, `05_`, `07_`). Boxes are locked until the design is copied under a name, which is sensible. Copying "one bay" as "bay and ward A" and pressing "Add a ward" produced a blank ward and at once: "This laydown is not played against these casualties, so there is no run to read. ward, turnaround (minutes): the model needs a whole number, 1 or more. You wrote nothing." I had to supply four figures (beds, surge places, turnaround, fit to step down) before anything ran, with no hint of what a plausible turnaround or step-down time is. I copied 30 and 240 from the bay. This is the tool refusing to substitute a value, as ruled; in use it is the worst moment of the session, because the planner is made to invent two numbers they have no view on in order to ask a question about beds. Pressing Save at that point gave a second sentence that disagrees with the first: "it takes a whole number from 0 to 1,000,000,000".

Changing bays to 2, tables to 2 and teams to 2 took one keystroke and Enter each, and each re-ran at once. Bays 0 and bays 1.5 were both refused in plain words that name the field and repeat what I wrote. "What has changed since it was copied" at the foot is a good audit line. From question to a new Read page took about 21 seconds of machine time and eleven actions.

One thing I noticed only later: staff are set for the critical care place alone. The ward draws nurse points but has no nurses of its own to set.

**(d) Casualties** (`09_`, `10_`). The arrival strip is clear and the sentence under it keeps priority and level of care apart. Drawing a list is seed, rate, days, a name, and "Draw it": about two seconds. I drew three days at 8 a day and at 16 a day (20 and 42 casualties). "Asked for, and drawn" is honest about a short list wandering from its shares. The kinds table shows "critical care needed after surgery 5,760 minutes" beside a facility that moves a casualty on after 240; I could not tell from the page how those two relate.

**(e) Compare** (`13_`, `14_`, `15b_`). It opened with "one bay" and the design in hand already picked, which was right the first time and wrong the second: when I made a no-surge copy to ask what surge bought, Compare silently swapped my earlier pick for the new design in hand, and I had to clear and re-pick. Laydowns I had saved in an earlier sitting were not offered at all until each had been opened on Laydown (choose a file, then a second "Open it" button). Three designs worked at 1280 and 1440 with no column cut.

The content is strong. For surge 0 against surge 2: "1 figure differs, and 23 are the same", then bay blocked 374 / 0, waited in all 10,330 / 8,320, run ended 6,666 / 6,364. That is a straight answer. Two things undercut it. The three headline facts are chosen afresh for each comparison (surgical team in one, ventilator in the next), so the eye cannot learn where to look. And the ledger prints "ward, free 8,292 / 20,218, difference 11,926", the largest number on the page, which (inferred) is nothing but two surge places being counted as two more units of ward.

**(f) The planner's questions.**

| Question | Could I answer it? | How |
|---|---|---|
| What is the constraint in this laydown? | Yes, after translation | "Short of" table and the headline: 6,346 of 6,346 casualty-minutes waited were short of the itu bay. The page never says "constraint", by ruling; the table does the job. |
| What did the surge place buy me? | Yes | Copy, set surge to 0, Compare. About fourteen actions. Bay blocked 374 to 0; waiting down 2,010 casualty-minutes; capacity still exceeded from the same minute in both. |
| At what casualty rate does this stop coping? | No | I drew 4, 8 and 16 a day by hand and got complete, exceeded from 2,570, exceeded from 611. That is three points from three single draws, six actions each, and a binary label I do not trust on one seed. |
| How many nurses does this laydown need? | Half | "Most drawn at once 2.5, of 1 present." A planner will round that up to three and be roughly right for this one list. Nothing says so, nothing shows how long the draw sat above one, and it is one stream. |
| Can I brief a commander from this page? | No | The headline is in the tool's dialect, the page is four screens long, the printed chart is cut at the right edge, and every claim rests on one list. I could brief my own staff from it. |

## The questions asked

### What is it for, as it behaves?

**It shows, exactly and auditably, where each resource's minutes went in one play of one facility against one list of casualties, and why each hold-up happened.** The owner's sentence in AGENTS.md says the same, so the product is what he says it is. But that sentence describes an instrument, and the planner test is a design task. The gap between the two is the gap between "how did this run go" and "is this laydown enough", and the app is on the first side of it.

### The core loop

Design, run, read, change one thing, compare. Running is free: every change plays at once, and that is the best decision in the product. The friction is all in the hand-offs.

- **Changing one figure and seeing the difference**: copy (name, button), edit, go to Compare, clear the picks, pick two. Eight to ten actions. It should be three.
- **State lives in three places**: what is "in hand" this session, what is saved in `designs/`, and what Compare has picked. They drift. A saved design is invisible to Read and Compare until opened on Laydown in two steps. Compare re-picks itself when the design in hand changes.
- **Adding a ward** costs four invented figures before any feedback.
- **Varying load** is the slowest loop of all: six actions per rate, and the answer comes back as a single label.
- **Reading** is long. Read is 3,500 pixels; Compare is over 4,000. The answer to most questions is in the first 500 and in one table two screens down.

### Three things that earn their place, three that could go

Earn their place:

1. **The lanes with "free but wanted" and the chain beneath.** Nothing else I know of shows idle-because-blocked as a state with a cause. This is the product.
2. **"What differs between the laydowns" with its sentence** ("1 figure differs, and 23 are the same"; "cannot be put down to one alone"). It teaches one-change-at-a-time without preaching.
3. **The account that visibly sums** ("= 1 × 5,752"). It is why I believed every other number.

Could go without loss:

1. **The repeated "Arrivals outran the facility from minute N"** under every table: four times on Read, up to eight on Compare. Once in the status line and once on the chart is enough.
2. **The engine and plan hashes, the list digest in Compare's first sentence, and "The engine's own words: ..."** under each refusal. Move to a single foot line.
3. **"Open a hand case" on Read.** Twelve raw test names in the prime position of the planner's main page. They are the builder's specification, not the planner's material. (The "where the time went" bar strip above the account is a close fourth: it repeats the table with less precision.)

### The most valuable thing it cannot yet say

**Whether a laydown copes across a range of load, and how sure that is.** Every other gap is smaller. The app already half-admits it: a binary "capacity exceeded" on one draw is standing in for a band.

Candidate next features, ranked by planner value per unit of build:

| Rank | Feature | Value | Build | Comment |
|---|---|---|---|---|
| 1 | **Saturation band over many streams** | Highest | Medium | Same laydown, N seeds at each of a few rates; show the share of runs exceeded and the spread of the key figures. Runs take well under a second each on what I saw. It also retires the fragile single-draw label. |
| 2 | **One-page brief (print)** | High | Small | Status, four figures, lanes, short-of table, what was assumed, on one A4 landscape sheet. Most of it exists; the print sheet needs the chart to fit. It is what turns a reading into something that leaves the room. |
| 3 | **One-resource sensitivity** ("bays 1, 2, 3") | High | Small to medium | A stepper that makes the copies and fills Compare. It is the core loop with the friction removed, and it does not choose anything: the planner names the resource and the steps. |
| 4 | **Per-casualty journey** (the patient card) | Medium | Medium | Useful for trust and for explaining a block. The chain already gives most of it for the casualties that matter. |
| 5 | More kinds of place | Medium | Large | Needed eventually; each is new arithmetic and new screens. |
| 6 | Patient types and interventions | Low for now | Large | See below. |
| 7 | A chain of facilities | High in the end | Very large | Not before one node can answer the load question. |

**Do not build yet: patient types and interventions.** It widens the input the planner must invent, adds no answer to any of the five questions above, and sits closest to the line on clinical claims. The chain of facilities should also wait, for the plainer reason that a chain of nodes each read on one stream multiplies the weakness.

### The honesty apparatus

It helps more than it hinders. The refusals are short and placed where the temptation is ("Not said here: which design is better ..."). The separation of priority and level of care never slipped in anything I read. "Synthetic" is in the masthead band, in every chart and under every chart. I trusted the tool because of this, and a sceptical staff officer would too.

Where it is overdone:

- The "arrivals outran" line under every table, as above.
- Three paragraphs of grey small print under every lanes chart, the same each time. First visit: useful. Tenth: a wall the eye learns to skip, which is the opposite of what a caveat is for.
- "What the engine plays today, and no box sets" in full on Laydown and again as "What was assumed" on Read.
- The blank ward. Refusing to supply a default is honest; refusing to offer the bay's own figures as a marked starting point is only strict.

Where it is missing:

- **"One list, one draw."** Nothing on Read says that another seed at the same rate could tell a different story. This is the largest honesty gap in the product, and it sits directly under the boldest claim on the page.
- **The basis of "capacity exceeded".** The rule (more waiting before the last arrival than at the halfway minute) is visible only as two numbers in a bullet. On a list of twelve it is a coin near its edge. The page should say it is provisional and how it is judged, in one line.
- **Staff.** "2.5 drawn, of 1 present" appears as the fourth figure in ordinary weight. A laydown short of nurses for hours reads as "Run complete". The model's rule that staff never hold a casualty back is stated; what that means for the reading ("this run assumes nurses who were not there") is not said plainly where it bites.
- **Placeholders.** Care times and ratios are "planner placeholders" in one foot line. No figure carries a mark.
- Tables lifted out of the page carry no synthetic label of their own.

### Is Streamlit still the right vehicle?

Yes, for now, and the look is no longer the argument against it. What I saw: pages settle in three to four seconds, a draw in two, charts of 42 casualties are fast. The costs are real but tolerable: the whole page re-runs on every keystroke, state is per browser tab and is lost on reload ("in hand until this page is closed or loaded again"), the casualty grid is a stock widget that does not match the rest, Plotly's toolbar appears on hover, and print is whatever the browser makes of a long scrolling page.

What would force a move:

- **Many runs.** Several hundred plays per question will not sit inside a page re-run. This needs a runner outside the page and results cached to disk; Streamlit can display them. That is a change behind the app, not a change of app.
- **A laydown drawn as a diagram** (places as boxes, routes as lines, drag to add). Streamlit cannot do direct manipulation. If the chain of facilities arrives and the planner must lay out nodes, that is the point to move.
- **A second user at the same time**, or a need to hand someone a link to a specific comparison.

To what: keep the Python engine and the record; put a thin service in front (FastAPI or similar) and a small hand-written front end, reusing the existing tokens and the Plotly figures. Not a dashboard framework: Dash or Panel would cost a rewrite and return the same ceiling. I would not move before the saturation band exists and has been used.

### Could a second planner use it unaided in ten minutes?

They could read the opening run and would understand the lanes. They would not get through the loop. I expect them to stall at: "free but wanted" in the headline before it has been explained; "unit-minutes"; "in hand"; finding the worked examples; the blank ward; and Compare changing its picks. Three changes that would help most:

1. **Lead with the constraint in the planner's direction**: "Waiting casualties were short of the itu bay for 6,346 of 6,346 casualty-minutes; the table and surgical team stood free for want of it." Same facts, same ruling, the right way round.
2. **One "change one figure" action on Read**: pick a figure, type the new value, and land on Compare with the two designs picked. Copy, name and navigation happen behind it.
3. **A ward that arrives filled from the bay's figures, each marked "copied from itu bay; yours to change"**, so the first press of "Add a ward" produces a run.

### Accessibility and print

- **Greyscale** (`18_read_ward_grey.png`): passes. Working is solid, reserved is horizontal lines, turnaround vertical, free but wanted dotted, surge a grid, blocked diagonal. Every state is told by pattern.
- **Colour-blind safety**: not simulated; inferred safe because no state depends on hue alone and the legend always shows all states with "none in this run".
- **Small marks at scale**: in the binned view a block of 198 blocked unit-minutes in the ward is a sliver a few pixels high (`11_read_A_8aday.png`). It is in the table; on the chart it is easy to miss. The grey small print (roughly 12 px, mid-grey on off-white) is light for long reading.
- **390 wide** (`22_390_strip.png`): better than a desk tool needs. The menu stays as four words, the four figures stack, lanes shrink but keep their pattern. The "Asked for, and drawn" table and the casualty grid clip on the right.
- **Print** (`19_read_print_p1.png`, `_p2.png`): a print style exists and is clean: four A4 pages, no chrome, tables intact. The fault is that **the lanes chart is cut at the right edge** (the axis stops at 540 of 1,080 minutes) and the "wants itu bay" labels overprint their dots. The drop-downs print as controls. As it stands a printed page cannot be handed over, because the one graphic that matters is half missing.

## Against the wireframes' intent

The wireframes asked for a ledger-like instrument that shows resource states with causes, refuses advice, and lets a planner set every figure and compare designs. On reading and on refusal the build meets or beats them: the pooled lanes, the binned view for long runs, the sums shown per row and the chain are all better than drawn. On the look, it is met: ruled tables, mono figures, one teal, no cards. Where it falls short of the intent is the editor and the bar. The wireframes had ruled tables of places with add and remove and source marks on every figure; the build is a fixed form with one optional ward and no marks. The wireframes had a persistent bar that made "which laydown, which casualties, is this current" impossible to lose; the build has the masthead line, which is good, and three sets of selectors beneath it that do not always agree.

**Finish: high. Usefulness for the owner's test: sufficient. Usefulness as a planning tool for anyone else: not yet, and for one reason, which is that it reads one run.**

## Changes, ranked (eight at most)

| # | Change | Why |
|---|---|---|
| 1 | **Many streams per design: a saturation band by casualty rate**, with the share of runs exceeded and the spread of waiting, blocking and staff draw. | The one planning question the app cannot answer, and the cure for a binary label on one draw. |
| 2 | **Until then, say "one list, one draw" beside the status line**, and state in a line how "capacity exceeded" is judged and that the rule is provisional. | The boldest claim on the page currently has the least support shown. |
| 3 | **"Change one figure" from Read straight into Compare** (or a stepper: bays 1, 2, 3). Compare keeps its picks until the planner changes them; every saved design is offered everywhere without a separate open. | Cuts the core loop from about ten actions to three and removes the state drift. |
| 4 | **Turn the headline round to the planner's direction** (what casualties were short of first, what stood idle second), and keep the same three facts in the same order on Compare. | First sentence a newcomer reads; currently the hardest one on the page. |
| 5 | **Make the printed page work**: chart fitted to the sheet, landscape, status and four figures and short-of table on page one, selectors hidden. | Small build; it is the difference between a screen and a brief. |
| 6 | **A new ward starts with the bay's turnaround and fit-to-move figures, marked as copied**, and one wording for its allowed range. | Removes the dead end at the most likely first edit. |
| 7 | **Fix the two misleading figures**: count surge places apart from beds in "how many" and "free" on Compare; drop or explain "unit-minutes short" for staff. Give a staff shortfall its own plain line in the status ("nurses drawn beyond those present for N minutes"). | Each is a number a planner would quote wrongly. |
| 8 | **Thin the repeats**: "arrivals outran" once; the small print under charts behind "What each state means"; hashes and digests to the foot; hand cases off Read (or behind Laydown). | Brings the chart onto the first screen and lets the caveats that matter be seen. |

## Contact sheet

`/home/claude/fin/out/ux_shots/contact_sheet.png`

1. Cold open at 1280 x 900: prose and four figures; the chart starts at the fold.
2. "One bay and a ward": lanes, surge strip, and the chain behind a hold-up.
3. Laydown: an added ward arrives blank; four figures are needed before anything runs.
4. Read at 8 a day: binned lanes, then one stretch drawn in full.
5. Compare, surge 0 against 2: one figure differs; three facts; two sets of lanes.
6. Compare ledger: "ward, free" 8,292 / 20,218, the surge places counted as units.
7. Printed A4, page 1: clean, with the chart cut at the right edge.
8. 390 wide: all four pages stack and read; tables clip on Casualties.
