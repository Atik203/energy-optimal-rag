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


def test_energy_v2b_prereg_matches_the_executed_protocol() -> None:
    text = (ROOT / "prereg" / "prereg-energy-v2b.md").read_text(encoding="utf-8")

    assert "`energy-v2b`" in text
    assert "120 s cooldown" in text
    assert "context-clustered" in text
    assert "seeded random order" in text
    assert "9658d75ae597963d85ccb861c31b0c279f68566925f40c92642a994acd67ed97" in text
    assert "63860547" in text
    assert "180 s cooldown" not in text
    assert "question-clustered" not in text


def test_energy_v2b_prereg_witness_matches_the_file() -> None:
    import hashlib

    path = ROOT / "prereg" / "prereg-energy-v2b.md"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    witness = (ROOT / "prereg" / "prereg-energy-v2b.md.sha256").read_text(encoding="utf-8")
    assert witness.split()[0] == digest
    assert prereg_sha256(ROOT, "ENERGY") == digest


def test_segment_saving_is_paired_and_fail_closed() -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "analyze_energy_v2", ROOT / "scripts" / "57_analyze_energy_v2.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    # Identical depth ratios give zero saving on every paired draw.
    segments = [{"energy_j": 10.0, "correct": 1}, {"energy_j": 20.0, "correct": 2}]
    blocks = {
        "depths": [
            {"k": 4, "segments": [dict(s) for s in segments]},
            {"k": 32, "segments": [dict(s) for s in segments]},
        ]
    }
    saving, ci = module._segment_saving(blocks, 1)
    assert saving == 0.0
    assert ci == [0.0, 0.0]

    # A depth with no segments or unequal lengths is not claimable.
    assert module._segment_saving({"depths": [{"k": 4, "segments": segments}]}, 1) == (
        None,
        [None, None],
    )
    assert module._segment_saving(
        {
            "depths": [
                {"k": 4, "segments": segments},
                {"k": 32, "segments": segments[:1]},
            ]
        },
        1,
    ) == (None, [None, None])

    # Zero correct answers at a depth cannot produce an energy per correct.
    assert module._block_e({"depths": [{"k": 4, "correct": 0, "block_energy_j": 1.0}]}, 4) is None


def test_artifact_manifest_seals_the_claim_files(tmp_path: Path) -> None:
    import csv
    import hashlib
    import importlib.util

    from rag_energy.resume import SessionCheckpoint, read_checkpoint, write_checkpoint

    spec = importlib.util.spec_from_file_location(
        "run_session_energy", ROOT / "scripts" / "45_run_session.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    run_id = "energy_3060_6570_qwen8b_v1_n1"
    run_root = tmp_path / "runs" / run_id
    run_root.mkdir(parents=True)
    raw = run_root / "raw.csv"
    raw.write_text("question_id,k\nq1,4\n", encoding="utf-8")
    blocks = run_root / "blocks-night-1.json"
    blocks.write_text('{"depths": []}\n', encoding="utf-8")
    repeat = run_root / "repeat-night-1.json"
    repeat.write_text('{"depths": {}}\n', encoding="utf-8")
    session = run_root / "session.json"
    session.write_text('{"status": "completed"}\n', encoding="utf-8")
    config = tmp_path / "config.toml"
    config.write_text('run_id = "energy_3060_6570_qwen8b_v1"\n', encoding="utf-8")
    registry = tmp_path / "registry.csv"
    with registry.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["run_id", "status"], lineterminator="\n")
        writer.writeheader()
        writer.writerow({"run_id": run_id, "status": "completed"})
    write_checkpoint(run_root / "checkpoint.json", SessionCheckpoint(run_id=run_id))

    module._write_artifacts(run_root, registry, run_id, raw, blocks, repeat, session, config)

    artifacts_path = run_root / "artifacts.json"
    artifacts = json.loads(artifacts_path.read_text(encoding="utf-8"))
    assert artifacts["run_id"] == run_id
    assert artifacts["raw_csv"] == hashlib.sha256(raw.read_bytes()).hexdigest()
    checkpoint = read_checkpoint(run_root / "checkpoint.json")
    assert checkpoint.artifacts_sha256 == hashlib.sha256(artifacts_path.read_bytes()).hexdigest()

    # Editing a sealed artifact breaks the recorded hash.
    blocks.write_text('{"depths": [{"k": 4}]}\n', encoding="utf-8")
    assert artifacts["blocks_json"] != hashlib.sha256(blocks.read_bytes()).hexdigest()
