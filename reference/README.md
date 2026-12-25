# Reference

Not product. Nothing here is imported by the engine, the app or the scripts. It is the record of how the design was
reached, and it may inform ideas only.

| Folder | What it holds | Still used by |
|---|---|---|
| `standin/` | A one-casualty stand-in engine and the worked extraction of the route into data, made before the real engine was brought in | `tests/test_kit.py` runs `run_case.py` and reads `tables.json`. Do not move it without changing that file |
| `bench/` | Throwaway benches from the design rounds: a data-driven test engine and nine additions made as data | nothing |
| `seed/` | Data from the design work: the state model, seven deep patient types, three facility files | nothing yet; material for patient types |
| `docs/` | The two concept documents of 15 December; the reports of the real-engine, gates and modularity seats; the rulebook as it stood on 24 December before it was cut to what is in force; the first plan of 22 December | `AGENTS.md` and `SCALING.md` point to the last two |

Paths beginning `/home/claude/` in these papers, and in `design/`, name the scratch folders of the sessions that
wrote them. Those folders were not kept.
