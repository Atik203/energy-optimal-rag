"""energy-v2 launch contract: frame, warmup fix, accounting and prereg mapping."""

from __future__ import annotations

import json
import random
from pathlib import Path

from rag_energy.config import load_toml
from rag_energy.data.frames import digest
from rag_energy.prereg import prereg_files, prereg_sha256

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs" / "runs" / "energy_3060_6570_qwen8b_v1.toml"
FRAME = ROOT / "data" / "splits" / "energy_6570.json"


def test_energy_v2_config_pins_the_new_protocol() -> None:
    config = load_toml(CONFIG)

    assert config["phase"] == "ENERGY"
    assert config["study"] == "energy-v2b"
    assert config["n_questions"] == 6570
    assert list(config["k_grid"]) == [4, 32]
    assert config["energy"]["block_size"] == 400
    assert config["energy"]["block_warmup_queries"] == 6
    assert config["energy"]["repeat_warmup_queries"] == 6
    assert config["energy"]["idle_baseline_s"] == 120
    assert config["measurement"]["repeat_blocks"] == 4
    assert config["measurement"]["repeat_queries_per_block"] == 30
    assert list(config["measurement"]["repeat_depths"]) == [0, 4, 32]
    assert config["gates"]["k7_max_cv"] == 0.15
    assert list(config["gates"]["calibration_depths"]) == [4, 32]
    assert config["frame"]["count"] == 6570
    assert config["frame"]["order_sha256"] == (
        "9658d75ae597963d85ccb861c31b0c279f68566925f40c92642a994acd67ed97"
    )
    assert config["notes"]["expected_rows"] == 13140


def test_energy_v2_frame_is_p1_plus_p11() -> None:
    document = json.loads(FRAME.read_text(encoding="utf-8"))
    frame = document["energy_6570"]
    qids = [str(qid) for qid in frame["qids"]]
    dev = json.loads(
        (ROOT / "data" / "splits" / "replacement_dev.json").read_text(encoding="utf-8")
    )["splits"]
    expected = sorted(set(sorted(dev["dev_nested"])[:1000]) | set(dev["dev_remainder"]))
    random.Random(20261201).shuffle(expected)

    assert len(qids) == 6570
    assert len(set(qids)) == 6570
    assert qids == expected
    assert digest(qids) == frame["digest"]
    assert document["order_sha256"] == (
        "9658d75ae597963d85ccb861c31b0c279f68566925f40c92642a994acd67ed97"
    )
    assert frame["digest"] == ("5bf17b33c5dc5ac1e8e0cf1bfea4c23ead1e12f724291d09569eb8ded51c1ec7")


def test_energy_v2_row_accounting() -> None:
    config = load_toml(CONFIG)
    raw = config["n_questions"] * len(config["k_grid"])
    blocks = config["energy"]["block_size"] * len(config["k_grid"])
    repeats = (
        config["measurement"]["repeat_blocks"]
        * config["measurement"]["repeat_queries_per_block"]
        * 3
    )

    assert raw == 13140
    assert blocks == 800
    assert repeats == 360
    assert raw + blocks + repeats == 14300


def test_energy_v2_prereg_is_mapped_and_hashed() -> None:
    assert prereg_files("ENERGY") == ("prereg/prereg-energy-v2b.md",)
    assert len(prereg_sha256(ROOT, "ENERGY")) == 64
