# HAELU-lite: concept

15 December 2026. Status: **concept, adjudicated after a fresh five-seat panel. A proposal for the owner's review.**
Greenfield. Flow and capacity only; no clinical outcome claim. Every clinical number is a placeholder.

Companion: `claude/haelu-lite-node-2026-12-15.md` (the node design this builds on). Where the two differ, this one is later.

Evidence marks: **[V]** run or read, and rerun by the adjudicator; **[P]** reasoned by a seat; **[U]** not checked.

---

## 1. In plain words

HAELU-lite is **the first node of FAER-HAELU, built alone.**

A planner writes a short file describing one facility: which modules it has, how many places, how many staff, the
ratios and policies, and the platforms that take patients away. HAELU-lite plays that facility against a stream of
casualties of **14 patient types** drawn from MYRDDIN and prints, for every resource, how its time was spent:
working, blocked, free, off duty.

It does three things and refuses the rest. It runs the facility as written. It shows where that facility blocks. It
says by name what it cannot model. It never chooses a laydown and never says what waiting does to a patient.

## 2. The four parts

| Part | What it is | Who owns it |
|---|---|---|
| **Catalogue** | The module kinds and what each offers and draws. Ships with HAELU-lite | Developer |
| **Facility file** | One facility: modules, counts, staff, ratios, policies, platforms. About 30 to 50 lines | Planner |
| **Patient types** | 14 types as data: ordered needs, shares, durations, state changes | Developer, from MYRDDIN |
| **Engine** | About 1,000 lines that know no department, no type and no number | Developer |

Everything a planner varies is data. If a new module or a new type needs an engine edit, "modular" has failed.

## 3. The 14 patient types

> **Amended the same evening: see section 13.** The first build uses fewer, deeper types with visible interventions
> and state change. The 14 below remain as data rows for later.

Selection rule: give each of the 44 in-scope MYRDDIN bands a *resource signature* (what it can draw, in order), and
make one type per signature. Result: 14 signatures, 14 types, all 44 bands covered, 22 battle and 22 non-battle. **[V]**

| Id | Plain name | Needs, in order | Surgery: share, minutes | Critical care: share, days | Ward days |
|---|---|---|---|---|---|
| T01 | Blast polytrauma and amputation | Resuscitation, surgery, critical care, ward | 1.00, 133 | 0.88, 4.1 | 5.7 |
| T02 | Penetrating cavity wound | as T01 | 0.88, 115 | 0.65, 2.5 | 4.0 |
| T03 | Serious mixed trauma | as T01 | 0.60, 100 | 0.43, 2.7 | 3.8 |
| T04 | Limb gunshot wound | Resuscitation, surgery, ward | 0.90, 60 | 0.05, 2.0 | 3.0 |
| T05 | Wound, fracture or abscess | Resuscitation, surgery for some, ward | 0.28, 41 | 0.01 | 1.2 |
| T06 | Major burns | as T01, heavy ward nursing | 1.00, 105 | 0.82, 3.5 | 1.2 |
| T07 | Severe head injury | Resuscitation, critical care, no ward | 0.10, 60 | 0.80, 2.0 | none |
| T08 | Acute surgical abdomen | Resuscitation, surgery, ward | 1.00, 90 | 0.30, 1.5 | 3.0 |
| T09 | Critical medical (sepsis, heat stroke) | Resuscitation, critical care, ward | none | 0.95, 2.5 | 2.0 |
| T10 | Serious medical, environmental, spinal | Resuscitation, critical care for some, ward | none | 0.35, 1.9 | 1.8 |
| T11 | Critical care then evacuate | Resuscitation, critical care | none | 0.97, 2.5 | none |
| T12 | Ward medical, blunt single-system | Resuscitation, ward | none | 0.03 | 2.4 |
| T13 | Observation gate | Observation, then home or escalate | none | 0.08 | 1.0 for some |
| T14 | Minor | Minor treatment | none | none | none |

T01 to T08 are the surgical stream for a 1/1/0. Left out: 19 bands (special populations, mental health, dental,
musculoskeletal, primary care).

**What the types really are.** The red team counted only nine distinct combinations of mechanism across the 44 bands.
A type is a row of shares and durations; type 12 teaches the engine nothing type 4 did not. The engineering is in
about seven mechanisms. The 14 types are there so the planner sees a casualty mix they recognise, and they cost
nothing to add once the mechanisms exist.

**No MYRDDIN source at all:** who is ventilated and for how long; advanced airway share; resuscitation minutes; the
casualty mix; whether surgery and critical care go together (drawn independently). All are planner placeholders.

**Interventions.** Of MYRDDIN's 18 families: surgery and minor treatment are stages with a bill; nursing and the
ventilator are continuing holdings; airway, haemorrhage control and similar sit inside the resuscitation bill;
anaesthesia inside the surgery bill; triage, records and the transfer decision are notes; blood, imaging and
laboratory attach later as extra bill items.

## 4. The facility file

Plain text (TOML), written by a planner in about ten minutes. Three examples were written and checked: 1/1/0, a Role 2
reference, and two tables with one team and no ward. **[V]** The 1/1/0 in full is 29 lines: a door, a theatre module
(one table, one team), an ITU bay module (one place, one ventilator, staff, ratios, "stands in for ward"), a holding
policy, and a platform pool.

**The facility is checked before it runs, and refused in plain words:**

- "Surgical casualties need critical care. Nothing here offers it and no platform has a critical care place, so they could never leave."
- "'itu bay' has 1 place and no nurse: no patient could ever be placed there."
- "Write one theatre module per team."

**Staff are the planner's numbers.** The bench derived staff from bed counts, which is the tool choosing the laydown.
That does not carry over.

**What "scalable" means here, honestly:**

| Design | HAELU-lite |
|---|---|
| More places or staff in a module | Yes |
| Two tables, one team | Yes; the team is the limit |
| Two wards or two theatres | Only as a fixed split the planner writes ("this ward takes medical") |
| "Whichever ward is free" | Refused, by name |
| Staff shared between modules; overflow | Refused, by name |
| One 100-bed ward | Runs, but flatters: nurses pool perfectly. Write wards at real size |

A design the engine cannot run honestly must be refused. A design that loads and gives a wrong figure is a hole.

## 5. The engine

**Nine things, closed list:** clock, resource, stage, bill, patient, occurrence (one patient at one stage), holding,
door, step.

**The rules that produce all behaviour:**

1. A stage asks for its whole bill and takes nothing until it can take everything.
2. When its work ends, the patient keeps what they hold until the next stage is granted. That time is **blocked**.
3. Things are released at one of three points only: the stage's own end, the next grant, or loading.
4. A need this facility does not offer is settled once, on arrival: the pathway is cut there, or passed to a module
   that stands in.
5. Every wait is a request, including the wait for a platform place.

**About 1,060 lines in ten small files, ceiling 1,200**, excluding data and tests.

**From the first line, not added later:**

- **A written record of every step, and every figure the planner sees computed from that record**, never from inside
  the engine. This is what makes HAELU-lite a first storey and not scaffolding: a later, fuller engine is correct if
  it writes the same record.
- Runs repeat exactly. Random draws are keyed to the patient, so changing the mix does not move other patients, and
  two designs can be compared on the same casualties.
- A step either happens whole or not at all.
- Only restoring a run from saved state waits.

**"No bloat" as five code rules:** records are plain data and behaviour is plain functions; the engine names no
department, type or number (a test enforces it); the repository holds source, data, tests and one README, with no
gate, evidence or review files; no function over 40 lines; no mechanism without a hand case that fails when it is
removed.

## 6. The lock, and return to theatre

Today's earlier design parked return to theatre because patients could freeze for good. Two new results:

- **The lock was not cured, only hidden.** With four critical care beds and four ventilated patients sharing one
  doctor, nobody could be packaged and nobody ever left; the bench's own detector reported nothing. **[V]**
- **A cure that is data, not engine.** Before a run, walk each type's pathway through the facility and look for a ring
  of "kept while wanting more". No ring, no lock. A ring is refused by name unless the facility cures it. One cure
  is to reserve ahead: surgery does not start until the critical care bed it will need is reserved. With that, the
  return-to-theatre case drained and 40 random streams produced no lock. **[V]**

**Ruling proposed:** return to theatre comes back in, with reserve-ahead. Twelve of the 18 surgical bands carry it, so
leaving it out understates the table. This needs the owner's agreement (section 9).

## 7. The build: a loop inside a spiral

Checked against Karpathy's repository, not the pasted summary. **[V]** AutoResearch has three files (instructions the
human owns, one file the agent edits, a fixed evaluator), one number to climb, and keep-or-revert.

**What transfers:** the fixed evaluator; the human-owned instruction file; keep or revert; never merge automatically.

**What does not:**

| AutoResearch | HAELU-lite |
|---|---|
| Climbs a model score | **Climbs the number of owner-written hand cases passing.** Fewer engine lines breaks ties |
| Agent writes its own results | The evaluator writes the results line |
| Never stops | Stops when green or out of budget |

**Never a target for the loop:** anything the simulated facility does (utilisation, blocking, queues, saturation). An
agent rewarded on those will change the engine until the facility looks good.

**One turn of the spiral:**

1. The owner writes the hand cases for one mechanism: a small facility, a few casualties, and the expected timeline.
   This happens **before** any code.
2. The evaluator is frozen. The agent edits engine files only, until the cases pass or the budget ends.
3. The owner reads the diff, runs a mutation check (deliberately break a rule; does any case notice?), and keeps or
   reverts the whole turn.

Each turn adds one mechanism or one module to something that already runs end to end. The first turn is the thinnest
facility that prints the real table: a 1/1/0 with surgical casualties. Adding a resuscitation module should then be
data only; that is the first test of "modular".

**The evaluator holds:** the hand cases; the checks that must be true after every step (nothing held beyond capacity,
every patient in one place, time for every resource adds up, no run hangs and any lock is printed); exact repeat;
the line ceiling; a check that the engine contains no case or department name.

**Files, and nothing else:** `program.md`, `cases/`, `evaluate.py`, `mutate.py`, `results.tsv`, `engine/`, `settings/`.

**The pasted pilot is not adopted.** "Minimise total waiting time" and "queue policy discovery" are a time measure and
the engine choosing, both ruled out. A study loop on a frozen engine comes later and returns a table for each option
the planner supplies, not a winner.

**The seats disagreed here.** The red team held that an engine this small is quicker written by hand, with agents used
only to attack it (hunt for locks, mutation tests, speed work with records held identical). The build seat held the
bounded loop works. Adjudication: the loop is adopted because the owner asked for it, on one condition. If the owner
cannot write a mechanism's expected timeline by hand before the code exists, that mechanism is not ready for a loop.

## 8. What will be over-read, and the wording that prevents it

Printed above every table, not below: *"Facility: [file]. Care times are placeholders. Not modelled: [list from the
run]. Shows where this design blocks under this stream; does not state capacity."*

- "Free 43%" is an average; the same table may have been full for ten hours at a stretch.
- "Blocked by" says where to look next, not that one more fixes it.
- Saturation is a band for comparing two designs, never a single number and never "capacity".
- "Hand cases pass" means the author's own cases pass.

Staff percentages have no honest meaning without a roster. Nursing rosters therefore belong inside HAELU-lite, not
after it.

## 9. Three decisions only the owner can make

1. **May surgery wait for a reserved critical care bed?** Proposed: yes, for patients who will need one. It is what
   lets return to theatre back in without a lock. If no, return to theatre needs a new engine idea.
2. **How many nurses at the 1/1/0 ITU bay?** The ruling names four doctors and no nurse. Taken: one.
3. **Will the owner write the expected timelines before the code?** The loop depends on it.

## 10. The commitment that stops the circling

This is the fourth frame in a few days. The red team's verdict was "drifting", and its sharpest point was that only
the bench, not the documents, found anything new today.

**Proposed: no new name, frame or concept document until HAELU-lite has printed a utilisation table for a facility
file the owner wrote by hand.**

## 11. What this does not establish

Any clinical number or real laydown. That the 1,060-line budget holds. That the ring walk catches every lock (it is
argued, and found the ones tested). That the loop is faster than writing by hand. The 14 types ran on a throwaway
bench that has no record log.

## 12. Panel record

Five fresh seats: patient types (on track; 14 types run through three facility designs, 20 runs each, no lock),
facility design (on track), engine (on track), build method (on track), red team (drifting). The adjudicator reran the
types run (identical output) and the engine seat's lock and reserve-ahead scripts (as reported). Supporting files in
the cloud workspace: `T_types.json`, three facility files, the bench and seat reports.

## 13. Amendment: fewer, deeper types (owner's direction, late 15 December)

Direction: reduce the patient types; expand interventions and patient state change. Four seats (clinical, bench,
engine, rulings and weight). The adjudicator reran the new bench (`deep.py`, 394 lines); output identical. This
amendment replaces "one current stage per patient" in section 5 and the type count in sections 1 and 3.

**Types.** Seven deep types are defined as data: blast polytrauma (full chain); cavity wound that worsens after
surgery; limb gunshot wound waiting for the table; blunt polytrauma that settles; major burns; head injury under
observation; minor wound. The rulings seat held that **four** carry every mechanism kept below (full surgical chain;
surgery then ward; observation or ward that may escalate; critical care without surgery). Adjudication: build against
the four; the other three are rows that switch on when their mechanism does.

**Interventions that become their own event.** The test: it draws something countable that can run out separately
from the bed.

| Event | Draws | Kept for the first build? |
|---|---|---|
| Advanced airway | A doctor for about 20 minutes; starts the ventilator and 1:1 nursing | Yes |
| Surgery; return to theatre | Table and team; the critical care bed stays reserved | Yes |
| Packaging for transfer | Staff by dependency level; a platform place first | Yes |
| Minor treatment | Couch and medic | With the minor module |
| Sedated burn dressing | Doctor and two nurses, recurring | Deferred |
| Routine ward wound care | Nothing of its own | **Not an event.** It is already inside the ward nursing ratio; billing it again made 84%-free nurses unable to start any care **[V]** |

Haemorrhage control and the rest of resuscitation stay inside the resuscitation stage until blood is added.

**State.** Five fields, each of which changes a bill or the route: priority (queue order only), dependency (3 means
ventilated), fit to move, disposition, remaining route. Three causes of change: an intervention completes; minutes of
care received; an event drawn at the door.

**The boundary, sharpened.** An escalation of need is drawn once, when the patient arrives, and timed against care
received in a named stage. It is never timed against arrival or length of stay, because a slow facility would then
catch more patients in the queue, which is "waiting causes deterioration" by the back door. Outside the rulings:
chances that depend on waiting, on staffing, or on whether an intervention was given; "within N minutes or else";
priority rising with waiting; any count of "deteriorated while waiting".

**Engine: no tenth concept; one rule reworded.** A patient has **one place** and may have interventions running
alongside it, each with its own bill. Anything the patient's onward move waits for (surgery, return to theatre,
step-down, packaging) stays a stage on the pathway; anything else runs alongside.

**A rise in need never blocks the patient.** When a need rises mid-stay and the extra is not free, the patient carries
on at the old level and the shortfall is printed as **unmet need**, beside the capacity sum and never inside it. Bench:
0 of 40 streams locked with this rule, 22 of 40 with its opposite. **[V]**

**What the bench showed [V].**

- Visible interventions change the answer. Folded into the stage, the critical care doctor read 44.5% blocked;
  visible, 0%. The table read 12.5% against 0%. Both differences are outside run-to-run spread. The folded form held
  the doctor for the whole resuscitation when the work is 20 minutes.
- The folded form, as written earlier in this document, locked in 22 of 40 streams. Visible, with reserve-ahead: 0 of
  40 in the Role 2 reference and 0 of 40 in the 1/1/0.
- Without reserve-ahead the 1/1/0 locked in 20 of 40. Reserve-ahead is not optional there.
- One blast casualty, checked by hand arithmetic for all 13 resources: totals equal the engine's.
- 1/1/0 hand case: one ventilated casualty holds the node for 480 minutes for 150 minutes of operating.

**Not settled.**

- The bench re-reads a bill when state changes; the engine seat's cleaner form (a fall ends an occurrence, a rise adds
  one) is argued on paper and not yet run.
- A ward patient who escalates while critical care and the ward are both full made a two-bed ring. The bench cured it
  by swapping the two; the engine seat cures it without a swap (the ward stay runs on, the need is unmet). The second
  is preferred and untested on the bench.
- The lock check over-reports when it compares names only (8 pairs flagged in a facility that never locked). It must
  compare amounts, and reports until then, not refuses.
- Size: about 1,225 to 1,300 lines. The 1,200 ceiling moves to 1,300.
- Of 15 events and state changes, 3 have a usable MYRDDIN number; 10 need every figure invented. Every input
  therefore carries a mark, M (workbook cell), N (workbook narrative) or P (planner placeholder), and each table prints
  how many of its inputs are P.

**Top-of-page paragraph for every output.** "This model shows how one facility's resources spend their time under a
casualty stream the planner supplied. It says nothing about what happens to patients. Every care time, share and
chance is a planning placeholder unless marked with a source. Where a patient's needs escalate, that was drawn at the
door from a figure the planner set; it is the same in every facility design and is not caused by anything the facility
did or failed to do. No figure here is a time standard, a survival estimate or a statement of capacity."

**Decisions added for the owner.**

4. Are both anaesthetists inside the indivisible team? If so the ITU bay has no doctor during every operation.
5. May a ventilated patient be shown short of a nurse or ventilator (as unmet need), or must the airway wait until
   everything it leads to is free?
6. Which interventions are required? A required one can hold a patient; an optional one is skipped when nothing is free.

**The artefact from this round** is not this amendment. It is hand case `cases/01_110.toml`: the 1/1/0, three
casualties with every draw fixed and every number marked M, N or P, a draft timeline for the first casualty, and the
other two left for the owner to write.

## 14. Amendment: state first (19 December)

A real engine now exists (982 lines, built from hand case 01). Its review left two things unresolved: ventilation
continuing during transfer, and care progressing during a long wait. Owner's direction: work back from the design of
patient state. A first proposal was reviewed by four seats (clinical, bench, engine, red team). The adjudicator reran
the bench (`state.py`, 499 lines; identical output) and ran one further check of its own (`hybrid.py`).

**The design.** Needs are of three kinds, each defined as data.

| Kind | What it is | Defined in |
|---|---|---|
| Standing need | What the patient needs every minute because of their state, in the place they are in | One table: state and place kind give a bill, and say who meets it |
| Intervention | A timed event with its own bill that may change state | Catalogue of four: advanced airway, surgery, return to theatre, packaging |
| Place | Where the patient is | Facility file |

Patient state has seven fields: priority; dependency 0 to 3 (3 means ventilated); fit to move; packaged; disposition;
remaining route; care received per level. A type is an arrival state plus triggers (on entering a place; on care
received reaching a figure; drawn at the door). The bench ran this from two data tables with no clinical name in the
engine and reproduced every row of hand case 01. **[V]** It needed one new engine concept, the **trigger**, because a
due minute now depends on whether care is being received.

**What the review changed in the first proposal.**

| First proposal | Finding | Now |
|---|---|---|
| A care clock runs while the standing need is met, and stops while short | Stopping while short turned a shortfall into a permanent lock (3 and 35 of 40 streams) **[V]**, and is "under-staffing lengthens the stay", an outcome claim | Care counts in any place that gives that level of care. A shortfall is printed beside the table and changes nothing else |
| A held patient is extubated on schedule and then needs only a stretcher | Not how a forward node works, and it says slow evacuation makes patients lighter to move | A facility setting, off by default: a node that intends to evacuate keeps the patient ventilated. Never once a platform place is reserved |
| No care counted on the table after surgery | Clinical seat: the anaesthetist is giving critical care there; saying no makes a blocked table lengthen the later stay. Red team: no. | Proposed yes; owner's call. On the table the node's ventilator is reserved, not working |
| The node's ventilator leaves with the patient | The escort matters more than the ventilator. With one doctor, a node-supplied escort meant the first casualty never left **[V]** | Each platform class states what it brings. Owner's ruling stands: platforms carry their own staff. What a node lends is held by the sortie until it returns |
| Rises are hard or soft by cause | Hard and the split gave identical results in every run **[V]** | See below |

**Hard or soft: what the runs showed [V].** Locks in 40 streams.

| Rule | Role 2 reference | Role 2, lean staff | 1/1/0 |
|---|---|---|---|
| Hard throughout, or the first proposal's split | 0 | 36 | 0 |
| Only moves hard, everything in place soft (clinical seat's rule) | 10 | 22 | 0 |
| The same, with staff reserved ahead of the move | 0 | 34 | 0 |
| Places block; staff and equipment never block, shortfall printed | 0 | 0 | 0 |

- Hard rules locked only where a staff or equipment pool was below places times peak standing need. They never locked
  under fully resourced bays.
- No rule that lets staff shortage block was free of locks when staff were lean. The only rule that never locked is
  the one where only places block. It flatters: under it the lean table read 0% blocked against 33% to 44% under hard.
- **The 1/1/0 never locked under any rule**, because its staff equal its one bed's peak need. The choice does not have
  to be made to proceed with the 1/1/0.

**Proposed.**

1. **Standard run: fully resourced bays.** Places block; staff and equipment are assumed present. Printed directly
   beneath the first table, from the same run: "Staff this would take at peak: to give care, n nurses and d doctors;
   to give care and package, n' and d'. These staff were assumed present." Never bundled into a bay: the covering
   doctor, the surgical team, the escort, the transfer set.
2. **Detailed run: the real establishment typed in.** Places block. Staff and equipment shortfall prints by resource
   ("ventilator: minutes requested beyond those held"), with no patient count and not the word "unmet". The facility
   check names every pool below places times peak standing need.
3. **Staff that block** (the hard rules) wait until the lock is closed by amounts. That is where the 294 and the 36
   locks live.

**Sequence.** The red team's point stands: for one surgical pathway, state-first is a generalisation ahead of need.
The existing route takes two rule changes now: care clocks stop freezing when the patient is fit to move, and a
platform class says whether it brings a ventilator. The state and standing-need tables are extracted when the second
department (resuscitation) is added, which is when one state first has to be supported in two kinds of place. Estimate
then: the 197 route-specific lines rewritten inside a kept 785-line shell, about 1,365 lines in all. **[P]**

**Every duration that drives the long-wait behaviour is a planner placeholder.** MYRDDIN has no figure for time on a
ventilator, weaning, or the timing of a return to theatre. Only mechanism and direction may be claimed, shown for two
planner values side by side.

**Decisions added for the owner.**

7. Does time held on the table after surgery count as critical care received? Proposed: yes.
8. Does a node extubate a patient it intends to evacuate? Proposed: no, unless the facility says so.
9. Standard and detailed runs as above, with blocking by staff deferred? Proposed: yes.

**The artefact from this round** is hand case `cases/02_held.toml`: casualty A alone in the 1/1/0, evacuation on time
against evacuation held to minute 7,000, with the expected timelines left for the owner to write. The re-proposed
state model is data: `haelu-lite-state-model.json`.

## 15. Final assurance: is modularity being built concurrently? (19 to 22 December)

Three seats, each by execution: a modularity ledger on the bench, an extraction of the real engine's route into data,
and a set of machine-run gates. Two seats were cut off by a usage limit after writing their reports; the adjudicator
reran all three sets of evidence on 22 December and every output was identical. This is declared the last review
round.

**Assurance statement.** Modularity is **not yet** being built concurrently: it has been shown beside the build, on
throwaway benches, and the real engine's one route still names its resources in code. It **can** be, cheaply, and the
order agreed on the morning of 19 December (two rule changes in the hard-coded route first, tables later) is
**reversed** on the evidence below. The answer becomes "yes" when an owner-written Role 1+ hand case passes with the
engine file unchanged.

**Evidence [V].**

| Test | Result |
|---|---|
| Real route moved into data in five steps (sequence and timers; place holdings; staff draws; bills; leaving record) | Each step identical to the original on 9,216 input combinations. 36 lines of generic code and 58 rows of data replace the 43-line route body. No pool, stage or event name left in the code |
| The two pending rule changes, written both ways | Platform brings a ventilator or not: 4 data rows and no code, against 3 new hard-coded lines. Care clocks that keep running: about the same cost either way, because the real work is four generic engine capabilities needed in both |
| A second department (resuscitation ahead of surgery) on the extracted route | 5 data lines, no code, file hashes unchanged |
| Nine additions on a frozen bench engine, as data only | Seven needed 0 engine lines (resuscitation, ward, more bays and tables, new types, a new intervention, a new department kind, the bays preset). Role 1+, a recurring intervention and a second node needed 13 lines once, for three general capabilities |
| The gates script on a test repository | All pass on a clean copy; each of six deliberate breaks fails its own gate only |

The extraction was done on a transcription of `flow.py`; the other six files of the real engine were not available.
"Identical route output" guarantees an identical record only if nothing else depends on step names; the engine's
alphabetical same-minute order may. The first act on the real engine is therefore to pin the record of its existing
cases.

**Two true modularity failures, recurring every time [V].**

1. A second, separately staffed module of the same kind is never used: counts scale, like modules do not.
2. Intervention bills name staff pools, so a facility with differently named staff locks or must restate every
   intervention. Fix: a bill names a role; the facility file says which pool gives that role.

**Faults found in the existing route [V, on the transcription].** If packing points are set below cover points the
packaging bill goes negative (1,152 of 9,216 combinations). A ventilated patient with no critical care figure leaves
classed "stretcher". A return to theatre falling due before the table reset ends frees the table mid-operation.

**Requirements and gates** (`gates.py`, 149 lines, one command, under a second).

| Req | Requirement | Gate |
|---|---|---|
| M1 | Engine code contains no word that the data names | Vocabulary generated from the data files and counted in the code |
| M2 | Data is inert | TOML or JSON only; nothing executable; engine uses no `eval` or `exec` |
| M3 | A new data file lands with the engine untouched | Engine hash unchanged when a file is added |
| M4 | The same engine gives the owner's expected figures for a facility it was not built around | A "same engine" hand case passes, then fails when one expected figure is nudged |
| M5 | The checker imports nothing from the engine | Imports checked |
| R | Ratchet: modularity may not get worse | Names in code may only fall; engine concepts may only rise with a one-line owner waiver; same-engine cases may only rise; engine under 1,300 lines |

On the real route today M1 reads 27 and M4 fails: no same-engine case exists. The red team's wording of the platform
rule (a named boolean in code) took M1 from 27 to 28; written against a list in the platform's data it stayed at 27.

**What the gates do not cover.** Locks; staff that block; routing among like modules; a pair of nodes. The honest
claim when every gate passes is "modular for fully resourced bays".

**Limit on gates:** six gates, 150 lines, one file. None added without one removed.

**The two hand cases that make M4 real, for the owner to write:** S1, a Role 1+ (bay and holding, no table, no ITU
bay); S2, two tables with one team, two ITU bays and a ward.
