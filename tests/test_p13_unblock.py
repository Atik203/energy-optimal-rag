"""P13 prerequisite tests: deterministic index pins and the frozen 200-ID probe frame."""

from __future__ import annotations

import copy
import json

import pytest

from rag_energy.config import REPO_ROOT, resolve_run_config
from rag_energy.data.frames import digest
from rag_energy.retrieval.digest import index_digest, verify_index_pins


def _bm25_config() -> dict:
    path = REPO_ROOT / "configs/runs/h200_p13_bm25_qwen8b.toml"
    return resolve_run_config(path, root=REPO_ROOT).data


def _dense_config() -> dict:
    path = REPO_ROOT / "configs/runs/h200_p13_dense_qwen8b.toml"
    return resolve_run_config(path, root=REPO_ROOT).data


class _Corpus:
    """Minimal dataframe-like corpus with the columns the digest helper reads."""

    columns = ["passage_id", "text"]

    def __init__(self, rows: list[tuple[str, str]]):
        self._rows = rows

    def __len__(self) -> int:
        return len(self._rows)

    @property
    def passage_id(self) -> list[str]:
        return [row[0] for row in self._rows]

    @property
    def text(self) -> list[str]:
        return [row[1] for row in self._rows]


def test_index_digest_is_deterministic_and_order_invariant() -> None:
    corpus = _Corpus([("b", "second"), ("a", "first")])
    other = _Corpus([("a", "first"), ("b", "second")])
    config = _bm25_config()
    assert index_digest(corpus, config) == index_digest(other, config)


def test_index_digest_changes_with_pinned_fields() -> None:
    corpus = _Corpus([("a", "first")])
    config = copy.deepcopy(_bm25_config())
    baseline = index_digest(corpus, config)
    config["retrieval"]["top_k"] = 64
    assert index_digest(corpus, config) != baseline


def test_verify_index_pins_accepts_real_pinned_configs() -> None:
    """The P13 pins must be recomputable from the frozen corpus and config."""
    import pandas as pd

    corpus = pd.read_parquet(REPO_ROOT / "data/processed/squad_corpus.parquet")
    for config in (_bm25_config(), _dense_config()):
        verify_index_pins(corpus, config)


def test_verify_index_pins_rejects_a_mismatch() -> None:
    corpus = _Corpus([("a", "first")])
    config = copy.deepcopy(_bm25_config())
    with pytest.raises(ValueError, match="index (passage count|digest) mismatch"):
        verify_index_pins(corpus, config)


def test_longest_prompt_frame_is_frozen() -> None:
    path = REPO_ROOT / "data/splits/replacement_h200_subsets.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    ids = document["splits"].get("p13_longest_prompt_ids")
    assert isinstance(ids, list) and len(ids) == 200
    assert len(set(ids)) == 200
    assert document["digests"]["p13_longest_prompt_ids"] == digest(ids)
    assert document["counts"]["p13_longest_prompt_ids"] == 200


@pytest.mark.parametrize(
    "name", ["h200_p13_probe_4k_qwen8b.toml", "h200_p13_probe_16k_qwen8b.toml"]
)
def test_probe_configs_are_frozen(name: str) -> None:
    data = resolve_run_config(REPO_ROOT / "configs/runs" / name, root=REPO_ROOT).data
    assert data["id_split"] == "p13_longest_prompt_ids"
    assert data["frame"]["id_split"] == "p13_longest_prompt_ids"
    assert data["frame"]["count"] == 200
    assert data["frame"]["digest"] != "TBD"
    assert data["design"]["status"] == "frozen"
    assert data["design"]["open_fields"] == []
    assert data["retrieval"]["index_sha256"] != "TBD"
