"""57 - energy-v2 G11-R analysis.

The saving is the **block** ratio (blocks.depths[k].block_energy_j / correct),
not the sweep ratio. Accuracy uses a context-clustered one-sided bootstrap.
The script fails closed: no gate is reported unless the session is completed
with the exact frame, 13,140 valid rows, both depths per question and all
metrology gates passed. It records the config/prereg/raw/git hashes.
"""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from rag_energy.config import load_toml
from rag_energy.data.frames import digest
from rag_energy.prereg import prereg_sha256

ROOT = Path(__file__).resolve().parents[1]
RUN_ID = "energy_3060_6570_qwen8b_v1_n1"
RUN = ROOT / "runs" / RUN_ID
CONFIG = ROOT / "configs" / "runs" / "energy_3060_6570_qwen8b_v1.toml"
OUT = ROOT / "paper" / "analysis" / "energy_v2.json"
B = 10_000


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _context_map() -> dict[str, str]:
    q = pd.read_parquet(ROOT / "data" / "processed" / "squad_questions.parquet")
    return dict(zip(q["qid"].astype(str), q["context_id"].astype(str), strict=False))


def _block_e(blocks: dict, k: int) -> tuple[float, int, float] | None:
    for depth in blocks.get("depths", []):
        if int(depth["k"]) != k:
            continue
        correct = int(depth["correct"])
        if correct <= 0:
            return None
        j = float(depth["block_energy_j"])
        return j, correct, j / correct
    return None


def _segment_saving(blocks: dict, seed: int) -> tuple[float | None, list[float | None]]:
    segs = {
        int(d["k"]): d.get("segments", [])
        for d in blocks.get("depths", [])
        if int(d["k"]) in (4, 32)
    }
    if not segs.get(4) or not segs.get(32):
        return None, [None, None]
    s4 = np.array([s["energy_j"] for s in segs[4]], float)
    c4 = np.array([s["correct"] for s in segs[4]], float)
    s32 = np.array([s["energy_j"] for s in segs[32]], float)
    c32 = np.array([s["correct"] for s in segs[32]], float)
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(B):
        i4 = rng.integers(0, len(s4), len(s4))
        i32 = rng.integers(0, len(s32), len(s32))
        vals.append(1 - (s4[i4].sum() / c4[i4].sum()) / (s32[i32].sum() / c32[i32].sum()))
    return float(np.mean(vals)), [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def main() -> int:
    cfg = load_toml(CONFIG)
    seed = int(cfg.get("seed", 20261201))
    expected_n = int(cfg["n_questions"])
    expected_rows = expected_n * len(cfg["k_grid"])
    frame_path = ROOT / "data" / "splits" / "energy_6570.json"
    frame = json.loads(frame_path.read_text(encoding="utf-8"))["energy_6570"]
    frame_qids = [str(qid) for qid in frame["qids"]]
    frame_ok = (
        len(frame_qids) == expected_n
        and len(set(frame_qids)) == expected_n
        and digest(frame_qids) == str(cfg["frame"]["digest"])
    )

    raw = list(csv.DictReader((RUN / "raw.csv").open(encoding="utf-8")))
    blocks = json.loads((RUN / "blocks-night-1.json").read_text(encoding="utf-8"))
    repeat = json.loads((RUN / "repeat-night-1.json").read_text(encoding="utf-8"))
    session = json.loads(
        (RUN / "sessions" / "night-1" / "session.json").read_text(encoding="utf-8")
    )
    valid = [r for r in raw if r.get("valid") == "1"]

    by_q: dict[str, dict[int, int]] = {}
    for r in valid:
        by_q.setdefault(r["question_id"], {})[int(r["k"])] = int(float(r["correct_em"]))
    complete_qids = [qid for qid, v in by_q.items() if 4 in v and 32 in v]
    ctx = _context_map()
    grouped: dict[str, list[int]] = {}
    for qid in complete_qids:
        grouped.setdefault(ctx.get(qid, qid), []).append(by_q[qid][4] - by_q[qid][32])
    diffs_by_context = {key: np.array(vals, float) for key, vals in grouped.items()}
    context_ids = list(diffs_by_context)
    rng = np.random.default_rng(seed)
    boot = []
    for _ in range(B):
        chosen = rng.choice(len(context_ids), size=len(context_ids), replace=True)
        boot.append(np.concatenate([diffs_by_context[context_ids[i]] for i in chosen]).mean())
    boot = np.array(boot)
    accuracy = {
        "n_questions": len(complete_qids),
        "n_contexts": len(context_ids),
        "mean_pp": float(np.mean([by_q[q][4] - by_q[q][32] for q in complete_qids]) * 100),
        "ci95_pp": [float(np.percentile(boot, 2.5) * 100), float(np.percentile(boot, 97.5) * 100)],
        "one_sided_lower_pp": float(np.percentile(boot, 5) * 100),
    }

    e4 = _block_e(blocks, 4)
    e32 = _block_e(blocks, 32)
    sweep_e = {}
    for k in (4, 32):
        rows = [r for r in valid if int(r["k"]) == k]
        j = sum(float(r["j_gpu_calibrated"]) for r in rows)
        c = sum(int(float(r["correct_em"])) for r in rows)
        sweep_e[str(k)] = {"j": j, "correct": c, "e": j / c if c else None}
    saving = None if not (e4 and e32) else 1 - e4[2] / e32[2]
    seg_saving, seg_ci = _segment_saving(blocks, seed)

    repeat_cv = {k: v.get("cv_max") for k, v in repeat.get("depths", {}).items()}
    claimable = bool(
        session.get("status") == "completed"
        and session.get("gates_evaluated") is True
        and len(raw) == expected_rows
        and len(valid) == expected_rows
        and len(complete_qids) == expected_n
        and len(by_q) == expected_n
        and frame_ok
        and set(by_q) == set(frame_qids)
        and blocks.get("all_passed") is True
        and repeat.get("all_depths_passed") is True
        and repeat.get("threshold") == 0.15
    )
    accuracy_pass = claimable and accuracy["one_sided_lower_pp"] > -5.0
    saving_pass = claimable and saving is not None and saving >= 0.20

    payload = {
        "run_id": RUN_ID,
        "analysis_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "config_sha256": _sha(CONFIG),
        "prereg_sha256": prereg_sha256(ROOT, "ENERGY"),
        "manifest_sha256": _sha(ROOT / "data" / "manifest.json"),
        "git_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "raw_csv_sha256": _sha(RUN / "raw.csv"),
        "status": session.get("status"),
        "gates_evaluated": session.get("gates_evaluated"),
        "rows": len(raw),
        "valid": len(valid),
        "complete_qids": len(complete_qids),
        "expected_rows": expected_rows,
        "frame_ok": frame_ok,
        "claimable": claimable,
        "idle": session.get("idle"),
        "blocks_all_passed": blocks.get("all_passed"),
        "block_e": {"4": e4[2] if e4 else None, "32": e32[2] if e32 else None},
        "sweep_e_diagnostic_only": sweep_e,
        "saving_block": saving,
        "saving_segment_bootstrap_mean": seg_saving,
        "saving_ci95": seg_ci,
        "repeat_cv": repeat_cv,
        "repeat_threshold": repeat.get("threshold"),
        "repeat_passed": repeat.get("all_depths_passed"),
        "accuracy": accuracy,
        "g11r_accuracy_pass": accuracy_pass,
        "g11r_saving_pass": saving_pass,
        "g11r_pass": bool(claimable and accuracy_pass and saving_pass),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
