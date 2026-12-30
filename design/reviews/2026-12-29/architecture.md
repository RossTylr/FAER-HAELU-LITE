# HAELU-lite: architecture review, zoomed out

*29 December 2026. A review of shape and direction by a reader new to the project, on the snapshot at `/home/claude/fin/r`. Not a line review; the reviews of 24 December in `design/reviews/` cover that ground.*

## Verdict

HAELU-lite is a sound small product for one job, which is playing one facility against one casualty list and reading the result, and it is a prototype as a foundation for FAER-HAELU. The core idea is right and should be kept: a scheduler that knows only pools, holdings, timers and requests; a self-describing record of events; and every figure derived from that record. The scheduler itself is 184 lines and I found nothing wrong with it. What surrounds it is uneven. The two abstractions the larger system depends on most, the casualty and the route, are still shaped like the first surgical case: the casualty is a fixed record of eleven fields drawn from the surgical pathway, and the route is a hand-written step table that expresses a branch as a holding of nought units. Meanwhile the effort went into things that scale least: refusal wording, a schema language written in TOML, 850 lines of sentence construction in the app, and a checking apparatus larger than the engine. For eight days it is unusually correct and unusually honest about what it has not shown. It is over-built around the edges and under-built at the two places the next year of work will press on.

## How this was checked

| Marked | Meaning |
|---|---|
| **Verified** | I ran it, in a copy at `/home/claude/fin/w_arch`; the snapshot was not changed |
| **Read** | Taken from the code or the documents, not run |
| **Inferred** | My judgement from the two above |

Measurements used below, all **verified** on the `one-bay-and-a-ward` example with streams drawn by `planner/stream.py`:

| Casualties | Events | Scheduler alone (s) | `run.play` in full (s) | App's `account.read` (s) |
|---:|---:|---:|---:|---:|
| 12 | 155 | 0.001 | 0.018 | 0.006 |
| 95 | 1,946 | 0.009 | 0.092 | 0.039 |
| 299 | 6,116 | 0.030 | 0.320 | 0.295 |
| 982 | 20,072 | 0.154 | 1.342 | 1.277 |
| 2,063 | 42,282 | 0.384 | 3.024 | 6.389 |

Two hundred seeded three-day streams, each drawn, played and read, took 6.6 seconds on one core.

Engine code lines by file (non-blank, non-comment; 1,216 by this count): `engine.py` 139 and `allocation.py` 45, the scheduler; `flow.py` 289 and `contract.py` 294, reading and checking the input; `readback.py` 283, the verifier; `__main__.py` 117 and `case.py` 48, the command line.

---

## 1. Is the core design the right foundation, and where does it break first?

The core is right. A step is a set of holdings, some timers and at most one request; a request is a bill that must be free all at once; the bank refuses any overdraw; the record carries its own input and route. That is a small, general resource-flow kernel, and it already produces the phenomenon the whole programme exists to show, which is a blocked chain: case 12 has a bay blocked because the ward behind it is full. A separately written arithmetic agreeing on 399 of 400 random facilities is better evidence of correctness than most simulation engines ever get.

It will not break on speed. Hundreds of runs per design cost seconds (**verified**, table above). The scheduler is a tenth of the cost of a played run; the rest is the run being executed twice, read back by the verifier, and the data tables being parsed sixteen times per run. None of that matters yet.

It breaks first at the casualty, on the first patient type or the first casualty who does not need surgery. The mechanism is `engine/contract.py`: `Person` is a fixed dataclass (`surgery`, `vent`, `critical`, `ward`, `repeat`, `pack`, `handover`), and `read_casualties` writes into code that priority is one of T1 to T3, that every casualty arrives resuscitated, that surgery lasts at least a minute, and that ventilation implies a critical care need. **Verified**: a casualty row with one extra field is refused ("unsupported ['needs_ct']"); a route `when` on a figure the dataclass lacks is refused ("No such figure of the patient: ['burns']"); a casualty with `surgery_min = 0`, which is what a patient arriving at a second node already operated on would be, is refused ("surgery needs an integer >= 1"). So patient types, interventions and the second node all stop at the same thirty lines, and all three need an engine edit, not data. The repository's own design paper saw this on 24 December (its turn "T-f", casualty fields from a table, prototyped at four lines fewer) and it was not built; the ward was built first.

It breaks second at the route, which has no choice, no race and no return. **Verified**: a step that leads back to an earlier one is refused ("The route never ends from these steps on"), so a return to theatre cannot be played, only reported as owed. **Read**: a casualty cannot ask for "a ward bed, or failing that a bay", which is HC-12's own second rung of placement, and two timers cannot race. Each casualty must match exactly one `[[level]]`, so each independent yes-or-no attribute doubles the rows: three levels today, six with "arrives resuscitated", twelve with one more.

It breaks third at naming. **Verified**: a facility with two wards is refused ("Duplicate module kind"). A pool is a field of a kind of place, not of a named place, so two of anything, and therefore two nodes in one world, cannot be said.

**Recommendation.** Make the casualty an open set of figures read from a table (id, arrival, priority, and whatever figures the tables list), with the surgical assumptions moved out of `contract.py` into `[[need]]` and `[[level]]` rows, before any further kind of place is added.

## 2. Is the route language workable as it grows?

No. It is already a programming language without tooling, and the ward route shows it. **Read**, from `data/routes/ward.toml`:

- A branch is written as arithmetic. `operate` holds both `["bay", "reserved", "first_place"]` and `["ward", "reserved", "first_place"]`; a casualty's level gives one of them a unit and the other nought, and a holding of nought is dropped. Which way a casualty goes cannot be read from the steps; it has to be worked out from the draws.
- The same branch is written a second time as `when` clauses on the timers of `admit` and `exit`, and a third time in the `[[leave]]` rows. The three must agree and nothing but the pins says they do.
- There are rules only the author knows: a pool may be given back at one step only; two steps due in one minute on one pool resolve by the alphabetical order of their names; a late pool needs step names of its own.
- The manual is a 105-line comment at the head of `data/route.toml`.
- The meaning of each route is then written again, in English, in `planner/words.py` (`BY_ROUTE["ward"]`), by hand.
- Routes for k optional kinds of place are 2^k files, and the app picks among them by set equality on the kinds a route uses.

The step table is a good compiled form. It is the wrong thing to write by hand. Look at what both routes actually say: every place goes through the same life (reserved, working, blocked, turnaround, free), and a casualty's way is a short sequence of stays: theatre for the length of surgery, then a bay until fit to step down, then the ward until fit to move, then a vehicle. The next place is reserved before the stay before it begins or ends, and the place behind is blocked until the place ahead is given. That is the source language: named pathways, one per class of casualty chosen once at the door, each an ordered list of stays with what accompanies each stay (team, ventilator, staff draw). The branch moves from inside every step to the choice of pathway, the cross product of levels disappears, and "ward, or failing that a bay" becomes an ordered list of acceptable places for one stay, which is the shape HC-12 already describes.

I would not replace the engine's interpreter. I would add a small translator from pathways of stays to today's step table, outside the scheduler, so the kernel and every pin stay as they are. A planner still writes no route (R36); the app composes pathways from the kinds of place a laydown holds, which is a far smaller problem than choosing among 2^k files.

**Recommendation.** The smallest step: write the ward route as three pathways of stays and a translator of well under a hundred lines that emits exactly today's `data/routes/ward.toml` (the plan key ignores row order, so equality is a one-line check), and have the same translator print, for each pathway, the resolved timeline of steps, holdings and timers. Do this before a third route is written by hand.

## 3. The 1,300-line ceiling and "the engine names nothing a planner names"

Both earned their keep early and both now measure the wrong thing.

What they bought: a scheduler that genuinely knows no pool or step, which is why a ward cost 24 engine lines. That is worth having, and the ceiling has not been the binding constraint; the ward landed with room to spare.

Where they distort, with evidence (**read**, counts **verified**):

- The ceiling counts the wrong lines. The scheduler is 184 of 1,216. Nearly half the engine (583 lines) reads and checks TOML. Another 165 are a command line with `resume` and `restore` verbs that no product path uses. The verifier's report (totals, intervals, waits) is read by no page of the app. Meanwhile the reader the product actually stands on, `planner/account.py` at 409 lines, sits outside the ceiling. The number protects the part that is small anyway and says nothing about the part that grows.
- HC-1 produced a schema language written in TOML. `data/facility.toml` now carries `fields = "kind places staff turnaround_min"`, `check.staff = { label, keys }`, `ratios`, `also`, `among`, and `contract.py` is a compressed interpreter for it whose functions return five-part tuples. This is more obscure than a typed description of a facility in Python would be, and it exists so that the word "ward" is not in a `.py` file.
- The names did not go away; they moved. `planner/words.py` names every pool, kind and route, and carries per-route prose. `kit.toml` carries a name map. The engine is pure and the system is not, which is fine, but it means HC-1 is a statement about one directory, not about the design.
- The rule is not measurable as written. The repository's own gate for it reports 1,667 hits against a target of nought and has never been armed. `contract.py` still names the casualty's fields, T1 to T3 and the policy flags.
- Density. The 40-line limit and the ceiling together push toward terse, clever code: `facility_rows`, `read_route` and `Catalogue.beside` are each correct and each hard to change safely.

The honest form of HC-1 is narrower and achievable: the scheduler, the bank and the route compiler name nothing; the input contract is allowed to know what a casualty is, because something must. The owner's ruling R7 is that the ceiling is not raised, and it need not be: what counts as "engine" can be re-drawn instead.

**Recommendation.** Move the command line's `resume` and `restore` verbs and the verifier's unused report out of `engine/`, state HC-1 as covering the scheduler, bank and route compiler only, and stop treating the 1,667 as a debt.

## 4. Is the boundary between engine, app and kit in the right place?

The app being four times the engine is not itself a fault; a careful interface is always bigger than a small kernel, and R32 already accepts its size. The Python coupling is clean: **verified**, `planner/run.py` is the only module that imports the engine, and it uses `engine.case` and `engine.contract` only. The real coupling is to file formats, and it is wider than the imports suggest (**read**):

- `planner/catalogue.py` reads the raw route tables (`step.hold`, `bill.units`) to work out which kinds of place a route uses, and reads the facility table's `check`, `also`, `ratios` and `among` to build its forms.
- `planner/account.py` parses the queue key as a string (`"operate/bay=1,table=1"`).
- `planner/run.py` reads `plus` from the pools table to tell beds from surge places.

These formats are the true public interface of the engine and none but the record carries a version.

Logic in the wrong layer:

1. **The reader.** `account.py`, `chain.py`, `compare.py`, `stream.py` and `run.py` import no Streamlit (**verified**: of the modules at the top of `planner/`, only `app.py` and `store.py` do). They are the analytical core of the product: the account that sums exactly, the chain behind a block, the stream generator. They live under `planner/`, tangled with `words.py` for labels, so the many-runs runner and the second node will each have to reach into the app for them.
2. **Route choice.** Which route plays a facility is decided in the app (`Catalogue.route`). The engine alone plays a ward facility by the standard route, sending ward casualties to the bay, without a word. That is the owner's open question from W1, and it is a symptom: a rule of the model lives in the interface.
3. **Three sweeps of one record.** `engine/readback.py` (the verifier), `scripts/journal.py` (the kit) and `planner/account.py` (the product) each walk the events and sum the spans, and `viewer/` is a fourth consumer kept only because the kit's tests drive it. Independence between scheduler and checker is worth one duplicate. It is not worth three.
4. **The kit reaches inside.** `scripts/selfcheck.py` imports engine internals, and the repository records that it stopped the ward turn until the owner edited it. Checks that go through the front door, input in and record out, cannot do that.

**Recommendation.** Move the pure modules out of `planner/` into one headless package that owns "play this, read that" and the choice of route, with the app importing it; no behaviour changes and the app's tests should pass untouched.

## 5. From one node to many runs, and to a second node

**Many runs.** The pieces exist and compose. `stream.draw(spec)` gives each figure its own seeded sequence, so changing one figure leaves the rest of a draw alone, and two designs can be played against identical streams; that is exactly right for comparing designs. `run.play` is a pure function of a dictionary. `account.read` returns flat rows. A study is those three in a loop over seeds, producing one long table of (design, seed, resource, state, unit-minutes) and a second of waits. **Verified**: 200 runs in 6.6 seconds. What must be settled is not code but content: which figures summarise a run, and what replaces R26's single-run judgement of "capacity exceeded", which is a provisional heuristic that a band over many streams makes unnecessary. Two cautions: the app's reader goes superlinear past about a thousand casualties (table above), and a played run pays tenfold for verification that a study does not need on every seed.

**A second node.** There are two different things this could mean, and the repository has quietly assumed the easier one.

*Feed-forward*: node 1 runs to the end, its leaving records become node 2's arrivals, node 2 runs. **Verified**: this works today in fifteen lines, with three gaps. The leaving record carries only what is still owed (`critical`, `ward`, `repeat_after_care`, `class`); priority, type and ventilation have to be joined back from node 1's input by id. Node 2 demands a surgery of at least one minute, so I had to invent one. And transit has no home: the vehicle's round trip belongs to node 1.

*Coupled*: when node 2 is full, the casualty stays at node 1, blocked, and the vehicle does not leave. This is what "overwhelmed means blocked" and "stay where they are" say, and it is the phenomenon a chain model exists to show. A feed-forward chain cannot show it: casualties would leave node 1 on time and queue at node 2's door, having been unloaded from vehicles that returned as if nothing were wrong.

The useful observation is that the engine already does the coupled case inside one facility. Theatre, bay and ward are a chain of three places with back-pressure, and case 12 holds it. A coupled chain of nodes is therefore not a second engine or a co-simulation; it is one world with one calendar, in which places belong to named nodes and the vehicle is a pool held for the transit. **Inferred**: what stands in the way is only that a pool is named by kind (`bay`) and a facility may hold one module of each kind. Every case, pin, route and table of words written from here on bakes that in a little deeper. **Verified**, for completeness: a run split at minute 2,000 and resumed gives exactly the events of the whole run, so stepping is sound; but arrivals are frozen into the plan's key, so lock-step co-simulation with injected arrivals is not available without change.

**Recommendation.** Decide now whether a full downstream node holds the casualty upstream. If it does, and I think the owner's own rulings say it does, then name places by instance rather than by kind before another route or pin is written, and treat the chain as one world.

## 6. Debt that matters and debt that does not

**Fix before building anything more.**

1. **The casualty as open figures** (section 1). It is the first break, it is already designed, and it unblocks patient types, interventions and a node that does no surgery. It also retires the `ventilated` exception.
2. **The headless package, with route choice inside it** (section 4). It is the seam for many runs and for node 2, and it closes the silent unused ward as a consequence rather than as a patch: one function either names the route that plays a facility or refuses.
3. **A source form and a printer for routes** (section 2). Before the third route. Every route written by hand in the present form is a cross product that will have to be unpicked.

**Deliberately ignore.**

1. **The purity debt**: the 1,667 hits, the unarmed ratchet, the planner's words left in `contract.py`, the unsigned field names. None of it changes a figure a planner sees.
2. **Performance**: the run executed twice, the tables parsed sixteen times, the reader's growth. Irrelevant below a thousand casualties a stream.
3. **The backlog of rules "held by no line"** in `SCALING.md` section 6, about twenty-five entries, and with it the parked turns, the `age` queue, the untested `resume` and the old viewer. Almost all concern inputs no data reaches. The one live item among them, the same-minute tie between equal casualties (the 1 in 400), needs a one-sentence ruling from the owner, not work; **read**, it currently falls to the order of casualty ids.

**Recommendation.** Take the three fixes in the order given, and add no kind of place, no page and no rule of care until the first is done.

## 7. Overall verdict, and what a competent team would have done differently

Something in between, and the two halves are distinct. As a single-node reader it is a sound small product: the kernel is correct on everything thrown at it, the account balances by construction, the app says only what the record supports, and the documents are candid to a fault about what is not established. As the first node of a larger system it is a prototype, because the casualty and the route have not yet been generalised and the only distribution anyone has seen is one run.

It is over-engineered in a specific way. The checking apparatus (`scripts/`, `tests/`, a 1,794-line digest of reviewer findings, 42 rulings, a debt list of some thirty entries) outweighs the engine about two to one, and much of it defends properties, such as which words appear in which file, that are not the product. The repository's own first rule says process may bound claims and must not generate work; by weight, it has come close to that line, and the plan's next entry being a parked turn is the visible sign.

A competent team given the same eight days would, I think, have differed in four ways:

1. **Fixed the two contracts first**: what a casualty is and what the record is, each as a typed, versioned description, rather than discovering them through refusals and writing a schema interpreter in TOML.
2. **Built the many-runs loop in the first week.** The planner's real question is the band of casualty rate at which a laydown stops coping. Everything for that loop exists and it runs in seconds; instead about 5,000 lines went on reading one run beautifully, and the one judgement the app makes of a run (R26) is a heuristic that a distribution would replace.
3. **Written routes as pathways from the start**, keeping the step table as the compiled form.
4. **Spent a fifth as much on rules and far more on one independent oracle.** The separately written arithmetic over 400 random facilities, done today, is worth more than the mutation findings put together, and it came last.

What they would not have done better is the discipline about claims: nothing clinical, nothing chosen for the planner, every figure traced to the record. That part is right and should not be traded away for speed.

**Recommendation.** Treat the single-node reader as finished, and spend the next stretch on the casualty, the headless package and a first band over many streams, in that order, before any second node.
