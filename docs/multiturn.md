# Simulated multi-turn conversations

`oye test --simulate` runs short conversations instead of single phrases. A
user simulator plays the person: it starts from a goal derived from a corpus
entry and answers the agent turn by turn, until the goal is reached, the agent
falls back, or the turn limit is hit.

## Install

The Gemini SDK is an optional extra, never a mandatory dependency:

```bash
pip install "oye[gemini]"
```

The `fake` simulator needs no extra and no network.

## Credentials

Set one of these environment variables with an API key from Google AI Studio:

- `GEMINI_API_KEY`
- `GOOGLE_API_KEY` (used if `GEMINI_API_KEY` is not set)

Without a key, the `gemini` simulator fails with an error explaining what to
configure. Tests never need a key or network access.

## Usage

```bash
oye test --agent fake --simulate --simulator fake --max-turns 6
GEMINI_API_KEY=... oye test --agent fake --simulate --simulator gemini
```

- `--simulate`: run multi-turn conversations seeded from the corpus entries.
- `--simulator`: `fake` (deterministic, offline, the default; use it in CI) or
  `gemini` (real API).
- `--max-turns`: maximum exchanges per conversation (default 6).

The summary reports conversations, turns, fallback turns and
`fallback_end_rate`. `oye test` also saves the conversations as JSONL in the
results directory unless `--no-save` is given.

Note: with `--simulate`, `--format`, `--fail-under` and `--compare` are ignored
(a warning goes to stderr), and `--simulator` without `--simulate` does nothing
(also a warning). Saved files get a `-N` suffix if the name already exists.

## One simulator per conversation

The runner takes either a simulator instance or a factory. The CLI passes a
factory, called once per corpus entry. The `fake` simulator is created anew for
each conversation. The `gemini` factory currently returns one shared client
(the simulator keeps no per-conversation state: the history is passed in on
every call).

## Cost

Pricing depends on the model and your account. See the official page:
https://ai.google.dev/pricing
