"""56 - Descriptive P14 (3080 Ti) energy and accuracy summary.

Reads the P14 raw CSV, blocks and repeat JSON, and writes
paper/analysis/p14.json. The saving interval resamples the recorded 10-query
block segments; the accuracy interval resamples paired questions. This is a
secondary, descriptive analysis: it never pools 3080 Ti joules with the 3060.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "runs" / "p14_3080ti_qwen8b_v1_n1"
OUT = ROOT / "paper" / "analysis" / "p14.json"
SEED = 20261201
B = 10_000


def main() -> int:
    raw = list(csv.DictReader((RUN / "raw.csv").open(encoding="utf-8")))
    blocks = json.loads((RUN / "blocks-night-1.json").read_text(encoding="utf-8"))
    repeat = json.loads((RUN / "repeat-night-1.json").read_text(encoding="utf-8"))
    session = json.loads((RUN / "sessions" / "night-1" / "session.json").read_text(encoding="utf-8"))

    valid = [r for r in raw if r.get("valid") == "1"]
    energy = {}
    accuracy = {}
    for k in (4, 32):
        rows = [r for r in valid if int(r["k"]) == k]
        j = sum(float(r["j_gpu_calibrated"]) for r in rows)
        c = sum(int(float(r["correct_em"])) for r in rows)
        energy[k] = {"n": len(rows), "j": j, "correct": c, "e": j / c if c else None}
        accuracy[k] = c / len(rows) if rows else None

    by_q: dict[str, dict[int, int]] = {}
    for r in valid:
        by_q.setdefault(r["question_id"], {})[int(r["k"])] = int(float(r["correct_em"]))
    dif = np.array([v[4] - v[32] for v in by_q.values() if 4 in v and 32 in v])
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(dif), size=(B, len(dif)))
    acc_ci = np.percentile(dif[idx].mean(axis=1), [2.5, 97.5])

    # Saving over recorded 10-query segments.
    seg = {k: blocks["depths"][str(k)]["segments"] for k in (4, 32)} if "depths" in blocks else {}
    # blocks payload stores depths as a list
    if isinstance(blocks.get("depths"), list):
        seg = {int(d["k"]): d.get("segments", []) for d in blocks["depths"] if int(d["k"]) in (4, 32)}
    e4 = energy[4]["e"]
    e32 = energy[32]["e"]
    saving = 1 - e4 / e32 if e4 and e32 else None
    save_ci = [None, None]
    if all(seg.get(k) for k in (4, 32)):
        s4 = np.array([s["energy_j"] for s in seg[4]], float)
        c4 = np.array([s["correct"] for s in seg[4]], float)
        s32 = np.array([s["energy_j"] for s in seg[32]], float)
        c32 = np.array([s["correct"] for s in seg[32]], float)
        rng2 = np.random.default_rng(SEED)
        vals = []
        for _ in range(B):
            i4 = rng2.integers(0, len(s4), len(s4))
            i32 = rng2.integers(0, len(s32), len(s32))
            a = s4[i4].sum() / c4[i4].sum()
            b = s32[i32].sum() / c32[i32].sum()
            vals.append(1 - a / b)
        save_ci = [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]

    payload = {
        "run_id": "p14_3080ti_qwen8b_v1_n1",
        "status": session.get("status"),
        "gates_evaluated": session.get("gates_evaluated"),
        "rows": len(raw),
        "valid": len(valid),
        "idle": session.get("idle"),
        "blocks_all_passed": blocks.get("all_passed"),
        "repeat_cv": {k: v.get("cv_max") for k, v in repeat.get("depths", {}).items()},
        "repeat_threshold": repeat.get("threshold"),
        "repeat_passed": repeat.get("all_depths_passed"),
        "energy": {str(k): v for k, v in energy.items()},
        "accuracy": {str(k): v for k, v in accuracy.items()},
        "accuracy_delta_pp": float(dif.mean() * 100),
        "accuracy_ci_pp": [float(acc_ci[0] * 100), float(acc_ci[1] * 100)],
        "saving": saving,
        "saving_ci": save_ci,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
