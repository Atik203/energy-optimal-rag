"""60 - Tail gates: G12 (train sign + seed DiD), G13 (dense-vs-BM25 paired DiD),
G16 (smallest depth within 5 pp on SQuAD and NQ), plus the R x Q terms for P13.

All estimands follow the frozen preregistrations: normalized exact match (EM) as the
accuracy rule, paired per-question contrast, question-clustered percentile bootstrap
with 10,000 draws and seed 20261201. Reads only registered raw CSVs; writes
paper/analysis/gate_tail.json. Descriptive gates only; nothing here is confirmatory.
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
OUT = ROOT / "paper" / "analysis" / "gate_tail.json"
SEED = 20261201
B = 10_000
MARGIN = 0.05


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load(run_id: str) -> list[dict[str, str]]:
    path = ROOT / "runs" / run_id / "raw.csv"
    if not path.is_file():
        raise SystemExit(f"missing {path}")
    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    # Invalid reader cells are excluded cell-wise; paired contrasts only use cells
    # where both arms and both depths are scored. The count is reported, never hidden.
    return rows


def _cell_map(rows: list[dict[str, str]], field: str = "correct_em") -> dict[tuple[str, int], float]:
    out: dict[tuple[str, int], float] = {}
    for r in rows:
        if r.get("valid") != "1":
            continue
        key = (r["question_id"], int(r["k"]))
        if key in out:
            raise SystemExit(f"duplicate valid cell {key}")
        out[key] = float(r[field])
    return out


def _clustered_boot(diffs: dict[str, list[float]], rng: np.random.Generator) -> tuple[float, list[float]]:
    keys = sorted(diffs)
    arr = [np.asarray(diffs[k], float) for k in keys]
    mean = float(np.mean(np.concatenate(arr)))
    draws = np.empty(B, float)
    n = len(keys)
    for i in range(B):
        pick = rng.integers(0, n, n)
        draws[i] = np.concatenate([arr[j] for j in pick]).mean()
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return mean, [float(lo), float(hi)]


def _paired_contrast(
    rows_a: list[dict[str, str]],
    rows_b: list[dict[str, str]],
    k_hi: int,
    k_lo: int,
    rng: np.random.Generator,
    field: str = "correct_em",
) -> dict:
    """Mean of [a(k_lo) - a(k_hi)] paired by question for one arm (rows_a), with CI."""
    a = _cell_map(rows_a, field)
    del rows_b
    qids = sorted({q for q, k in a if (q, k_lo) in a and (q, k_hi) in a})
    diffs = {q: [a[(q, k_lo)] - a[(q, k_hi)]] for q in qids}
    mean, ci = _clustered_boot(diffs, rng)
    acc_lo = float(np.mean([a[(q, k_lo)] for q in qids]))
    acc_hi = float(np.mean([a[(q, k_hi)] for q in qids]))
    return {
        "n_questions": len(qids),
        "acc_k_lo": acc_lo,
        "acc_k_hi": acc_hi,
        "delta_lo_minus_hi": mean,
        "ci95": ci,
    }


def _did(
    dense: list[dict[str, str]],
    bm25: list[dict[str, str]],
    rng: np.random.Generator,
    field: str = "correct_em",
) -> dict:
    """Paired DiD = [A_dense(4)-A_dense(32)] - [A_bm25(4)-A_bm25(32)] over shared questions."""
    d = _cell_map(dense, field)
    b = _cell_map(bm25, field)
    qids = sorted({q for q, k in d if all((q, kk) in d for kk in (4, 32)) and all((q, kk) in b for kk in (4, 32))})
    diffs = {
        q: [(d[(q, 4)] - d[(q, 32)]) - (b[(q, 4)] - b[(q, 32)])]
        for q in qids
    }
    mean, ci = _clustered_boot(diffs, rng)
    dense_delta = float(np.mean([d[(q, 4)] - d[(q, 32)] for q in qids]))
    bm25_delta = float(np.mean([b[(q, 4)] - b[(q, 32)] for q in qids]))
    return {
        "n_questions": len(qids),
        "dense_delta_4_minus_32": dense_delta,
        "bm25_delta_4_minus_32": bm25_delta,
        "did": mean,
        "ci95": ci,
        "dense_acc_k4": float(np.mean([d[(q, 4)] for q in qids])),
        "dense_acc_k32": float(np.mean([d[(q, 32)] for q in qids])),
        "bm25_acc_k4": float(np.mean([b[(q, 4)] for q in qids])),
        "bm25_acc_k32": float(np.mean([b[(q, 32)] for q in qids])),
    }


def _curve(rows: list[dict[str, str]]) -> dict[str, dict]:
    by_k: dict[int, list[float]] = defaultdict(list)
    for r in rows:
        if r.get("valid") != "1":
            continue
        by_k[int(r["k"])].append(float(r["correct_em"]))
    return {str(k): {"n": len(v), "em": float(np.mean(v))} for k, v in sorted(by_k.items())}


def _smallest_within_5pp(curve: dict[str, dict], k_ref: int = 32) -> dict:
    ref = curve[str(k_ref)]["em"]
    threshold = ref - MARGIN
    candidates = []
    for k in sorted(int(k) for k in curve):
        if k <= k_ref and curve[str(k)]["em"] >= threshold:
            candidates.append(k)
    return {
        "a_k32": ref,
        "threshold": threshold,
        "smallest_k": candidates[0] if candidates else None,
        "curve_em": {k: v["em"] for k, v in curve.items()},
    }


def main() -> int:
    rng = np.random.default_rng(SEED)
    out: dict = {
        "schema_version": 1,
        "generated_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "accuracy_rule": "normalized exact match (correct_em)",
        "bootstrap": {"seed": SEED, "resamples": B, "cluster": "question_id"},
        "scope": "G12/G13/G16 are descriptive per prereg; no energy claim; no significance test",
        "runs": {},
    }
    run_ids = [
        "p1_scenario_a_qwen8b_v2",
        "p11_scenario_a_qwen8b_v2",
        "h200r_p12_train_qwen8b_v1",
        "h200r_p12b_seeds_qwen8b_v1",
        "h200r_p12b_seeds2_qwen8b_v1",
        "h200r_p12d_train_k0_qwen8b_v1",
        "h200r_p13_bm25_qwen8b_v1",
        "h200r_p13_dense_qwen8b_v1",
        "h200r_p16_nq_qwen8b_v1",
        "h200s_p16_k32_qwen8b_v1",
    ]
    data = {rid: _load(rid) for rid in run_ids}
    for rid in run_ids:
        out["runs"][rid] = {"raw_sha256": _sha(ROOT / "runs" / rid / "raw.csv")}

    # ---- dev reference (P1 nested + P11 remainder, primary Qwen3-8B, 4,096 ctx)
    p1 = _load("p1_scenario_a_qwen8b_v2")
    p11 = _load("p11_scenario_a_qwen8b_v2")
    dev_curve = {str(k): {"n": v["n"], "em": v["em"]} for k, v in _curve(p1).items()}
    # combined dev contrast, paired by question, EM
    combined = p1 + p11
    cmap = _cell_map(combined)
    cq = sorted({q for q, k in cmap if (q, 4) in cmap and (q, 32) in cmap})
    dev_diffs = {q: [cmap[(q, 4)] - cmap[(q, 32)]] for q in cq}
    dev_delta, dev_ci = _clustered_boot(dev_diffs, rng)
    out["dev"] = {
        "n_questions": len(cq),
        "acc_k4": float(np.mean([cmap[(q, 4)] for q in cq])),
        "acc_k32": float(np.mean([cmap[(q, 32)] for q in cq])),
        "delta_4_minus_32": dev_delta,
        "ci95": dev_ci,
        "nested_curve_em": dev_curve,
    }

    # ---- G12: train direction + seed DiD
    train = _load("h200r_p12_train_qwen8b_v1")
    tr = _paired_contrast(train, train, 32, 4, rng)
    s1 = _load("h200r_p12b_seeds_qwen8b_v1")
    s2 = _load("h200r_p12b_seeds2_qwen8b_v1")
    s1m, s2m = _cell_map(s1), _cell_map(s2)
    seed_q = sorted(set(q for q, _ in s1m) & set(q for q, _ in s2m))
    if any(not all((q, kk) in s1m and (q, kk) in s2m for kk in (4, 32)) for q in seed_q):
        raise SystemExit("seed runs do not share all k=4/32 cells")
    seed_diffs = {
        q: [(s1m[(q, 4)] - s1m[(q, 32)]) - (s2m[(q, 4)] - s2m[(q, 32)])]
        for q in seed_q
    }
    seed_did, seed_ci = _clustered_boot(seed_diffs, rng)
    s1_delta = float(np.mean([s1m[(q, 4)] - s1m[(q, 32)] for q in seed_q]))
    s2_delta = float(np.mean([s2m[(q, 4)] - s2m[(q, 32)] for q in seed_q]))
    out["g12"] = {
        "criterion": "train point estimate same sign as dev AND seed DiD 95% CI covers zero",
        "dev_delta_4_minus_32": dev_delta,
        "train": tr,
        "same_sign": bool(np.sign(tr["delta_lo_minus_hi"]) == np.sign(dev_delta)),
        "seed_did": {
            "n_questions": len(seed_q),
            "seed1_delta": s1_delta,
            "seed2_delta": s2_delta,
            "did": seed_did,
            "ci95": seed_ci,
            "ci_covers_zero": bool(seed_ci[0] <= 0.0 <= seed_ci[1]),
        },
        # Contamination kill-gate inputs (k=0 floor and train vs dev k=32)
        "kill_gate": {
            "train_k0_em": _curve(data["h200r_p12d_train_k0_qwen8b_v1"])["0"]["em"],
            "dev_k0_em": dev_curve["0"]["em"],
            "train_k32_em": tr["acc_k_hi"],
            "dev_k32_em": float(np.mean([cmap[(q, 32)] for q in cq])),
            "k0_gap_pp": 100 * (_curve(data["h200r_p12d_train_k0_qwen8b_v1"])["0"]["em"] - dev_curve["0"]["em"]),
            "k32_gap_pp": 100 * (tr["acc_k_hi"] - float(np.mean([cmap[(q, 32)] for q in cq]))),
        },
    }

    # ---- G13: dense vs BM25 paired DiD
    dense = _load("h200r_p13_dense_qwen8b_v1")
    bm25 = _load("h200r_p13_bm25_qwen8b_v1")
    did = _did(dense, bm25, rng)
    dense_arm = _paired_contrast(dense, dense, 32, 4, rng)
    bm25_arm = _paired_contrast(bm25, bm25, 32, 4, rng)
    did_lenient = _did(dense, bm25, rng, field="correct_lenient")
    out["g13"] = {
        "criterion": "paired dense-vs-BM25 DiD with 95% CI, accuracy-only, descriptive",
        "did_em": did,
        "did_lenient": did_lenient,
        "dense_arm_em": dense_arm,
        "bm25_arm_em": bm25_arm,
    }

    # ---- R x Q terms for P13 (both arms, both depths)
    def rq(rows):
        out_rq = {}
        for k in (4, 32):
            sub = [r for r in rows if int(r["k"]) == k]
            r_val = float(np.mean([float(r["gold_contained"]) for r in sub]))
            contained = [r for r in sub if float(r["gold_contained"]) == 1.0]
            q_val = float(np.mean([float(r["correct_em"]) for r in contained])) if contained else None
            out_rq[str(k)] = {"n": len(sub), "R": r_val, "Q_given_contained": q_val}
        return out_rq

    out["rxq_p13"] = {"bm25": rq(bm25), "dense": rq(dense)}

    # ---- G16: smallest depth within 5 pp of A(32), SQuAD nested and NQ-open
    nq_frozen = _load("h200r_p16_nq_qwen8b_v1")
    nq_curve = _curve(nq_frozen)
    nq_supp = _load("h200s_p16_k32_qwen8b_v1")
    nq_supp_em = float(np.mean([float(r["correct_em"]) for r in nq_supp]))
    nq_curve_with_supp = dict(nq_curve)
    nq_curve_with_supp["32"] = {"n": len(nq_supp), "em": nq_supp_em}
    squad_curve = dev_curve
    out["g16"] = {
        "criterion": "smallest depth with A(k) within 5 pp of A(32) is <=4 on SQuAD and NQ, or pre-frozen heterogeneity",
        "squad_nested": _smallest_within_5pp({k: {"em": v["em"]} for k, v in squad_curve.items() if k != "0"}),
        "nq_supplemental_k32": _smallest_within_5pp({k: {"em": v["em"]} for k, v in nq_curve_with_supp.items() if k != "0"}),
        "nq_frozen_k32_valid_cells": nq_curve["32"]["n"],
        "nq_frozen_note": "frozen k=32 has only 2 scored cells of 1,000; A_NQ(32) requires the 12,288-ctx supplemental (A-044)",
        "nq_curve_with_supp": nq_curve_with_supp,
        "nq_contrast_4_minus_32": {
            "value": nq_curve["4"]["em"] - nq_supp_em,
            "note": "uses supplemental k=32; no frozen contrast exists",
        },
        "heterogeneity": {
            "squad_delta_4_minus_32": dev_delta,
            "nq_delta_4_minus_32": nq_curve["4"]["em"] - nq_supp_em,
            "same_sign": bool(np.sign(dev_delta) == np.sign(nq_curve["4"]["em"] - nq_supp_em)),
        },
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
