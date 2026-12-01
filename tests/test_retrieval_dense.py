"""CPU-only tests for the injectable dense retrieval path."""

from __future__ import annotations

import pytest

pytest.importorskip("pandas")
pytest.importorskip("numpy")

import pandas as pd

from rag_energy.retrieval.dense import DenseIndex
from rag_energy.retrieval.index import RetrievalIndex, build_index_for_config

RETRIEVAL = {
    "backend": "dense",
    "encoder_repo": "local/fake-encoder",
    "encoder_revision": "a" * 40,
    "dimensions": 2,
    "normalize": True,
    "similarity": "cosine",
    "top_k": 32,
    "query_instruction": "q: ",
    "passage_instruction": "",
}


class Encoder:
    """A fixed-vector encoder; no model, filesystem or network access."""

    def __init__(self, vectors: dict[str, list[float]]) -> None:
        self.vectors = vectors
        self.batches: list[list[str]] = []

    def __call__(self, texts) -> list[list[float]]:
        batch = [str(text) for text in texts]
        self.batches.append(batch)
        return [self.vectors[text] for text in batch]


def _corpus() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"passage_id": "p1", "context_id": "", "text": "A doc"},
            {"passage_id": "p2", "context_id": "", "text": "B doc"},
            {"passage_id": "p3", "context_id": "", "text": "C doc"},
        ]
    )


def test_cosine_uses_config_instruction_and_l2_normalization() -> None:
    encoder = Encoder(
        {
            "A doc": [1.0, 0.0],
            "B doc": [0.0, 1.0],
            "C doc": [1.0, 1.0],
            "q: A": [2.0, 0.0],  # magnitude must not affect cosine
        }
    )
    index = DenseIndex.from_corpus(_corpus(), RETRIEVAL, encoder=encoder)

    results = index.search("any-qid", "A", 2)

    assert [result.passage_id for result in results] == ["p1", "p3"]
    assert [result.rank for result in results] == [1, 2]
    assert all(isinstance(result.score, float) for result in results)
    assert encoder.batches[0] == ["A doc", "B doc", "C doc"]
    assert encoder.batches[1] == ["q: A"]
    assert index.scope == "global"


def test_dot_similarity_without_normalization_uses_raw_magnitudes() -> None:
    retrieval = {**RETRIEVAL, "normalize": False, "similarity": "dot", "query_instruction": ""}
    encoder = Encoder(
        {"A doc": [1.0, 0.0], "B doc": [3.0, 0.0], "C doc": [0.0, 1.0], "A": [1.0, 0.0]}
    )
    index = DenseIndex.from_corpus(_corpus(), retrieval, encoder=encoder)

    results = index.search("any-qid", "A", 2)

    assert [result.passage_id for result in results] == ["p2", "p1"]
    assert encoder.batches[1] == ["A"]
    assert index.search("any-qid", "A", 0) == []


def test_dense_index_validates_pins_and_never_downloads() -> None:
    vectors = {
        "A doc": [1.0, 0.0, 0.0],
        "B doc": [0.0, 1.0, 0.0],
        "C doc": [0.0, 0.0, 1.0],
        "q: A": [1.0, 0.0, 0.0],
    }
    with pytest.raises(ValueError, match="encoder_revision"):
        DenseIndex.from_corpus(
            _corpus(),
            {key: value for key, value in RETRIEVAL.items() if key != "encoder_revision"},
            encoder=Encoder(vectors),
        )
    with pytest.raises(ValueError, match="dimensions"):
        DenseIndex.from_corpus(_corpus(), RETRIEVAL, encoder=Encoder(vectors))
    with pytest.raises(ValueError, match="similarity"):
        DenseIndex.from_corpus(
            _corpus(),
            {**RETRIEVAL, "similarity": "jaccard"},
            encoder=Encoder({"A doc": [1.0, 0.0]}),
        )
    with pytest.raises(ValueError, match="local/fake-encoder.*" + "a" * 40):
        DenseIndex.from_corpus(_corpus(), RETRIEVAL)


def test_build_index_for_config_dispatches_on_backend() -> None:
    config = {"retrieval": RETRIEVAL}
    dense = build_index_for_config(
        _corpus(),
        config,
        encoder=Encoder({"A doc": [1.0, 0.0], "B doc": [0.0, 1.0], "C doc": [1.0, 1.0]}),
    )
    assert isinstance(dense, DenseIndex)

    bm25 = build_index_for_config(_corpus(), {"retrieval": {"backend": "bm25"}})
    assert isinstance(bm25, RetrievalIndex)

    with pytest.raises(ValueError, match="backend"):
        build_index_for_config(_corpus(), {"retrieval": {"backend": "lsi"}})
