# Reviews of 24 December 2026

Five independent reviews of the repository as it stood at `a656e2a`, each by a reviewer who had not seen the project
or the others' work. They bound what may be claimed; the owner's rulings in `AGENTS.md` and the turns in `turns.toml`
decide what is done about them. Paths beginning `/home/claude/` are the reviewers' own working copies and do not exist
in this repository.

| File | What was reviewed | Verdict in a line |
|---|---|---|
| `engine.md` | Every line of `engine/`, hostile inputs, two timelines by hand, 30 planted faults | The scheduler is correct on everything tried; HC-1 is not met in two files; 13 planted faults went unnoticed |
| `app-code.md` | All of `planner/`, with every figure recomputed by a separate script | The numbers are right; one sentence is untrue; the chain overcounts; the account will not survive R18 as written |
| `app-in-use.md` | The app driven in a browser as a planner would, with `app-contact-sheet.png` | Sound on small cases; a swamped run reads "run complete"; the lanes do not scale |
| `kit-and-tests.md` | What a green result proves, with planted faults in the engine, the app and the kit's inputs | Green rests on seven signed cases; several rulings are held by nothing; about half the kit could go |
| `repo-clean-up.md` | Every tracked file and document | The code is clean; the documents were stale. Its tier A is applied; tier B waits for the owner |
