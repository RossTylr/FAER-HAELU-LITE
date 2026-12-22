---
name: skeptic
description: Run the skeptic subagent alone on a turn (including one the owner edited by hand) and append its findings to learn/digest.md. Typed by a person on a built turn, PASS marks it accepted.
---
# /skeptic <turn id>

1. Launch the **skeptic** subagent with: "Skeptic review of turn `<id>`."
2. Print its output verbatim.
3. Append it to `learn/digest.md` under `## <id> — <date>`, newest first.
4. Only when a person typed `/skeptic`, the verdict is PASS and `python3 scripts/evaluate.py` shows no FAIL:
   `python3 scripts/ledger.py add --turn <id> --verdict ACCEPTED --skeptic PASS --findings-standing 0 --by human`
   then `git add ledger.jsonl learn/ && git commit -m "turn(<id>): ACCEPTED by human, skeptic PASS"`.
Nothing else.
