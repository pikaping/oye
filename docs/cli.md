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

## `oye --version`

```bash
oye --version
```

Prints `oye <version>` and exits with code 0.

## `oye validate`

```bash
oye validate [PATH ...] [--strict] [--ignore CODE]
```

- `PATH`: JSONL files or directories. Default: `corpus/data/`.
- `--strict`: treat warnings as errors.
- `--ignore CODE`: skip issues with this code. Repeatable.

Exit codes: 0 if the corpus has no errors, 1 if it has errors (or warnings
with `--strict`).

Example:

```bash
oye validate corpus/data --strict --ignore region-concentration
```

## `oye test`

```bash
oye test --agent {fake,dialogflow,http,vertex} [PATH ...] [--format {markdown,json,html}] [--output FILE] [--fail-under RATE] [--limit N] [--seed S] [--language CODE] [--environment ENV] [--url URL] [--timeout SECONDS] [--simulate] [--simulator {fake,gemini}] [--max-turns N] [--results-dir DIR] [--no-save] [--compare PREVIOUS.jsonl]
```

Takes the same options as `oye run` (below): `--agent`, `PATH`, `--format`,
`--output`, `--fail-under`, `--limit`, `--seed`, `--language`, `--environment`, `--url` and `--timeout`, with the same
meaning, report and exit codes. It also saves the per-phrase results.

- `--results-dir DIR`: directory for the results file (default `oye-results/`).
  Each run writes `DIR/<timestamp>-<agent>.jsonl` and prints its path to stderr.
- `--no-save`: do not write a results file.
- `--compare PREVIOUS.jsonl`: read a results file from an earlier run (read-only,
  no network) and, after the report, print the change in intent accuracy and
  fallback rate, plus the ids that went from correct to incorrect and the ones
  that went from incorrect to correct. Only phrases present in both runs count
  as flips. With `--format json` and no `--output` the comparison goes to stderr
  so stdout stays valid JSON. With `--format html` the comparison is part of
  the report itself and is not written separately to stdout or stderr. If the file is unreadable or invalid, `oye test`
  prints an error and exits with code 2 before running anything.

- `--simulate`, `--simulator {fake,gemini}` and `--max-turns N`: run simulated
  multi-turn conversations (see `oye run`). The conversations are saved to
  `DIR/<timestamp>-<agent>-conversations.jsonl` unless `--no-save` is given.
  With `--simulate`, the options `--format`, `--fail-under` and `--compare` are
  ignored, and `oye test` prints a warning to stderr for each one you pass.
  Using `--simulator` without `--simulate` has no effect and also prints a
  warning to stderr.

`oye run` is an alias that behaves the same but never saves results.

### Results files

Results go to `oye-results/` (or `--results-dir`), which is created if missing
and is ignored by git. The file name is `<UTC timestamp>-<agent>.jsonl`, for
example `20261223T101500Z-fake.jsonl`. The timestamp has one-second resolution,
so if the name already exists, a `-N` suffix is added (`-2`, `-3`, ...) and
the earlier file is never overwritten, for example
`20261223T101500Z-fake-2.jsonl`.

The file is JSONL. The first line is a header; each following line is one
phrase, in run order:

```jsonl
{"oye_version": "0.1.0", "agent": "fake", "timestamp": "2026-12-23T10:15:00+00:00", "phrases": 2}
{"id": "oye-0001", "text": "ey q tal, me pasas el saldo", "expected_intent": "check_balance", "actual_intent": "check_balance", "fallback": false, "correct": true, "region": "es-ES", "features": ["typo", "colloquial"]}
```

Header keys: `oye_version`, `agent`, `timestamp` (UTC, ISO 8601) and `phrases`
(number of phrase lines). Phrase keys: `id`, `text`, `expected_intent`,
`actual_intent`, `fallback`, `correct`, `region` and `features`. Use a saved
file with `--compare`.

## `oye run`

```bash
oye run --agent {fake,dialogflow,http,vertex} [PATH ...] [--format {markdown,json,html}] [--output FILE] [--fail-under RATE] [--limit N] [--seed S] [--language CODE] [--environment ENV] [--url URL] [--timeout SECONDS] [--simulate] [--simulator {fake,gemini}] [--max-turns N]
```

- `--agent` (required): `fake` is an offline agent that needs nothing;
  `dialogflow` calls a real Dialogflow CX agent; `http` calls any agent over
  HTTP (see [http-agent.md](http-agent.md)); `vertex` talks to a Gemini model on Vertex AI (needs `oye[vertex]`,
  see below).
- `PATH`: JSONL files or directories (only `*.jsonl` files in a directory are
  used). Default: `corpus/data/`.
- `--format`: `markdown` (default), `json` or `html`. The HTML report is a
  single self-contained file; see the [HTML report](html-report.md).
- `--output FILE`: write the report to `FILE` instead of stdout.
- `--fail-under RATE`: quality gate for CI. `RATE` is a fraction between 0 and 1
  and is compared with the overall intent accuracy. The report is always
  written, whether the gate passes or not. If the intent accuracy is below
  `RATE`, `oye run` exits with code 1; a value equal to `RATE` counts as
  success. A `RATE` that is not a number in the 0..1 range is an invalid
  argument and exits with code 2.
- `--limit N`: run only `N` phrases (the first `N` in corpus order). A value
  below 1 or not an integer is an invalid argument and exits with code 2.
- `--seed S`: with `--limit`, run a random sample of `N` phrases instead of the
  first `N`. The same seed and corpus always give the same sample. Without
  `--limit` it has no effect.
- `--language CODE`: language code sent to Dialogflow CX (default `es`).
- `--environment ENV`: Dialogflow CX environment id (default: `DIALOGFLOW_CX_ENVIRONMENT`, or the draft environment). Both options are rejected with any agent other than `dialogflow`.
- `--url URL`: endpoint of the generic HTTP agent (default: `OYE_HTTP_URL`). Only with `--agent http`.
- `--timeout SECONDS`: per-request timeout for `--agent http` (default: 30). Rejected with `--agent vertex`.
- `--simulate`: run multi-turn simulated conversations seeded from the corpus entries and print a text summary (conversations, turns, fallback turns, `fallback_end_rate`).  `oye test` also saves the conversations as JSONL in the results directory (see `oye test`).
- `--simulator {fake,gemini}`: user simulator for `--simulate` (default: `fake`, offline). `gemini` needs `GEMINI_API_KEY` and `oye[gemini]`.
- `--max-turns N`: maximum exchanges per simulated conversation (default: 6).  See [multiturn.md](multiturn.md).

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

- `FILE`: the `.txt` or `.jsonl` file to process.
- `--output FILE`: write the result to `FILE` (default: stdout).
- `--check`: do not rewrite anything; only report whether personal data was found.
- `--names NAME,NAME`: comma-separated proper names to flag.

Exit codes: 0 on success (with `--check`, nothing found), 1 with `--check`
when personal data is found, 2 for an unsupported or unreadable input.

Example:

```bash
oye anonymize corpus/inbox/reales.txt --check
```

## `oye stats`

```bash
oye stats [PATH ...]
```

- `PATH`: JSONL files or directories. Default: `corpus/data/`.

Prints the corpus version and style statistics (count, median words,
lowercase-start and typo percentages) for synthetic and real phrases.
The same report is available without installing the CLI by running
`python -m corpus.stats [PATH ...]`; `oye stats` reuses that module, so the
output is identical.

Exit codes: 0 on success, 1 if a path does not exist (an error is printed).

Example:

```bash
oye stats corpus/data
```

## Vertex AI environment variables

`--agent vertex` needs `GOOGLE_CLOUD_PROJECT` and `VERTEX_AI_MODEL`, plus Google
credentials (`GOOGLE_APPLICATION_CREDENTIALS` or Application Default
Credentials). Optional: `VERTEX_AI_LOCATION` (default `us-central1`) and
`VERTEX_AI_SYSTEM_PROMPT`. Install the SDK with `pip install "oye[vertex]"`. See [vertex-ai.md](vertex-ai.md).
`--url`, `--timeout`, `--language` and `--environment` are rejected with this
agent. For pricing see the
[Vertex AI pricing page](https://cloud.google.com/vertex-ai/generative-ai/pricing).
