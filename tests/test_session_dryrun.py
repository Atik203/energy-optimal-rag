"""Dry-run test for the Phase 11 session runner (no GPU, no network)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def _load():
    path = ROOT / "scripts" / "45_run_session.py"
    spec = importlib.util.spec_from_file_location("session_runner", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _fixture(tmp_path: Path) -> Path:
    # A Phase 11 run may not register without a frozen preregistration.
    import hashlib

    prereg = tmp_path / "prereg"
    prereg.mkdir(parents=True, exist_ok=True)
    text = "stand-in P11 protocol for the dry-run test\n"
    (prereg / "prereg-p11-v1.md").write_text(text, encoding="utf-8")
    digest = hashlib.sha256((prereg / "prereg-p11-v1.md").read_bytes()).hexdigest()
    (prereg / "prereg-p11-v1.sha256").write_text(f"{digest}  prereg-p11-v1.md\n", encoding="utf-8")

    configs = tmp_path / "configs"
    (configs / "runs").mkdir(parents=True)
    (configs / "base.toml").write_text(
        """\
schema_version = 1
kind = "base"
seed = 20261129
[project]
name = "test"
[paths]
data_raw = "data/raw"
[reader]
backend = "ollama"
model = "fake"
num_ctx = 4096
[retrieval]
top_k = 32
passage_words = 70
[energy]
sampler = "nvml"
sample_interval_ms = 10
idle_baseline_s = 1
block_size = 2
warmup_queries = 0
nonce_hex_chars = 10
cpu_retrieval_proxy_watts = 20.0
[measurement]
repeat_blocks = 2
repeat_queries_per_block = 2
repeat_depth = 2
""",
        encoding="utf-8",
    )
    (configs / "runs" / "p11.toml").write_text(
        """\
schema_version = 1
kind = "run"
run_id = "p11_dry"
dataset = "squad"
n_questions = 2
k_grid = [0, 2, 4, 32]
id_split = "p1"
seed = 20261129
phase = "P11"
hardware_condition = "laptop-rtx3060-6gb"
population = "dev"
[reader]
model = "fake"
[retrieval]
top_k = 32
chunking = "words"
[energy]
sampler = "nvml"
sample_interval_ms = 10
idle_baseline_s = 1
block_size = 2
warmup_queries = 0
nonce_hex_chars = 10
cpu_retrieval_proxy_watts = 20.0
[measurement]
repeat_blocks = 2
repeat_queries_per_block = 2
[scoring]
primary = "normalized_em"
[output]
dir = "runs"
""",
        encoding="utf-8",
    )

    processed = tmp_path / "data" / "processed"
    processed.mkdir(parents=True)
    pd.DataFrame(
        [
            {
                "qid": f"q{i}",
                "question": f"Question q{i}?",
                "gold": "alpha",
                "wh_type": "what",
                "context_id": f"squad:c{i}",
                "title": "t",
            }
            for i in (1, 2)
        ]
    ).to_parquet(processed / "squad_questions.parquet", index=False)
    pd.DataFrame(
        [
            {
                "passage_id": f"p{i}",
                "context_id": f"squad:c{i}",
                "title": "t",
                "chunk_index": 0,
                "text": "alpha context",
                "n_words": 2,
            }
            for i in (1, 2)
        ]
    ).to_parquet(processed / "squad_corpus.parquet", index=False)
    (processed / "squad_splits.json").write_text(
        json.dumps({"schema_version": 1, "splits": {"p1": ["q1", "q2"]}}),
        encoding="utf-8",
    )
    return configs / "runs" / "p11.toml"


def test_dry_run_session_writes_ledger(tmp_path: Path) -> None:
    mod = _load()
    config = _fixture(tmp_path)
    out_root = tmp_path / "runs"

    code = mod.main(
        [
            "--dry-run",
            "--config",
            str(config),
            "--night",
            "1",
            "--out-root",
            str(out_root),
        ]
    )

    ledger_path = out_root / "p11_dry_n1" / "sessions" / "night-1" / "session.json"
    assert ledger_path.is_file()
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    assert ledger["schema_version"] == 1
    assert ledger["night"] == 1
    assert ledger["dry_run"] is True
    assert ledger["config_sha256"]
    assert "idle" in ledger
    assert ledger["status"] in ("completed", "aborted")
    # the dry path is deterministic, so it must complete
    assert code == 0
    assert ledger["status"] == "completed"


def test_dry_run_accepts_manual_lock_without_auto_lock(tmp_path: Path) -> None:
    mod = _load()
    config = _fixture(tmp_path)
    out_root = tmp_path / "runs"

    code = mod.main(
        [
            "--dry-run",
            "--config",
            str(config),
            "--night",
            "1",
            "--out-root",
            str(out_root),
            "--manual-lock",
            "--settle-s",
            "30",
        ]
    )

    ledger_path = out_root / "p11_dry_n1" / "sessions" / "night-1" / "session.json"
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    assert code == 0
    assert ledger["quiet"]["lock_method"] == "manual-attestation"
    assert ledger["quiet"]["manual_lock_attested"] is True
    assert ledger["quiet"]["screen_locked"] is False


def test_manual_lock_attestation_is_recorded_as_locked_for_real_sessions(tmp_path: Path) -> None:
    mod = _load()
    args = SimpleNamespace(
        night=1,
        dry_run=False,
        cooldown=120.0,
        lock_screen=False,
        manual_lock=True,
        settle_s=30.0,
    )
    path = tmp_path / "session.json"
    config = tmp_path / "config.toml"
    config.write_text('phase = "P11B"\n', encoding="utf-8")

    mod._write(
        path,
        {"status": "completed"},
        "2026-11-30T00:00:00Z",
        config,
        args,
        "squad_qwen4b_p11b_n1",
    )

    ledger = json.loads(path.read_text(encoding="utf-8"))
    assert ledger["quiet"] == {
        "screen_locked": True,
        "lock_method": "manual-attestation",
        "manual_lock_attested": True,
        "settle_s": 30.0,
    }
