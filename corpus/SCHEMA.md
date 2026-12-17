# Oye Corpus format

Each file in `corpus/data/` is JSONL: one JSON object per line, UTF-8.
The machine-readable definition is [`schema.json`](schema.json) (JSON Schema).
For how to label each field and feature, see the [labeling guide](LABELING.md).
To check files against this format, see [Validating](README.md#validating).

| Field       | Type      | Required | Description |
|-------------|-----------|----------|-------------|
| `id`        | string    | yes      | Unique id, `oye-` plus at least 4 digits (e.g. `oye-0001`). |
| `text`      | string    | yes      | The utterance, in colloquial Spanish, anonymized. |
| `intent`    | string    | yes      | What the speaker wants (e.g. `cancel_order`). |
| `region`    | string    | yes      | Closed set: `es-ES`, `es-MX`, `es-AR`, `es-CO`, `es-CL`, `es-PE`, `es-VE`, `es-UY`, `neutral`. Any other value is a validation error. See the [labeling guide](LABELING.md#region-format). |
| `features`  | string[]  | yes      | Closed set: `slang`, `ellipsis`, `typo`, `diminutive`, `code-switching`, `filler`, `abbreviation`, `emoji`, `repeated-punctuation`, `missing-opening-mark`. See [Features](#features). |
| `synthetic` | boolean   | no       | `true` if generated rather than collected. Defaults to `false`. |
| `source`    | string    | no       | Origin of the entry: `collected`, `synthetic` or `inbox`. |
| `notes`     | string    | no       | Free-form text for annotators. |

## Schema version

The current schema version is **0.2** (see `version` in [`schema.json`](schema.json)).

### Changes from v0.1

- Added the optional `source` field (`collected`, `synthetic` or `inbox`).
- Added the optional `notes` field (free-form text for annotators).
- No existing field was changed or removed.

### Backward compatibility

Every valid v0.1 entry is still valid in v0.2, because both new fields are optional.
Existing files need no migration.

### `synthetic` and `source`

`synthetic` is the authority on whether an entry was generated. `source` is
informational only and is not validated against `synthetic`; if they disagree,
trust `synthetic`.

## Features

| Feature | Definition | Example |
|---------|------------|---------|
| `slang` | Informal or regional vocabulary. | `ostia q me ha llegado otra cosa` |
| `ellipsis` | Omitted words or trailing-off; includes telegraphic phrases (no verb or subject). | `el producto ha llegado roto y encima tarde...`, `cita jueves tarde` |
| `typo` | Omitted accents, changed or transposed letters, missing capitals. A lowercase initial is not required. | `Cuanto me queda en la cuenta?`, `cancela el pedio ya` |
| `diminutive` | Diminutive suffixes. | `un momentito` |
| `code-switching` | Mixing Spanish with another language. | `me hace falta el refund` |
| `filler` | Discourse fillers and openers. | `a ver es que...` |
| `abbreviation` | Shortened words or SMS-style spellings. | `q`, `porfa`, `x la tarde` |
| `emoji` | Contains one or more emoji. | `me ha llegado otra cosa 🤣` |
| `repeated-punctuation` | Repeated `?`, `!` or `.` marks (`??`, `!!`, `...`). | `ok perfe, gracias!!` |
| `missing-opening-mark` | A question (or exclamation) lacking the opening `¿` (or `¡`). | `A que hora abris mañana?` |

## Style calibration

The rules below follow how people really write in chat.

- `typo` does not require a lowercase initial: about 80% of real messages start with a capital letter.
  A phrase can carry `typo` through omitted accents, a changed or transposed letter, and so on.
- A missing opening `¿` is the norm, not a defect. It is never required and never penalized.
- Target median length: about 6 words per phrase. Real chat messages are short.

The validator enforces this with two warnings:

- `low-typo-ratio`: fewer than one third of the synthetic entries in a file carry `typo`.
- `long-median-length`: the median length of the synthetic entries exceeds 10 words. It is a warning
  that does not break `--strict`.

## Example

```json
{"id": "oye-0001", "text": "oye, quiero cancelar mi pedido, ¿se puede o k?", "intent": "cancel_order", "region": "es-ES", "features": ["filler", "slang", "typo"], "synthetic": false}
```

A v0.2 entry using the optional fields:

```json
{"id": "oye-0002", "text": "q hora abren mañana??", "intent": "opening_hours", "region": "es-MX", "features": ["abbreviation", "typo", "repeated-punctuation"], "synthetic": false, "source": "inbox", "notes": "Imported from the inbox."}
```

Phrases must not contain real names, phone numbers, emails or other personal data.
