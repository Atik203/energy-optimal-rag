"""Invariants for the prepared, not-yet-executed H200 Qwen rerun."""

from __future__ import annotations

import hashlib

import pytest

from rag_energy.config import REPO_ROOT, resolve_run_config
from rag_energy.runner_accuracy import _resolve_prereg

PAIRS = {
    "h200r_p2a_hotpot_qwen8b": "h200_p2a_hotpot_qwen8b",
    "h200r_p2b_qwen14b": "h200_p2b_qwen14b",
    "h200r_p12_train_qwen8b": "h200_p12_train_qwen8b",
    "h200r_p12b_seeds_qwen8b": "h200_p12b_seeds_qwen8b",
    "h200r_p12b_seeds2_qwen8b": "h200_p12b_seeds2_qwen8b",
    "h200r_p12d_train_k0_qwen8b": "h200_p12d_train_k0_qwen8b",
    "h200r_p13_bm25_qwen8b": "h200_p13_bm25_qwen8b",
    "h200r_p13_dense_qwen8b": "h200_p13_dense_qwen8b",
    "h200r_p13_probe_4k_qwen8b": "h200_p13_probe_4k_qwen8b",
    "h200r_p13_probe_16k_qwen8b": "h200_p13_probe_16k_qwen8b",
    "h200r_p16_nq_qwen8b": "h200_p16_nq_qwen8b",
}
EXPECTED_ROWS = sum(
    len(resolve_run_config(REPO_ROOT / "configs/runs" / f"{stem}.toml").data["k_grid"])
    * resolve_run_config(REPO_ROOT / "configs/runs" / f"{stem}.toml").data["n_questions"]
    for stem in PAIRS
)


@pytest.mark.parametrize(("new", "old"), PAIRS.items())
def test_rerun_config_preserves_frozen_design(new: str, old: str) -> None:
    new_spec = resolve_run_config(REPO_ROOT / "configs/runs" / f"{new}.toml")
    old_spec = resolve_run_config(REPO_ROOT / "configs/runs" / f"{old}.toml")
    data = new_spec.data
    assert data["run_id"] == f"{new}_v1"
    assert data["study"] == "h200-rerun-v1"
    assert data["provenance"]["prereg"] == "prereg-h200-rerun-v1"
    assert data["provenance"]["freeze_tag"] == "h200-rerun-v1"
    assert data["frame"] == old_spec.data["frame"]
    assert data["k_grid"] == old_spec.data["k_grid"]
    assert data["seed"] == old_spec.data["seed"]
    assert data["reader"]["revision"] == old_spec.data["reader"]["revision"]
    assert data["reader"]["enable_thinking"] is False
    assert data["reader"]["max_tokens"] == old_spec.data["reader"]["max_tokens"] == 24
    assert data["energy"]["claim"] is False


def test_rerun_prereg_is_frozen_and_row_total_matches() -> None:
    path = REPO_ROOT / "prereg/prereg-h200-rerun-v1.md"
    witness = REPO_ROOT / "prereg/prereg-h200-rerun-v1.md.sha256"
    value = hashlib.sha256(path.read_bytes()).hexdigest()
    assert witness.read_text(encoding="utf-8").split()[0] == value
    spec = resolve_run_config(REPO_ROOT / "configs/runs/h200r_p13_bm25_qwen8b.toml")
    assert _resolve_prereg(REPO_ROOT, spec.data)[0] == value
    assert EXPECTED_ROWS == 59_540
