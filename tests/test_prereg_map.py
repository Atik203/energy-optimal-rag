"""Phase-scoped preregistration hashing.

Before Phase 11 one protocol covered every run. These tests pin the two things
that could silently break the provenance chain: which files a phase hashes, and
whether the committed ``.sha256`` witness still matches the text.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from rag_energy.prereg import (
    LEGACY_FILES,
    is_legacy,
    prereg_files,
    prereg_sha256,
    sidecar_path,
    verify_sidecar,
)


def test_legacy_phases_keep_the_original_pair() -> None:
    for phase in ("", "P0", "P1", "P2", "p1"):
        assert is_legacy(phase)
        assert prereg_files(phase) == LEGACY_FILES


def test_phase_11_hashes_its_own_prereg() -> None:
    assert prereg_files("P11") == ("prereg/prereg-p11-v1.md",)
    assert not is_legacy("P11")


def test_unknown_phase_falls_back_to_the_legacy_pair() -> None:
    assert prereg_files("RERUN") == ("prereg/prereg-rerun-v1.md",)
    assert prereg_files("P99") == LEGACY_FILES


def test_hash_changes_when_a_phase_prereg_changes(tmp_path: Path) -> None:
    path = tmp_path / "prereg" / "prereg-p11-v1.md"
    path.parent.mkdir(parents=True)
    path.write_text("frozen text\n", encoding="utf-8")
    first = prereg_sha256(tmp_path, "P11")
    path.write_text("edited text\n", encoding="utf-8")

    assert prereg_sha256(tmp_path, "P11") != first


def test_missing_prereg_is_an_error_not_an_empty_hash(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="prereg-p11-v1.md"):
        prereg_sha256(tmp_path, "P11")


def test_sidecar_verifies_the_frozen_text(tmp_path: Path) -> None:
    path = tmp_path / "prereg" / "prereg-p11-v1.md"
    path.parent.mkdir(parents=True)
    path.write_text("frozen text\n", encoding="utf-8")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    (tmp_path / "prereg" / "prereg-p11-v1.sha256").write_text(
        f"{digest}  prereg-p11-v1.md\n", encoding="utf-8"
    )

    assert verify_sidecar(tmp_path, "P11") == digest


def test_edited_prereg_fails_its_witness(tmp_path: Path) -> None:
    path = tmp_path / "prereg" / "prereg-p11-v1.md"
    path.parent.mkdir(parents=True)
    path.write_text("frozen text\n", encoding="utf-8")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    (tmp_path / "prereg" / "prereg-p11-v1.sha256").write_text(f"{digest}\n", encoding="utf-8")
    path.write_text("edited after the freeze\n", encoding="utf-8")

    with pytest.raises(ValueError, match="changed after it was frozen"):
        verify_sidecar(tmp_path, "P11")


def test_sidecar_accepts_the_doubled_md_suffix(tmp_path: Path) -> None:
    path = tmp_path / "prereg" / "prereg-p12-v1.md"
    path.parent.mkdir(parents=True)
    path.write_text("frozen text\n", encoding="utf-8")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    (tmp_path / "prereg" / "prereg-p12-v1.md.sha256").write_text(
        f"{digest}  prereg-p12-v1.md\n", encoding="utf-8"
    )

    assert verify_sidecar(tmp_path, "P12") == digest


def test_sidecar_is_only_defined_for_later_phases(tmp_path: Path) -> None:
    assert sidecar_path(tmp_path, "P1") is None
    assert sidecar_path(tmp_path, "P11") == tmp_path / "prereg" / "prereg-p11-v1.sha256"


def test_repository_phase_11_prereg_matches_its_witness() -> None:
    root = Path(__file__).resolve().parents[1]
    digest = verify_sidecar(root, "P11")

    assert len(digest) == 64
    assert digest != prereg_sha256(root, "P1")
