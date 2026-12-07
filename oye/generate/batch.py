"""Generate a quality-checked batch of synthetic corpus entries.

Quality rules (see CLAUDE.md, "Calidad del corpus"):

* every variant carries at least one colloquial feature, otherwise it is dropped;
* variants whose normalized text matches an existing entry (or an earlier
  variant of the batch) are dropped, using the validator's ``normalize_text``;
* at least one third of the batch carries ``typo``. Decision: when the quota is
  not met we drop surplus variants without ``typo`` (from the end of the batch)
  until it is. If the batch has no ``typo`` variant at all there is nothing to
  rebalance and ``BatchQualityError`` is raised instead of returning a batch
  that breaks the rule.

Ids continue after the highest ``oye-NNNN`` id found in ``entries``.
"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Sequence

from corpus.loader import Entry
from corpus.validate import normalize_text
from oye.generate.base import VariantGenerator
from oye.generate.entries import build_variant_entries

_ID_NUM = re.compile(r"^oye-(\d+)$")


class BatchQualityError(ValueError):
    """Raised when a batch cannot satisfy the corpus quality rules."""


def _next_id(entries: Sequence[Entry]) -> int:
    nums = [int(m.group(1)) for e in entries if (m := _ID_NUM.match(e.id))]
    return max(nums, default=0) + 1


def generate_batch(
    entries: Sequence[Entry], generator: VariantGenerator, per_entry: int
) -> list[Entry]:
    """Return new synthetic entries: ``per_entry`` candidates per source entry,
    filtered by the quality rules. ``entries`` are the sources and also the
    existing corpus used for duplicate detection."""
    if per_entry < 0:
        raise ValueError("per_entry must be non-negative")
    seen = {normalize_text(e.text) for e in entries}
    kept: list[Entry] = []
    for source in entries:
        texts = generator.generate(source, per_entry)
        for cand in build_variant_entries(source, texts, 0):
            key = normalize_text(cand.text)
            if not cand.features or key in seen:
                continue
            seen.add(key)
            kept.append(cand)

    typos = sum(1 for e in kept if "typo" in e.features)
    if kept and typos == 0:
        raise BatchQualityError(
            "no generated variant carries 'typo'; at least a third of the batch must"
        )
    max_plain = 2 * typos  # typos / (typos + plain) >= 1/3
    plain = 0
    final: list[Entry] = []
    for e in kept:
        if "typo" not in e.features:
            plain += 1
            if plain > max_plain:
                continue
        final.append(e)

    start = _next_id(entries)
    return [
        dataclasses.replace(e, id=f"oye-{start + i:04d}") for i, e in enumerate(final)
    ]
