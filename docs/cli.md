# Oye command line

The `oye` command validates the Oye Corpus and runs it against an agent.

## Install

From the root of the repository:

```bash
pip install -e .
```

To run against Dialogflow CX, install the optional extra:

```bash
pip install -e ".[dialogflow]"   # or: pip install "oye[dialogflow]"
```

## `oye validate`

```bash
oye validate [PATH ...] [--strict] [--ignore CODE]
```

- `PATH`: JSONL files or directories. Default: `corpus/data/`.
- `--strict`: treat warnings as errors.
- `--ignore CODE`: skip issues with this code. Repeatable.

## `oye run`

```bash
oye run --agent {fake,dialogflow} [PATH ...] [--format {markdown,json}] [--output FILE]
```

- `--agent` (required): `fake` is an offline agent that needs nothing;
  `dialogflow` calls a real Dialogflow CX agent.
- `PATH`: JSONL files or directories (only `*.jsonl` files in a directory are
  used). Default: `corpus/data/`.
- `--format`: `markdown` (default) or `json`.
- `--output FILE`: write the report to `FILE` instead of stdout.

A directory without `*.jsonl` files produces a warning; if no file is left to
run at all, `oye run` prints an error and exits with code 1.

Example:

```bash
oye run --agent fake --format json --output report.json
```

## JSON report

With `--format json` the report is an object with these keys (sorted, UTF-8):

- `overall`: stats for all phrases.
- `by_region`: stats per region.
- `by_intent`: stats per intent.
- `by_trait`: stats for `typo` and `no_typo`.

Every stats object has `total`, `fallbacks`, `correct`, `fallback_rate` and
`intent_accuracy`.

## Exit codes

| Code | Meaning |
|------|---------|
| 0 | Success. |
| 1 | Error (invalid corpus, I/O error, missing credentials or SDK for `dialogflow`). For `validate`, the corpus has errors. |
| 2 | No command given (help is printed). |

## Dialogflow environment variables

`--agent dialogflow` needs `GOOGLE_CLOUD_PROJECT`, `DIALOGFLOW_CX_LOCATION`,
`DIALOGFLOW_CX_AGENT_ID` and `GOOGLE_APPLICATION_CREDENTIALS`. See
[dialogflow-cx.md](dialogflow-cx.md) for how to set them up and for pricing
information.

## `oye anonymize`

```bash
oye anonymize FILE [--output FILE] [--check] [--names NAME,NAME]
```

Replaces personal data in a `.txt` or `.jsonl` file with placeholders.
See the [anonymization guide](anonymization.md).
