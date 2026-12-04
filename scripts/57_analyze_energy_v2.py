"""57 - energy-v2 G11-R analysis.

Reads the fresh 6,570-question session and writes paper/analysis/energy_v2.json.
The accuracy bound is a question-clustered one-sided 95% bootstrap; the saving
uses the recorded 10-query block segments. Gate: lower accuracy bound > -5 pp
and S(4) >= 0.20. Nothing is inferred if the session did not complete.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "runs" / "energy_3060_6570_qwen8b_v1_n1"
OUT = ROOT / "paper" / "analysis" / "energy_v2.json"
SEED = 20261201
B = 10_000


def main() -> int:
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
    dif = np.array([v[4] - v[32] for v in by_q.values() if 4 in v and 32 in v])
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(dif), size=(B, len(dif)))
    boot_acc = dif[idx].mean(axis=1)
    accuracy = {
        "n": len(dif),
        "mean_pp": float(dif.mean() * 100),
        "ci95_pp": [
            float(np.percentile(boot_acc, 2.5) * 100),
            float(np.percentile(boot_acc, 97.5) * 100),
        ],
        "one_sided_lower_pp": float(np.percentile(boot_acc, 5) * 100),
    }

    energy = {}
    for k in (4, 32):
        rows = [r for r in valid if int(r["k"]) == k]
        j = sum(float(r["j_gpu_calibrated"]) for r in rows)
        c = sum(int(float(r["correct_em"])) for r in rows)
        energy[str(k)] = {"n": len(rows), "j": j, "correct": c, "e": j / c if c else None}

    gate_depths = {int(d["k"]): d for d in blocks.get("depths", []) if int(d["k"]) in (4, 32)}
    seg_ok = all(len(gate_depths.get(k, {}).get("segments", [])) for k in (4, 32))
    saving = None
    save_ci = [None, None]
    if energy["4"]["e"] and energy["32"]["e"]:
        saving = 1 - energy["4"]["e"] / energy["32"]["e"]
    if seg_ok:
        s4 = np.array([s["energy_j"] for s in gate_depths[4]["segments"]], float)
        c4 = np.array([s["correct"] for s in gate_depths[4]["segments"]], float)
        s32 = np.array([s["energy_j"] for s in gate_depths[32]["segments"]], float)
        c32 = np.array([s["correct"] for s in gate_depths[32]["segments"]], float)
        rng2 = np.random.default_rng(SEED)
        vals = []
        for _ in range(B):
            i4 = rng2.integers(0, len(s4), len(s4))
            i32 = rng2.integers(0, len(s32), len(s32))
            vals.append(1 - (s4[i4].sum() / c4[i4].sum()) / (s32[i32].sum() / c32[i32].sum()))
        save_ci = [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]

    payload = {
        "run_id": "energy_3060_6570_qwen8b_v1_n1",
        "status": session.get("status"),
        "gates_evaluated": session.get("gates_evaluated"),
        "rows": len(raw),
        "valid": len(valid),
        "idle": session.get("idle"),
        "blocks_all_passed": blocks.get("all_passed"),
        "repeat_cv": {k: v.get("cv_max") for k, v in repeat.get("depths", {}).items()},
        "repeat_threshold": repeat.get("threshold"),
        "repeat_passed": repeat.get("all_depths_passed"),
        "energy": energy,
        "saving": saving,
        "saving_ci95": save_ci,
        "accuracy": accuracy,
        "g11r_accuracy_pass": accuracy["one_sided_lower_pp"] > -5.0,
        "g11r_saving_pass": saving is not None and saving >= 0.20,
    }
    payload["g11r_pass"] = bool(
        payload["status"] == "completed"
        and payload["g11r_accuracy_pass"]
        and payload["g11r_saving_pass"]
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
