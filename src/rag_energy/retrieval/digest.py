"""Deterministic SHA-256 pins for P13 retrieval indexes.

The P13 prereg requires the BM25 and dense index SHA-256 values and passage counts
to be recorded before any row; a mismatch stops the arm. This module defines one
canonical, reproducible digest over the *inputs* of an index (never over a
library-internal object whose bytes vary between versions) and verifies it against
the pins in a frozen run config. No GPU, model load or network access is used.
"""

from __future__ import annotations

import hashlib
from typing import Any

INDEX_DIGEST_VERSION = "index:v1"


def _values(obj: Any, name: str) -> list[str]:
    column = getattr(obj, name, None)
    if column is None:
        try:
            column = obj[name]
        except (TypeError, KeyError) as exc:
            raise ValueError(f"corpus is missing column {name!r}") from exc
    return [str(value) for value in column]


def corpus_digest(corpus: Any) -> str:
    """SHA-256 over passage IDs and text sorted by passage ID.

    Sorting makes the digest independent of dataframe row order. The same corpus
    preparation must yield the same digest on the local machine and on the H200.
    """
    passage_ids = _values(corpus, "passage_id")
    texts = _values(corpus, "text")
    if not passage_ids or len(passage_ids) != len(texts):
        raise ValueError("corpus must have equal, non-empty passage_id and text columns")
    ordered = sorted(zip(passage_ids, texts, strict=True))
    payload = "".join(f"{pid}\t{text}\n" for pid, text in ordered)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def index_digest(corpus: Any, config: dict[str, Any]) -> str:
    """Deterministic digest of the configured retrieval index inputs."""
    retrieval = config.get("retrieval", {})
    backend = str(retrieval.get("backend", "bm25"))
    lines: list[str] = [
        INDEX_DIGEST_VERSION,
        f"backend:{backend}",
        f"corpus:{corpus_digest(corpus)}",
        f"n_passages:{len(corpus)}",
    ]
    if backend == "bm25":
        lines.extend(
            [
                f"tokenizer:{retrieval.get('tokenizer', '')}",
                f"implementation:{retrieval.get('implementation', '')}",
                f"top_k:{int(retrieval.get('top_k', 0))}",
                f"passage_words:{int(retrieval.get('passage_words', 0))}",
            ]
        )
    elif backend == "dense":
        lines.extend(
            [
                f"encoder_repo:{retrieval.get('encoder_repo', '')}",
                f"encoder_revision:{retrieval.get('encoder_revision', '')}",
                f"dimensions:{int(retrieval.get('dimensions', 0))}",
                f"normalize:{bool(retrieval.get('normalize', False))}",
                f"similarity:{retrieval.get('similarity', '')}",
                f"query_instruction:{retrieval.get('query_instruction', '')}",
                f"passage_instruction:{retrieval.get('passage_instruction', '')}",
                f"top_k:{int(retrieval.get('top_k', 0))}",
            ]
        )
    else:
        raise ValueError(f"unsupported retrieval.backend: {backend!r}")
    return hashlib.sha256(("\n".join(lines) + "\n").encode("utf-8")).hexdigest()


def verify_index_pins(corpus: Any, config: dict[str, Any]) -> str:
    """Verify the config's pinned passage count and index digest.

    Returns the computed digest. Any mismatch raises before a run directory or a
    registry row is created, so a bad index cannot contaminate P13.
    """
    retrieval = config.get("retrieval", {})
    declared_count = retrieval.get("n_passages")
    declared_digest = str(retrieval.get("index_sha256", ""))
    if declared_digest == "TBD":
        declared_digest = ""
    # Only arms that declare pins carry a verification contract. Non-P13 test
    # fixtures and exploratory configs have no pins and are intentionally exempt.
    if declared_count is None and not declared_digest:
        return ""
    if declared_count is None or not declared_digest:
        raise ValueError("retrieval.n_passages and retrieval.index_sha256 must both be pinned")
    if int(declared_count) != len(corpus):
        raise ValueError(
            f"index passage count mismatch: config {declared_count}, corpus {len(corpus)}"
        )
    actual = index_digest(corpus, config)
    if declared_digest == "TBD" or not declared_digest:
        raise ValueError("retrieval.index_sha256 must be pinned before a P13 sweep")
    if declared_digest != actual:
        raise ValueError(
            f"index digest mismatch: config {declared_digest[:12]}..., corpus {actual[:12]}..."
        )
    return actual
