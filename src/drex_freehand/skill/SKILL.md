---
name: drex-decide
description: Get calibrated decisions from Drex, a decision model, for judgement calls (yes/no, pick one option, score on a scale) such as triage, routing, urgency, severity, risk or what to do next.
---

# drex-decide

Use Drex when a step depends on a judgement you would otherwise make by feel: is this urgent, which team owns
this, is this safe to retry, how bad is this. Drex returns numbers, so you can branch on them.

Run `drex_decide.py`, which is in the same folder as this file, with the request as JSON on stdin:

```bash
python3 /path/to/this/folder/drex_decide.py <<'JSON'
{
  "state": "The deploy failed on the migration step with a timeout. 3 of 7 tables were altered.",
  "questions": {
    "next": {
      "type": "choice",
      "instructions": "What should we do next?",
      "criteria": {"retry": "Retry the migration", "rollback": "Roll back the deploy", "escalate": "Ask a human"}
    },
    "urgent": {"type": "noul", "instructions": "Is this urgent?"},
    "severity": {"type": "score", "instructions": "How severe is this?", "criteria": ["low", "medium", "high"]}
  }
}
JSON
```

Put everything relevant in `state`, in full. Ask one or more questions, each under an id you choose; types can mix:

| Type | Use it for | You send | You get back |
|---|---|---|---|
| `noul` | a yes/no question | `instructions` | `noul`: the probability of yes, 0 to 1 |
| `choice` | pick exactly one option | `instructions`, `criteria`: object of option to what it means | `choice`, with `probabilities` per option |
| `score` | rate on an ordered scale | `instructions`, `criteria`: array of levels, lowest first | `score` from 0 to the last level, with `legend` |

The script prints a one-line summary, then Drex's full response as JSON:

```
next: choice escalate (0.891) | urgent: noul 0.968 | severity: score 1.88 (high)
{"model": "drex-max-v2", "answers": {...}, "request_id": "req_..."}
```

Reading the result: `confidence` says how sure Drex is. When it is low (a choice with close probabilities, a `noul`
near 0.5), say so and gather more facts or ask the user before acting. Report the numbers you used.

If it prints `drex_decide error: ...` and exits 1: fix the request when the message names a path (such as
`questions.next.criteria`). If `DREX_API_KEY` is not set, tell the user to export it before starting Freehand;
otherwise carry on without Drex and say so.
