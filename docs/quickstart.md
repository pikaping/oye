# Quickstart

Go from a fresh checkout to a tested corpus in under 5 minutes. Everything runs
offline: no credentials, no network, no cost.

You need Python 3.12 or newer.

## 1. Install

From the root of the repository:

```bash
pip install -e ".[dev]"
oye --version
```

## 2. Validate the corpus

```bash
oye validate
```

This checks every file in `corpus/data/` against the
[corpus schema](https://github.com/pikaping/oye/blob/main/corpus/SCHEMA.md). A clean corpus ends with
`0 error(s), 0 warning(s)` and exit code 0. Add `--strict` to treat warnings
as errors.

## 3. See what is in the corpus

```bash
oye stats
```

Prints the corpus version, entries per region and style statistics (phrase
count, median words, lowercase-start and typo percentages) for synthetic and
real phrases.

## 4. Run the corpus against an agent

```bash
oye run --agent fake
```

`fake` is an offline agent that needs nothing. It is a deterministic stand-in
that does not understand any phrase, so it answers every one with a fallback.
Expect a 100% fallback rate and 0% intent accuracy: it shows the report
format and the pipeline, not a good agent. To try a quick, smaller run, add
`--limit 20`.

The report is Markdown by default. It shows the overall number of phrases,
fallback rate and intent accuracy, followed by tables by region, intent and
typo. For a file instead of stdout, or another format:

```bash
oye run --agent fake --format html --output report.html
oye run --agent fake --format json --output report.json
```

See the [HTML report](html-report.md) for what the HTML file contains.

## 5. Fail the build when quality drops

```bash
oye run --agent fake --fail-under 0.8
echo $?
```

`--fail-under` takes a fraction between 0 and 1 and compares it with the
overall intent accuracy. The report is always written. If accuracy is below
the threshold, `oye run` prints an error and exits with code 1; otherwise it
exits with 0. With the fake agent this exits with 1, which is what you would
see in CI when an agent regresses. Use the same flag in a CI job to gate
merges.

## 6. Save results and compare runs

`oye test` takes the same options as `oye run` and also saves per-phrase
results to `oye-results/`:

```bash
oye test --agent fake
oye test --agent fake --compare oye-results/<earlier-file>.jsonl
```

## Next steps

- [Oye command line](cli.md): every command and option.
- [Dialogflow CX](dialogflow-cx.md): run the corpus against a real agent.
- [Simulated multi-turn conversations](multiturn.md): `--simulate`.
- [Anonymization guide](anonymization.md): contributing your own phrases.
