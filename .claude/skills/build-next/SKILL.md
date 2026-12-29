---
name: build-next
description: Build the next unbuilt HAELU-lite turn through builder → evaluate → skeptic → one revision → skeptic → ledger → commit. BUILT is the evaluator; the reviewer's remaining findings travel with the commit. Optional count argument.
---
# /build-next [N]

Run this loop N times (default 1). Every turn attempted counts toward N, whatever its verdict.

BUILT means no evaluator line says FAIL and every line the turn names says PASS. The reviewer bounds, it does not block:
it gets one revision round, and whatever it still finds is written to `learn/digest.md` and into the commit message.
BLOCKED means one of three things: the evaluator still fails after two builder attempts; the builder stopped, for the owner to
settle something; or the turn is done but moved pins on purpose, and waits for the owner ("pins moved").

0. If `learn/HALT` exists, print it and stop. Never clear or remove it yourself.
1. `python3 scripts/next.py --json`. If `done` is true, say so and stop. If `ready` is false, print each `waiting_on`
   line and stop: those are the owner's to clear. Do not write expected rows, do not skip to a later turn.
   If the turn's last row in `ledger.jsonl` says "pins moved", its change is committed and reviewed already, in the commit that
   `git log -1 --format=%h --grep '^turn(<id>):.*pins moved$'` names. If `git diff <that commit> -- engine data` shows
   the turn's change taken out again, the owner has refused it: go on from step 2. Otherwise evaluate as in step 3.
   If a line fails, say that the owner has yet to read what moved, pin it again and correct any status that moved, and stop,
   with no new row. If none does, go to step 8 with that row's attempt and reviewer and the findings it has after "pins moved",
   and at step 9 write under the first line what that commit's message has under its own.
2. `rm -rf scratch/<id> && mkdir -p scratch/<id>`. Launch the **builder** subagent with: "Build turn `<id>`. Scratch:
   `scratch/<id>/`." Wait for its report. That is builder attempt 1. If the report says that it stopped, for the owner to
   settle something, the verdict is BLOCKED, with its reason as the findings: go to step 7.
3. Evaluate: `python3 scripts/evaluate.py --building <id>`. If any line says FAIL, send the FAIL lines to the SAME builder
   once (attempt 2) and evaluate again. Still failing → BLOCKED (go to step 7). For a turn that writes in `planner/`, the
   app's tests count as one more line: `python3 -m pytest planner/tests -q`, by a Python that has pytest (README.md).
   If the turn has `moves_pins = true` and only E2 and E3 lines fail, do not send them back: go on to step 4. The verdict at
   step 8 is then BLOCKED, whatever the reviewer finds, with "pins moved" and the cases' names first among the findings.
4. Launch the **skeptic** subagent (fresh) with: "Skeptic review of turn `<id>`. The turn's report: <the builder's lines
   after the evaluator's output>". Parse VERDICT. PASS → step 7.
5. REVISE: send F1 to F3 verbatim (not U-lines) to the same builder with: "Fix each finding. Change nothing else."
   Evaluate as in step 3. A failure gets one more builder pass; a second → BLOCKED.
6. Launch the **skeptic** again (fresh), as in step 4. There is no second revision: its F-lines are the findings that stand.
7. Append every review round's F- and U-lines to `learn/digest.md` under `## <id>`, newest first, saying which stand. Then
   `rm -rf scratch/<id>` (the owner's ruling R5).
8. `python3 scripts/ledger.py add --turn <id> --verdict <BUILT|BLOCKED> --attempt <n> --evaluate "<the evaluator's last
   line>" --skeptic <PASS|REVISE|n/a> --findings-standing <N> --findings "<F1;F2;F3 or the FAIL lines>"`
9. Commit either verdict: `git add -A .`, then `git commit` with a message whose first line is
   - BUILT, none standing: `turn(<id>): built — evaluator clean, skeptic PASS`
   - BUILT, N standing: `turn(<id>): built — <N> reviewer findings standing`
   - BLOCKED: `turn(<id>): <title> — BLOCKED attempt <n>` (a failed attempt is a result), or `— pins moved`.
   Under it stand the findings that remain and, from the builder's last report, each new name in a data table, why each pin
   moved, each sentence of AGENTS.md that the turn makes untrue, and what it could not do.
10. If `learn/HALT` now exists, print it and stop. If the verdict is "pins moved", stop as well, whatever N is: the owner
   reads what moved and pins again, or takes the change out (BUILD.md), and the next `/build-next` goes on from there.

Report one line per turn: `<id> <verdict> attempts=<n> skeptic=<last verdict> standing=<N>`. If the run stopped because a
turn was not ready, one more line naming what the owner must write; if because its pins moved, one naming the cases that
moved, for the owner to read. Nothing else. Do not summarise the code. Do not suggest what to build next.
