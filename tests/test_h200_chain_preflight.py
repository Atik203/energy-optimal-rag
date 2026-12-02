"""Preflight every queued H200 phase with a tiny fake-reader sweep.

Catches setup failures (frame source, train/dev dispatch, index pins, prereg,
manifest, registry) before the chain reaches a phase, without a GPU or a model
download. P16 is checked statically: its 1M-passage BM25 index is too large for
a unit-test smoke.
"""

from __future__ import annotations

import csv
import json
from collections.abc import Sequence
from pathlib import Path

import pytest

from rag_energy.config import REPO_ROOT, resolve_run_config
from rag_energy.data.frames import digest
from rag_energy.readers.base import ReaderResult
from rag_energy.runner_accuracy import build_accuracy_index, run_accuracy_sweep

QUEUED = (
    "h200_p12b_seeds_qwen8b",
    "h200_p12b_seeds2_qwen8b",
    "h200_p12d_train_k0_qwen8b",
    "h200_p13_bm25_qwen8b",
    "h200_p13_dense_qwen8b",
    "h200_p13_probe_4k_qwen8b",
    "h200_p13_probe_16k_qwen8b",
)


class FakeReader:
    name = "preflight-fake"

    def generate(self, question: str, passages: Sequence[str], nonce: str) -> ReaderResult:
        return ReaderResult("unknown", 0.0, prompt_tokens=10, output_tokens=1)


def _fake_encoder(texts: Sequence[str]) -> list[list[float]]:
    """Deterministic 768-d vectors; only shape matters for a preflight."""
    return [[float(len(text) % 7 + 1)] * 768 for text in texts]


@pytest.mark.parametrize("stem", QUEUED)
def test_queued_phase_starts_and_writes_rows(stem: str, tmp_path: Path) -> None:
    spec = resolve_run_config(REPO_ROOT / "configs/runs" / f"{stem}.toml", root=REPO_ROOT)
    config = spec.data
    registry = tmp_path / "registry.csv"
    encoder = _fake_encoder if config.get("retrieval", {}).get("backend") == "dense" else None
    raw = run_accuracy_sweep(
        REPO_ROOT / "configs/runs" / f"{stem}.toml",
        root=REPO_ROOT,
        out_root=tmp_path / "runs",
        registry_path=registry,
        reader=FakeReader(),
        encoder=encoder,
        limit_questions=2,
        mark_completed=False,
    )
    with raw.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 2 * len(config["k_grid"]), (stem, len(rows))
    assert {row["run_id"] for row in rows} == {spec.run_id}
    manifest = json.loads((raw.parent / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["energy_claim"] is False
    assert manifest["counts"]["questions"] == 2


def test_prebuilt_dense_index_can_be_injected(tmp_path: Path) -> None:
    """The CPU index build must be usable before a GPU reader is loaded."""
    stem = "h200_p13_dense_qwen8b"
    config_path = REPO_ROOT / "configs/runs" / f"{stem}.toml"
    index = build_accuracy_index(config_path, root=REPO_ROOT, encoder=_fake_encoder)
    raw = run_accuracy_sweep(
        config_path,
        root=REPO_ROOT,
        out_root=tmp_path / "runs",
        registry_path=tmp_path / "registry.csv",
        reader=FakeReader(),
        encoder=_fake_encoder,
        index=index,
        limit_questions=2,
        mark_completed=False,
    )
    with raw.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 2 * len(resolve_run_config(config_path).data["k_grid"])


def test_p16_frame_and_corpus_are_pin_ready() -> None:
    spec = resolve_run_config(REPO_ROOT / "configs/runs/h200_p16_nq_qwen8b.toml")
    config = spec.data
    frame = json.loads((REPO_ROOT / "data/splits/replacement_nq.json").read_text(encoding="utf-8"))
    ids = frame["splits"][config["id_split"]]
    assert len(ids) == config["frame"]["count"] == 1000
    assert digest(ids) == config["frame"]["digest"]
    assert (REPO_ROOT / "data/processed/nq_open_questions.parquet").is_file()
    assert (REPO_ROOT / "data/processed/nq_wiki_1m.parquet").is_file()
    assert config["corpus"]["n_passages"] == 1_000_000
