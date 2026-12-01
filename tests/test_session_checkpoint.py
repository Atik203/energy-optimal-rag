"""Guarded crash-recovery checkpoint for a registered sweep session.

These tests define the contract required by UPDATE_PLAN.md §11.2 and AGENTS.md §13(7).
"""

from __future__ import annotations

import hashlib

import pytest

from rag_energy import resume


def _checkpoint(**overrides: object) -> resume.SessionCheckpoint:
    values: dict[str, object] = {
        "run_id": "squad_qwen8b_p1_n1",
        "session": "night-1",
        "last_completed": {"question_id": "q7", "k": 4},
        "row_count": 12,
        "raw_sha256": "a" * 64,
        "config_sha256": "b" * 64,
        "model_digest": "c" * 64,
        "prereg_sha256": "d" * 64,
        "host_id": "host-a",
        "git_commit": "abc1234",
        "nonce_digests": [],
        "resumed": False,
        "downtime_s": None,
    }
    values.update(overrides)
    return resume.SessionCheckpoint(**values)  # type: ignore[arg-type]


def _identity(**overrides: str) -> resume.ResumeIdentity:
    values = {
        "run_id": "squad_qwen8b_p1_n1",
        "config_sha256": "b" * 64,
        "model_digest": "c" * 64,
        "prereg_sha256": "d" * 64,
        "host_id": "host-a",
        "git_commit": "abc1234",
    }
    values.update(overrides)
    return resume.ResumeIdentity(**values)


def test_checkpoint_round_trips_every_field(tmp_path) -> None:
    path = tmp_path / "checkpoint.json"
    cp = _checkpoint()

    resume.write_checkpoint(path, cp)

    assert resume.read_checkpoint(path) == cp


def test_write_checkpoint_keeps_old_file_when_replace_fails(tmp_path, monkeypatch) -> None:
    path = tmp_path / "checkpoint.json"
    original = _checkpoint()
    resume.write_checkpoint(path, original)

    def fail(*_args: object) -> None:
        raise OSError("replace failed")

    monkeypatch.setattr(resume.os, "replace", fail)
    with pytest.raises(OSError, match="replace failed"):
        resume.write_checkpoint(path, _checkpoint(row_count=99))

    assert resume.read_checkpoint(path) == original


def test_verify_accepts_matching_identity(tmp_path) -> None:
    raw = tmp_path / "raw.csv"
    raw.write_text("a,b\n1,2\n", encoding="utf-8")
    cp = _checkpoint(raw_sha256=resume.sha256_file(raw), row_count=1)

    assert resume.verify_checkpoint(cp, _identity(), raw) is None


@pytest.mark.parametrize(
    "field", ["run_id", "config_sha256", "model_digest", "prereg_sha256", "host_id", "git_commit"]
)
def test_verify_rejects_identity_mismatch(tmp_path, field: str) -> None:
    cp = _checkpoint()
    identity = _identity(**{field: "different"})

    with pytest.raises(resume.ResumeGuardError, match=field):
        resume.verify_checkpoint(cp, identity)


def test_verify_rejects_empty_identity_field(tmp_path) -> None:
    cp = _checkpoint(model_digest="")

    with pytest.raises(resume.ResumeGuardError, match="model_digest"):
        resume.verify_checkpoint(cp, _identity(model_digest=""))


def test_verify_rejects_changed_raw_hash(tmp_path) -> None:
    raw = tmp_path / "raw.csv"
    raw.write_text("a,b\n1,2\n", encoding="utf-8")
    cp = _checkpoint(raw_sha256=resume.sha256_file(raw))

    raw.write_text("a,b\n1,3\n", encoding="utf-8")

    with pytest.raises(resume.ResumeGuardError, match="raw_sha256"):
        resume.verify_checkpoint(cp, _identity(), raw)


def test_register_nonce_refuses_a_repeat(tmp_path) -> None:
    cp = _checkpoint()
    nonce = "0123456789abcdef"

    assert resume.register_nonce(cp, nonce) is True
    assert resume.register_nonce(cp, nonce) is False
    assert cp.nonce_digests == [hashlib.sha256(nonce.encode()).hexdigest()]


def test_durable_append_fsyncs_only_at_the_interval(tmp_path, monkeypatch) -> None:
    calls: list[int] = []
    monkeypatch.setattr(resume.os, "fsync", lambda fd: calls.append(fd))
    target = tmp_path / "raw.csv"

    with target.open("w", encoding="utf-8", newline="") as handle:
        count = resume.durable_append(handle, "row1\n", 0, fsync_every=2)
        assert calls == []
        count = resume.durable_append(handle, "row2\n", count, fsync_every=2)

    assert count == 2
    assert len(calls) == 1
    assert target.read_text(encoding="utf-8") == "row1\nrow2\n"


def test_completed_keys_ignores_invalid_rows(tmp_path) -> None:
    raw = tmp_path / "raw.csv"
    raw.write_text(
        "question_id,k,valid\nq1,4,1\nq1,32,1\nq2,4,0\n",
        encoding="utf-8",
    )

    assert resume.completed_keys(raw) == {("q1", 4), ("q1", 32)}


def test_verify_rejects_wrong_row_count_for_raw(tmp_path) -> None:
    raw = tmp_path / "raw.csv"
    raw.write_text("question_id,k\nq1,4\n", encoding="utf-8")
    cp = _checkpoint(raw_sha256=resume.sha256_file(raw), row_count=2)

    with pytest.raises(resume.ResumeGuardError, match="row_count"):
        resume.verify_checkpoint(cp, _identity(), raw)


def test_verify_guards_window_and_idle_baseline() -> None:
    cp = _checkpoint(
        question_offset=7,
        limit_questions=11,
        split_digest="e" * 64,
        idle_power_w=12.5,
    )
    identity = _identity(
        question_offset="7",
        limit_questions="11",
        split_digest="e" * 64,
        idle_power_w="12.5",
    )

    assert resume.verify_checkpoint(cp, identity) is None

    for field, value in (
        ("question_offset", "8"),
        ("limit_questions", "12"),
        ("split_digest", "f" * 64),
        ("idle_power_w", "99.0"),
    ):
        changed = _identity(**{field: value})
        with pytest.raises(resume.ResumeGuardError, match=field):
            resume.verify_checkpoint(cp, changed)
