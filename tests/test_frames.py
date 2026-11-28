"""Tests for the Phase 11 split arithmetic (CPU only, no data files)."""

from __future__ import annotations

import pytest

from rag_energy.data.frames import (
    FrameError,
    collect_question_ids,
    digest,
    fresh_ids,
    qids_from,
    union_ids,
)


def _doc(*ids: str) -> dict:
    return {
        "data": [
            {"paragraphs": [{"qas": [{"id": qid} for qid in ids]}]},
        ]
    }


def test_collect_question_ids_reads_nested_squad_shape() -> None:
    assert collect_question_ids(_doc("a", "b")) == ["a", "b"]


def test_collect_question_ids_skips_duplicates_and_non_strings() -> None:
    document = {
        "data": [
            {
                "paragraphs": [
                    {"qas": [{"id": "a"}, {"id": "a"}, {"id": 3}, {}]},
                ]
            }
        ]
    }
    assert collect_question_ids(document) == ["a"]


def test_qids_from_accepts_all_tracked_shapes() -> None:
    assert qids_from(["a", "b"]) == {"a", "b"}
    assert qids_from({"splits": {"p1": ["a"]}}) == {"a"}
    assert qids_from({"frames": {"qc": {"qids": ["b"]}}}) == {"b"}


def test_qids_from_ignores_non_id_lists_when_names_given() -> None:
    payload = {"strata": ["what", "who"], "splits": {"p1": ["a"]}}
    assert qids_from(payload, ("p1",)) == {"a"}
    assert "what" in qids_from(payload)


def test_fresh_ids_returns_only_unused_sorted() -> None:
    assert fresh_ids(["c", "a", "b"], {"a"}) == ["b", "c"]


def test_fresh_ids_caps_at_n() -> None:
    assert fresh_ids(["a", "b", "c"], {"b"}, n=1) == ["a"]


def test_fresh_ids_raises_when_pool_too_small() -> None:
    with pytest.raises(FrameError, match="only 1 available"):
        fresh_ids(["a", "b"], {"a"}, n=2)


def test_fresh_ids_rejects_consumed_outside_population() -> None:
    with pytest.raises(FrameError, match="not in the population"):
        fresh_ids(["a"], {"a", "z"})


def test_fresh_ids_rejects_duplicate_population() -> None:
    with pytest.raises(FrameError, match="duplicate"):
        fresh_ids(["a", "a"], set())


def test_union_and_digest_are_order_independent() -> None:
    assert union_ids([["a"], ["b", "a"]]) == {"a", "b"}
    assert digest(["b", "a"]) == digest(["a", "b"])
    assert digest(["a"]) != digest(["a", "b"])
