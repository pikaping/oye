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

Check the installed version with `oye --version`, which prints `oye <version>`.

## `oye validate`

```bash
oye validate [PATH ...] [--strict] [--ignore CODE]
```

- `PATH`: JSONL files or directories. Default: `corpus/data/`.
- `--strict`: treat warnings as errors.
- `--ignore CODE`: skip issues with this code. Repeatable.

## `oye run`

```bash
oye run --agent {fake,dialogflow} [PATH ...] [--format {markdown,json}] [--output FILE] [--fail-under RATE]
```

- `--agent` (required): `fake` is an offline agent that needs nothing;
  `dialogflow` calls a real Dialogflow CX agent.
- `PATH`: JSONL files or directories (only `*.jsonl` files in a directory are
  used). Default: `corpus/data/`.
- `--format`: `markdown` (default) or `json`.
- `--output FILE`: write the report to `FILE` instead of stdout.
- `--fail-under RATE`: quality gate for CI. `RATE` is a fraction between 0 and 1
  and is compared with the overall intent accuracy. The report is always
  written, whether the gate passes or not. If the intent accuracy is below
  `RATE`, `oye run` exits with code 1; a value equal to `RATE` counts as
  success. A `RATE` that is not a number in the 0..1 range is an invalid
  argument and exits with code 2.

A directory without `*.jsonl` files produces a warning; if no file is left to
run at all, `oye run` prints an error and exits with code 1.

Example:

```bash
oye run --agent fake --format json --output report.json
```

Example in CI, failing the job if intent accuracy drops below 80 %:

```bash
oye run corpus/data --agent fake --fail-under 0.8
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
| 1 | Error (invalid corpus, I/O error, missing credentials or SDK for `dialogflow`). For `validate`, the corpus has errors. For `run`, intent accuracy is below `--fail-under`. |
| 2 | Invalid argument (for example `--fail-under` outside 0..1) or no command given (help is printed). |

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

## `oye stats`

```bash
oye stats [PATH ...]
```

Prints the corpus version and style statistics (count, median words,
lowercase-start and typo percentages) for synthetic and real phrases,
reading JSONL files or directories. Without arguments it uses `corpus/data/`.
Output is identical to `python -m corpus.stats`. A path that does not exist
prints an error and exits with code 1.
