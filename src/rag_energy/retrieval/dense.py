"""Dense bi-encoder retrieval for accuracy-only H200 sweeps.

The encoder is injected by the caller; this module never loads weights, contacts
a model hub or downloads data. Encoder repo/revision, dimensions, normalization,
similarity and query/passage instructions all come from the run config (which
must mirror the frozen prereg). Raw accuracy rows stay energy-free.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

from rag_energy.retrieval.bm25 import RetrievedPassage

Encoder = Callable[[Sequence[str]], Sequence[Sequence[float]]]
SUPPORTED_SIMILARITIES: tuple[str, ...] = ("cosine", "dot")


def _require_pins(retrieval: dict[str, Any]) -> tuple[str, str, int, bool, str, str, str]:
    """Validate the frozen dense-retriever settings from the run config."""
    repo = str(retrieval.get("encoder_repo", "")).strip()
    revision = str(retrieval.get("encoder_revision", "")).strip()
    if not repo or not revision:
        raise ValueError(
            "dense retrieval requires pinned retrieval.encoder_repo and retrieval.encoder_revision"
        )
    dimensions = retrieval.get("dimensions")
    if not isinstance(dimensions, int) or isinstance(dimensions, bool) or dimensions < 1:
        raise ValueError("retrieval.dimensions must be a positive integer")
    normalize = retrieval.get("normalize")
    if not isinstance(normalize, bool):
        raise ValueError("retrieval.normalize must be a boolean")
    similarity = str(retrieval.get("similarity", ""))
    if similarity not in SUPPORTED_SIMILARITIES:
        raise ValueError(
            f"unsupported retrieval.similarity {similarity!r}; "
            f"expected one of {SUPPORTED_SIMILARITIES}"
        )
    # No instruction is invented here: an absent key means no instruction.
    query_instruction = str(retrieval.get("query_instruction", ""))
    passage_instruction = str(retrieval.get("passage_instruction", ""))
    return repo, revision, dimensions, normalize, similarity, query_instruction, passage_instruction


def _embed(
    encoder: Encoder,
    texts: Sequence[str],
    dimensions: int,
    *,
    what: str,
) -> np.ndarray:
    """Encode a batch and enforce the configured shape and finiteness."""
    try:
        matrix = np.asarray(list(encoder(texts)), dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"dense encoder returned a non-numeric or ragged matrix for {what}"
        ) from exc
    expected = (len(texts), dimensions)
    if matrix.ndim != 2 or matrix.shape != expected:
        raise ValueError(
            f"dense encoder returned shape {matrix.shape} for {what}; "
            f"expected {expected} from retrieval.dimensions={dimensions}"
        )
    if not np.isfinite(matrix).all():
        raise ValueError(f"dense encoder returned non-finite values for {what}")
    return matrix


def _l2_normalize(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    if np.any(norms == 0):
        raise ValueError("dense encoder returned a zero vector; cannot L2-normalize")
    return matrix / norms


@dataclass(frozen=True)
class DenseIndex:
    """One global cosine/dot index over a fixed passage embedding matrix."""

    passage_ids: tuple[str, ...]
    texts: tuple[str, ...]
    vectors: np.ndarray
    encoder: Encoder
    dimensions: int
    normalize: bool
    similarity: str
    query_instruction: str
    passage_instruction: str

    @classmethod
    def from_corpus(
        cls,
        corpus: Any,
        retrieval: dict[str, Any],
        *,
        encoder: Encoder | None = None,
    ) -> DenseIndex:
        """Encode the fixed passage pool once using the injected encoder."""
        (
            repo,
            revision,
            dimensions,
            normalize,
            similarity,
            query_instruction,
            passage_instruction,
        ) = _require_pins(retrieval)
        if encoder is None or not callable(encoder):
            raise ValueError(
                f"retrieval.backend='dense' requires a locally loaded encoder for "
                f"{repo}@{revision}; inject encoder=... into the runner; "
                "this module never downloads weights"
            )
        columns = getattr(corpus, "columns", [])
        missing = [column for column in ("passage_id", "text") if column not in columns]
        if missing:
            raise ValueError(f"dense corpus is missing columns {missing}")
        ordered = (
            corpus.sort_values("passage_id").reset_index(drop=True)
            if hasattr(corpus, "sort_values")
            else corpus
        )
        passage_ids = tuple(str(value) for value in ordered["passage_id"])
        texts = tuple(str(value) for value in ordered["text"])
        if not texts:
            raise ValueError("dense corpus is empty")
        if len(set(passage_ids)) != len(passage_ids):
            raise ValueError("dense corpus has duplicate passage IDs")

        inputs = [f"{passage_instruction}{text}" for text in texts]
        vectors = _embed(encoder, inputs, dimensions, what="passages")
        if normalize:
            vectors = _l2_normalize(vectors)
        return cls(
            passage_ids=passage_ids,
            texts=texts,
            vectors=vectors,
            encoder=encoder,
            dimensions=dimensions,
            normalize=normalize,
            similarity=similarity,
            query_instruction=query_instruction,
            passage_instruction=passage_instruction,
        )

    def search(self, question_id: str, query: str, k: int) -> list[RetrievedPassage]:
        """Return the top-``k`` passages for one question in rank order."""
        if k < 0:
            raise ValueError("k must be non-negative")
        if k == 0:
            return []
        vector = _embed(
            self.encoder,
            [f"{self.query_instruction}{query}"],
            self.dimensions,
            what="query",
        )[0]
        if self.similarity == "cosine":
            vector = _l2_normalize(vector.reshape(1, -1))[0]
        scores = self.vectors @ vector
        order = np.argsort(-scores, kind="stable")[:k]
        return [
            RetrievedPassage(
                passage_id=self.passage_ids[int(index)],
                text=self.texts[int(index)],
                score=float(scores[int(index)]),
                rank=rank,
            )
            for rank, index in enumerate(order, start=1)
        ]

    @property
    def scope(self) -> str:
        return "global"
