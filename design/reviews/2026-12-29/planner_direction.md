# HAELU-lite: a planner's view of purpose, usefulness and direction

*Fresh-eyes review of the snapshot of 29 December 2026, by a reviewer reading as a deployed medical planner and as someone deciding whether the tool is worth continuing. Read: `README.md`, `AGENTS.md`, `SCALING.md`, `data/assumptions.toml`, `data/facility.toml`, cases 01 and 12, `design/planner-app-ux.md` section a, `design/reviews/README.md`, the stream in `streams/three-days.toml`, and the repository's own screenshots of the Read and Compare pages (`planner/shots/after-*-1280.png`, which may be a few days behind HEAD). I did not run the app or the engine and did not review code. Everything below is professional judgement unless marked **[needs a source]** or **[needs a user]**.*

## Verdict

**Continue, with changes.** HAELU-lite is an honest, well-made small queueing bench for one surgical facility, and its central picture (the table standing free while casualties wait because the bay behind it is full) is a real planning insight shown more clearly than a spreadsheet shows it. But today it answers its own question ("how did each resource spend its time?") rather than the planner's ("where does my laydown choke, how near the edge is it, and what does one change buy?"), it does so for one hand-picked stream in which every casualty is surgical, and nobody other than the owner has used it. The build effort has gone disproportionately into proving the engine's purity and too little into finding out whether a second planner wants the output. Finish it as a standalone tool: give each design a band over many streams, make the casualty mix recognisable, put it in front of one other planner, and stop work on engine modularity and the larger system until that planner comes back for a second look.

---

## 1. Who has the problem, and is this the question they ask?

**Who.** The staff officer who sizes or checks a deployed treatment facility: a medical planner in a formation or joint headquarters, a capability or workforce desk asking what a given laydown can carry, and a unit commander rehearsing how the facility will behave under a casualty estimate. Today they use a casualty estimate multiplied through planning factors in a spreadsheet (casualties per day, proportion surgical, hours on the table, days in a bed, evacuation policy), rules of thumb held by experienced staff, judgement in a wargame, and occasionally a large simulation run by analysts whose turnaround is weeks and whose internals the planner cannot see. The spreadsheet handles averages well and interactions badly: it cannot show that a full ward blocks the bay which idles the table. That interaction gap is the genuine niche here.

**Is "how did each resource spend its time" a real question?** It is a proxy. No planner briefs utilisation for its own sake. They brief constraint, margin, and the effect of a change. The resource account is the evidence for those answers, not the answer. The app half-knows this: its "short of" table and its Compare page are closer to the real questions than the lanes and the unit-minute ledger are.

**Five planning questions a tool like this should serve.**

| # | The planner's question | HAELU-lite |
|---|---|---|
| 1 | Against this casualty estimate, where does the laydown choke first, and behind which resource does the queue form? | **Today**, for one stream of surgical casualties ("short of", block chain, free but wanted) |
| 2 | What does one change buy: a second bay, ward surge places, another vehicle? | **Today** for one stream (Compare); **soon** as a defensible finding once it holds across many streams |
| 3 | What rate can it sustain, for how long before it falls behind, and how long to recover after a surge? | **Soon.** One run gives "exceeded from minute N" only; `SCALING.md` itself says no rate band can be claimed |
| 4 | How much does it depend on evacuation: what if lift is late, fewer, or the holding policy lengthens? | **Partly today** (vehicle count, round trip, fit-to-move are the planner's figures); **soon** for an evacuation gap, which nothing expresses yet |
| 5 | What workforce does it take to run this around the clock for days? | **Partly today** as load against those present at 100%; a staffing requirement with rest and endurance **cannot** be read under R18 and R33 |

A sixth question, the one a commander asks first, is whether casualties are treated in time. That is **structurally refused** by HC-6. The refusal is defensible; its cost is discussed next.

**Recommendation:** rewrite the tool's one-line purpose around questions 1 to 3 (constraint, effect of a change, margin) and treat the resource account as the supporting evidence.

## 2. The rulings as a product position

**Make it more trustworthy.** *No recommendation* and *the planner designs everything* are right: a headquarters distrusts a tool that advises, and the Compare page's closing sentence ("Not said here: which design is better") is the correct posture. *No clinical outcome claims* is right and necessary; a flow model with placeholder timings has no business near survival. *Everything synthetic, said on every page* is right. *Staff measured rather than limiting* is an honest way out of a hard problem, provided the page never lets the load be read as an establishment.

**Make it hard to brief.** *No time standard* is the costly one. The app already prints waits (a T2 waiting 1,744 minutes for surgery in the repository's own screenshot) and then declines to say anything about them. A senior reader will supply their own yardstick silently, which is worse than letting them supply it openly. A middle course exists that stays inside the spirit of the ruling: the planner may type their own yardstick, marked P like any other assumption, and the tool counts waits beyond it without calling it a standard. Whether that breaches HC-6 is the owner's call. *Unit-minutes* and four-digit minute counts compound the problem; nobody briefs "2,636 unit-minutes". Hours and days would cost little.

**No modelled rationing and "valid up to saturation".** The ethical ruling is sound and I would not reopen it. But saturation is exactly where planners most need help, so the position only works if the product is turned to face the edge rather than stop at it: the output that matters is *where the edge is and what moves it*. On one stream that is an anecdote; across many it is the tool's most useful finding. As built, it is a limit; with a band, it becomes the strength.

**The honest one-line conclusion from a run:** "Against this casualty list and these assumed timings, casualties in this laydown waited mostly for X, and the facility kept pace, or fell behind from hour N; this says nothing about patients and nothing about a real facility."

**Recommendation:** keep all four rulings; report in hours and days; and decide whether a planner-entered yardstick (marked P) is permitted, because without it the "so what?" has no answer on the page.

## 3. Fidelity versus usefulness

Ranked by threat to face validity at a first showing, most serious first:

1. **The casualty stream is not one a planner recognises.** Every casualty in the examples is surgical, arrives resuscitated and goes straight to the table; there are three kinds. Any planner knows that most of those arriving at a facility are not surgical and that the front door (reception, resuscitation, pre-operative holding) is where pressure first shows. This will be the first objection.
2. **One stream, fixed durations.** A single hand-drawn list with every operation exactly 150 or 60 minutes invites "change the seed and your answer changes". The repository admits it.
3. **Evacuation is always there.** A vehicle is ready from minute 0, takes one casualty a trip although the platform is written with two stretcher places, and every casualty leaves 240 minutes after surgery. In practice beds fill because lift does not come. A ventilated casualty leaving by "ambulance" four hours after surgery will also raise eyebrows.
4. **Staff at 100% for days.** One surgical team available continuously for four days is visibly unreal, even though it operated for under a quarter of that time in the screenshot run.
5. **No blood, oxygen, sterilisation, imaging or laboratory.** Real constraints, but planners expect a first model to omit them.
6. **A single node, no diversion or regulation.** Understood as scope.

**Address before showing to others:** items 1 and 2. A stream with a recognisable mix (at least casualties who need no surgery and go to a ward bed or straight out) and a result that holds across many drawn streams. Neither needs a new clinical claim.

**Declare openly as limits:** items 3 to 6, with one cheap correction to item 3: either fill the second stretcher place or say on the page why not, because the mismatch is visible in the facility file. The proportions in any casualty mix, and every timing, would need an authoritative source before they could be called anything but placeholders **[needs a source]**.

**Recommendation:** fix the casualty mix and the single-stream problem; put the rest in a short, plain "what this model leaves out" list on the page.

## 4. The plan

The agreed step, the owner designing two or three facilities and reading them, is right but insufficient: the owner already knows what the pages mean. The test that matters is a second planner.

- **Next:** many streams per design, reported as a band (in how many of N streams it fell behind, and the range of the headline figures), with operation and stay durations drawn rather than fixed. Then casualty fields as data to the minimum needed for a recognisable mix, including non-surgical casualties.
- **Wait:** resuscitation in front (worth doing, but after a second planner confirms it is their first objection **[needs a user]**); the patient card; patient types beyond the minimum mix; a second node.
- **Drop:** staff that hold patients back (every rule tried locked the run, and measured staff is the more honest reading); interventions as data (it leans towards the clinical claims the tool forbids itself); bays kept for the highest priority (a niche setting nobody has asked for).

**Smallest thing that would make it useful to a second planner within a week:** the Compare page for two laydowns across, say, fifty drawn streams, in hours, with the assumptions and their P marks on the same page, so that planner can change three figures to their own and take one page away. **[needs a user]** to confirm that is what they would take away.

**Recommendation:** build the band next, then the mix, then stop building and hand it to one other planner.

## 5. The demonstration

**Scenario.** One small surgical facility with a ward, three synthetic days, three laydowns side by side: one bay; two bays; one bay with ward surge places. One story: the constraint is not where you would first look, and it moves.

**Three screens.**
1. Read, lanes only: the table and team "free but wanted" while the bay is full. Say: "the table is not the problem."
2. The chain behind one block (the case 12 shape): a full ward holds a casualty in the bay, which holds the next casualty off the table.
3. Compare: the same casualties, bay blocked 165 minutes against none with surge places; one bay falling behind where two keep pace.

**Do not show:** the unit-minute ledger; the staff panel (a line reading "nurse, 1 present, 1 drawn" will be heard as "one nurse is enough"); the laydown editor at length; the build kit, rulings or evaluator; any run far past saturation.

**Safe claim:** "For a synthetic stream and placeholder timings, this shows which resource the queue formed behind and how that moved when I changed the laydown; the arithmetic is checked against timelines worked by hand."

**Forbidden claim:** anything of the form "this facility can take N casualties a day", "it needs N nurses", "two bays is enough", or any statement about casualties being treated in time or surviving.

**Recommendation:** rehearse the three screens as one story of a moving constraint, and leave everything else closed.

## 6. Risks of use and misuse

- **Over-reading.** The on-screen caveats are good, and the chart carries "synthetic model output, not a forecast" inside its own frame, which survives a screenshot. Tables and headline figures do not; any exported or copied figure should carry the same words and the stream's name.
- **Notional figures hardening.** The marks need plain names. In this repository **M means a cell of a planning workbook, not a measurement**; the task brief I was given already read it as "measured". Show the mark beside each figure in "What was assumed", and spell M out as "from a planning workbook" with that workbook's own standing stated **[needs a source]**.
- **Being taken as a requirement.** Head the staff panel "load at 100% availability; not an establishment or a staffing requirement". Never print a single capacity number; print the band.
- **Sensitivity of laydown data.** As general good practice only: keep facility files generic and invented, do not enter a real unit's laydown, real casualty estimates or real timings into a personal build, and treat any file that does resemble a real capability under whatever handling rules apply to that information. The owner will know those rules; I do not speculate on them.

**Recommendation:** make the caveat travel with every figure that can be copied, and rename M before anyone else reads the files.

## 7. The bigger picture

**First node or standalone tool?** Judge and finish it as a standalone tool. "First node of a larger system" has already cost effort: the drive to have the engine name nothing a planner names (a gate count of 1,667 against a target of nought, a 1,300-line ceiling, 41 pinned inputs) serves a future second node, not today's planner. The leaving record is a sensible seam to leave in place; nothing more should be spent on it.

**What would have to be true for the larger system:** a second planner has used this and returned; a real planning question has been met that one node cannot answer; the inputs a chain needs (timings, mix, lift) can be sourced rather than invented **[needs a source]**; and the single-node results have survived someone trying to break their face validity.

**Was the eight days proportionate?** In part. The hand-worked timelines written before code are the most valuable thing in the repository and exactly what lets the safe claim be made. The rest (42 rulings, 134 commits, a kit the README says is half removable) is heavier than a product with one user warrants. The discipline produced a correct engine; it did not produce evidence of usefulness, and no amount of it can.

**Stop doing:** chasing engine purity and the modularity gates; pinning generated cases; issuing rulings about page wording; adding mechanisms before another planner has read a run; describing the work as part of a larger system when briefing it.

**Recommendation:** freeze the engine's architecture where it is and spend the next effort only on what a second planner would see.

## 8. Blunt verdict

**Continue with changes.** Keep the rulings. Build the band over many streams and a recognisable casualty mix; report in hours and days; show three screens to one other planner; let their objections, not the parked list, set what follows. Do not start a second node, staff that block, or interventions. If a second planner looks and does not ask to change a figure and run it again, pause.
