"""Blinded variance checkpoint: maths and the blindness guard.

The point of these tests is not the arithmetic alone. It is that the payload
cannot carry a treatment effect, because the checkpoint is the one place in the
protocol where a hidden look at the outcome would be easy to hide.
"""

from __future__ import annotations

import csv
import importlib.util
from pathlib import Path

import pytest

from rag_energy.stats.checkpoint import (
    ALLOWED_KEYS,
    Z_ALPHA,
    Z_POWER,
    blinded_checkpoint,
)

ROOT = Path(__file__).resolve().parents[1]


def test_p1_like_discordance_reproduces_the_published_n() -> None:
    # 0.1293 discordance at 1,000 pairs is the P1 rate the plan quotes; with a
    # 5 pp margin and a 4.30 pp assumed effect it implies ~16.3k pairs.
    result = blinded_checkpoint(129, 1000)

    assert result.p_disc == pytest.approx(0.129)
    assert result.design_effect == pytest.approx(1 + 2.9 * 0.041, rel=1e-9)
    assert 16000 <= result.n_for_80pct <= 16600
    assert result.n_for_80pct_clustered > result.n_for_80pct


def test_n_matches_the_closed_form() -> None:
    result = blinded_checkpoint(129, 1000, rho=0.0, mean_cluster=0.0)
    factor = (Z_ALPHA + Z_POWER) ** 2
    expected = factor * 0.129 / (0.05 - 0.043) ** 2

    assert result.n_for_80pct == pytest.approx(expected, rel=0.01)


def test_payload_never_carries_an_effect() -> None:
    payload = blinded_checkpoint(40, 500).as_dict()

    assert set(payload) == ALLOWED_KEYS
    for forbidden in ("d", "b", "c", "p_b", "p_c", "effect", "diff"):
        assert forbidden not in payload
    assert payload["resize_permitted"] is False


def test_impossible_counts_are_refused() -> None:
    with pytest.raises(ValueError, match="discordant"):
        blinded_checkpoint(101, 100)
    with pytest.raises(ValueError, match="n_pairs"):
        blinded_checkpoint(1, 0)


def test_effect_on_the_margin_is_undefined() -> None:
    with pytest.raises(ValueError, match="on the margin"):
        blinded_checkpoint(10, 100, assumed_d_pp=-5.0)


def _write_raw(path: Path) -> None:
    fields = ["question_id", "k", "correct_em", "valid"]
    rows = [
        ("q1", "4", "1", "1"),
        ("q1", "32", "0", "1"),  # discordant
        ("q2", "4", "1", "1"),
        ("q2", "32", "1", "1"),
        ("q3", "4", "0", "1"),
        ("q3", "32", "0", "1"),
        ("q4", "4", "1", "1"),
        ("q4", "32", "1", "0"),  # invalid reference row, excluded
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(dict(zip(fields, row, strict=True)))


def _load_script():
    spec = importlib.util.spec_from_file_location(
        "blinded_checkpoint", ROOT / "scripts" / "47_blinded_checkpoint.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write_registry(
    path: Path,
    raw: Path,
    status: str = "completed",
    run_id: str = "squad_qwen4b_p11b_n1",
    phase: str = "P11B",
) -> None:
    from rag_energy.registry import REGISTRY_FIELDS

    row = {field: "" for field in REGISTRY_FIELDS}
    row.update({"run_id": run_id, "status": status, "phase": phase, "raw_csv": str(raw)})
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=REGISTRY_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerow(row)


def test_script_counts_only_shared_valid_pairs(tmp_path: Path) -> None:
    module = _load_script()
    raw = tmp_path / "raw.csv"
    _write_raw(raw)
    registry = tmp_path / "registry.csv"
    _write_registry(registry, raw)
    out = tmp_path / "checkpoint.json"

    code = module.main(
        [
            "--run-id",
            "squad_qwen4b_p11b_n1",
            "--registry",
            str(registry),
            "--out",
            str(out),
        ]
    )

    assert code == 0
    import json

    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["n_pairs"] == 3
    assert payload["discordant"] == 1
    assert payload["resize_permitted"] is False
    assert payload["source_runs"] == ["squad_qwen4b_p11b_n1"]
    assert payload["source_raw"] == [str(raw)]


def test_script_refuses_an_aborted_run(tmp_path: Path) -> None:
    module = _load_script()
    raw = tmp_path / "raw.csv"
    _write_raw(raw)
    registry = tmp_path / "registry.csv"
    _write_registry(registry, raw, status="aborted")

    with pytest.raises(SystemExit, match="completed sessions only"):
        module.main(
            [
                "--run-id",
                "squad_qwen4b_p11b_n1",
                "--registry",
                str(registry),
                "--out",
                str(tmp_path / "x.json"),
            ]
        )


def test_script_refuses_a_p11b_run_outside_the_allowlist(tmp_path: Path) -> None:
    module = _load_script()
    raw = tmp_path / "raw.csv"
    _write_raw(raw)
    registry = tmp_path / "registry.csv"
    _write_registry(
        registry,
        raw,
        run_id="squad_qwen4b_p11b_n4",
        phase="P11B",
    )

    with pytest.raises(SystemExit, match="allowlist"):
        module.main(
            [
                "--run-id",
                "squad_qwen4b_p11b_n4",
                "--registry",
                str(registry),
                "--out",
                str(tmp_path / "x.json"),
            ]
        )
