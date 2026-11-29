"""Tests for the P11B session-1 to session-2 overnight handoff."""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    path = ROOT / "scripts" / "49_advance_p11b.py"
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
