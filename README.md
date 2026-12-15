<a href="https://nace.ai"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/nace-ai/drex-freehand/main/docs/assets/hero-dark.gif">
  <img src="https://raw.githubusercontent.com/nace-ai/drex-freehand/main/docs/assets/hero-light.gif" alt="Drex for Freehand, by Nace.AI: decisions your agent can branch on. Animated: the user tells Freehand checkout has been down since a deploy. The model runs the skill's drex_decide.py through bash with the ticket as state and two questions, and Drex answers in 187 ms: urgent, yes at 0.996; owner, web at 0.651, which the model reports as a lean, not a firm call. Each answer is a bar per option. The session is scripted; Drex's numbers are a real drex-max-v2 response.">
</picture></a>

[![Discord: nace-ai](https://img.shields.io/badge/-nace--ai-0c9c78?labelColor=12120f&style=flat-square&logo=discord&logoColor=white)](https://discord.com/invite/nace-ai)
[![X: @NaceAI](https://img.shields.io/badge/-%40NaceAI-0c9c78?labelColor=12120f&style=flat-square&logo=x&logoColor=white)](https://x.com/NaceAI)
[![LinkedIn: Nace AI](https://img.shields.io/badge/-Nace_AI-0c9c78?labelColor=12120f&style=flat-square&logo=data:image/svg%2Bxml;base64,PHN2ZyByb2xlPSJpbWciIHZpZXdCb3g9IjAgMCAyNCAyNCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48dGl0bGU%2BTGlua2VkSW48L3RpdGxlPjxwYXRoIGZpbGw9IndoaXRlIiBkPSJNMjAuNDQ3IDIwLjQ1MmgtMy41NTR2LTUuNTY5YzAtMS4zMjgtLjAyNy0zLjAzNy0xLjg1Mi0zLjAzNy0xLjg1MyAwLTIuMTM2IDEuNDQ1LTIuMTM2IDIuOTM5djUuNjY3SDkuMzUxVjloMy40MTR2MS41NjFoLjA0NmMuNDc3LS45IDEuNjM3LTEuODUgMy4zNy0xLjg1IDMuNjAxIDAgNC4yNjcgMi4zNyA0LjI2NyA1LjQ1NXY2LjI4NnpNNS4zMzcgNy40MzNjLTEuMTQ0IDAtMi4wNjMtLjkyNi0yLjA2My0yLjA2NSAwLTEuMTM4LjkyLTIuMDYzIDIuMDYzLTIuMDYzIDEuMTQgMCAyLjA2NC45MjUgMi4wNjQgMi4wNjMgMCAxLjEzOS0uOTI1IDIuMDY1LTIuMDY0IDIuMDY1em0xLjc4MiAxMy4wMTlIMy41NTVWOWgzLjU2NHYxMS40NTJ6TTIyLjIyNSAwSDEuNzcxQy43OTIgMCAwIC43NzQgMCAxLjcyOXYyMC41NDJDMCAyMy4yMjcuNzkyIDI0IDEuNzcxIDI0aDIwLjQ1MUMyMy4yIDI0IDI0IDIzLjIyNyAyNCAyMi4yNzFWMS43MjlDMjQgLjc3NCAyMy4yIDAgMjIuMjIyIDBoLjAwM3oiLz48L3N2Zz4%3D)](https://www.linkedin.com/company/nace-ai/)

A skill for [Freehand](https://github.com/microsoft/FreeHand) that gives the model calibrated decisions from Drex: a
yes/no probability, a pick from options, or a score on a scale. Freehand has one tool, bash, so the skill is a
`SKILL.md` and a small Python script (standard library only) that the model runs with that tool.

[Drex](https://nace.ai) is Nace's decision model. It is a top-3 decision model in the world right now ([Artificial Analysis](https://x.com/ArtificialAnlys/status/2132500597731676480)).

## Install

```bash
uvx drex-freehand install         # or: pipx run drex-freehand install
```

This copies the `drex-decide` skill to `~/.freehand/skills/drex-decide/` (or `$FREEHAND_HOME/skills/`). Then export
your key in the shell that starts Freehand. Get a key by signing in at https://console.nace.ai/dashboard and creating one under **API Keys**. New accounts get $5 of credit.

```bash
export DREX_API_KEY=nace_sk_...
freehand skills                   # drex-decide is listed
```

Without Python packaging, copy the folder yourself: `cp -R src/drex_freehand/skill ~/.freehand/skills/drex-decide`.

Freehand tells the model the skill's name and description, and the model reads `SKILL.md` when a task matches. To ask
for it directly, type `/drex-decide` in a session, or ask, for example: *"Use Drex: is this stack trace a regression
or a flaky test?"* [`docs/evidence.md`](docs/evidence.md) has one real call from inside Freehand.

## The tool

The skill runs `drex_decide.py` with a request that has a `state` (the situation, sent in full) and one or more `questions`, keyed by ids you choose:

| Type | Question | Answer |
|---|---|---|
| `noul` | `{"type":"noul","instructions":"Is this urgent?"}` | the probability of yes |
| `choice` | `{"type":"choice","instructions":"Which team?","criteria":{"billing":"...","tech":"..."}}` | the option, with per-option probabilities |
| `score` | `{"type":"score","instructions":"How severe?","criteria":["low","medium","high"]}` | a score on the scale, lowest level first |

The script prints a one-line summary, then Drex's full response as JSON:

```
is_urgent: noul 0.989 | route: choice billing (0.980) | severity: score 2.22 (high)
{"model":"drex-max-v2","answers":{...},"usage":{...},"request_id":"req_..."}
```

Errors (a bad input, a missing or rejected key, rate limits after two retries) print `drex_decide error: ...` and exit
1, so the model can fix the request or carry on. The shared contract is [`SPEC.md`](https://github.com/nace-ai/drex-agent-tools/blob/main/SPEC.md)
in `nace-ai/drex-agent-tools`; `tests/` replays its fixtures.

## Configuration

| Variable | Default | |
|---|---|---|
| `DREX_API_KEY` | (required) | your Nace API key |
| `DREX_MODEL` | `drex-latest` | the model when the call names none |
| `DREX_BASE_URL` | `https://console.nace.ai` | the API host |


Freehand passes your environment to bash commands by default. If you set `shell_environment_policy` to scrub
variables named like `*KEY*`, add `DREX_API_KEY` to its `include_only` or `set`.

## What it sends

Each call is one `POST https://console.nace.ai/v1/systemone` with your key, the `state` and the `questions`, and
nothing else from your session. It names itself with `X-Nace-Client: drex-freehand/<version>`, so its usage shows up as
its own channel.

## Limits

- The model decides when to use the skill; nothing calls Drex automatically.
- Needs `python3` (3.10 or later) on the `PATH` of Freehand's bash.

## Development

```bash
python3 -m unittest discover -s tests -v      # with src/ importable: PYTHONPATH=src
```

To release, bump `version` in `pyproject.toml` and `CLIENT` in `drex_decide.py` (a test checks they match), then
publish a GitHub release tagged `v<version>`: `.github/workflows/publish.yml` uploads it to PyPI.

## Support

For questions or support, reach out in the Nace Discord: https://discord.com/invite/nace-ai

X: https://x.com/NaceAI

LinkedIn: https://www.linkedin.com/company/nace-ai/

## License

Apache-2.0
