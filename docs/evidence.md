# Evidence: one real call from inside Freehand

14 Dec 2026. `freehand -p` (freehand-ai from PyPI, OpenRouter through `openai-chat`) with the skill installed by
`drex-freehand install`, against `drex-latest` on `console.nace.ai`. The model read `SKILL.md`, then ran this with
its bash tool:

```bash
python3 /tmp/fhhome/skills/drex-decide/drex_decide.py <<'JSON'
{
  "state": "Support ticket: our checkout page returns HTTP 500 for every customer since the 14:02 deploy; revenue is stopped.",
  "questions": {
    "urgent": {"type": "noul", "instructions": "Is this urgent?"},
    "owner": {
      "type": "choice",
      "instructions": "Which team should own it?",
      "criteria": {
        "payments": "payments team",
        "web": "web frontend team",
        "infra": "infrastructure team"
      }
    }
  }
}
JSON
echo "exit=$?"
```

It printed:

```
urgent: noul 0.996 | owner: choice web (0.477)
{"model": "drex-max-v2", "answers": {"urgent": {"type": "noul", "noul": 0.9961444570875887, "confidence": 0.9961444570875887}, "owner": {"type": "choice", "choice": "web", "confidence": 0.47718299959327276, "probabilities": {"payments": 0.1895973356128136, "web": 0.6514553330621818, "infra": 0.15894733132500452}}}, "usage": {"input_tokens": 148, "output_tokens": 147}, "evaluation_time_ms": 187.4, "request_id": "req_5789d76a29062e3bf8f3051aadc8961d"}
exit=0
```
