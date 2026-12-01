"""Session-runner resume guard and resumed-ledger marker."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from rag_energy.resume import SessionCheckpoint, write_checkpoint
from test_session_dryrun import _load


def _args(resume: bool = True, downtime_s: float | None = 9.5) -> SimpleNamespace:
    return SimpleNamespace(
        night=1,
        dry_run=False,
        cooldown=120.0,
        lock_screen=False,
        manual_lock=True,
        settle_s=30.0,
        resume=resume,
        downtime_s=downtime_s,
    )


def test_resume_guard_refuses_existing_session_without_checkpoint(tmp_path: Path) -> None:
    mod = _load()
    session_run_dir = tmp_path / "run_n1"
    session_dir = session_run_dir / "sessions" / "night-1"
    session_dir.mkdir(parents=True)
    (session_dir / "session.json").write_text("{}", encoding="utf-8")
    config = tmp_path / "run.toml"
    config.write_text('run_id = "run"\n', encoding="utf-8")

    with pytest.raises(SystemExit, match="checkpoint"):
        mod._guard_resume_paths(session_dir, session_run_dir, config, _args())


def test_resume_guard_accepts_matching_checkpoint(tmp_path: Path) -> None:
    mod = _load()
    session_run_dir = tmp_path / "run_n1"
    session_dir = session_run_dir / "sessions" / "night-1"
    session_dir.mkdir(parents=True)
    (session_dir / "session.json").write_text("{}", encoding="utf-8")
    (session_run_dir / "raw.csv").write_text("question_id,k\nq1,4\n", encoding="utf-8")
    config = tmp_path / "run.toml"
    config.write_text('run_id = "run"\n', encoding="utf-8")
    cp = SessionCheckpoint(
        run_id="run_n1",
        config_sha256=hashlib.sha256(config.read_bytes()).hexdigest(),
    )
    write_checkpoint(session_run_dir / "checkpoint.json", cp)

    assert mod._guard_resume_paths(session_dir, session_run_dir, config, _args()) is None


def test_resume_guard_rejects_wrong_config_hash(tmp_path: Path) -> None:
    mod = _load()
    session_run_dir = tmp_path / "run_n1"
    session_dir = session_run_dir / "sessions" / "night-1"
    session_dir.mkdir(parents=True)
    (session_run_dir / "raw.csv").write_text("question_id,k\nq1,4\n", encoding="utf-8")
    config = tmp_path / "run.toml"
    config.write_text('run_id = "run"\n', encoding="utf-8")
    write_checkpoint(
        session_run_dir / "checkpoint.json",
        SessionCheckpoint(run_id="run_n1", config_sha256="wrong" * 12),
    )

    with pytest.raises(SystemExit, match="config hash"):
        mod._guard_resume_paths(session_dir, session_run_dir, config, _args())


def test_guard_uses_registered_run_id_not_config_filename(tmp_path: Path) -> None:
    mod = _load()
    session_run_dir = tmp_path / "other_n1"
    session_dir = session_run_dir / "sessions" / "night-1"
    session_dir.mkdir(parents=True)
    (session_run_dir / "raw.csv").write_text("question_id,k\nq1,4\n", encoding="utf-8")
    config = tmp_path / "run.toml"
    config.write_text('run_id = "other"\n', encoding="utf-8")
    write_checkpoint(
        session_run_dir / "checkpoint.json",
        SessionCheckpoint(
            run_id="other_n1",
            config_sha256=hashlib.sha256(config.read_bytes()).hexdigest(),
        ),
    )

    assert (
        mod._guard_resume_paths(session_dir, session_run_dir, config, _args(), run_id="other_n1")
        is None
    )


def test_interruption_with_durable_rows_is_not_terminal(tmp_path: Path) -> None:
    mod = _load()
    checkpoint_path = tmp_path / "checkpoint.json"
    write_checkpoint(
        checkpoint_path,
        SessionCheckpoint(run_id="run_n1", row_count=3),
    )

    assert mod._interruption_status(checkpoint_path) == "interrupted"
    assert mod._interruption_status(tmp_path / "missing.json") == "aborted"


def test_ledger_records_resumed_marker_and_downtime(tmp_path: Path) -> None:
    mod = _load()
    path = tmp_path / "session.json"
    config = tmp_path / "run.toml"
    config.write_text('phase = "P11B"\n', encoding="utf-8")

    mod._write(
        path,
        {"status": "completed"},
        "2026-12-01T00:00:00Z",
        config,
        _args(downtime_s=9.5),
        "run_n1",
    )

    ledger = json.loads(path.read_text(encoding="utf-8"))
    assert ledger["resumed"] is True
    assert ledger["downtime_s"] == 9.5
