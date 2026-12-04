"""P14 launch contract: frozen frame, 2-depth gate, and exact row accounting."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from rag_energy.config import load_toml
from rag_energy.data.frames import digest
from rag_energy.prereg import prereg_files, verify_sidecar
from rag_energy.runner import _calibration_gate

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs" / "runs" / "p14_3080ti_qwen8b_v1.toml"
FRAME = ROOT / "data" / "splits" / "p14_nested_500.json"


def _load_session():
    path = ROOT / "scripts" / "45_run_session.py"
    spec = importlib.util.spec_from_file_location("session_runner_p14", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_p14_config_pins_the_frozen_design() -> None:
    config = load_toml(CONFIG)

    assert config["run_id"] == "p14_3080ti_qwen8b_v1"
    assert config["phase"] == "P14"
    assert config["study"] == "p14-v1"
    assert config["provenance"]["freeze_tag"] == "replacement-freeze-v1"
    assert config["n_questions"] == 500
    assert list(config["k_grid"]) == [4, 32]
    assert config["energy"]["block_size"] == 400
    assert config["measurement"]["repeat_blocks"] == 3
    assert config["measurement"]["repeat_queries_per_block"] == 20
    assert list(config["measurement"]["repeat_depths"]) == [0, 4, 32]
    assert list(config["gates"]["repeat_depths"]) == [4, 32]
    assert list(config["gates"]["calibration_depths"]) == [4, 32]
    assert config["gates"]["k7_max_cv"] == 0.15
    assert config["frame"]["count"] == 500
    assert config["frame"]["digest"] == (
        "280662eaa260f3acaf2604c908ade5a167eb243e195d08921357c75caa32b6d4"
    )
    assert config["notes"]["expected_rows"] == 1000


def test_p14_frame_is_the_first_500_sorted_nested_ids() -> None:
    frame = json.loads(FRAME.read_text(encoding="utf-8"))["p14_nested_500"]
    qids = [str(qid) for qid in frame["qids"]]
    nested = json.loads(
        (ROOT / "data" / "splits" / "replacement_dev.json").read_text(encoding="utf-8")
    )["splits"]["dev_nested"]

    assert len(qids) == 500
    assert len(set(qids)) == 500
    assert qids == sorted(nested)[:500]
    assert digest(qids) == frame["digest"]


def test_p14_row_accounting_matches_the_code() -> None:
    config = load_toml(CONFIG)
    n = int(config["n_questions"])
    depths = len(config["k_grid"])
    block = int(config["energy"]["block_size"])
    repeats = int(config["measurement"]["repeat_queries_per_block"])
    repeat_blocks = int(config["measurement"]["repeat_blocks"])

    raw_rows = n * depths
    block_windows = block * depths
    repeat_windows = repeats * repeat_blocks * 3  # repeats run k=0/4/32

    assert raw_rows == 1000
    assert raw_rows + block_windows + repeat_windows == 1980


def test_calibration_gate_follows_measured_depths_only() -> None:
    mod = _load_session()

    assert mod._calibration_depths({"k_grid": [4, 32]}) == (4, 32)
    assert mod._calibration_depths({"k_grid": [0, 1, 2, 4, 8, 16, 32]}) == (
        1,
        2,
        4,
        8,
        16,
        32,
    )
    assert mod._calibration_depths({"k_grid": [4, 32], "gates": {"calibration_depths": [4]}}) == (
        4,
    )

    measured = [{"k": 4, "passed": True}, {"k": 32, "passed": True}]
    assert _calibration_gate(measured, (4, 32))
    assert not _calibration_gate(measured, (1, 4, 32))


def test_p14_prereg_and_witness_are_present_and_match() -> None:
    assert prereg_files("P14") == ("prereg/prereg-p14-v1.md",)
    assert len(verify_sidecar(ROOT, "P14")) == 64
