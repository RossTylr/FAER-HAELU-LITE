# HAELU-lite: data science and operational research review

*Zoomed-out review with fresh eyes, 29 December 2026. Snapshot of HEAD read at `/home/claude/fin/r`; all experiments run
on a copy, `/home/claude/fin/w_ds`. Every figure below is synthetic model output from that copy and is traced to a
script in `review_ds/` (listed at the end). Where a statement is my judgement and not a computed result, it says so.*

## Verdict

The engine is a correct, deterministic, trace-driven queueing network with blocking, and on the degenerate cases
where queueing theory gives an exact answer it reproduces that answer within sampling error. What it cannot yet do
is support the sentence a planner most wants to say: "this laydown copes with N casualties a day". One run of one
seeded stream is one draw from a wide distribution: for the app's own example specification (4 a day for 3 days)
the casualty-minutes waited range over a factor of 36 to 170 between the 5th and 95th percentile of seeds, and the
"capacity exceeded" verdict comes out both ways for every laydown tested. Comparisons on the same stream are far
more robust than single figures, and for nested laydowns (the same facility with one more of something) the sign of
the difference is nearly always stable; for laydowns of different shape it is not (the app's own seed 18 sits in a
16% minority). The R26 rule is not a sound test: it flags a quarter of comfortably sub-saturated runs, the rate of
false flags does not fall as the list gets longer, and it reverses as the arrival rate rises in a third of seeds.
The remedy is modest and already planned: many streams per design, paired across laydowns, reported as a band. That
is the first step, and nothing else should come before it.

---

## 1. Conceptual validity

**What kind of model it is.** In OR terms HAELU-lite is a deterministic, trace-driven, multi-resource queueing
network with simultaneous resource possession (a casualty needs table, team, bay and perhaps a ventilator together),
blocking after service (a casualty fit to move holds its place until a vehicle or ward bed is free), advance
reservation of the downstream place, and non-pre-emptive priority with first-come-first-served order inside each
priority. All randomness is in the input trace; the engine adds none. That is a respectable and well-understood
class. It is the right class for "where does this laydown block, and why", and the event record makes every figure
auditable, which most simulation tools cannot claim.

**What determines capacity in the model.** One fact shapes everything else: with `send_on_when_fit = true` a
casualty's stay is set by the facility's `fit_to_move_min` (240, marked P), not by the casualty's own
`critical_care_need_min` or `ward_need_min` (5,760 and 8,640, marked M). The bay cycle is therefore surgery + 240 +
packaging + handover + turnaround: 480, 360 or 450 minutes for the three example kinds, mean 430, coefficient of
variation 0.12 (`e1.out`). The one-bay facility saturates at 3.35 casualties a day and the two-bay facility at 6.39
(`e3.out`; 1,440 / 430 = 3.35). So the capacity the model reports rests almost entirely on planner placeholders,
and on evacuation always being accepted downstream. The sourced figures barely enter.

**The structural assumptions, ranked by how much they limit conclusions.** "Optimistic" means the model shows the
facility coping better than it would if the assumption were relaxed.

| Assumption | Direction for capacity | How much it could matter | In a comparison of two laydowns |
|---|---|---|---|
| Arrivals are a steady Poisson stream; no clustering | Optimistic | Large. At the same mean rate, batches of mean size 2 raised waited minutes per casualty 2.8 times and batches of mean 4 raised them 4.9 times (two bays, 4 a day, 200 seeds; `e4.out`) | Does not wash out: clustering punishes small buffers more than large ones, so it can change which laydown looks better |
| Stay is a fixed facility figure (fit-to-move, step-down), the same for every casualty | Optimistic, and the level is set by a placeholder | Dominant. Halving or doubling fit-to-move changed waited minutes per casualty from 186 to 89 or 897 (two bays; `e7.out`). Variation about the mean adds less: spreading the stay uniformly over 0 to 420 minutes at the same mean raised waits 16% (`e1.out`); by the Pollaczek-Khinchine formula a single server with a coefficient of variation of 1 would wait twice as long as with fixed service at the same load (judgement: real lengths of stay are usually nearer 1 than 0.12; a source would be needed) | The level largely washes out for nested laydowns. The ranking of two bays against bay + ward held in 94% or more of seeds under every change except fit-to-move doubled (74%) |
| Staff never limit (R18) | Optimistic | Not measurable inside the model, by construction. But the bay + ward example has one nurse and drew beyond that in 99% to 100% of runs (`e5.out`) | Does not wash out between a laydown with a ward and one without: the ward's nursing comes from the critical care nurses, who are not there |
| Evacuation is always accepted; nothing downstream is ever full | Optimistic | Unbounded in principle. Inside the model only vehicles limit leaving | Washes out if both laydowns evacuate alike |
| No balking, diversion or deterioration; the queue grows without limit | Neither: it is where the model stops meaning anything | Past saturation every figure is a function of how long the list is. One bay at 4 a day: median 8,509 casualty-minutes waited over 3 days and 78,926 over 10 (`e2.out`) | Does not wash out past saturation. This is why "valid up to saturation" must be enforced, not merely printed |
| Durations fixed per casualty (no variation within a run beyond what the list carries) | Mildly optimistic | Small here. Drawing surgery uniformly with the same means raised waits 15% (182 to 208, standard errors 7 and 9; `e1.out`) | Mostly washes out |
| One casualty per vehicle trip | Conservative | Nil with two ambulances at a 180-minute round trip; with one ambulance waits rose 25% and 1,016 unit-minutes of blocking appeared (`e1.out`). Doubling the round trip took ward-laydown blocking from 159 to 827 (`e7.out`) | Washes out unless the laydowns differ in vehicles |
| Priority then time of asking; no pre-emption; no hold-back; reservations stand | Neutral for throughput; moves waiting between priorities | Verified against Cobham's formula (section 6). A side effect: greedy non-idling rules with reservations are not monotone. Adding a surge place made a figure worse on the same stream in 0.5% to 4.5% of seeds; adding a ward to one bay lengthened the run in 7.5% (`e2.out`) | Matters at the margin: a single paired run can show more capacity doing worse, and that is the scheduling rule, not a bug |
| The facility starts empty and the run goes on until it drains | Optimistic for short lists | Whole-run figures mix an empty start, the arrival window and the drain. With 12 casualties most of the run is start and drain | Washes out in paired comparison |

**For a planner comparing two laydowns** the assumptions that matter are clustering, staff, and anything that
differs in kind between the two (a ward against a second bay). The level of fit-to-move, fixed surgery times and the
empty start largely cancel when the same list is played against both.

---

## 2. Single-run fragility

**Method.** The app's generator (`planner/stream.py`) and the app's own example specification
(`planner/examples/three-days-seed-18.toml`: 4 a day, 3 days, T1:T2 = 2:1, three kinds equally weighted), seeds 1 to
200. Four laydowns: one bay (`designs/one-bay.toml`), two bays (`designs/two-bays.toml`), one bay and a ward with one
bed, and the same with one surge place (`planner/examples/one-bay-and-a-ward.toml`). Each run is read exactly as
the app reads it (`planner.account.read`). Repeated at 10 days. Script: `e2_fragility.py`; output `e2.out`; every run
in `e2_runs.csv`.

**Spread of the headline figures, 3 days at 4 a day, 200 seeds (5th percentile / median / 95th percentile).**

| Laydown | Casualties drawn | Run end (min) | Waited (casualty-min) | Blocked (unit-min) | Free but wanted (unit-min, summed) | Peak nurses | "Capacity exceeded" |
|---|---|---|---|---|---|---|---|
| One bay | 7 / 12 / 17 | 4,555 / 5,830 / 7,956 | 879 / 8,509 / 31,633 | 0 / 0 / 0 | 1,542 / 6,839 / 13,035 | 1 | 45% of seeds |
| Two bays | 7 / 12 / 17 | 3,976 / 4,712 / 5,300 | 41 / 1,339 / 6,401 | 0 / 0 / 0 | 63 / 1,486 / 4,014 | 2 | 15.5% |
| Bay + ward, 1 bed | 7 / 12 / 17 | 4,316 / 5,258 / 6,870 | 328 / 3,879 / 18,350 | 0 / 300 / 1,110 | 474 / 3,894 / 9,386 | 2 (1 present) | 33% |
| Bay + ward, 1 bed + 1 surge | 7 / 12 / 17 | 4,181 / 5,036 / 6,424 | 77 / 2,315 / 13,327 | 0 / 0 / 269 | 141 / 2,707 / 7,761 | 2 to 3 (1 present) | 28.5% |

In 26.5% of seeds the draw gave fewer than ten casualties and the app says "too short to judge". Among the runs long
enough to judge, the verdict was "exceeded" in 61%, 21%, 45% and 39% respectively.

**What this means for one run.**

- Waited casualty-minutes span a factor of 36 (one bay) to 174 (bay + ward with surge) between the 5th and 95th
  percentile; the interquartile range alone is a factor of 4 to 5. At 10 days the 5th-to-95th factor is still 7 to
  12. Run end is the steadiest figure (coefficient of variation 0.09 to 0.19) and is the least informative.
- The app's example, seed 18, is a mild draw: its waited figure lies at the 39th, 14th, 26th and 8th percentile of
  the four distributions.
- **The verdict.** Two planners who drew different seeds for the same laydown and the same specification would be
  told opposite things about "capacity exceeded" with probability 49% (one bay), 26% (two bays), 44% and 41% (the
  ward laydowns) at 3 days, and 39%, 42%, 50% and 49% at 10 days. For three of the four laydowns the verdict is
  close to a coin toss.

**How often "A beats B" flips.** "Paired" is what the Compare page does: one list played against both. "Unpaired"
is what happens if the two laydowns are read on different draws of the same specification.

| Comparison (figure: casualty-minutes waited) | Paired, 3 days: second lower / same / higher | Paired, 10 days | Unpaired: wrong sign, 3 days | Unpaired, 10 days |
|---|---|---|---|---|
| Two bays against one bay (nested) | 100% / 0 / 0 | 100% / 0 / 0 | 13.6% | 0.8% |
| 1 bed + 1 surge against 1 bed (nested) | 89% / 11% / 0 | 100% / 0 / 0 | 37.4% | 29.6% |
| Bay + ward with surge against two bays (different shape) | 16% / 5% / 79% | 0.5% / 0 / 99.5% | 36.0% | 17.9% |
| Bay + ward, 1 bed, against one bay | 97.5% / 0.5% / 2% | 100% / 0 / 0 | 33.2% | 18.0% |

Other figures flip more than waiting does. For the surge place against none, at 3 days: blocked unit-minutes lower
in 75.5%, the same in 22%, higher in 2.5%; free but wanted higher in 4.5%; run end the same in 36%. The verdict is
the least stable: on the same stream the laydown with more capacity was flagged "exceeded" while the one with less
was not in 0.5% (two bays against one), 4.5% (surge against none) and 2% of seeds.

**Reading.** Computed: on a shared stream, a nested comparison keeps its sign on waited minutes in 89% to 100% of
seeds, and never reverses outright; the size of the difference still varies by a factor of about 40 (two bays less
one bay: 5th to 95th percentile −25,636 to −660). A comparison between laydowns of different shape flips in about
one seed in six at 3 days, and seed 18 is one of them: on the app's own example the bay + ward laydown waits 253
casualty-minutes against 283 for two bays, while across 200 seeds two bays waits less in 79% and the median
difference is 814 the other way. Judgement: the Compare page's refusal to compare runs on different lists is the
single most valuable statistical decision in the app and should be kept; a single paired run is adequate to say
"more of the same thing waits less" and inadequate to rank two different designs.

![Spread of one run's figures over 200 seeds](ds_fig1.png)

*Figure 1 (`ds_fig1.png`, from `e2_fragility.py`). Synthetic model output. Left and centre: casualty-minutes waited
and minutes from the last arrival to the run's end, for four laydowns over 200 seeds; the triangle is seed 18. Right:
the paired difference in waited minutes, bay + ward with surge less two bays, seed by seed.*

---

## 3. The capacity-exceeded rule (R26)

**As implemented** (`planner/account.py`, `Reading.queue` and `Reading.exceeded`). Let *half* be the whole-number
midpoint of the first and last arrival minutes and *last* the last arrival minute. Count the casualties waiting in
any request (a) at *half*, after everything the record writes in that minute, and (b) just before *last*. The run
is "capacity exceeded" if and only if it drained, the list has ten or more casualties, and (b) is strictly greater
than (a). It is then marked exceeded from the end of the last interval, beginning before *last*, in which nobody
was waiting (minute 0 if there is none). Two snapshots of an integer-valued queue decide it.

**Across rates** (`e3_r26.py`, `e3b_band.py`; 10 days, 100 seeds per rate; ρ is the rate over the laydown's
saturation throughput, measured by feeding it 120 a day).

| Laydown | Rate a day | ρ | R26 flagged (95% interval) | Realised load > 1 | Most waiting at once, 5th / median / 95th |
|---|---|---|---|---|---|
| One bay | 1 | 0.30 | 0.05 (0.02 to 0.11) | 0.00 | 0 / 1 / 3 |
| | 2 | 0.60 | 0.19 (0.13 to 0.28) | 0.01 | 1 / 3 / 5 |
| | 3 | 0.89 | 0.37 (0.28 to 0.47) | 0.44 | 2 / 5 / 10 |
| | 4 | 1.19 | 0.71 (0.61 to 0.79) | 0.95 | 5 / 10 / 19 |
| | 5 | 1.49 | 0.94 (0.88 to 0.97) | 0.99 | 10 / 19 / 28 |
| | 8 | 2.39 | 1.00 | 1.00 | 33 / 48 / 62 |
| Two bays | 2 | 0.31 | 0.07 (0.03 to 0.14) | 0.00 | 1 / 2 / 3 |
| | 4 | 0.63 | 0.25 (0.18 to 0.34) | 0.00 | 2 / 4 / 6 |
| | 5 | 0.78 | 0.34 (0.25 to 0.44) | 0.00 | 3 / 5 / 9 |
| | 6 | 0.94 | 0.54 (0.44 to 0.63) | 0.35 | 4 / 8 / 14 |
| | 7 | 1.10 | 0.67 (0.57 to 0.75) | 0.76 | 6 / 12 / 23 |
| | 8 | 1.25 | 0.89 (0.81 to 0.94) | 0.95 | 8 / 21 / 33 |
| | 10 | 1.57 | 1.00 | 1.00 | 23 / 40 / 53 |

**Does it behave monotonically?** On average, yes: the share flagged rises with the rate. Run by run, no. The
generator scales one seed's gaps by the rate, so a seed can be followed up the rates: the verdict went from
"exceeded" back to "not exceeded" at a higher rate in 26% of seeds for one bay and 35% for two bays.

**False positives.** Against ρ < 1, R26 flagged 21.4% of runs. They are not marginal cases: of 102 flagged runs
with ρ below 0.8, the midpoint count was nought in 85%, the difference was exactly one casualty in 52%, and no more
than two were waiting at the last arrival in 72%. One casualty waiting at an arbitrary instant is ordinary queueing,
not a facility outrun. Worse, the false-positive rate does not fall with a longer list, as a sound test's would:
two bays at 4 a day (ρ 0.63) were flagged in 25%, 25%, 27% and 37% of runs at 5, 10, 30 and 75 days. The status
line then says "arrivals outran the facility", which at ρ 0.63 is untrue.

**False negatives.** Against ρ > 1, R26 missed 10.2%: 29% at ρ 1.19 and 33% at ρ 1.10. In the 49 missed runs
with ρ above 1.1 the median counts were 9 waiting at the midpoint and 6 at the last arrival, with a median of 10
waiting at the peak: a large queue that happened to be lower at the second snapshot.

**A better single-run diagnostic.** I would not look for a cleverer verdict; I would replace the verdict with three
facts, none of which is a test.

1. **Realised offered load, by resource that limits**: the unit-minutes the list brought (held, less blocked)
   divided by units × minutes from first to last arrival. It depends only on the list and the laydown, not on how
   the queue happened to move, so it is monotone in the rate (no seed reversed; `e3.out`) and needs no threshold to
   be true. "This list brought 1.27 bays' worth of work to one bay" is a statement of arithmetic. As a classifier
   against ρ > 1 it erred in 8.9% and 4.4% of runs, all near ρ = 1, where the list drawn really did differ from the
   rate asked. Caveat: it is computed per resource and misses coupling between resources (two bays saturate at 6.39
   a day, not the 6.70 the bay alone would give).
2. **Most casualties waiting at once, and the time-averaged number waiting in each half of the arrival window.**
   The second, used as a rule, is no better than R26 below saturation (20.3% flagged) though better above (2.6%
   missed); it is worth showing, not worth ruling on.
3. **Minutes from the last arrival to the run's end**, against the same for a list that never waits.

Judgement: if a one-run status word must remain, tie it to the first fact ("this list brought more work than the
bays could do while it was arriving") and drop "from minute N", which is the least stable part of the rule.

**What the multi-run band should report.** For each laydown, a grid of rates; at each rate the same N seeds for
every laydown, so that differences are paired. Report, by rate: the share of streams whose realised load exceeded
1, with a Wilson interval; and the 5th, 50th and 95th percentile of a queue figure the planner can picture (most
waiting at once; minutes to clear after the last arrival). The band is the range of rates between "one stream in
ten" and "nine in ten". From the table above that is roughly 2.5 to 4 a day for one bay and 5.5 to 8 for two, on
these placeholder figures. N of 200 gives an interval of about ±0.07 on a share near one half, which is enough;
100 gives ±0.10. Word it as counts of synthetic streams ("of 200 lists drawn at 6 a day, 70 brought more work than
the bays could do") and never as a probability that something will happen. State the list length with every band:
below saturation the figures settle as the list lengthens, above it they grow with it.

---

## 4. The arrival process

**What it generates** (`planner/stream.py`, `arrivals`; checked in `e4_arrivals.py`). Gaps are exponential with mean
1,440 / per_day minutes, cut to whole minutes, until the days asked for are over: a homogeneous Poisson process.
Confirmed: over 12,000 seeds the count for "4 a day for 3 days" has mean 11.98 and variance 12.11, daily counts have
an index of dispersion of 1.00, and 20,059 gaps from one long draw have coefficient of variation 0.99, lag-one
correlation 0.01 and pass a Kolmogorov-Smirnov test against the exponential (p = 0.58). Kind and priority are drawn
independently of each other and of time. Each field has its own random sequence, so changing one figure leaves the
rest of the draw alone: that is sound practice for paired comparison and deserves to be kept.

Two consequences a planner may not expect. The number of casualties is itself random: asking for 12 gives 7 to 18
(5th to 95th percentile), and 24% of such draws fall under the ten that R26 needs. And priority is independent of
kind, so a T1 limb wound and a T2 ventilated polytrauma are as likely as their weights make them.

**Is it defensible?** As a null model, yes: Poisson is the standard assumption for independent arrivals and the
right place to start. As a picture of military casualty flow, no, and the model should not be read as one. Casualties
from one incident arrive together; rates follow the tempo of operations; lulls are long. I cite no figures for this:
a claim about real clustering needs a source, and none is in the repository. What can be computed is the model's
sensitivity to it: at the same mean rate, batches of mean size 2 multiplied waited minutes per casualty by 2.8 and
batches of mean 4 by 4.9, and raised the R26 flag from 30% to 48% and 68% of runs (two bays, 4 a day, 10 days, 200
seeds; `e4.out`; the batch generator is mine, for sizing only). A Poisson stream is therefore the kindest stream a
facility can be given at that rate, and every capacity figure drawn from it is an upper bound on coping.

**Minimal additions** (all as planner's assumptions, labelled P; none claims realism):

1. A rate that differs by period: a short table of "from day, casualties a day". Still Poisson within a period.
2. Batches: incidents arrive as now, each bringing a number of casualties drawn from a planner-set range, within a
   planner-set number of minutes.
3. The option of an exact count (the asked number, placed at uniform random minutes), so that a comparison of rates
   is not also a comparison of counts.
4. Priority weights by kind, since the level of care and the priority are plainly related even though they are
   different things.
5. Beside every drawn list, the dispersion of its daily counts, so that a reader can see how bunched it is.

---

## 5. The accounting

The account is internally sound: for each resource the states sum to units × run length, and the reader refuses a
record that does not balance. The questions are of interpretation (`e5_accounting.py`, `e5.out`).

| Statistic | Well-defined? | Problem | What I would do |
|---|---|---|---|
| Unit-minutes by state | Yes | None. It is the firmest thing the app prints | Keep |
| "Held for the largest part of the run" and any share of the whole run | Defined, but the denominator is not the facility's | The run ends when the last vehicle returns. Same list, same bay minutes (5,010), same waits: the bay's share is 0.551, 0.492 or 0.431 as the round trip goes from 180 to 720 to 1,440 minutes. Between first and last arrival it is 0.588 in all three | Give shares over the arrival window (first to last arrival), or call it "share of the whole run including the empty start and the drain" |
| Waited casualty-minutes, in all | Yes | It counts only queueing for a request. A casualty who is fit to step down or leave and cannot is not "waiting": that time is blocked unit-minutes on the place. For the one-bed ward this is a median 4.6% of all delay, up to 10.7% | Say so beside the figure, or print "delayed in place" beside "waited" |
| Waited "short of" each resource | Yes | The parts overlap and sum to more than the whole: seed 18, one bay, 6,346 in all; short of bay 6,346, table 1,910, team 1,490 (sum 9,746). The table and team figures are an echo of the bay | Keep, with "these overlap" in the label; or show only the first cause |
| Free but wanted | Defined; within a resource not double counted | It is nearly a restatement of waiting: rank correlation with waited minutes 0.84 to 0.95 across seeds. A sum over resources counts one waiting casualty once per resource (table 2,396 + team 2,636 + ventilator 362). Its real content is the *which*: "the table stood free because the bay was short" | Keep per resource with its cause; never sum; name it for what it shows, for example "idle for want of a bay" |
| "Blocked most" across resources | Yes | Compares pools of different size in unit-minutes; the page already says so | Keep the caveat |
| Staff shortfall and peak | Yes | "Present" for nurses is the critical care module's nurses only, and the ward draws on them. Every bay + ward run was short (99% to 100%), by a median of 0.05 nurses averaged over the run, peaking at 2 to 3 against 1 present. The average hides the peak | Lead with the peak against those present and the minutes spent above; and say on the Compare page that a laydown with a ward and no more nurses is not like for like |
| "Capacity exceeded from minute N" | Defined | See section 3 | Replace |
| Whole-run totals for lists of different length | Yes | Past saturation they grow with the list, so two runs of different length cannot be set side by side | Per casualty, and per day of arrivals, beside the totals |

---

## 6. Validation and credibility

**What validation can mean here.** With no data and no outcome claims, it cannot mean agreement with reality. It
can mean four things, in descending order of strength: the code does what the rules say (verification); the model
agrees with theory where theory is exact; the model behaves sensibly at the extremes; and planners who know such
facilities recognise the behaviour and accept the assumptions (face validity). Operational validity against an
exercise or real flow is absent and should be said to be absent, as the README does.

**Comparison with analytic results, done here** (`e6_analytic.py`, `e6.out`). A one-bay facility with ample
vehicles is a single server whose service time is surgery + 240 + packaging + handover + 30.

| Case | Theory: mean wait (min) | Engine (standard error) | Ratio |
|---|---|---|---|
| D/D/1, arrivals every 400 or 360, service 360 | 0 for all | 0 for all 40 casualties | exact |
| D/D/1, arrivals every 300, service 360 | 60 × (i − 1) for the i-th | equal for all 40 | exact |
| M/D/1, ρ 0.25 | 60.0 | 59.1 (2.9) | 0.98 |
| M/D/1, ρ 0.50 | 180.0 | 174.1 (6.6) | 0.97 |
| M/D/1, ρ 0.75 | 540.0 | 520.0 (28.8) | 0.96 |
| M/G/1, service uniform 330 to 870, ρ 0.42 | 228.8 | 229.1 (11.8) | 1.00 |
| M/G/1, same, ρ 0.83 | 1,601.6 | 1,629.9 (112.9) | 1.02 |
| M/D/1, two priorities, no pre-emption, ρ 0.50: T1 / T2 | 135.0 / 270.0 | 135.4 (4.4) / 252.2 (13.6) | 1.00 / 0.93 |
| Same, ρ 0.75: T1 / T2 | 270.0 / 1,080.0 | 269.9 (8.1) / 1,015.4 (73.7) | 1.00 / 0.94 |

Forty replications of 150 days each, the first 30 casualties discarded. Every result is within two standard errors
of theory; the small shortfall at higher load is what a finite run started empty should show. The priority rule
reproduces Cobham's formula. Together with the checks already made (determinism, conservation, hand arithmetic,
the 400 ward facilities), this is good evidence that the engine computes what it says it computes.

**A proportionate plan.**

1. *Verification* is largely done. Add the analytic cases above as standing comparisons, and one multi-server case
   (two bays with fixed service against an M/D/2 approximation or a separately written simulator).
2. *Extreme conditions.* Nought arrivals; all in one minute; a rate far above saturation (throughput should equal
   1,440 / cycle: it does, 3.35 for one bay); one resource made effectively infinite in turn (the bottleneck should
   move to the next); every turnaround set to its least. Each has an answer known in advance.
3. *Monotonicity, stated honestly.* More capacity should not make waits worse. It mostly does not, but section 2
   shows exceptions of 0.5% to 7.5% that arise from the no-hold-back and reservation rules. These should be
   documented as a property of the rules, with one worked example, so a planner who meets one is not misled.
4. *Sensitivity to the P and N figures* (`e7_sensitivity.py`). One at a time, halved and doubled, two bays, 4 a day:

   | Figure | Waited per casualty, halved / baseline / doubled |
   |---|---|
   | Fit to move, 240 | 89 / 186 / 897 |
   | Bay turnaround, 30 | 171 / 186 / 225 |
   | Theatre turnaround, 30 | 182 / 186 / 198 |
   | Vehicle round trip, 180 | 186 / 186 / 194 |
   | Ward step-down, 240 (bay + ward laydown) | 324 / 507 / 1,101 |

   Fit-to-move and step-down carry the result; the rest are second order at these values. Those two figures are the
   ones for which a source, or a planner's stated range, is worth the most.
5. *Face validity.* Walk two or three planners and a clinician through one lane chart and one block chain and ask
   one question: "is this how it would jam?" Record what they reject. The assumptions most likely to be rejected,
   in my judgement, are the fixed 240-minute stay, staff never limiting, and evacuation always accepted.
6. *An assumptions register*: each structural assumption of section 1, its direction, and its M, N or P mark, in
   one page a reader of any output can reach.

**What may be claimed today.** A paragraph a planner could put in a brief:

> HAELU-lite is a deterministic flow model of one treatment facility of the planner's own design. For a given list
> of casualties and a given laydown it shows, minute by minute and reproducibly, which resource each casualty
> waited for and which places stood blocked or idle and why; its arithmetic has been checked against hand cases and
> against standard queueing results. Played against the same list, it shows the direction of the difference between
> two laydowns that differ by more or less of one thing, and where the constraint moves. It does not give the
> casualty rate a laydown can sustain: a single list is one draw, and on the present evidence the size of any
> figure, and the "capacity exceeded" line, change materially from one draw to the next. Arrivals are modelled as a
> steady random stream without surges, lengths of stay are planner's placeholders, staff are counted but never
> limit, and evacuation is always accepted; each of these flatters the facility. Every figure is synthetic model
> output. The model says nothing about what happens to patients and is not a forecast.

**Not defensible today:** any capacity number or rate ("copes with 4 a day"); the "capacity exceeded" verdict as a
finding about a laydown; a ranking of two laydowns of different shape from one run; the size of a difference as
opposed to its sign; any staff requirement beyond "the model drew more than were present"; anything beyond
saturation; and anything about casualty flow in a real operation.

---

## 7. What next

Ranked by decision value for a planner, with my judgement of each.

| Rank | Step | Why |
|---|---|---|
| 1 | **Many streams per design, paired across designs, with a band** | It converts every figure from an anecdote into a distribution, makes the capacity question answerable, and retires R26. It needs no engine change: the experiments in this review are that runner in miniature, at 0.04 seconds a run. Everything below depends on it, since no later feature can be judged from single runs |
| 2 | **Sensitivity sweeps on one figure or one resource** | The same runner with one figure varied. Fit-to-move moves waits by a factor of ten across its plausible range; a planner should see that before trusting any level. Cheap once step 1 exists |
| 3 | **Arrival clustering in the generator** (section 4) | The largest optimism measured here, a factor of 3 to 5, and it changes which laydown looks better. A small change to `planner/stream.py`, wholly outside the engine |
| 4 | **Stay that varies by casualty** (stochastic or per-kind durations in place of one facility figure) | Removes the largest placeholder's grip and brings the sourced need figures into play. Second-order for variation alone (about 15% here) but first-order for the mean. Wants an engine turn and a ruling on how need and fit-to-move relate |
| 5 | **Patient types** | Valuable only as far as types differ in what they hold and for how long, which the kinds in a stream already express. Do after 4, of which it is largely a consequence |
| 6 | **Interventions** | Hard to keep on the flow side of the line against outcome claims; low value until the flow figures are trustworthy |
| 7 | **A second node** | Not yet. It multiplies every unvalidated assumption, introduces blocking between nodes (which ends "evacuation always accepted" and changes what capacity means), and cannot be read from single runs at all |

**Do first:** many streams per design with a band, paired. **Do not do yet:** a second node. Staff that limit, which
the owner has already parked, is rightly parked: it is the assumption most likely to be challenged, but it cannot be
judged until step 1 exists to show what it changes.

---

## Scripts and outputs

All in `/home/claude/fin/w_ds/review_ds/`. Each `.out` file is the printed output of the script of the same stem.

| Script | Section | What it does | Outputs |
|---|---|---|---|
| `common.py` | all | Driver: loads a laydown, draws a stream with `planner.stream.draw`, plays it with `planner.run.play`, reads it with `planner.account.read`, and extracts the app's headline figures | |
| `e1_assumptions.py` | 1 | Surgery and stay variation at fixed means; 1, 2 and 4 ambulances | `e1.out`, `e1_assumptions.csv` |
| `e2_fragility.py` | 2 | 200 seeds × 4 laydowns × 3 and 10 days; spread, paired and unpaired flips, the figure | `e2.out`, `e2_runs.csv`, `e2_flips_3d.csv`, `e2_flips_10d.csv`, `/home/claude/fin/out/ds_fig1.png` |
| `e3_r26.py` | 3 | Saturation throughput; R26 and two alternatives across rates; list length | `e3.out`, `e3_rates.csv`, `e3_length.csv` |
| `e3b_band.py` | 3 | Band statistics with Wilson intervals; pattern of R26's errors | `e3b.out` |
| `e4_arrivals.py` | 4 | Tests the generator against a Poisson process; clustered arrivals at the same mean rate | `e4.out` |
| `e5_accounting.py` | 5 | Shares against run end; overlapping sums; delay outside "waited"; staff shortfall | `e5.out` |
| `e6_analytic.py` | 6 | D/D/1, M/D/1, M/G/1 and two-priority M/D/1 against theory | `e6.out` |
| `e7_sensitivity.py` | 1, 6 | Facility figures halved and doubled, 100 seeds; whether a ranking survives | `e7.out`, `e7_sensitivity.csv` |

**Limits of this review.** One stream specification and its placeholder figures; four laydowns; 100 to 200 seeds per
cell, so shares carry intervals of about ±0.07 to ±0.10. In the first 2,000 seeds the count of arrivals departed
from a Poisson distribution at p = 0.005; the next 10,000 did not (p = 0.44), and I read the first as chance. The
clustered-arrival generator and the stay-variation emulation are mine and exist only to size an effect. The `r/`
snapshot was not altered.
