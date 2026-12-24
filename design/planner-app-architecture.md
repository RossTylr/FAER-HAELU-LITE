# HAELU-lite planner app: application architecture and feasibility

**Status:** design plus a working spike, 24 December 2026. Written with fresh eyes from the repository alone.
**Scope:** the Streamlit application outside `engine/`. Nothing here asks for a change to `scripts/` or the evaluator.
**Evidence:** `/home/claude/design/app/spike/` runs on today's engine, unedited. Result: `105 passed in 3.57s`.

Statements are marked **[verified]** where the spike or a command proved them, and **[inferred]** where they rest on
reading code or on library knowledge that was not exercised.

---

## The short version

Three registers, as the owner prefers.

**Plain.** The engine already does the hard part. Given a case as a Python dict it returns a complete run record in
a few milliseconds, and the record alone is enough to say where every resource's time went and why anything waited.
The app is therefore a thin shell: edit a dict, run, read the record, compare two records. No subprocess and no
engine growth are needed for the first four slices.

**Working.** One new package beside `viewer/`, with pure modules (design, TOML, run, account, charts, stream,
messages) and thin Streamlit pages. The design model is the engine's own input shape, held as plain dicts, and the
editor's forms are generated from `data/facility.toml`, the same table the engine validates against. When the engine
is opened to any laydown, the forms follow the table rather than the code.

**Precise.** Cache key is `engine.contract.resolve(raw).key()`, which already digests the input and every data table,
joined with a hash of the engine source. The account (ledger) is a sweep over the record's `changes`; its identity
`sum(states) == capacity x until` holds on all 41 pinned cases and equals `engine.readback`'s own totals. Two real
limits exist and both are outside the app: the engine reads its data tables from fixed paths (so a route or kind
catalogue cannot differ between two designs in one process), and the identity as written will not survive ruling R18
for staff pools without a seventh column.

---

## a. Assessment of `viewer/app.py` and `viewer/gantt.py` today

### Verdict

Keep `viewer/` exactly as it is and build the planner app beside it. `tests/test_kit.py` drives `viewer/app.py`
through `AppTest` by widget key (`journal_pick`, lines 541 to 548) and compares it with `viewer/page.py`; that test
belongs to the frozen kit. The viewer is a record reader with a plan overlay, which is a different job from a design
bench, and it should not be stretched into one.

### What to keep (as ideas or by import)

| Thing | Where | Why |
|---|---|---|
| The disclaimer caption | `app.py:48-51` | Correct wording for HC-6. Reuse verbatim on every page. |
| Locked, pending and "cut" banners, with who waits on whom | `app.py:94-106`, `page.lock_chain` | The right behaviour; the chain text is already shared by both viewers. |
| `gantt.py` being pure (rows in, figure out, no Streamlit) | `gantt.py:1-2` | The right boundary. Keep the boundary, replace the body. |
| `time_account_bars` | `gantt.py:89-112` | Sound stacked-share chart. Needs patterns and a "short" segment later. |
| `page_template.html` | whole file | The best chart in the repository (see section e). Keep as the export. |
| Palette and mono font | `gantt.py:9-17` | Matches the owner's ledger style. |

### What to throw away (for the new app)

- The top-level script shape. `app.py` is 176 lines of module-level code with no function a test can call; the only
  way to test it is a full `AppTest` run.
- The file-centred flow (upload or pick a saved record, then pick a hand case to overlay). The planner flow is
  design, stream, run, read, compare.
- The dependency on `scripts/journal.py`. The app must not import the evaluator's kit: it is frozen, it is the
  review, and its module names collide (see defect 2).

### Concrete defects

1. **`app.py:2` against `app.py:69-70`.** The docstring says the viewer "never changes a file"; an upload is written
   to `viewer/.uploaded.json`. The path is shared by every browser session, so two sessions overwrite each other.
2. **`app.py:20-22`.** `sys.path.insert(0, scripts)` puts `scripts/ledger.py` and `scripts/journal.py` at the front
   of the import path. **[verified]** In the spike, a module named `ledger` was silently shadowed by
   `scripts/ledger.py` the moment `scripts/` went on the path. No app module may be called `ledger`, `journal`,
   `gates`, `evaluate` or `next`.
3. **`app.py:44`.** `open()` without close, at import, on every rerun; `kit.toml` is the evaluator's settings file.
4. **`app.py:75`.** The empty-state hint tells the reader to run `reference/standin/run_case.py`. AGENTS.md says
   `reference/` is "Not product. Never imported." The real command is `python3 -m engine.case`.
5. **`app.py:41`.** The fallback branch of `frame()` drops `key`, so tables lose identity on older Streamlit.
6. **No caching anywhere.** Every widget change re-reads the record and recomputes intervals, waits and shares.
7. **`gantt.py:45` and `:64`.** One Plotly trace per row. **[verified]** On a 300-casualty run (3,948 holdings) the
   existing `super_gantt` produces 3,948 traces and 1.45 MB of JSON in 1.3 s on the server alone; the same bars as
   one trace per state are 5 traces, 0.15 MB, 0.04 s. Browser cost of thousands of traces is worse **[inferred]**.
8. **`gantt.py:20-22` with `:79` (`barmode="overlay"`).** With one lane per resource, two casualties holding the
   same pool at once are drawn on top of each other. **[verified]** In `s0_110_two_bays` the bay, nurse and vehicle
   pools each have two concurrent holders. `page_template.html` already packs sub-lanes (its `lanes()` function);
   the Streamlit chart does not.
9. **`gantt.py:9-15`.** State is carried by colour alone. No pattern, so it fails in greyscale print. Free time is
   not drawn at all in the Gantt.
10. **`gantt.py:49`.** The hover text prints the state twice ("%s units, %s" after "%s · %s").
11. **`gantt.py:80`.** 54 px per lane: 20 lanes is 1,200 px before any sub-lanes.

---

## b. Module layout

A new top-level package. `planner` is used below; any name will do except the collisions listed in defect 2.

```
planner/
  __init__.py
  design.py        Design, Stream, Study: plain containers over engine-shaped dicts; edit helpers; diff
  catalogue.py     reads data/facility.toml and data/pools.toml: kinds, fields, checks, resources, scales
  tomlio.py        read (tomllib) and write (own emitter) case files; round-trip guard
  run.py           the adapter: fill assumptions, key, play in-process, Refused
  account.py       pure: record -> spans, account rows (six states), causes, waits, lock chain, sub-lane packing
  compare.py       pure: two or more accounts on one stream -> delta rows on a common window
  stream.py        pure: seeded casualty stream generator; stream digest
  messages.py      engine refusal text -> planner-language sentence (table driven); preflight checks
  charts.py        pure: account/spans -> Plotly figures (lanes, shares, compare); no Streamlit
  store.py         designs/ and streams/ on disk; session-state accessors (the only module that touches st.session_state)
  app.py           st.navigation entry; shared sidebar (current design, current stream)
  pages/
    1_design.py    edit a laydown
    2_stream.py    pick or generate casualties
    3_run.py       run and read: banner, account, lanes, causes
    4_compare.py   designs side by side on one stream
  requirements.txt streamlit, plotly (as viewer/ today; nothing new)
tests_planner/     pytest for pure modules; AppTest per page; the golden identity test
```

Import rule, enforced by one test: `streamlit` is imported only in `app.py`, `pages/` and `store.py`; `engine` is
imported only in `run.py` and `catalogue.py`; `scripts` is imported nowhere.

### The model of a design: plain dicts, with one thin wrapper

The engine's input is `{name, facility, casualty}` and the engine refuses any field it does not list. The engine is
about to accept any place kinds and any per-place figures **by data**. A dataclass per place kind would put planner
names (theatre, bay, ward) into app code and would need rewriting at every engine turn. So:

- The **source of truth is the engine-shaped dict**, exactly what `tomllib` reads and the engine plays.
- `Design` is a small frozen dataclass around it: `name`, `facility: dict`, `note: str`, `parent: str | None` (the
  design it was copied from, so "one change" can be shown as a diff). `Stream` is `name`, `casualty: list[dict]`,
  `origin: dict` (seed, rate, mix, or "from case X").
- Edits are pure functions `dict -> dict` (deep copy, change, return), which makes undo, diff and test trivial.
- What the forms show comes from `catalogue.py`, which reads the `fields`, `check.keys` and `check.among` of each
  `[[module]]` row in `data/facility.toml`, and each pool's `counts`, `least` and `scale` from `data/pools.toml`.
  The app then names nothing a planner names either; a new kind in the table appears in the editor.

### TOML round-trip

Read with `tomllib`. **Write with a small own emitter (about 60 lines), guarded by a read-back check.**
`tomlio.dumps(doc)` builds the text and then requires `tomllib.loads(text) == doc`, raising before anything reaches
disk if not.

Why not a library: `tomli-w` is small and good, but it is a new dependency for a subset this narrow (strings, whole
numbers, booleans, lists, tables, arrays of tables); `tomlkit` preserves comments but is heavy and its documents are
not plain dicts. Why not JSON: the owner reads and signs cases as TOML, and the engine's case runner takes TOML.

**[verified]** The spike's emitter (`spike/tomlout.py`, 58 lines) round-trips every one of the 49 files in `cases/`
to an equal dict, and `01_110` edited to two bays, written, reloaded and run gives the same events as the owner's
own `s0_110_two_bays`.

One cost, stated plainly: **comments are lost on write.** The hand cases carry source marks (M, N, P) and "TO
CONFIRM" notes as comments. The app must never write over a file in `cases/`. It writes to `designs/` and
`streams/`, and carries provenance as data: the engine's case runner passes on only `name`, `facility` and
`casualty` (`engine/case.py:36`), so a top-level `[planner]` table (note, parent, stream origin, seed) travels in
the same file and is ignored by the run. **[verified by reading; the spike writes a header comment only]**

### The adapter (`run.py`)

In-process, four functions, all thin:

```python
def prepare_input(design, stream) -> dict     # {name, facility, casualty} + data/assumptions.toml filled in
def key(raw) -> str                           # engine.contract.resolve(raw).key(); raises Refused
def run(raw) -> dict                          # engine.case.play(deepcopy(raw)); raises Refused
def capacities(raw) -> dict[str, int]         # dict(resolve(raw).capacities)
```

`Refused` wraps exactly the exception types `engine/__main__.py:133` catches (`ValueError`, `TypeError`,
`KeyError`, `IndexError`) and keeps the engine's message verbatim for `messages.py`.

**[verified]** `01_110`: drained, until 1440, 42 events, about 9 ms. `s0_110_two_bays`: drained, until 990, 40
events, about 8 ms. Same input gives an equal record on a second call.

### The account (`account.py`), the "ledger"

Pure, no engine import. Input: the record and a `{resource: capacity}` map. Output:

- `spans(record)`: `(resource, holder, state, units, start, end, open_at_cutoff)`, from each event's `changes`.
- `account(record, capacities, window=None)`: rows `{resource, state, minutes, share}` for all six states, with
  `free` as the remainder, and the identity asserted per resource: `sum == capacity x window`.
- `causes(record)`: each stretch a request was held up, from the record's own `barrier` events:
  `{request, start, end, missing: [(resource, need, free, holders)]}`.
- `waits(record)`, `lock_chain(record)`, `pack(spans)` (sub-lanes).

**[verified]** On all 41 pinned cases the spike's account satisfies the identity and equals
`engine.readback.inspect(record)["totals"]` exactly, including the four cases meant to lock. Staff pools are in
point-minutes (one nurse is 60 points), so the app must label units per resource from `data/pools.toml`'s `scale`.

The account is deliberately a second reading, independent of `readback.py`. HC-4 says every figure a planner sees
is computed from the written record; the equality with the engine's reading is kept as a test, not as a dependency.

### Charts and pages

`charts.py` returns Plotly figures from spans and account rows and can be tested by inspecting the figure object.
Pages contain only widgets, calls into the pure modules, and layout.

---

## c. State and performance

### `st.session_state` shape

```python
{
  "designs":  {name: Design},          # several named designs; insertion order is display order
  "streams":  {name: Stream},
  "current":  {"design": name, "stream": name},
  "study":    [design_name, ...],      # the designs ticked for compare
  "last":     {design_name: {"key": str, "status": str, "until": int}},   # small facts only, never records
  "editor":   {design_name: {...}},    # per-design widget drafts, so switching design does not lose typing
}
```

Records are **not** kept in session state. They live in the cache and are fetched by key. All access goes through
`store.py`, so pages never spell a key twice.

### Caching

```python
@st.cache_data(max_entries=64, show_spinner=False)
def played(key: str, engine: str, _raw: dict) -> dict: ...
```

- `key = resolve(raw).key()`. This already covers the facility, the casualties, the filled-in assumptions and a
  digest of `route.toml`, `pools.toml` and `facility.toml` (`Plan.rules`, `engine/contract.py:289`). **[verified
  by reading]** Editing a data table therefore invalidates correctly without the app knowing the tables exist.
- `engine` = SHA-256 over the bytes of `engine/*.py`, computed once per process with `st.cache_resource`. Engine
  code is not in the plan key, so a rebuilt engine would otherwise serve stale records.
- `_raw` is excluded from hashing (leading underscore); the key stands for it.
- The account and the figures are cached the same way on `(key, engine, window)`.

Cost today **[verified]**: 30 casualties 29 ms, 100 casualties 72 ms, 300 casualties (5,037 events, 3,948
holdings, 73,050 minutes) 207 ms to run and 11 ms to account. `play()` runs the plan twice (once to find the last
event, once to it) and reads it back once; that is acceptable and needs no change.

### How compare works

1. A study is a list of designs and **one** stream. Each pair is prepared, keyed and fetched from the cache.
2. The stream's identity is `digest(casualty list)`; the page shows it and refuses to compare records whose
   `input["casualty"]` differ.
3. **Runs end at different minutes** (`01_110` 1440, two bays 990 **[verified]**), and capacities differ between
   designs, so shares and free minutes are not comparable as they stand. `compare.py` therefore:
   - reports working, blocked, reserved, turnaround and off in **absolute unit-minutes**, with deltas;
   - re-bases free time on a common window `H = max(until)` by passing `window=H` to `account` (the identity then
     holds against `capacity x H`), and says so on the page;
   - shows capacity beside every row, and the minute each design drained or locked;
   - shows total and per-priority minutes waited, and the causes table per design.
4. "What changed" is a structural diff of the two facility dicts (`design.diff`), printed in words above the
   numbers, so the planner sees the one change next to its effect. The app never ranks designs and never suggests
   an edit (HC-7).

### Locked, pending, refused

| Situation | What the engine does | What the app does |
|---|---|---|
| **Locked** | Returns a full record, `state.status == "locked"`, `state.waiting` non-empty. **[verified]**: two bays with one nurse locks at minute 780 with two waiting, and the account identity still holds. | Red banner first, then who waits on whom and for what, from the record. The account and chart are still shown, to the lock minute. In compare, a locked design is shown with its lock minute and is not hidden. |
| **Pending** | Cannot arise from `play()`, which always runs to the last event. Arises only if the app offers a cut-off minute (`engine.engine.execute(prepare(resolve(raw)), until)`). | Blue banner; open holdings and waits measured to the cut and marked open. Offer the cut-off only once streams are large. |
| **Refused** | Raises before any record exists. | No run, no stale result. The message is shown in planner language with the engine's words beneath. The previous result for that design is greyed, not left looking current. |

### Validation and messages

Two layers.

**Preflight** (`messages.preflight(design, stream, catalogue)`), run on every edit, cheap, and able to point at a
field: counts below a pool's `least`; a ratio that does not divide its scale; a casualty placed for care the
facility has no place for; a platform with none of the place a casualty must leave in; duplicate ids. These are
derived from the same tables the engine reads, so they are a convenience, never a second rule book: **the engine's
refusal is always the authority**, and the run button stays enabled if preflight is unsure.

**Translation** (`messages.explain(text)`): an ordered table of pattern to sentence, kept in
`planner/messages.toml`, with the engine's own words always shown underneath in small type. Examples from the
spike, verbatim on the left **[verified]**:

| Engine says | Planner reads |
|---|---|
| `Expected theatre + critical_care modules` | This engine plays a facility with exactly one theatre and one critical care module. Adding or removing a module is not supported yet. |
| `Expected one platform` | Only one kind of platform is supported at present. |
| `A unsupported ventilation` | Casualty A is ventilated after surgery, and this laydown has no ventilator (or no doctor) to give that. |
| `casualty: missing [], unsupported ['blood_units']` | The casualty table has a column the engine does not read: blood_units. |
| `A priority` | Casualty A's priority must be T1, T2 or T3. |
| `Non-integral points for nurse_not_ventilated` | One nurse to that many patients does not divide evenly; choose a ratio that divides 60. |

An untranslated message is shown verbatim with "the engine refused this laydown". A test fails if any message in
`scripts/refusals.toml` has no translation (read only; the file is not changed).

---

## d. Editing a laydown in Streamlit

### Principle

The page edits a **draft** dict and commits it to the named design on "Apply". Widgets are generated from the
catalogue. Nothing a planner types is trusted until it has round-tripped through TOML and been keyed by the engine.

### Places, teams and platforms

- **Places** (one row per `[[facility.module]]`): `st.data_editor` with `num_rows="dynamic"` once the engine
  accepts any kinds; fixed rows today. Columns: name, kind (`SelectboxColumn` from the catalogue), places
  (`NumberColumn`, minimum from `least`), turnaround minutes. Row-specific fields (ventilators, staff, ratios,
  stands in for) do not fit a rectangular grid because they differ by kind, so the selected row opens a **detail
  form** below (`st.form`), generated from that kind's `fields` and `check`. Data editor for the list, form for the
  detail; one pattern everywhere.
- **Teams and staff**: part of the place's detail form, since the facility file writes staff inside the module.
  Today, while staff can lock a run, the form carries one explicit switch, on by default: "nurses rise with bays
  (ruling R9)". It disappears when staff stop limiting.
- **Platforms**: the same list-plus-detail pattern; fixed at one row today.
- **Policy**: a plain form. Settings the engine refuses to vary today (`send_on_when_fit`,
  `surgery_reserves_itu_bay`, `transfer`) are shown as read-only facts, not as switches that only ever error.

`st.data_editor` returns the edited frame on every rerun and keeps its own edit state under its key; the page
converts it straight back to the dict shape and discards the frame. Give each editor a key that includes the
design name, or switching design shows the previous design's pending edits **[inferred; a known Streamlit trap]**.

### The route

The engine reads a step table (`data/route.toml`: steps, holds, timers, levels, bills, leaves). It is **shared by
every case in the process** (see section h) and it is the model's behaviour, not a property of one laydown. So:

- **Default: the planner does not edit the route.** The planner places kinds and counts; the route says what each
  step holds by pool name. The page shows the route **read-only**, as a path (arrive, operate, admit, settle,
  package, hand over, leave) with, under each step, what it holds and what the request for it asks, drawn from
  the table. This is what lets the planner see why a request can be short of something.
- **Coverage check, not editing.** For the current design the page lists each pool the route names with what the
  laydown gives of it, and flags a pool the route asks for that the laydown gives none of, and a place the laydown
  has that no step ever uses. That is the useful question for a planner and needs no route editing.
- **Templates later, direct edit last.** If different laydowns need different routes, the right shape is a small
  set of owner-signed route tables chosen per design ("surgical pathway", "surgical pathway with ward step-down"),
  not a step editor. A raw step-table editor is an expert tool that writes behaviour; it should sit behind an
  "advanced" page, and only after the engine can take a route per run.

### Renaming and removing

Today a module's `name` is a label only **[verified]**: renaming the bay module to "ICU" changes nothing in the
run. Pools are bound by **kind** and field (`data/pools.toml`: `module = "critical_care"`, `field = ["places"]`),
not by the planner's name. After the engine is opened, references will exist in three places: `stands_in_for`
lists (kind names today), platform `places` keys, and whatever the route and need tables use to name a place.

- Each row gets a hidden stable `uid` in the draft; `name` is display text. References inside the draft are held
  by `uid` and written out as names on save. A rename is then one field changing, with no dangling references.
- **Remove** first asks `design.references(draft, uid)`; if anything points at the place (a stand-in list, a
  casualty need that would have nowhere to go, a route step for that kind), the page lists the references in
  words and offers "remove and clear these" or cancel. It never cascades silently.
- After any structural edit the draft is keyed (`run.key`), so an edit that the engine would refuse is reported
  before "Apply", with the design unchanged.

---

## e. Charting choice

**Recommendation: Plotly for everything inside the app, built as one trace per state; keep `page_template.html`
unchanged as the export.**

| Need | Plotly | Altair | Hand-built SVG/HTML component |
|---|---|---|---|
| Already a dependency | Yes (`viewer/requirements.txt`) | Ships with Streamlit | None needed |
| Six states with greyscale patterns | Native: `marker.pattern.shape` on bars **[verified it builds and serialises]** | No native pattern fill in Vega-Lite; needs a workaround **[inferred]** | Yes; the template already defines hatch and dots |
| 20+ lanes, thousands of minutes | Zoom, pan, range slider built in | Needs explicit interval selections | Must be written (scroll only today) |
| 4,000 bars | 5 traces, 0.15 MB **[verified]** | `MaxRowsError` at 7,896 rows unless the limit is lifted **[verified in bare Altair; Streamlit's handling not checked]** | 4,000 `<rect>` is fine **[inferred]** |
| Hover reveals cause | `customdata` + `hovertemplate` | `tooltip` encoding | `<title>` tooltips, already present |
| Click returns to Python | `st.plotly_chart(on_select="rerun")` returns the points **[verified it runs under AppTest; a real click not exercised]** | `st.altair_chart(on_select=...)` with a selection parameter | Needs a bidirectional component and its own maintenance |
| Testable without a browser | Inspect `fig.data` | Inspect the spec | Only by string matching |

The lane chart is built as: `pack(spans)` gives each holding a sub-lane within its resource; one `go.Bar` per
state with arrays for `y`, `base`, `x` and `customdata`; pattern and colour both carry the state; free is the
empty lane (drawn as a faint track so absence reads as "free" and not as "missing"); waits are a dashed outline
trace on a casualty strip above; a click on a bar or a wait selects it and the page prints the cause from
`account.causes` beside the chart. Sub-lanes are a drawing convention: the record says "A holds one unit of bay",
not which bay, and the caption must say so. Pools counted in points (nurse, doctor) are drawn as a load profile
against capacity, not as unit lanes.

### What `page_template.html` already gives for free

Self-contained, no library, no network: hatch and dot patterns for blocked and reserved; sub-lane packing; dashed
wait bars with the casualty and request named; arrival markers; "still open at the cutoff" arrows; planned-row
outlines with mismatches in red; a minute scrubber showing who holds and who waits at any minute with the reason;
per-pool share bars; a headline computed from the record ("Why is the X free while N casualties wait?"); light and
dark through CSS variables. It is the right artefact for a briefing or an email. The app offers it as "Download
run page" by calling `viewer/page.py` on the cached record, and can show it read-only with
`st.components.v1.html`. It is one-way, so it cannot drive selection in the app, and it is not where compare
should be built.

---

## f. Casualty stream generator

Outside the engine, in `planner/stream.py`, pure.

```python
def generate(spec: dict, seed: int) -> list[dict]
```

- `spec` is data: `{count or duration_min, per_hour, priority_mix: {T1: w, ...}, types: [{weight, fields...}]}`.
  A field is either a fixed value or a draw `{choice: [...]}`, `{uniform: [lo, hi]}`, `{triangular: [lo, mode, hi]}`,
  rounded to whole minutes. Which fields exist comes from the catalogue (`[[need]]` rows today; the casualty field
  table once the engine reads one), so the generator names no field.
- `random.Random(seed)` only; one generator instance; draws made in a fixed, documented order (arrival gap, type,
  priority, then fields in table order). The same spec and seed give the same list. **[verified]** in the spike,
  including a different list for a different seed.
- Ids are `S{seed}-{n:04d}`, which satisfy the engine's id pattern.
- **Replayable by construction:** the generated rows are written into the case as ordinary `[[casualty]]` tables.
  The run never consults the generator. The spec and seed are recorded in the file's `[planner.stream]` table as
  provenance only; a test asserts that regenerating from that table reproduces the rows written.
- The generator validates each row through preflight, since the engine refuses combinations it cannot place (for
  example a care need no longer than `fit_to_move_min`).
- HC-6: draws are made at the door and never depend on waiting or on the facility.

### Room for many runs, without building it

- `run.run(raw)` is a pure function of a picklable dict returning a picklable dict, with no global state touched,
  so a later `runner.py` can map it over `[(design, generate(spec, seed)) for seed in seeds]` with
  `concurrent.futures.ProcessPoolExecutor`. At about 70 ms per 100 casualties **[verified]**, 300 streams is about
  20 s on one core.
- `account` returns flat rows keyed by resource and state; adding `seed` and `design` columns gives a long table
  that a band chart reads directly.
- The cache key already separates streams, and the study model already holds one stream name; many-runs replaces
  that with a `spec` plus a seed range.
- What is deliberately left out now: any band, percentile or "capacity" figure (SCALING.md stage 8 holds back "any
  single capacity number").

---

## g. Testing

| Layer | Tool | What it holds |
|---|---|---|
| Pure modules | `pytest` | `tomlio` round-trips every file in `cases/`; `design` edits are pure and `diff` names the one change; `stream` is reproducible; `messages` covers every refusal in `scripts/refusals.toml`; `charts` produce six-or-fewer traces whatever the row count, and no two bars in one sub-lane overlap. |
| **Golden identity** | `pytest`, parametrised over `cases/*.pin.json` | For every pinned case: run in-process, account, assert all six states present and `sum == capacity x until` for every resource, and assert equality with `engine.readback.inspect(...)["totals"]`. Runs that lock are included. |
| Adapter | `pytest` | Same input, same record; record digest equals the pin's digest where the pin stores one; the listed edits are refused with the listed words. |
| Pages | `streamlit.testing.v1.AppTest` | Each page runs with no exception from a cold session; design: change a count, apply, run, banner and account change; a refused edit shows a message and leaves the design unchanged; a locked run shows the lock banner and still shows the account; compare with two designs shows a delta table. |
| Boundaries | `pytest` reading source | `streamlit` imported only in pages, `app.py`, `store.py`; `scripts` imported nowhere in `planner/`; no file under `cases/`, `data/`, `engine/` or `scripts/` is written by any test (run in a temp copy, compare a tree hash). |

`AppTest` cannot click inside a Plotly chart, so chart selection is tested by calling the page's handler with a
synthetic selection, and the figure by inspection.

**[verified]** The spike's `test_spike.py` does the golden test over 41 pinned cases, the TOML round trip over 49
case files, the edit round trip, three refusals, the lock case, stream reproducibility, and an `AppTest` run of the
mini page with a widget change. `105 passed in 3.57s`.

---

## h. What the app needs from the engine

### Called today, all existing, none modified

| Function | Used for |
|---|---|
| `engine.case.world(path)` | read a case file into engine input with assumptions filled |
| `engine.case.fill(into, given)` and `engine.case.ASSUMPTIONS` | fill assumptions into a dict built in the app |
| `engine.case.play(raw)` | run to the last event; returns the record (it reads the record back before returning) |
| `engine.contract.resolve(raw)` | validation; `.key()` for the cache; `.capacities` for the account |
| `engine.contract.digest(obj)` | record and stream digests |
| `engine.contract.read(path)` | read a TOML table |
| `engine.readback.inspect(record, pin)` | **tests only**: cross-check of the account |
| `engine.engine.prepare`, `execute` | only if a cut-off minute is offered |

That is sufficient for slices 1 to 4. **No engine line is needed for them.**

### The one seam that matters: where the tables come from

`engine/contract.py:13-18` fixes `POOLS`, `FACILITY`, `ROUTE` as paths under `data/`; `resolve()` calls
`pool_rows()` and `facility_rows()` with those defaults, and `engine.prepare()` calls `read_route()` with its
default (`engine/engine.py:24`), which was bound when the function was defined. **[verified by reading]**
Consequences:

- Every design in a process is played by the same route, the same pool table and the same kind catalogue.
- The app cannot give design B a different route or kind list from design A without writing to the shared `data/`
  directory (unsafe across sessions and forbidden to the app) or copying the engine tree per run.
- Patching module constants from outside does not reach `read_route`'s bound default.

This is fine **if** the opened engine keeps the present division: `data/` is a house catalogue (what kinds, fields
and steps exist), and the case carries everything that differs between designs. Then the app needs nothing.

If instead a design must carry its own route or its own kinds, the minimum seam is an optional `tables` argument
(a directory, or the three already-read dicts) on `resolve` and `prepare`, defaulting to `data/`. That is a
handful of lines, but it **is engine growth under a 1,300-line ceiling**, so it should be decided inside the
"any laydown by data" turns and not asked for by the UI. **Flagged for the owner; not required to start.**

### Things that would force engine growth, and how the design avoids each

| Temptation | Avoided by |
|---|---|
| Per-unit identity ("bay 2") in the record | Sub-lane packing in `account.pack`, labelled as a drawing convention |
| Engine emitting planner-language errors | `planner/messages.toml` outside the engine |
| A run-to-minute or partial API | `prepare` and `execute` already exist |
| Engine reading a design's notes or stream spec | The `[planner]` table, which `engine.case.world` already ignores |
| Engine-side summaries for compare | `compare.py` over two accounts |
| A hook to say which kinds and fields exist | `catalogue.py` reads the same TOML tables |

One fragility to accept knowingly: `engine.case.world`, `play` and `fill` are internal functions with no stated
contract, and `scripts/selfcheck.py` already has a recorded debt for the same kind of coupling. The app confines it
to `run.py` (about 40 lines) and holds it with the adapter tests, so a reshaped engine breaks one file loudly.

---

## i. Build slices

Each slice leaves a working app and has its own tests. Line counts are code lines, tests extra.

| # | Slice | Delivers | Code | Tests | Engine dependency |
|---|---|---|---|---|---|
| 1 | **Read a run** | `run.py`, `account.py`, `tomlio.py`, `charts.py` (lanes, shares), page 3: pick any case in `cases/`, run in-process, banner, account table with identity, packed lanes with patterns, causes table, lock chain. Golden test. | ~380 | ~180 | **Now** |
| 2 | **Design by counts** | `design.py`, `catalogue.py`, `messages.py`, `store.py`, page 1: named designs, copy, edit counts and figures of today's two modules, platform and policy through generated forms; preflight; translated refusals; save and load under `designs/`. | ~400 | ~200 | **Now** (bays, nurses, ventilators, tables, teams, vehicles, turnarounds, ratios all run today **[verified for the first six]**) |
| 3 | **Streams** | `stream.py`, page 2: take the casualties of a case, edit them in a grid, or generate from a seeded spec; stream library under `streams/`; provenance table written. | ~280 | ~120 | **Now** for today's casualty fields; generic once casualty fields come from a table |
| 4 | **Compare** | `compare.py`, `charts.compare`, page 4: several designs, one stream, common window, delta account, "what changed" in words, waits by priority, download of the run page per design. | ~300 | ~150 | **Now** |
| 5 | **Any laydown** | Add, remove and rename places and platforms; kinds from the catalogue; references by uid; route shown read-only with the coverage check; lanes grouped by place. | ~400 | ~200 | Needs **any module kinds** and **figures by name** (N06). Blocked today: adding a ward or a second platform is refused **[verified]** |
| 6 | **Staff measured** | Account gains a `short` column and the identity is restated for pools that may be overdrawn; staff shown as load against establishment; the R9 switch is removed; lock handling kept only for non-staff pools. | ~220 | ~120 | Needs **staff never limiting** (R18) |

Slices 1 to 4 total about 1,360 lines of code and can be built in order on today's engine. Slice 5 should wait
until the first "any laydown" case passes, then be built against that case file. Many runs (SCALING.md stage 8)
follows slice 6 and is not in this plan.

A caution that fits the repository's one rule: the app is not the product's physics. Slices 1 and 2 are enough for
the owner to stop writing TOML by hand for count changes. If engine turns are waiting, they come first.

---

## j. Risks

1. **The identity breaks under R18.** Today `free = capacity x until - held` can never be negative because the
   engine refuses an overdraw. Once staff are "measured, never limiting", a staff pool can be drawn beyond what the
   facility has, and the six states no longer sum to capacity times time. The account must then integrate over
   time (free = max(0, capacity - held) and short = max(0, held - capacity) at each instant) and the identity
   becomes `working + ... + free - short == capacity x until`. Slices 1 to 4 should write `account` as a sweep
   from the start so this is a column added, not a rewrite. The reader in `engine/readback.py` has the same
   problem ("Resource overdraw", "Capacity balance"), which is the engine turn's to solve.

2. **The opened engine's input shape is unknown, and the editor is the part most exposed to it.** Today's
   catalogue (`fields`, `check.keys`, `check.among`, `count`) describes exactly two kinds with `count = 1`. If the
   new shape drops or renames those table fields, `catalogue.py` and the generated forms change. Mitigation:
   forms are generated from the table and never hard-coded; slice 5 is not started until a real multi-kind case
   file exists; slices 1, 3 and 4 do not depend on the facility's shape at all.

3. **Process-global data tables.** Section h. If two designs ever need different routes or kinds, the app cannot
   provide it without an engine seam. A planner who expects "add a ward" to bring its own step-down route will hit
   this first.

4. **Lanes are pools, not things.** The record has no unit identity and counts staff in points, so "bay 2 was
   blocked from 300 to 420" cannot be read from it; only "one unit of bay was". Packed sub-lanes look like
   individual bays and will be read as such in a briefing. The caption must say so, and points pools must not be
   drawn as lanes. With two modules of one kind later, pools may or may not be split per module; the chart
   grouping depends on that engine decision.

5. **Comparison that misleads.** Different run lengths and different capacities make shares and free time
   incomparable; a design that locks ends early and looks "less busy". Mitigated by absolute minutes, a common
   window, capacity printed on every row and the lock shown first, but it needs the UX designer's attention, and
   it is the place where the tool could be read as recommending a design (HC-7) or implying a capacity figure
   (HC-6).

Smaller, noted once: comments are lost on TOML write, so the app must never save into `cases/`; `st.data_editor`
state is keyed by widget and leaks between designs unless the key includes the design name; engine refusals that
surface as bare `KeyError` give a field name with no sentence, which the translation table must catch generically.

---

## Appendix: the spike

`/home/claude/design/app/spike/` (imports the engine from `repo_copy/`; nothing under `repo_copy/engine` edited).

| File | Lines | What it proves |
|---|---|---|
| `adapter.py` | 68 | In-process run of both cases; `Refused` carries the engine's words. |
| `ledger.py` | 104 | Pure record to (resource, state, minutes); identity asserted; equals the engine's totals; causes from barriers. |
| `tomlout.py` | 58 | Dependency-free TOML writer with read-back guard. |
| `edit_roundtrip.py` | 91 | Bays 1 to 2 with nurses 1 to 2, written, reloaded, run; ledger changes; thirteen probe edits. |
| `stream.py` | 41 | Seeded generator; 30, 100 and 300 casualty runs timed. |
| `mini_app.py` | 92 | One page: case, bay count, cached run, banner, ledger table, packed patterned lanes, causes. |
| `test_spike.py` | 102 | 105 tests including `AppTest` on the mini page. |

### Ledger output (unit-minutes; nurse and doctor in point-minutes)

```
01_110.toml  status drained  until 1440
  resource     working     blocked    reserved  turnaround        free         off     total
       bay         840           0         360          90         150           0      1440
    doctor        5175           0           0           0       81225           0     86400
     nurse       35100           0           0           0       51300           0     86400
     table         360           0           0          90         990           0      1440
      team         360           0           0           0        1080           0      1440
   vehicle         540           0         120           0        2220           0      2880
      vent         300           0         150           0         990           0      1440

s0_110_two_bays.toml  status drained  until 990
  resource     working     blocked    reserved  turnaround        free         off     total
       bay         840           0         360          90         690           0      1980
    doctor        5175           0           0           0       54225           0     59400
     nurse       35100           0           0           0       83700           0    118800
     table         360           0           0          90         540           0       990
      team         360           0           0           0         630           0       990
   vehicle         540           0         120           0        1320           0      1980
      vent         300           0         150           0         540           0       990
```

### What today's engine says to each edit of `01_110` (verbatim)

```
2 bays, nurses rise to 2 (R9)          runs: drained at minute 990, 0 still waiting
3 bays, 3 nurses                       runs: drained at minute 870, 0 still waiting
2 bays, still 1 nurse                  runs: locked at minute 780, 2 still waiting
2 tables (places = 2), 1 team          runs: drained at minute 1440, 0 still waiting
2 tables, 2 teams                      runs: drained at minute 1440, 0 still waiting
a second theatre module                REFUSED: Expected theatre + critical_care modules
add a ward module                      REFUSED: Expected theatre + critical_care modules
rename the bay module (name = 'ICU')   runs: drained at minute 1440, 0 still waiting
a second platform                      REFUSED: Expected one platform
3 ambulances                           runs: drained at minute 1440, 0 still waiting
0 ventilators (A is ventilated)        REFUSED: A unsupported ventilation
an unknown casualty field              REFUSED: casualty: missing [], unsupported ['blood_units']
priority 'P1'                          REFUSED: A priority
```

Two readings worth the owner's eye. First, two tables with one team, and two tables with two teams, both run and
both end at minute 1440, the same as one table: with three casualties the bay, not the table, sets the pace, so
the edit is accepted but shows nothing. Second, the two-bay edit made in the browser path gives the same events as
the owner's hand-written `s0_110_two_bays`, which is the property the whole app rests on.

### Not verified

- A real browser session: rendering speed, pattern legibility in print, and a real chart click.
- Streamlit's handling of Altair's row limit.
- `viewer/page.py` called as a function on a cached record (read, not run).
- Anything about the opened engine's input shape.
