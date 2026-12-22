"""Address token normalization for matching.

Coerce already trims and collapses whitespace. Matching also case-folds,
strips punctuation, and expands street suffixes from the rule pack.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence

_TOKEN_SPLIT = re.compile(r"[^a-z0-9]+")


def address_tokens(
    address: str | None,
    suffix_aliases: Mapping[str, str],
) -> tuple[str, ...]:
    """Return lowercase address tokens with street suffixes expanded."""
    if address is None:
        return ()
    folded = str(address).strip().lower()
    if not folded:
        return ()
    tokens: list[str] = []
    for raw in _TOKEN_SPLIT.split(folded):
        if not raw:
            continue
        tokens.append(suffix_aliases.get(raw, raw))
    return tuple(tokens)


def normalize_address(
    address: str | None,
    suffix_aliases: Mapping[str, str],
) -> str | None:
    """Canonical matching key for a street address, or None when missing."""
    tokens = address_tokens(address, suffix_aliases)
    if not tokens:
        return None
    return " ".join(tokens)


def token_overlap(left: Sequence[str], right: Sequence[str]) -> float:
    """Jaccard overlap of two token sequences. Empty vs empty is 1.0."""
    left_set = set(left)
    right_set = set(right)
    if not left_set and not right_set:
        return 1.0
    if not left_set or not right_set:
        return 0.0
    return len(left_set & right_set) / len(left_set | right_set)
