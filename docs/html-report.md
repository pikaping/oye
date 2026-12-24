# HTML report

`oye test` and `oye run` can write a single HTML report with `--format html`.
The file is self-contained: styles are inline and it needs no JavaScript, no
fonts and no network, so you can open it from disk, attach it to an email or
upload it as a CI artifact.

## What it contains

- **Summary**: total phrases, correct, fallbacks, intent accuracy and fallback rate.
- **Tables** with the same stats broken down by region, by intent and by trait
  (`typo` and `no_typo`).
- **Failed phrases**: the phrases whose intent was wrong, with the expected and
  the actual intent.
- **Comparison**: with `--compare PREVIOUS.jsonl` (`oye test` only), the change
  in intent accuracy and fallback rate, and the phrases that flipped between
  correct and incorrect. In HTML the comparison lives inside the report; it is
  not printed separately to stdout or stderr.

## Usage

```bash
oye test --agent fake --format html --output report.html
oye test --agent fake --format html --output report.html --compare oye-results/previous.jsonl
```

Without `--output` the HTML goes to stdout.

## Example in CI

Write the report to a file, keep it as an artifact and gate on accuracy:

```bash
oye test corpus/data --agent fake --format html --output report.html --fail-under 0.8
```

The report is written even when the gate fails (exit code 1), so upload it with
an "always" condition in your CI. See the [command line reference](cli.md) for
all options.
