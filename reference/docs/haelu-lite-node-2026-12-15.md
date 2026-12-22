# HAELU-lite: the treatment node

15 December 2026. Status: **concept, adjudicated after one panel round. A proposal for the owner's review, not a ruling.**
Greenfield. Every clinical number is a placeholder. Flow and capacity only; no clinical outcome claim.

Evidence marks: **[V]** run or read and rerun by the adjudicator; **[P]** reasoned by a seat; **[U]** not checked.

---

## 1. In plain words

HAELU-lite is **one treatment node**. Casualties arrive at its door in lifts. Inside, it is built from **modules**
(resuscitation, theatre, critical care, ward), each with a number of places and its own staff. Patients leave on
evacuation platforms from a pool the planner sets.

The planner sizes it. HAELU-lite plays it against many casualty streams and shows, for every resource, how much of its
time was **working**, how much was **blocked** (occupied but unable to hand its patient on), and how much was free.

It is built once and set many ways. A Role 2 is one setting. A forward surgical node and a Role 1+ are others. A mesh
is several nodes joined later.

**The one rule that makes it modular:** a patient's pathway names what they need, never a place. If this node offers
it, it happens here. If not, the patient is packaged where they are and sent on, with the unmet need recorded.

## 2. What was tested, and what held

A throwaway bench (448 lines, standard library) ran the same engine as three settings by changing data only. **[V]**

| Test | Result |
|---|---|
| Ten hand cases | 10 pass, 0 fail **[V]** |
| Role 2 reference (2 bays / 1 table / 2 critical care beds / 16 ward beds), 1/1/0, Role 1+ | All ran from module counts alone. The engine names no department and no setting **[V]** |
| Holding policy | With full stays the table was blocked 27% whatever the platforms. With a 24-hour policy the critical care bed was blocked 0%, 14%, 28% as platforms thinned **[V]** |
| Blocking chain | Bay blocked by table, table by critical care bed, bed by platform: seen at one minute in a scarce-platform run **[V]**; present in only 2 to 3 of 10 such runs |
| Kernel | No new record kind, trigger or bill form needed **[P, worked on paper]** |
| MYRDDIN | 44 of 63 condition bands are in scope (22 battle, 22 non-battle); one explicit rule maps them to three shapes **[V]** |
| Speed | 0.003 s a run at reference size; about 0.5 s at ten times the node **[V]** |

The bench says the design can be expressed and behaves. It says nothing about any real Role 2.

## 3. What broke, and the ruling taken

| # | Finding | Ruling in this document |
|---|---|---|
| 1 | **Permanent lock.** "Hold everything until the next stage is granted" froze patients for good in three cases: a return to theatre while a post-operative patient needs the bed; a doctor held from resuscitation onward (4 of 20 runs); two ventilated patients each wanting the whole doctor to package **[V]** | Procedure staff are released at the end of their own stage. The doctor is points, not one unit. **Return to theatre is parked** until a cure is tested. Any lock found is printed, never hidden |
| 2 | **The two doors are not the same thing.** In one node the in door is demand and the out door is a resource | In door: a stream of lifts. Out door: a platform pool. "Lifts waiting at the door" is derived |
| 3 | **MYRDDIN stays were misread.** They are planned bed occupancy, already shortened for bands routed to early evacuation (0.93 ward days against 3.57) **[V]** | Read as care still needed at that level; the page says need is understated for those seven bands |
| 4 | **Died-of-wounds share was misread.** It spans the whole chain and MYRDDIN's surgery and critical care shares are already net of it **[V]** | Deferred. When added: exit drawn first, planner sets the fraction falling at this node |
| 5 | **Saturation point is not one number.** Across eleven seed sets the table's point ran 5 to 8 a day; not monotone **[V]** | Reported as a band from at least 100 runs. The order (table, then bay) was stable and is the firmer claim |
| 6 | **Overweight.** Of 36 mechanisms: 14 keep, 12 defer, 10 cut **[P]** | Sections 4 to 7 hold only the keeps. Section 9 lists the deferred with where each attaches |
| 7 | **"Scalable" was overstated.** Counts scale inside a module. Several like modules (two wards, three theatres with separate teams) need a routing decision not yet written **[P]** | Claim limited to: scalable in counts, one module of each kind |
| 8 | **In 1/1/0 the rule as first written blocked the table while the ITU bay stood empty.** Owner's ruling: 1/1/0 is one table and one ITU bay, nothing else. Run that way, a patient needing only ward care had "no ward here", was packaged on the table, and blocked it 29% of the time with the bay 88% free **[V]** | A module may **stand in** for a lesser need (section 4). With the ITU bay standing in for ward care, table blocking fell to 11%, all of it waiting for the bay; with one platform on an eight-hour round trip it rose to 26%, the bay itself blocked 30% on evacuation **[V]** |

Withdrawn from the earlier draft: the triage point as a place; the handover as a separate phase; evacuation priority
as a second field; "steady state" start; shortened table time in an incident; and the waiting penalty sensitivity,
which was a time threshold driving a clinical consequence and so broke two standing rulings.

## 4. The node

**Modules, first version.**

| Module | Places | Its own staff | Offers |
|---|---|---|---|
| Resuscitation | Bays | Reception nurses | Reception and resuscitation |
| Theatre | Tables | Surgical team, one indivisible unit | Surgery |
| Critical care | Beds, ventilators | Critical care nurses | Critical care |
| Ward | Beds | Ward nurses | Ward care |

A node is a list of these with counts. A count of zero means the capability is not offered.

**Standing in.** A module may be declared to stand in for a lesser need: a critical care bed may hold a patient who
needs only ward care, at that bed's lower nursing draw. This is data on the module, set by the planner. It is what lets
a small node use the one post-operative place it has.

**Settings (owner's rulings, 15 December).**

| Setting | Modules | Notes |
|---|---|---|
| Role 2 reference | 2 bays, 1 table, 2 critical care beds, 16 ward beds | Resuscitation is led by an emergency medicine medical officer, outside the surgical team |
| 1/1/0 | 1 table, 1 ITU bay, no ward | Surgery and ITU bay only; receives surgical casualties only. Team: trauma and orthopaedic surgeon, general surgeon, two anaesthetists. The ITU bay stands in for ward care |
| Role 1+ | Bays, no table | A patient needing surgery is resuscitated, packaged and sent on |

**Staff.**

- **Nursing as points.** One nurse on duty is 60 points. A patient draws `ceiling(60 / ratio)`: 60 at 1:1, 30 at 1:2,
  10 at 1:6. The ratio is the planner's. The ward dependency multiplier applies to ward nursing only.
- **Surgical team.** One unit, added or removed whole. No new case while its table time in the last 24 hours is 16
  hours or more; a case in progress finishes. Valid for a one-team theatre only.
- **Emergency doctor.** Leads resuscitation; a resource of the resuscitation module, outside the surgical team
  (owner's ruling).
- **Critical care doctor.** Points, like nursing: cover of a ventilated patient draws a planner-set share; advanced
  airway and packaging draw more. **The count may be zero**, in which case those bills name the surgical team.

**Doors.**

- **In.** Casualties arrive in lifts of one to four. Each needs a bay. Those without one wait aboard; the wait is
  counted. A node must have a place for every casualty it accepts.
- **Out.** A pool of platforms with places by class (critical care, stretcher, sitting) and a round-trip time.
  Platforms carry their own staff.

## 5. The patient

**One pathway shape: the admitted trunk.** Reception and resuscitation; surgery for some; critical care for some;
ward; leave. Surgery and critical care are drawn per patient from the band's shares, independently, because MYRDDIN
gives no joint figure.

**State, only what changes a bill or the route.**

| Field | Values |
|---|---|
| Priority | T1, T2, T3 (from the band) |
| Dependency | Ward; critical care not ventilated; critical care ventilated (follows the current stage) |
| Remaining pathway | What is still needed (written out when the patient leaves) |
| Fit to move | Yes after a settling time since the last operation, or since resuscitation if none |
| Disposition and transfer class | Return to duty or evacuate; critical care, stretcher or sitting |

The share ventilated and the share needing an advanced airway have no MYRDDIN source; they are planner placeholders.

**Where a patient waits is what makes waiting cost something.** A T1 patient waiting for the table holds a bay and its
nurses. Waiting carries no other penalty, and every page says so.

## 6. Staying and leaving

- **Holding policy** (hours; one for critical care, one for the ward). At entry to a level, a patient whose remaining
  need exceeds it is nominated for evacuation.
- **Capability not here.** The patient is nominated when the stage before the first unmet need starts, so the platform
  is called early, not when surgery ends.
- **Blocked on evacuation.** From fit to move until loaded, the patient's bed, nurse and ventilator are counted as
  blocked, not working.
- **Packaging happens in the place the patient already holds**, with that place's staff, plus the doctor for a
  ventilated patient. Each module has its own packaging bill; in theatre it is the table and the team. Everything is
  released when the patient is loaded.
- **Table turnaround**: the table is held for 30 minutes with nobody on it, the team free.
- **A full capability is waited for, never sent on.** Overflow would be a planner policy, later.

## 7. What the planner sees

For each resource, across runs: share of time **working, blocked, free, off duty**; hours a day **full** (every unit in
use and someone waiting); the **longest full spell**; the queue; and **what it was blocked by**.

**Saturation** is a band: the casualties a day at which one run in five, and one run in two, pass six full hours in a
day. Printed in the cell, not the footer: *placeholder care times; not a capacity statement*.

The two outputs most likely to be over-read are the saturation band and "blocked by". The second is a pointer to where
to look, not a promise that adding one fixes it.

## 8. Fit to the kernel

No new kernel word. Three written laws need rewording and two timing rules need stating. **[P]**

1. A place may be held briefly after its patient has moved on (turnaround).
2. Units held may exceed capacity after a roster change; nothing new is granted until they fall.
3. A patient's journey ends at loading, not at the decision to leave.
4. A rule that depends on the clock (team rest, fit to move) must supply the minute it lapses.
5. A trigger whose milestone has already happened is satisfied at once.

Bench seat asked for a "bill whatever I hold now" form. Not adopted: a packaging bill per module says the same thing
with no new form.

## 9. Deferred, with where each attaches

| Deferred | Attaches as |
|---|---|
| Minor treatment; observation gate; evacuation holding | One more module each. Adding them is itself the test of "modular" |
| Return to theatre (re-look, dressings under anaesthesia) | A stage keeping the bed. Parked until the lock in finding 1 has a tested cure |
| Shifts, roster, over-ratio line; platform availability windows | A calendar on the resource |
| Step from ventilated to not ventilated in the same bed | A second stage carrying the bed |
| Labelled exit and care after death | A draw at a stage boundary, then a short stage holding the place |
| Turnaround of bays and critical care beds; exit lag | Data rows on the same mechanism. Exit lag was undetectable on the bench **[V]** |
| Reserve beds for T1; early step-down | A grant condition |
| Several like modules | A routing decision at request |
| Blood, oxygen, sterilisation, imaging, laboratory | Extra bill items on resuscitation, surgery, ventilated holding, turnaround |
| A second node | The leaving record (patient, band, state, remaining need in hours by level, time of leaving) becomes the next node's arrival. Joining also needs a destination rule and a transit leg, both outside the node. Round-trip time then becomes a result, not a setting |

## 10. Owner's rulings, and what is still open

**Ruled, 15 December.**

- 1/1/0 is surgery and an ITU bay only. It receives surgical casualties only.
- Its team is a trauma and orthopaedic surgeon, a general surgeon and two anaesthetists.
- An emergency medicine medical officer leads resuscitation (where a node has resuscitation).

**Reading taken from those rulings, to confirm.** With two anaesthetists, one is in theatre and the other covers the
ITU bay and packages a ventilated patient for transfer. So in 1/1/0 the surgical team stays one unit for surgery, and
the second anaesthetist is the doctor resource for the bay, count one. This is how the 1/1/0 bench runs in finding 8
were set. If both anaesthetists are needed at the table for some cases, the bay is uncovered during them and the
figures flatter the node.

**Still open.** Does a platform bring its own ventilator and monitor? Taken: yes.

## 11. What this does not establish

Any clinical number or any real laydown. Record kinds, replay and restore for this node. Behaviour with shifts,
incidents or reserved beds. That the lock in finding 1 is fully cured. That nodes join cleanly; that is argued, not run.

## 12. Panel record

Round one (interrupted): clinical director, hospital operations and nursing, medical planner; all "drifting" against
the first draft. Round two against the pivot draft: kernel and state (on track), MYRDDIN mapping (on track), bench by
execution (on track), red team and ablation (drifting: overweight, two claims overstated). The adjudicator reran the
bench; outputs matched apart from timings. After the owner's 1/1/0 ruling the adjudicator ran that setting on the same
bench (ten seeds, surgical casualties only, `bench2/owner_110.py`); the figures in finding 8 are from that run.
