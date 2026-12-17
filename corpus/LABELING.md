# Oye Corpus labeling guide

How to label entries in `corpus/data/*.jsonl`. The format is defined in [`SCHEMA.md`](SCHEMA.md)
and [`schema.json`](schema.json). Examples below are illustrative; none contains personal data.

## Golden rule: do not fix the text

Never correct the text: the typos are the value of the phrase. Keep missing accents, swapped letters,
lowercase sentence starts, missing `¿`/`¡`, odd spacing and SMS spelling exactly as written.
Label the mistakes (`typo`, `missing-opening-mark`, ...) instead of repairing them.

## Features

Pick every feature that applies, from this closed set. An entry may have an empty list only if it is plain, standard Spanish.

### `slang`
Informal or regional vocabulary.
- Positive: `cuanta plata me queda, che`, `ostia q me ha llegado otra cosa`.
- Borderline: `oye` or `anda` alone are fillers, not slang. Mild words like `vale` are not slang.

### `ellipsis`
Omitted words, telegraphic phrasing, or trailing off.
- Positive: `cita jueves tarde`, `saldo`, `se puede anular si ya pone enviado o ya no`.
- Positive: `el producto ha llegado roto y encima tarde...` (trailing `...` that leaves the idea open; also `repeated-punctuation`).
- Borderline: a `...` in the middle of a complete sentence that does not trail off is only `repeated-punctuation`; add `ellipsis` when the sentence trails off or drops words.

### `typo`
Omitted accents, swapped or changed letters, missing capitals where expected.
- Positive: `cancela el pedio ya`, `Cuanto me queda en la cuenta?`, `Cancelame` (missing accent).
- Borderline: all-lowercase text typed on purpose in a chat style counts as `typo` (missing capitals), but `typo` does not require a lowercase initial: about 80% of real messages start with a capital, and omitted accents or a changed or transposed letter are enough. Deliberate SMS spellings (`q`, `k`) are `abbreviation`, not `typo`.

### `diminutive`
Diminutive suffixes (-ito, -ita, -illo).
- Positive: `un momentito`, `una cosita rapida`.
- `ahorita` is a diminutive in Mexico: label it.
- Borderline: lexicalized words (`cafetería`) and names of things that only look diminutive (`bolsillo`) are not labeled.

### `code-switching`
Spanish mixed with another language.
- Positive: `me hace falta el refund`, `quiero hacer el checkout`.
- Borderline: widely adopted loanwords (`email`, `wifi`) are not labeled; brand names are not labeled.

### `filler`
Discourse fillers and openers that carry no request.
- Positive: `a ver es que...`, `eh, me podrias decir`, `oye,`.
- Borderline: a greeting that is the whole request (`hola`) is the `greeting` intent, not a filler.

### `abbreviation`
Shortened words or SMS-style spelling.
- Positive: `q`, `porfa`, `x la tarde`, `cta`, `pls`.
- Borderline: `xd` and similar chat interjections count as `abbreviation`.

### `emoji`
Contains one or more emoji.
- Positive: `me ha llegado otra cosa 🤣`.
- Borderline: text emoticons such as `:)` are not emoji; label them `slang` only if they are informal in context.

### `repeated-punctuation`
Repeated `?`, `!` or `.` (`??`, `!!`, `...`).
- Positive: `ok perfe, gracias!!`, `se puede??`, `llego roto...`.
- Borderline: a single `!` or `?` is not repeated. A normal full stop is not labeled.

### `missing-opening-mark`
A question or exclamation lacking the opening `¿` or `¡`.
- Positive: `A que hora abris mañana?`, `gracias por todo!`.
- Borderline: if the text has no question at all, do not label. If the opening mark is present, do not label, even if the closing one is missing.

## Quality rules checked by the validator

`python -m corpus.validate` applies three rules to synthetic entries. All are warnings; the first two fail with `--strict`.

- `no-colloquial-feature`: every synthetic phrase needs at least one feature. Do not write standard,
  complete phrases such as a customer-service manual would.
- `low-typo-ratio`: at least one third of the synthetic entries in a file must carry `typo`
  (omitted accents, changed or transposed letters, no capitals, no opening marks).
- `long-median-length`: the median length of the synthetic entries should stay near 6 words, as in real chat.
  It warns above 10 words and does not break `--strict`.

The opening `¿` is optional: real chat rarely uses it, so its absence is never a problem.
Use `--ignore CODE` to skip a rule when you have a good reason.

## Intents

Intents used in `corpus/data` (snake_case):

- `book_appointment`
- `cancel_order`
- `change_address`
- `check_balance`
- `complaint`
- `farewell`
- `greeting`
- `invoice_request`
- `opening_hours`
- `payment_failed`
- `refund_status`
- `reset_password`
- `return_item`
- `talk_to_human`
- `track_order`

Reuse an existing intent when it fits. A new intent must be snake_case, describe what the speaker wants,
and be added to this list in the same change.

## Region format

`region` is a closed set: `es-ES`, `es-MX`, `es-AR`, `es-CO`, `es-CL`, `es-PE`, `es-VE`, `es-UY` or `neutral`.
Any other value (for example `es-BO` or `es-mx`) makes the validator fail with `unknown region`.
To add a region, extend the `region` enum in `schema.json` and this list in the same change.

How to choose:

1. Label the region of the speaker, not of the topic.
2. Pick the country when the phrase has a clear marker: vocabulary (`che`, `wey`, `parce`, `tío`), voseo (`vos tenés`), or a local expression.
3. Use `neutral` when there is no regional marker and any Spanish speaker could have written it. Do not use `neutral` as a fallback for "not sure" when a marker exists.
4. If the country is not in the list, use `neutral` and mention it in the pull request.

## The `synthetic` field

- `true`: written or generated (by a model or by hand) rather than collected from real speech.
- `false`: genuinely collected from a real person, anonymized.
- Default is `false`, so always set it explicitly. When unsure, use `true`.

## The `source` and `notes` fields

Both are optional (schema v0.2); see [`SCHEMA.md`](SCHEMA.md#schema-version).

- `source`: set it when the origin is worth recording: `collected` (gathered from real speech),
  `synthetic` (written or generated) or `inbox` (imported from `corpus/inbox/`). It never replaces `synthetic`,
  which stays the authority on whether a phrase was generated. Leave it out when there is nothing to add.
- `notes`: set it only when an annotator needs context that the other fields cannot carry, such as why a
  borderline feature was chosen. Keep it short, in English, and free of personal data. Never use it to
  describe a correction of the text.

## Anonymization

Phrases must not contain real:
- names (people or small businesses),
- phone numbers,
- email addresses,
- street addresses,
- bank account, card or ID numbers.

Phrases with such data are not imported. Never replace them with a "similar" real value, and do not alter the
rest of the text beyond what is needed (see the golden rule). Generic words (`mi cuenta`, `mi pedido`) are fine.
