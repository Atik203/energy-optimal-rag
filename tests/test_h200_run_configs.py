"""Contract tests for the free H200 accuracy-only run configs.

No GPU, no weights and no network: these tests only read tracked TOML and the
pinned manifest. They check that every planned H200 phase has a config, that the
model/engine/frame pins come from ``data/manifest.json`` and that the row counts
sum to the 101,820 rows in ``UPDATE_PLAN.md`` §9.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from rag_energy.config import REPO_ROOT, resolve_run_config, validate_all

MANIFEST_PATH = REPO_ROOT / "data" / "manifest.json"


def _manifest() -> dict:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


# stem -> (phase, dataset, frame key or "TBD", n per seed, k_grid, model key,
#          context, batch, order seeds, planned rows)
EXPECTED: dict[str, tuple[str, str, str, int, list[int], str, int, int, int, int]] = {
    "h200_p2a_hotpot_qwen8b": (
        "P2a",
        "hotpot",
        "hotpot_transport",
        500,
        [0, 1, 2, 4, 8, 10],
        "primary",
        4096,
        16,
        1,
        3000,
    ),
    "h200_p2b_llama8b": ("P2b", "squad", "dev_all", 10570, [4, 32], "llama8b", 4096, 16, 1, 21140),
    "h200_p2b_qwen14b": ("P2b", "squad", "dev_all", 10570, [4, 32], "qwen14b", 4096, 8, 1, 21140),
    "h200_p2b_gemma12b": (
        "P2b",
        "squad",
        "dev_all",
        10570,
        [4, 32],
        "gemma12b",
        4096,
        8,
        1,
        21140,
    ),
    "h200_p12_train_qwen8b": (
        "P12",
        "squad",
        "train_10500",
        10500,
        [4, 32],
        "primary",
        4096,
        16,
        1,
        21000,
    ),
    "h200_p12b_seeds_qwen8b": (
        "P12b",
        "squad",
        "p12b_train_ids",
        500,
        [4, 32],
        "primary",
        4096,
        16,
        1,
        1000,
    ),
    "h200_p12b_seeds2_qwen8b": (
        "P12b",
        "squad",
        "p12b_train_ids",
        500,
        [4, 32],
        "primary",
        4096,
        16,
        1,
        1000,
    ),
    "h200_p12d_train_k0_qwen8b": (
        "P12d",
        "squad",
        "p12d_train_k0_ids",
        1000,
        [0],
        "primary",
        4096,
        16,
        1,
        1000,
    ),
    "h200_p13_bm25_qwen8b": (
        "P13",
        "squad",
        "p13_nested_ids",
        1000,
        [4, 32],
        "primary",
        4096,
        16,
        1,
        2000,
    ),
    "h200_p13_dense_qwen8b": (
        "P13",
        "squad",
        "p13_nested_ids",
        1000,
        [4, 32],
        "primary",
        4096,
        16,
        1,
        2000,
    ),
    "h200_p13_probe_4k_qwen8b": (
        "P13",
        "squad",
        "p13_longest_prompt_ids",
        200,
        [32],
        "primary",
        4096,
        1,
        1,
        200,
    ),
    "h200_p13_probe_16k_qwen8b": (
        "P13",
        "squad",
        "p13_longest_prompt_ids",
        200,
        [64],
        "primary",
        16384,
        1,
        1,
        200,
    ),
    "h200_p16_nq_qwen8b": (
        "P16",
        "nq_open",
        "nq_open",
        1000,
        [0, 1, 2, 4, 8, 16, 32],
        "primary",
        4096,
        16,
        1,
        7000,
    ),
}

PLANNED_TOTAL_ROWS = 101820


def _config_path(stem: str) -> Path:
    return REPO_ROOT / "configs" / "runs" / f"{stem}.toml"


def test_all_h200_configs_validate() -> None:
    report = validate_all(REPO_ROOT)
    assert report.ok, report.errors
    for stem in EXPECTED:
        assert _config_path(stem) in report.files


def test_train_population_configs_dispatch_to_train_parquet() -> None:
    from rag_energy.runner_accuracy import SQUAD_TRAIN_SPLITS

    for stem in EXPECTED:
        data = resolve_run_config(_config_path(stem)).data
        if data.get("population") == "train":
            assert data["id_split"] in SQUAD_TRAIN_SPLITS, stem


def test_all_h200_frame_sources_are_plain_json_paths() -> None:
    """_load_frame requires a replacement_*.json path, not a path with a split suffix."""
    for stem in EXPECTED:
        data = resolve_run_config(_config_path(stem)).data
        source = str(data["frame"]["source"])
        assert source.startswith("data/splits/replacement_"), (stem, source)
        assert source.endswith(".json"), (stem, source)


@pytest.mark.parametrize("stem", sorted(EXPECTED))
def test_h200_config_pins_manifest_values(stem: str) -> None:
    phase, dataset, frame, n_questions, k_grid, model_key, num_ctx, batch, n_seeds, rows = EXPECTED[
        stem
    ]
    pinned = _manifest()["replacement_study"]
    resolved = resolve_run_config(_config_path(stem))
    data = resolved.data

    assert resolved.run_id == f"{stem}_v1"
    assert data["phase"] == phase
    assert data["dataset"] == dataset
    assert data["n_questions"] == n_questions
    assert data["k_grid"] == k_grid
    expected_seed = pinned["seed"] + (1 if stem == "h200_p12b_seeds2_qwen8b" else 0)
    assert data["seed"] == expected_seed
    assert rows == n_questions * len(k_grid) * n_seeds
    if n_seeds > 1:
        assert data["design"]["n_order_seeds"] == n_seeds

    reader = data["reader"]
    assert reader["backend"] == "vllm"
    assert reader["model"] == pinned["models"][model_key]["repo"]
    assert reader["revision"] == pinned["models"][model_key]["revision"]
    assert reader["engine_version"] == pinned["engine"]["vllm"] == "0.34.0"
    assert reader["num_ctx"] == num_ctx
    assert reader["temperature"] == 0.0
    assert reader["enable_thinking"] is False
    assert reader["batch_size"] == batch
    assert reader["max_num_seqs"] == batch

    assert data["hardware_condition"] == "h200-1g.18gb"
    assert data["energy"]["claim"] is False
    assert data["energy"]["sampler"] == "none"
    assert data["frame"]["count"] == n_questions
    if frame == "TBD":
        assert data["frame"]["digest"] == "TBD"
        assert data["design"]["status"] == "TBD"
        assert data["design"]["open_fields"]
    else:
        assert data["frame"]["digest"] == pinned["frames"]["digests"][frame]
        assert data["id_split"] == frame


def test_h200_configs_sum_to_planned_rows() -> None:
    assert sum(item[-1] for item in EXPECTED.values()) == PLANNED_TOTAL_ROWS


def test_h200_configs_do_not_reuse_legacy_identity() -> None:
    legacy_splits = {"p1_primary", "p11_fresh", "p0_golden", "hotpot", "p12_train"}
    for stem, (_, _, frame, _, _, _, _, _, _, _) in EXPECTED.items():
        data = resolve_run_config(_config_path(stem)).data
        assert data["run_id"].startswith("h200_")
        assert data["study"] == "replacement-freeze-v1"
        if frame != "TBD":
            assert data["id_split"] not in legacy_splits


def test_p2b_panel_covers_three_models_on_full_dev() -> None:
    panel = {stem: EXPECTED[stem][5] for stem in EXPECTED if EXPECTED[stem][0] == "P2b"}
    assert panel == {
        "h200_p2b_gemma12b": "gemma12b",
        "h200_p2b_llama8b": "llama8b",
        "h200_p2b_qwen14b": "qwen14b",
    }
    for stem in panel:
        assert resolve_run_config(_config_path(stem)).data["n_questions"] == 10570


def test_p16_pins_nq_corpus_and_index() -> None:
    pinned = _manifest()["replacement_study"]["frames"]["nq_corpus"]
    data = resolve_run_config(_config_path("h200_p16_nq_qwen8b")).data
    assert data["corpus"]["sha256"] == pinned["corpus_sha256"]
    assert data["corpus"]["index_sha256"] == pinned["index_sha256"]
    assert data["corpus"]["n_passages"] == pinned["n_passages"]


def test_p13_pins_encoder_and_index_hash() -> None:
    pinned = _manifest()["replacement_study"]["models"]["p13_dense"]
    data = resolve_run_config(_config_path("h200_p13_dense_qwen8b")).data
    assert data["retrieval"]["backend"] == "dense"
    assert data["retrieval"]["encoder_repo"] == pinned["repo"]
    assert data["retrieval"]["encoder_revision"] == pinned["revision"]
    assert (
        data["retrieval"]["index_sha256"]
        == _manifest()["replacement_study"]["frames"]["p13_indexes"]["dense_index_sha256"]
    )
    assert data["design"]["status"] == "frozen"
