# Anonymization guide

Oye Corpus must never contain personal data. This guide explains what counts as
personal data, how to remove it, and how to check the result.

## What is personal data

Anything that identifies, or helps to identify, a real person: email addresses,
phone numbers, bank account numbers (IBAN), national ID numbers, card numbers,
street addresses and personal names. When in doubt, treat it as personal data.

## Placeholders

`oye anonymize` replaces each detected item with a placeholder.

| Marker        | Replaces                              |
|---------------|---------------------------------------|
| `<EMAIL>`     | Email addresses                       |
| `<TELEFONO>`  | Phone numbers                         |
| `<IBAN>`      | Bank account numbers (IBAN)           |
| `<DNI>`       | National ID numbers (DNI/NIE)         |
| `<DIRECCION>` | Street addresses                      |
| `<TARJETA>`   | Payment card numbers                  |
| `<NOMBRE>`    | Personal names (only those you list)  |

## Recommended workflow

1. Anonymize the file: `oye anonymize FILE --output CLEAN`.
2. Review the result by hand. The detector is not exhaustive.
3. Run `oye validate`. The `possible-pii` check has error severity: text that
   still looks like personal data makes `oye validate` fail. Findings are
   printed masked on stderr as `path:line: TYPE`. The validator calls
   `find_pii` without `names`, so proper names are not detected there.

## Usage

```bash
oye anonymize FILE [--output FILE] [--check] [--names NAME,NAME]
```

- `FILE`: a `.txt` or `.jsonl` file.
- `--output FILE`: write the result to `FILE` (default: stdout).
- `--check`: write nothing; exit with code 1 if personal data is found.
- `--names`: comma-separated proper names to replace with `<NOMBRE>`.

## Limits

- Proper names are not detected on their own. Pass them with `--names`.
- Street addresses are only detected with a prefix (`calle`, `avenida`,
  `plaza`, `paseo`, `camino`) followed by a number.
- Context is not understood: a detail that identifies someone only in
  combination with other details can be missed.
- Always review the output by hand.

## Keep the typos

Only the personal data is replaced. Leave every typo, missing accent and
capitalization exactly as it was: those mistakes are the value of the phrase.

## When not to import

If a phrase contains personal data, do not import it into the corpus. Note it
for the author instead of keeping a partially cleaned copy.

See also the [CLI reference](cli.md) and the [corpus README](https://github.com/pikaping/oye/blob/main/corpus/README.md).
