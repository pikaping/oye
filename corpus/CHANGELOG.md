# Oye Corpus changelog

## 0.3

Corpus release 0.3 (`CORPUS_VERSION = "0.3"`).

Content:

- 300 phrases in 5 batches: `oye-es-001` (50), `oye-es-002` (50), `oye-es-003` (40),
  `oye-es-004` (80) and `oye-es-005` (80).
- 260 synthetic and 40 real phrases.
- Regions: es-ES 77, es-MX 40, es-AR 35, es-CO 35, es-CL 35, es-PE 26, es-VE 26, es-UY 26.

Schema v0.2:

- New optional field `source` (`collected`, `synthetic` or `inbox`).
- New optional field `notes` for annotators.
- See [SCHEMA.md](SCHEMA.md#schema-version).

Style statistics:

- `python -m corpus.stats` prints the corpus version and, for synthetic and real phrases,
  the count, median words, share of lowercase starts and share of `typo`.
- A `long-median-length` warning is emitted when the synthetic median length is above 10 words.
  It never breaks `--strict`.

Recalibrated typo rules:

- `typo` no longer requires a lowercase initial (omitted accents, changed letters and so on are enough).
- `low-typo-ratio` warns when fewer than one third of the synthetic entries in a file carry `typo`.

Validator (`python -m corpus.validate`):

- Possible personal data detection (`possible-pii`).
- Exact duplicates (error) and near-duplicates (warning).
- Quality rules and region concentration warnings.
