# Drex for Freehand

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

## Support

For questions or support, reach out in the Nace Discord: https://discord.com/invite/nace-ai

X: https://x.com/NaceAI

LinkedIn: https://www.linkedin.com/company/nace-ai/

## License

Apache-2.0
