"""Frame arithmetic for the Phase 11/12 splits.

This module answers one question with no ambiguity: given the questions that
exist and the IDs already used, which IDs are still fresh? It is deliberately
pure, so the answer can be tested without a GPU, a parquet file, or a network.

Distinct from :mod:`rag_energy.data.splits`, which assigns policy folds by
hashing a question ID. This module is about phase frames and their accounting.

All ID lists are sorted before hashing so a digest is order-independent.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Mapping, Sequence
from typing import Any


class FrameError(ValueError):
    """Raised when a requested frame cannot be drawn from the available IDs."""


def collect_question_ids(document: Mapping[str, Any]) -> list[str]:
    """Return every question ID in a SQuAD-style document, in file order."""
    ids: list[str] = []
    seen: set[str] = set()
    for article in document.get("data", []):
        for paragraph in article.get("paragraphs", []):
            for qa in paragraph.get("qas", []):
                qid = qa.get("id")
                if isinstance(qid, str) and qid not in seen:
                    seen.add(qid)
                    ids.append(qid)
    return ids


def qids_from(payload: Any, names: Iterable[str] | None = None) -> set[str]:
    """Extract question IDs from any of the tracked split/frame shapes.

    Accepted shapes:
      - a list of IDs
      - {"<name>": [ids, ...], ...}
      - {"splits": {...}} or {"frames": {...}} with the above inside
      - {"<name>": {"qids": [...]}, ...}

    ``names`` restricts reading to the given keys, which is required for
    documents that also carry non-ID lists such as ``strata``.
    """
    if isinstance(payload, list):
        return {str(item) for item in payload}
    if not isinstance(payload, dict):
        raise FrameError(f"unsupported ID container: {type(payload).__name__}")

    wanted = None if names is None else set(names)
    found: set[str] = set()
    for key in ("splits", "frames"):
        if key in payload:
            found |= qids_from(payload[key], names)
    for name, value in payload.items():
        if name in {"splits", "frames"}:
            continue
        if wanted is not None and name not in wanted:
            continue
        if isinstance(value, list):
            found |= {str(item) for item in value}
        elif isinstance(value, dict) and "qids" in value:
            found |= {str(item) for item in value["qids"]}
    return found


def union_ids(sources: Iterable[Iterable[str]]) -> set[str]:
    total: set[str] = set()
    for source in sources:
        total |= {str(item) for item in source}
    return total


def fresh_ids(
    all_ids: Sequence[str],
    consumed: Iterable[str],
    n: int | None = None,
) -> list[str]:
    """IDs that are in ``all_ids`` but not in ``consumed``.

    Args:
        all_ids: every question ID in the population.
        consumed: IDs already used by any previous phase.
        n: how many fresh IDs are required. ``None`` returns all of them.

    Raises:
        FrameError: if ``n`` exceeds the fresh count, ``all_ids`` has
            duplicates, or ``consumed`` contains IDs outside the population.
    """
    population = [str(item) for item in all_ids]
    if len(population) != len(set(population)):
        raise FrameError("all_ids contains duplicate question IDs")

    used = {str(item) for item in consumed}
    outside = used - set(population)
    if outside:
        sample = sorted(outside)[:3]
        raise FrameError(f"{len(outside)} consumed IDs are not in the population, e.g. {sample}")

    fresh = sorted(set(population) - used)
    if n is None:
        return fresh
    if n < 0:
        raise FrameError("n must be non-negative")
    if n > len(fresh):
        raise FrameError(f"requested {n} fresh IDs but only {len(fresh)} available")
    return fresh[:n]


def digest(ids: Iterable[str]) -> str:
    """Stable SHA-256 over a sorted ID list."""
    ordered = sorted({str(item) for item in ids})
    return hashlib.sha256("\n".join(ordered).encode("utf-8")).hexdigest()
