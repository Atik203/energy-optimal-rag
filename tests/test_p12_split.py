"""Tests for the P12 train-frame builder (synthetic data, no raw files)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    path = ROOT / "scripts" / "43_build_p12_split.py"
    spec = importlib.util.spec_from_file_location("p12_builder", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _doc() -> dict:
    def qa(qid: str, question: str) -> dict:
        return {"id": qid, "question": question, "answers": [{"text": "x"}]}

    return {
        "data": [
            {
                "title": "T",
                "paragraphs": [
                    {
                        "context": "some context",
                        "qas": [qa("a", "Who is it?"), qa("b", "Where is it?")],
                    }
                ],
            }
        ]
    }


def test_collect_reads_train_shape_and_strata() -> None:
    mod = _load()
    rows = mod._collect(_doc())
    assert [row["qid"] for row in rows] == ["a", "b"]
    assert rows[0]["wh_type"] == "who"
    assert rows[1]["wh_type"] == "where"
    assert rows[0]["context_id"].startswith("squad:")
    assert len(rows[0]["context_id"]) == len("squad:") + 16


def test_stratified_is_deterministic_and_capped() -> None:
    mod = _load()
    rows = [{"qid": f"q{i}", "wh_type": "what"} for i in range(10)]
    first = mod._stratified(rows, 4, 7)
    second = mod._stratified(list(reversed(rows)), 4, 7)
    assert [r["qid"] for r in first] == [r["qid"] for r in second]
    assert len(first) == 4
