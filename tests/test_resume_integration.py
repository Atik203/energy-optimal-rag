"""Integration tests for guarded resume of a registered depth sweep."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from rag_energy import runner
from rag_energy.registry import read_registry
from rag_energy.resume import ResumeGuardError, SessionCheckpoint, read_checkpoint, write_checkpoint
from rag_energy.runner import run_depth_sweep
from test_runner_sweep import FakeReader, FakeSampler, _write_config, _write_processed

pytest.importorskip("pandas")
pytest.importorskip("pyarrow")

MODEL_DIGEST = "c" * 64
HOST_ID = "integration-host"


def _sweep_args(config: Path, processed: Path, out: Path, registry: Path) -> dict:
    return {
        "root": config.parents[2],
        "processed_dir": processed,
        "out_root": out,
        "registry_path": registry,
        "reader": FakeReader(),
        "sampler_factory": FakeSampler,
        "idle_power_w": 15.0,
        "host_id": HOST_ID,
        "model_digest": MODEL_DIGEST,
    }


def test_resume_refuses_changed_model_digest(tmp_path: Path) -> None:
    processed = _write_processed(tmp_path)
    config = _write_config(tmp_path)
    out = tmp_path / "runs"
    registry = out / "registry.csv"
    _sweep = _sweep_args(config, processed, out, registry)
    _sweep["mark_completed"] = False
    raw_path = run_depth_sweep(config, **_sweep)

    checkpoint = SessionCheckpoint(
        run_id="test_run",
        config_sha256=json.loads((out / "test_run" / "manifest.json").read_text(encoding="utf-8"))[
            "config_sha256"
        ],
        model_digest="wrong-digest",
        prereg_sha256="d" * 64,
        host_id=HOST_ID,
        git_commit="abc1234",
        raw_sha256="a" * 64,
        row_count=6,
    )
    write_checkpoint(raw_path.parent / "checkpoint.json", checkpoint)

    _sweep["resume"] = True
    with pytest.raises(ResumeGuardError, match="model_digest"):
        run_depth_sweep(config, **_sweep)


def test_resume_skips_completed_rows_and_writes_checkpoint(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(runner, "_git_commit", lambda _root: "abc1234")
    monkeypatch.setattr(runner, "_prereg_sha256", lambda _root, _phase: "d" * 64)
    processed = _write_processed(tmp_path)
    config = _write_config(tmp_path)
    out = tmp_path / "runs"
    registry = out / "registry.csv"
    first = _sweep_args(config, processed, out, registry)
    first["mark_completed"] = False
    raw_path = run_depth_sweep(config, **first)

    checkpoint_path = raw_path.parent / "checkpoint.json"
    checkpoint = read_checkpoint(checkpoint_path)
    assert checkpoint.row_count == 6
    assert checkpoint.last_completed is not None
    assert checkpoint.host_id == HOST_ID
    assert checkpoint.model_digest == MODEL_DIGEST

    resumed = _sweep_args(config, processed, out, registry)
    resumed["resume"] = True
    resumed["mark_completed"] = False
    run_depth_sweep(config, **resumed)

    with raw_path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 6
    assert len({row["nonce"] for row in rows}) == 6
    assert read_checkpoint(checkpoint_path).resumed is True
    assert read_registry(registry)[0]["status"] in {"running", "completed"}


def test_completion_fsyncs_raw_csv(tmp_path: Path, monkeypatch) -> None:
    calls: list[int] = []
    monkeypatch.setattr(runner.os, "fsync", lambda fd: calls.append(fd))
    processed = _write_processed(tmp_path)
    config = _write_config(tmp_path)
    out = tmp_path / "runs"
    args = _sweep_args(config, processed, out, out / "registry.csv")
    args["mark_completed"] = False
    args["checkpoint_interval"] = 25

    run_depth_sweep(config, **args)

    # one fsync for the atomic checkpoint, one for the raw CSV before it is trusted
    assert len(calls) >= 2


def test_resume_reuses_stored_idle_baseline(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(runner, "_git_commit", lambda _root: "abc1234")
    monkeypatch.setattr(runner, "_prereg_sha256", lambda _root, _phase: "d" * 64)
    processed = _write_processed(tmp_path)
    config = _write_config(tmp_path)
    out = tmp_path / "runs"
    registry = out / "registry.csv"
    first = _sweep_args(config, processed, out, registry)
    first["checkpoint_interval"] = 1
    first["mark_completed"] = False
    raw_path = run_depth_sweep(config, **first)

    checkpoint = read_checkpoint(raw_path.parent / "checkpoint.json")
    assert checkpoint.idle_power_w == 15.0
    assert checkpoint.question_offset == 0
    assert checkpoint.limit_questions is None

    resumed = _sweep_args(config, processed, out, registry)
    resumed["idle_power_w"] = 99.0
    resumed["checkpoint_interval"] = 1
    resumed["mark_completed"] = False
    resumed["resume"] = True
    run_depth_sweep(config, **resumed)

    assert read_checkpoint(raw_path.parent / "checkpoint.json").idle_power_w == 15.0


def test_restore_drill_resumes_from_copied_artifacts(tmp_path: Path, monkeypatch) -> None:
    """A lost host is simulated by copying raw+checkpoint into a fresh temp root."""
    monkeypatch.setattr(runner, "_git_commit", lambda _root: "abc1234")
    monkeypatch.setattr(runner, "_prereg_sha256", lambda _root, _phase: "d" * 64)
    processed = _write_processed(tmp_path)
    config = _write_config(tmp_path)
    out = tmp_path / "runs"
    registry = out / "registry.csv"
    first = _sweep_args(config, processed, out, registry)
    first["mark_completed"] = False
    raw_path = run_depth_sweep(config, **first)

    restored = tmp_path / "restored" / "runs"
    restored_run = restored / "test_run"
    restored_run.mkdir(parents=True)
    (restored_run / raw_path.name).write_bytes(raw_path.read_bytes())
    (restored_run / "checkpoint.json").write_bytes(
        (raw_path.parent / "checkpoint.json").read_bytes()
    )
    restored_registry = restored / "registry.csv"
    registry_content = registry.read_bytes()
    restored_registry.write_bytes(registry_content)

    resumed = _sweep_args(config, processed, restored, restored_registry)
    resumed["resume"] = True
    resumed["mark_completed"] = False
    restored_raw = run_depth_sweep(config, **resumed)

    with restored_raw.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 6
    assert len({(row["question_id"], row["k"]) for row in rows}) == 6
    assert read_checkpoint(restored_run / "checkpoint.json").resumed is True


class FailingReader(FakeReader):
    """Simulates a lost host after a durable checkpoint exists."""

    def __init__(self, fail_after: int) -> None:
        super().__init__()
        self.fail_after = fail_after
        self.calls = 0

    def generate(self, question: str, passages: list[str], nonce: str):
        self.calls += 1
        if self.calls == self.fail_after:
            raise RuntimeError("host lost")
        return super().generate(question, passages, nonce)


def test_sweep_exception_with_durable_checkpoint_stays_resumable(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(runner, "_git_commit", lambda _root: "abc1234")
    monkeypatch.setattr(runner, "_prereg_sha256", lambda _root, _phase: "d" * 64)
    processed = _write_processed(tmp_path)
    config = _write_config(tmp_path)
    out = tmp_path / "runs"
    registry = out / "registry.csv"
    interrupted = _sweep_args(config, processed, out, registry)
    interrupted["reader"] = FailingReader(3)
    interrupted["checkpoint_interval"] = 1
    interrupted["mark_completed"] = False

    with pytest.raises(RuntimeError, match="host lost"):
        run_depth_sweep(config, **interrupted)

    assert read_registry(registry)[0]["status"] == "running"
    assert (out / "test_run" / "checkpoint.json").is_file()

    resumed = _sweep_args(config, processed, out, registry)
    resumed["checkpoint_interval"] = 1
    resumed["mark_completed"] = False
    resumed["resume"] = True
    raw_path = run_depth_sweep(config, **resumed)

    with raw_path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 6
    assert len({(row["question_id"], row["k"]) for row in rows}) == 6


def test_checkpoint_row_count_counts_invalid_retry_rows(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(runner, "_git_commit", lambda _root: "abc1234")
    monkeypatch.setattr(runner, "_prereg_sha256", lambda _root, _phase: "d" * 64)
    processed = _write_processed(tmp_path)
    config = _write_config(tmp_path)
    out = tmp_path / "runs"
    registry = out / "registry.csv"
    first = _sweep_args(config, processed, out, registry)
    first["reader"] = FakeReader(fail_on="When is two?")
    first["checkpoint_interval"] = 1
    first["mark_completed"] = False
    raw_path = run_depth_sweep(config, **first)

    resumed = _sweep_args(config, processed, out, registry)
    resumed["checkpoint_interval"] = 1
    resumed["mark_completed"] = False
    resumed["resume"] = True
    run_depth_sweep(config, **resumed)

    with raw_path.open(encoding="utf-8", newline="") as handle:
        physical_rows = sum(1 for _ in csv.DictReader(handle))
    assert read_checkpoint(raw_path.parent / "checkpoint.json").row_count == physical_rows

    resumed_again = _sweep_args(config, processed, out, registry)
    resumed_again["checkpoint_interval"] = 1
    resumed_again["mark_completed"] = False
    resumed_again["resume"] = True
    run_depth_sweep(config, **resumed_again)
