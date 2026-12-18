# Oye Corpus

A dataset of colloquial Spanish utterances for testing conversational agents.
The text of each entry is in Spanish; the documentation is in English.

## Format

Files in `corpus/data/` are JSONL (UTF-8, one JSON object per line). Each entry has:

| Field       | Description |
|-------------|-------------|
| `id`        | Unique id, `oye-` plus at least 4 digits. |
| `text`      | The utterance, in colloquial Spanish, anonymized. |
| `intent`    | What the speaker wants (e.g. `check_balance`). |
| `region`    | `es-ES`, `es-MX`, `es-AR`, `neutral`, ... |
| `features`  | Linguistic features from a closed set (`slang`, `ellipsis`, `typo`, ...). |
| `synthetic` | `true` if the phrase was generated rather than collected. Defaults to `false`. |
| `source`    | Optional. Origin of the entry: `collected`, `synthetic` or `inbox`. |
| `notes`     | Optional. Free-form text for annotators. |

See [SCHEMA.md](SCHEMA.md) and [schema.json](schema.json) for the full definition.
The current schema version is **0.2**.
The [Schema version](SCHEMA.md#schema-version) section lists what changed between versions.
The [changelog](CHANGELOG.md) lists what changed between corpus releases.

## Loading

```python
from corpus import load_corpus

entries = load_corpus("corpus/data/oye-es-001.jsonl")
print(entries[0].text)
```

`load_corpus` validates every line and raises `CorpusError` with `<path>:<line>` on the first invalid one.

## Validating

Check corpus files for format errors and duplicates with:

```
python -m corpus.validate [--strict] [PATH ...]
```

Without paths it validates `corpus/data/`. Paths may be files or directories.
Every problem is printed as `file:line: code: message`, followed by a summary.
The validator reports all problems, never stops at the first one, and never modifies any text.

Exit codes:

- `0`: no errors.
- `1`: at least one error (or, with `--strict`, at least one warning).

Duplicates:

- **Exact duplicate** (error): the same `id` or exactly the same `text` appears more than once.
- **Near-duplicate** (warning): texts that differ but are equal once normalized
  (lowercase, accents removed except ñ, no punctuation, collapsed spaces), e.g. `Cuanto cuesta?` and `cuánto cuesta`.
  The letter ñ is kept distinct from n, so `año` and `ano` are different phrases, not near-duplicates.

Warnings do not change the exit code unless you pass `--strict`, which treats them as errors.

Quality rules (warnings; the first two fail only with `--strict`):

- `no-colloquial-feature`: a synthetic entry has an empty `features` list, so it is not colloquial.
- `low-typo-ratio`: in a file, fewer than one third of the synthetic entries carry `typo`.
- `long-median-length`: the median length of the synthetic entries is above 10 words (target is about 6).
  It never breaks `--strict`.

Region statistics: the CLI prints an "Entries per region" summary (count and share per region).
The `region-concentration` warning is emitted when one region holds more than 40 % of all entries (only checked with at least 10 entries).
It is informational: it never fails the run, not even with `--strict`.

A missing opening `¿` is the norm in real chat, so the validator never asks for it: it is optional.

To skip a rule, pass `--ignore CODE` (repeatable), e.g. `python -m corpus.validate --strict --ignore low-typo-ratio`.

This validator is the basis of the next milestone, a CI check. That workflow will be staged in `ci/`
and noted in `NOTES.md` for the author to move into place.
See [docs/corpus-ci.md](../docs/corpus-ci.md) for what it checks and how to run it locally.

## Region coverage

The corpus has 300 entries. Counts per region (`python -m corpus.validate` prints the same summary):

| Region    | Entries | Share |
|-----------|--------:|------:|
| `es-ES`   | 77 | 26% |
| `es-MX`   | 40 | 13% |
| `es-AR`   | 35 | 12% |
| `es-CL`   | 35 | 12% |
| `es-CO`   | 35 | 12% |
| `es-PE`   | 26 | 9% |
| `es-UY`   | 26 | 9% |
| `es-VE`   | 26 | 9% |
| `neutral` | 0 | 0% |
| **Total** | **300** | 100% |

## Labeling

See the [labeling guide](LABELING.md) for feature criteria, intents, regions and anonymization rules.

## Contributing

1. Add entries to a file in `corpus/data/` (or a new `oye-es-NNN.jsonl`), with the next free `id`.
2. Fill in every field and pick `features` only from the closed set.
3. Run `pytest` and make sure it passes.

## Anonymization

Phrases must never contain real names, phone numbers, emails, addresses or any other personal data.
Replace or invent such details before contributing.
See the [anonymization guide](../docs/anonymization.md).

## Release checklist

Run these from the repository root before cutting a corpus release (nothing here publishes anything):

```
python -m corpus.validate --strict      # no errors, no strict warnings
pytest                                  # includes tests/test_corpus_release.py
python -m corpus.stats                  # sanity-check counts per region and intent
```

Then check that the phrase count in [CHANGELOG.md](CHANGELOG.md) matches the data
and that the schema version in this README and in SCHEMA.md matches `version` in `schema.json`.

## Synthetic phrases

Any phrase written or generated by a model or by hand-crafting rather than collected from real speech
must be marked `"synthetic": true`. Only mark `false` for genuinely collected, anonymized phrases.

## Running the corpus against an agent

The notebook [notebooks/oye_corpus_dialogflow_cx.ipynb](../notebooks/oye_corpus_dialogflow_cx.ipynb)
runs the corpus against a Dialogflow CX agent. Setup is in
[docs/dialogflow-cx.md](../docs/dialogflow-cx.md).
