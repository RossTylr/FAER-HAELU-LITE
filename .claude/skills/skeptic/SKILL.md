---
name: skeptic
description: Run the skeptic subagent alone on a turn (including one the owner edited by hand) and append its findings to learn/digest.md. On PASS, print the command by which a person marks the turn accepted.
---
# /skeptic <turn id>

1. Launch the **skeptic** subagent with: "Skeptic review of turn `<id>`."
2. Print its output verbatim.
3. Append it to `learn/digest.md` under `## <id> — <date>`, newest first, then
   `git add learn/ && git commit -m "turn(<id>): reviewed again, skeptic <verdict>"`, and remove `scratch/<id>/`.
4. Only when the verdict is PASS and `python3 scripts/evaluate.py --building <id>` shows no FAIL, print this for a person
   to run at a terminal of their own, where alone it works:
   `python3 scripts/ledger.py add --turn <id> --verdict ACCEPTED --skeptic PASS`
Nothing else.
