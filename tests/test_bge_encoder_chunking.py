"""Regression test for bounded-memory BGE encoding on the H200 host."""

from __future__ import annotations

from rag_energy.retrieval.encoder import ENCODE_BATCH_SIZE, chunked


def test_chunked_preserves_order_and_bounds_batch_size() -> None:
    texts = [str(i) for i in range(ENCODE_BATCH_SIZE * 2 + 3)]
    batches = chunked(texts)
    assert len(batches) == 3
    assert max(len(batch) for batch in batches) == ENCODE_BATCH_SIZE
    assert [text for batch in batches for text in batch] == texts


def test_chunked_empty_input() -> None:
    assert chunked([]) == []


def test_chunked_rejects_invalid_batch_size() -> None:
    from pytest import raises

    with raises(ValueError):
        chunked(["a"], 0)
