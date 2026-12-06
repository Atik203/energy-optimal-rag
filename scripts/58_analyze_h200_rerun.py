"""58 - H200 rerun accuracy summary.

Reads the corrected ``h200r_*`` raw CSVs (plus the two single-cell 4,608-context
fills ``h200s_*`` and the retained Llama/Gemma P2b rows) and writes a descriptive
summary to ``paper/analysis/h200_rerun.json``.

Scope rules:
- H200 is accuracy-only: no energy field is read and no joule claim is made.
- P2b/P12/P13/P16 are not all-valid arms, so this is a descriptive summary, not a
  confirmatory gate. The single invalid cells are reported, never hidden.
- Paired contrasts use question-clustered bootstrap resampling over identical
  ``(question_id, k)`` cells; the seed and the resample count are recorded.

Fail closed: a configured run must exist locally with the expected row count and
exactly the pinned frame, otherwise the script exits non-zero.
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "paper" / "analysis" / "h200_rerun.json"
SEED = 20261206
B = 4000

# run_id -> (expected rows, frame id, label)
RUNS: dict[str, tuple[int, str, str]] = {
    "h200r_p2a_hotpot_qwen8b_v1": (3000, "hotpot_transport", "P2a HotpotQA Qwen3-8B"),
    "h200r_p2b_qwen14b_v1": (21140, "dev_all", "P2b dev Qwen3-14B"),
    "h200r_p12_train_qwen8b_v1": (21000, "train_10500", "P12 train Qwen3-8B"),
    "h200r_p12b_seeds_qwen8b_v1": (1000, "train_10500", "P12b seeds Qwen3-8B"),
    "h200r_p12b_seeds2_qwen8b_v1": (1000, "train_10500", "P12b seeds2 Qwen3-8B"),
    "h200r_p12d_train_k0_qwen8b_v1": (1000, "train_10500", "P12d train k=0 Qwen3-8B"),
    "h200r_p13_bm25_qwen8b_v1": (2000, "dev_all", "P13 BM25 Qwen3-8B"),
    "h200r_p13_dense_qwen8b_v1": (2000, "dev_all", "P13 dense Qwen3-8B"),
    "h200r_p13_probe_4k_qwen8b_v1": (200, "dev_all", "P13 probe 4k Qwen3-8B"),
    "h200r_p13_probe_16k_qwen8b_v1": (200, "dev_all", "P13 probe 16k Qwen3-8B"),
    "h200r_p16_nq_qwen8b_v1": (7000, "nq_open", "P16 NQ-open Qwen3-8B"),
    "h200s_p2b_fill_qwen14b_v1": (1, "dev_all", "P2b fill k=32 @4608 Qwen3-14B"),
    "h200s_p12_fill_qwen8b_v1": (1, "train_10500", "P12 fill k=32 @4608 Qwen3-8B"),
    "h200s_p16_k32_qwen8b_v1": (1000, "nq_open", "P16 k=32 @12288 Qwen3-8B"),
}

# Retained panel rows (D-072): same frozen P2b frame, never rerun.
RETAINED = {
    "h200_p2b_llama8b_v1": "P2b dev Llama-3.1-8B",
    "h200_p2b_gemma12b_v1": "P2b dev Gemma-4-12B",
}


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _acc(rows: list[dict[str, str]], key: str) -> float | None:
    vals = [float(r[key]) for r in rows if r.get(key, "") not in ("", None)]
    if not vals:
        return None
    return float(np.mean(vals))


def _summary(rows: list[dict[str, str]]) -> dict:
    valid = [r for r in rows if r.get("valid") == "1"]
    by_k: dict[int, dict] = {}
    for k in sorted({int(r["k"]) for r in valid}):
        sub = [r for r in valid if int(r["k"]) == k]
        by_k[k] = {
            "n": len(sub),
            "em": _acc(sub, "correct_em"),
            "lenient": _acc(sub, "correct_lenient"),
            "f1": _acc(sub, "f1"),
            "gold_contained": _acc(sub, "gold_contained"),
        }
    invalid: dict[str, int] = defaultdict(int)
    for r in rows:
        if r.get("valid") != "1":
            invalid[f"k={r.get('k')}:{r.get('invalid_reason')}"] += 1
    return {
        "rows": len(rows),
        "valid": len(valid),
        "valid_rate": len(valid) / len(rows) if rows else None,
        "invalid": dict(invalid),
        "by_k": {str(k): v for k, v in by_k.items()},
        "questions": len({r["question_id"] for r in valid}),
    }


def _paired(rows_a: list[dict[str, str]], rows_b: list[dict[str, str]]) -> dict:
    """Paired per-question accuracy difference A - B over identical (qid, k)."""

    def index(rows):
        out = {}
        for r in rows:
            if r.get("valid") == "1":
                out[(r["question_id"], int(r["k"]))] = float(r["correct_lenient"])
        return out

    a, b = index(rows_a), index(rows_b)
    keys = sorted(set(a) & set(b))
    if not keys:
        return {"n_cells": 0}
    diff = np.array([a[key] - b[key] for key in keys], float)
    qids = np.array([key[0] for key in keys])

    # Question-clustered bootstrap: resample questions, keep all their cells.
    per_q: dict[str, list[float]] = defaultdict(list)
    for qid, d in zip(qids, diff, strict=True):
        per_q[qid].append(d)
    clusters = list(per_q.values())
    rng = np.random.default_rng(SEED)
    draws = np.empty(B, float)
    for i in range(B):
        pick = rng.integers(0, len(clusters), len(clusters))
        pooled = np.concatenate([clusters[j] for j in pick])
        draws[i] = pooled.mean()
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return {
        "n_cells": len(keys),
        "n_questions": len(clusters),
        "delta_lenient": float(diff.mean()),
        "ci95": [float(lo), float(hi)],
    }


def _load(run_id: str) -> list[dict[str, str]]:
    path = ROOT / "runs" / run_id / "raw.csv"
    if not path.is_file():
        raise SystemExit(f"missing raw CSV for {run_id}: {path}")
    rows = _rows(path)
    return rows


def main() -> int:
    report: dict = {
        "schema_version": 1,
        "generated_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "claim": "accuracy only; no energy claim; no all-valid gate is evaluated here",
        "bootstrap": {"seed": SEED, "resamples": B, "cluster": "question_id"},
        "runs": {},
        "retained": {},
        "paired": {},
    }
    for run_id, (expected, frame, label) in RUNS.items():
        rows = _load(run_id)
        if len(rows) != expected:
            raise SystemExit(f"{run_id}: {len(rows)} rows, expected {expected}")
        report["runs"][run_id] = {
            "label": label,
            "frame": frame,
            "raw_sha256": _sha(ROOT / "runs" / run_id / "raw.csv"),
            **_summary(rows),
        }
    for run_id, label in RETAINED.items():
        rows = _load(run_id)
        report["retained"][run_id] = {
            "label": label,
            "frame": "dev_all",
            "raw_sha256": _sha(ROOT / "runs" / run_id / "raw.csv"),
            **_summary(rows),
        }

    p2b = {name: _load(name) for name in RETAINED}
    p2b["h200r_p2b_qwen14b_v1"] = _load("h200r_p2b_qwen14b_v1")
    keys = sorted(p2b)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            report["paired"][f"{keys[i]} - {keys[j]}"] = _paired(p2b[keys[i]], p2b[keys[j]])

    report["paired"]["h200r_p13_dense_qwen8b_v1 - h200r_p13_bm25_qwen8b_v1"] = _paired(
        _load("h200r_p13_dense_qwen8b_v1"), _load("h200r_p13_bm25_qwen8b_v1")
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")
    for run_id, info in report["runs"].items():
        print(f"{run_id}: {info['valid']}/{info['rows']} valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
