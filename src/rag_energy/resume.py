"""Guarded crash-recovery checkpoint for a registered sweep.

The checkpoint is provenance, not a result: it records where a sweep stopped and the identity that
produced the rows so a resume can be refused if anything changed. See ``UPDATE_PLAN.md`` §11.2.
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, TextIO

SCHEMA_VERSION = 1
VALID_FLAGS = {"1", "true", "yes"}


class ResumeGuardError(ValueError):
    """A resume was requested with a checkpoint that does not match the run."""


@dataclass(frozen=True)
class ResumeIdentity:
    """Provenance that must match before a sweep may resume."""

    run_id: str
    config_sha256: str
    model_digest: str
    prereg_sha256: str
    host_id: str
    git_commit: str
    question_offset: str = ""
    limit_questions: str = ""
    split_digest: str = ""
    idle_power_w: str = ""


@dataclass
class SessionCheckpoint:
    """Last durable state of a sweep; written atomically at a fixed row interval."""

    schema_version: int = SCHEMA_VERSION
    run_id: str = ""
    session: str | None = None
    last_completed: dict[str, Any] | None = None
    row_count: int = 0
    raw_sha256: str = ""
    config_sha256: str = ""
    model_digest: str = ""
    prereg_sha256: str = ""
    host_id: str = ""
    git_commit: str = ""
    nonce_digests: list[str] = field(default_factory=list)
    resumed: bool = False
    downtime_s: float | None = None
    question_offset: int | None = None
    limit_questions: int | None = None
    split_digest: str = ""
    idle_power_w: float | None = None
    artifacts_sha256: str = ""


def sha256_file(path: Path) -> str:
    """SHA-256 of a file's bytes; empty string when absent."""
    target = Path(path)
    return hashlib.sha256(target.read_bytes()).hexdigest() if target.is_file() else ""


def write_checkpoint(path: Path, checkpoint: SessionCheckpoint) -> None:
    """Atomically replace ``path`` with the checkpoint and fsync the new file."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".tmp")
    payload = json.dumps(asdict(checkpoint), sort_keys=True, indent=2) + "\n"
    with tmp.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, target)


def read_checkpoint(path: Path) -> SessionCheckpoint:
    """Load a checkpoint written by :func:`write_checkpoint`."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema_version") != SCHEMA_VERSION:
        raise ResumeGuardError(
            f"unsupported checkpoint schema_version: {data.get('schema_version')}"
        )
    allowed = set(SessionCheckpoint().__dict__)
    unknown = set(data) - allowed
    if unknown:
        raise ResumeGuardError(f"unknown checkpoint fields: {sorted(unknown)}")
    return SessionCheckpoint(**data)


def verify_checkpoint(
    checkpoint: SessionCheckpoint,
    identity: ResumeIdentity,
    raw_path: Path | None = None,
) -> None:
    """Refuse a resume when provenance differs or the raw CSV changed."""
    mismatches: list[str] = []
    for field_name in (
        "run_id",
        "config_sha256",
        "model_digest",
        "prereg_sha256",
        "host_id",
        "git_commit",
    ):
        expected = getattr(identity, field_name)
        actual = getattr(checkpoint, field_name)
        if not expected or not actual or expected != actual:
            mismatches.append(field_name)

    for field_name in ("question_offset", "limit_questions", "split_digest", "idle_power_w"):
        expected = getattr(identity, field_name)
        if expected in (None, ""):
            continue
        actual = getattr(checkpoint, field_name)
        if actual is None or str(actual) != str(expected):
            mismatches.append(field_name)

    if raw_path is not None:
        if checkpoint.raw_sha256 != sha256_file(raw_path):
            mismatches.append("raw_sha256")
        if checkpoint.row_count != _count_rows(raw_path):
            mismatches.append("row_count")

    if mismatches:
        raise ResumeGuardError("checkpoint mismatch: " + ", ".join(sorted(mismatches)))


def nonce_digest(nonce: str) -> str:
    """Digest stored in the checkpoint so a reused nonce can be detected."""
    return hashlib.sha256(nonce.encode("utf-8")).hexdigest()


def register_nonce(checkpoint: SessionCheckpoint, nonce: str) -> bool:
    """Record a nonce; return False and change nothing if it was already used."""
    digest = nonce_digest(nonce)
    if digest in checkpoint.nonce_digests:
        return False
    checkpoint.nonce_digests.append(digest)
    checkpoint.nonce_digests.sort()
    return True


def durable_append(
    handle: TextIO,
    text: str,
    rows_written: int,
    fsync_every: int = 25,
) -> int:
    """Append one row and fsync at the configured interval; return the new count."""
    handle.write(text)
    count = rows_written + 1
    if fsync_every > 0 and count % fsync_every == 0:
        handle.flush()
        os.fsync(handle.fileno())
    return count


def completed_keys(raw_path: Path) -> set[tuple[str, int]]:
    """Valid ``(question_id, k)`` pairs already written; invalid rows stay retryable."""
    target = Path(raw_path)
    if not target.is_file():
        return set()
    with target.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        return {
            (row["question_id"], int(row["k"]))
            for row in reader
            if str(row.get("valid", "")).lower() in VALID_FLAGS
        }


def _count_rows(raw_path: Path) -> int:
    target = Path(raw_path)
    if not target.is_file():
        return -1
    with target.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        return max(0, sum(1 for _ in reader) - 1)
