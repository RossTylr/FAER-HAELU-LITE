---
name: build-next
description: Build the next unbuilt HAELU-lite turn through builder → evaluate → skeptic → one revision → skeptic → ledger → commit. BUILT is the evaluator; the reviewer's remaining findings travel with the commit. Optional count argument.
---
# /build-next [N]

Run this loop N times (default 1). Every turn attempted counts toward N, whatever its verdict.

BUILT means no evaluator line says FAIL and every line the turn names says PASS. The reviewer bounds, it does not block:
it gets one revision round, and whatever it still finds is written to `learn/digest.md` and into the commit message.
BLOCKED means the evaluator still fails after two builder attempts.

0. If `learn/HALT` exists, print it and stop. Never clear or remove it yourself.
1. `python3 scripts/next.py --json`. If `done` is true, say so and stop. If `ready` is false, print each `waiting_on`
   line and stop: those are the owner's to clear. Do not write expected rows, do not skip to a later turn.
2. `rm -rf scratch/<id> && mkdir -p scratch/<id>`. Launch the **builder** subagent with: "Build turn `<id>`. Scratch:
   `scratch/<id>/`." Wait for its report. That is builder attempt 1.
3. Evaluate: `python3 scripts/evaluate.py --json --building <id>`. If any line says FAIL, send the FAIL lines to the SAME builder once
   (attempt 2) and evaluate again. Still failing → BLOCKED (go to step 7).
4. Launch the **skeptic** subagent (fresh) with: "Skeptic review of turn `<id>`." Parse VERDICT. PASS → step 7.
5. REVISE: send F1 to F3 verbatim (not U-lines) to the same builder with: "Fix each finding. Change nothing else."
   Evaluate as in step 3. A failure gets one more builder pass; a second → BLOCKED.
6. Launch the **skeptic** again (fresh). There is no second revision: its F-lines are the findings that stand.
7. Append every review round's F- and U-lines to `learn/digest.md` under `## <id>`, newest first, saying which stand.
8. `python3 scripts/ledger.py add --turn <id> --verdict <BUILT|BLOCKED> --attempt <n> --evaluate "<the evaluator's last
   line>" --skeptic <PASS|REVISE|n/a> --findings-standing <N> --findings "<F1;F2;F3 or the FAIL lines>"`
9. Commit either verdict: `git add -A . ':!scratch'` then
   - BUILT, none standing: `git commit -m "turn(<id>): built — evaluator clean, skeptic PASS"`
   - BUILT, N standing: `git commit -m "turn(<id>): built — <N> reviewer findings standing"`
   - BLOCKED: `git commit -m "turn(<id>): <title> — BLOCKED attempt <n>"` — a failed attempt is a result.
   Then `rm -rf scratch/<id>`.
10. If `learn/HALT` now exists, print it and stop.

Report one line per turn: `<id> <verdict> attempts=<n> skeptic=<last verdict> standing=<N>`. If the run stopped because a
turn was not ready, one more line naming what the owner must write. Nothing else. Do not summarise the code. Do not
suggest what to build next.
