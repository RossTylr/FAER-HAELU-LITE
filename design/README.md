# Design papers, 24 December 2026

Three independent design papers written for the owner by a fresh design team, and a small feasibility spike. They are
reference for the builder; the owner's rulings in `AGENTS.md` and the turns in `turns.toml` decide what is built. Where
a paper and a ruling differ, the ruling stands.

| File | What it is |
|---|---|
| `planner-app-ux.md` | The planner app: its screens, what each says and refuses to say, and the build slices |
| `planner-app-wireframes.html` | Static wireframes of the four screens, filled with figures from real engine runs |
| `planner-app-architecture.md` | The app's module layout, state, charting, file format, tests and risks |
| `engine-any-laydown.md` | The engine design for any laydown by data, with a line budget per turn |
| `spike/` | A working spike on the engine as it stood at `d1c6c4b`, made before `planner/` was built. Evidence, not the product: read it, do not import it |

Three rulings made after the papers were written change them (see `AGENTS.md`, R23 to R25): the "free but wanted"
mark is adopted; a planner may keep a number of bays for the highest priority; a ward takes surge places and no
ward-level casualty steps up into a critical care bay.

The papers were written before the app turns A1 to A4 were built; `planner/` is what was built from them. Paths in
the papers beginning `/home/claude/` name scratch folders of the design sessions, which were not kept; the
prototype patches the engine paper cites are not in this repository.
