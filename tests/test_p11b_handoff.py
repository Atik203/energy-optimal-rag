"""Tests for the P11B session-1 to session-2 overnight handoff."""

from __future__ import annotations

import csv
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    path = ROOT / "legacy" / "scripts" / "49_advance_p11b.py"
    spec = importlib.util.spec_from_file_location("p11b_handoff", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_roadmap_marks_session1_completed_and_session2_next() -> None:
    mod = _load()
    text = "\n".join(
        [
            "**P11 ❌ aborted twice; P11B 📋 frozen, smoke passed / session 1 next (D-042/D-043)** · last updated 2026-11-30 00:41",
            "| **P11B — confirmatory replication** | ⏳ smoke passed; session 1 next | **G11-R** | note |",
            "- [ ] Session 1: questions 1–1,957 (13,699 rows)",
            "- [ ] Session 2: questions 1,958–3,914 (13,699 rows)",
        ]
    )

    updated = mod.update_roadmap(text, "2026-11-30 05:30")

    assert "session 1 completed / session 2 next" in updated
    assert "last updated 2026-11-30 05:30" in updated
    assert "- [x] Session 1: questions 1–1,957 (13,699 rows)" in updated
    assert "- [ ] Session 2: questions 1,958–3,914 (13,699 rows)" in updated


def test_handoff_requires_completed_ledger_and_registry() -> None:
    mod = _load()

    assert mod.can_advance("completed", "completed") is True
    assert mod.can_advance("aborted", "aborted") is False
    assert mod.can_advance("running", "running") is False
    assert mod.can_advance("completed", "running") is False
    assert mod.can_advance(None, None) is False


def test_registry_row_exposes_the_data_producing_commit(tmp_path: Path, monkeypatch) -> None:
    mod = _load()
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    runs = tmp_path / "runs"
    runs.mkdir()
    (runs / "registry.csv").write_text(
        "run_id,status,git_commit\nsquad_qwen4b_p11b_n1,completed,be6e5ec\n",
        encoding="utf-8",
    )

    row = mod.registry_row(mod.RUN1)

    assert row is not None
    assert row["status"] == "completed"
    assert row["git_commit"] == "be6e5ec"


def test_session1_gate_verification_rejects_incomplete_or_failed_evidence() -> None:
    mod = _load()
    good = {
        "status": "completed",
        "gates_evaluated": True,
        "idle": {"pre_cv": 0.01, "post_cv": 0.02, "drift": 0.03},
        "blocks": {"all_passed": True, "gate_depths": [1, 2, 4, 8, 16, 32]},
        "repeat": {"all_depths_passed": True},
        "quiet": {
            "screen_locked": True,
            "lock_method": "manual-attestation",
            "manual_lock_attested": True,
            "settle_s": 30.0,
        },
    }

    assert mod.ledger_gate_errors(good) == []
    assert mod.ledger_gate_errors({**good, "status": "aborted"})
    assert mod.ledger_gate_errors({**good, "gates_evaluated": False})
    assert mod.ledger_gate_errors({**good, "idle": {"pre_cv": 0.06}})
    assert mod.ledger_gate_errors({**good, "repeat": {"all_depths_passed": False}})
    assert mod.ledger_gate_errors({**good, "quiet": {"screen_locked": False}})


def test_p11b_config_verification_rejects_protocol_drift() -> None:
    mod = _load()
    good = {
        "phase": "P11B",
        "run_id": "squad_qwen4b_p11b",
        "dataset": "squad",
        "split": "dev",
        "id_split": "p11_fresh",
        "n_questions": 5870,
        "k_grid": [0, 1, 2, 4, 8, 16, 32],
        "seed": 20261130,
        "hardware_condition": "laptop-rtx3060-6gb",
        "population": "dev",
        "energy": {
            "sampler": "nvml",
            "sample_interval_ms": 100,
            "idle_baseline_s": 60,
            "block_size": 200,
            "warmup_queries": 20,
            "nonce_hex_chars": 10,
            "idle_max_cv": 0.05,
            "post_query_tail_s": 0.3,
        },
        "gates": {"repeat_depths": [4, 32], "k7_max_cv": 0.15},
        "reader": {"model": "qwen3.5:4b", "num_ctx": 4096, "temperature": 0.0},
    }

    assert mod.config_errors(good) == []
    assert mod.config_errors({**good, "n_questions": 5871})
    assert mod.config_errors({**good, "gates": {"repeat_depths": [0, 4, 32]}})
    assert mod.config_errors({**good, "energy": {"block_size": 20}})


def test_raw_identity_verification_rejects_wrong_questions_or_depths(tmp_path: Path) -> None:
    mod = _load()
    raw = tmp_path / "raw.csv"
    qids = ["q1", "q2"]
    with raw.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["question_id", "k", "valid"])
        for qid in qids:
            for depth in (0, 1, 2, 4, 8, 16, 32):
                writer.writerow([qid, depth, "true"])

    assert mod.raw_identity_errors(raw, qids) == []
    assert mod.raw_identity_errors(raw, ["q1", "q3"])


def test_prelaunch_commands_are_cpu_only_and_exact() -> None:
    mod = _load()

    commands = mod.prelaunch_commands()

    assert commands == [
        [sys.executable, "-m", "pytest", "-q"],
        [sys.executable, "-m", "ruff", "check", "--no-cache", "src", "scripts", "tests"],
        [
            sys.executable,
            "-m",
            "ruff",
            "format",
            "--check",
            "--no-cache",
            "src",
            "scripts",
            "tests",
        ],
        [sys.executable, "-m", "rag_energy.cli", "validate"],
    ]


def test_duplicate_launch_guard_includes_the_pid_file(tmp_path: Path, monkeypatch) -> None:
    mod = _load()
    monkeypatch.setattr(mod, "SESSION2", tmp_path / "n2")
    monkeypatch.setattr(mod, "PID2", tmp_path / "session2.pid")
    mod.PID2.write_text("1234\n", encoding="utf-8")

    assert mod.session2_already_started() is True
