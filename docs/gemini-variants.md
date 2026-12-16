# Gemini variant generator

`oye.generate` creates new synthetic corpus entries from existing ones. A
generator turns a source entry into colloquial variants; the batch step filters
them with the corpus quality rules.

## Install

The Gemini SDK is an optional extra, never a mandatory dependency:

```bash
pip install "oye[gemini]"
```

The `fake` generator needs no extra and no network.

## Credentials

Set one of these environment variables with an API key from Google AI Studio:

- `GEMINI_API_KEY`
- `GOOGLE_API_KEY` (used if `GEMINI_API_KEY` is not set)

Without a key, the `gemini` generator fails with an error explaining what to
configure. Tests never need a key or network access.

## Usage

```bash
python -m oye.generate --generator fake|gemini \
  --input corpus/data/example.jsonl \
  --output /tmp/new_variants.jsonl \
  --per-entry 4
```

- `--generator`: `fake` (deterministic, offline) or `gemini` (real API).
- `--input`: source corpus JSONL. These entries are also used for duplicate detection.
- `--output`: JSONL file where the new entries are written.
- `--per-entry`: number of candidate variants requested per source entry (default 4).

## Synthetic marking

Every generated entry is written with `synthetic: true`. Entries are never
presented as real phrases. Ids continue after the highest `oye-NNNN` id found
in the input.

## Quality rules applied

- Every variant must carry at least one colloquial feature; otherwise it is dropped.
- At least one third of the batch carries `typo`. Surplus variants without
  `typo` are dropped to meet the quota (trimmed from the end of the batch); if no
  variant has `typo`, the batch fails.
- Leading `¿` and `¡` are ignored when comparing upper/lower case with the source
  text, so a lowercase first letter after them still counts as `typo`.
- No duplicates: variants whose normalized text matches an existing entry or an
  earlier variant are dropped.

Review the output by hand before adding it to `corpus/data/`.

## Cost

Pricing depends on the model and your account. See the official page:
https://ai.google.dev/pricing
