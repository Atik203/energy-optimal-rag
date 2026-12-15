"""61 - Exploratory CPU tail under A-045/D-107: P4 R x Q, G4, G8, K3/K5.

All analyses are CPU-only, use registered raw rows that already exist, and are
exploratory/descriptive. No GPU job, no threshold change, no confirmatory claim.
Definitions are frozen in prereg/amendments.md A-045 before this script was written.
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "paper" / "analysis" / "exploratory_tail.json"
SEED = 61201 * 1000 + 16  # unused; fixed seed below is the prereg seed
SEED = 20261201
B = 10_000
MARGIN = 0.05
WH_LEVELS = ["what", "when", "where", "who", "which", "why", "how", "other"]


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def _rows(run_id: str) -> list[dict[str, str]]:
    p = ROOT / "runs" / run_id / "raw.csv"
    if not p.is_file():
        raise SystemExit(f"missing {p}")
    with p.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _question_features() -> dict[str, tuple[float, list[float]]]:
    out: dict[str, tuple[float, list[float]]] = {}
    for path in ("data/processed/squad_questions.parquet", "data/processed/squad_train_questions.parquet"):
        table = pq.read_table(ROOT / path, columns=["qid", "question", "wh_type"])
        for qid, question, wh in zip(table["qid"].to_pylist(), table["question"].to_pylist(), table["wh_type"].to_pylist(), strict=True):
            qid = str(qid)
            words = len(str(question).split())
            wh = str(wh).lower()
            onehot = [1.0 if wh == level else 0.0 for level in WH_LEVELS[:-1]]
            if not any(onehot):
                onehot.append(1.0)
            else:
                onehot.append(0.0)
            out[qid] = (float(words), onehot)
    return out


def _design(pairs: dict[str, dict], feats: dict[str, tuple[float, list[float]]], depth: int) -> tuple[list[str], np.ndarray]:
    qids = sorted(pairs)
    rows = []
    missing = 0
    for q in qids:
        p = pairs[q]
        if depth not in p or q not in feats:
            missing += 1
            continue
        words, wh = feats[q]
        d = 1.0 if depth == 32 else 0.0
        tok = np.log1p(float(p[depth]["prompt_tokens"]))
        base = [1.0, tok, words / 10.0, *wh]
        row = base + [d, d * tok, d * (words / 10.0)]
        rows.append(row)
    if missing:
        print(f"note: skipped {missing} questions without features at depth {depth}")
    return qids, np.asarray(rows, float)


def _fit_logistic(X: np.ndarray, y: np.ndarray, ridge: float = 1e-6, iters: int = 30) -> np.ndarray:
    w = np.zeros(X.shape[1])
    w[0] = np.log((y.mean() + 1e-6) / (1 - y.mean() + 1e-6))
    for _ in range(iters):
        z = X @ w
        p = 1.0 / (1.0 + np.exp(-np.clip(z, -35, 35)))
        g = X.T @ (p - y) + ridge * w
        W = p * (1 - p) + 1e-9
        H = (X.T * W) @ X + ridge * np.eye(X.shape[1])
        step = np.linalg.solve(H, g)
        w -= step
        if np.max(np.abs(step)) < 1e-8:
            break
    return w


def _pairs(rows: list[dict[str, str]], depths: tuple[int, ...] = (4, 32)) -> dict[str, dict[int, dict[str, str]]]:
    out: dict[str, dict[int, dict[str, str]]] = defaultdict(dict)
    for r in rows:
        if r.get("valid") != "1":
            continue
        k = int(r["k"])
        out[r["question_id"]][k] = r
    return {
        q: {k: d[k] for k in depths if k in d}
        for q, d in out.items()
        if all(k in d for k in depths)
    }


def _boot_ci(per_question: np.ndarray, rng: np.random.Generator) -> tuple[float, list[float]]:
    mean = float(per_question.mean())
    n = len(per_question)
    draws = np.empty(B)
    for i in range(B):
        idx = rng.integers(0, n, n)
        draws[i] = per_question[idx].mean()
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return mean, [float(lo), float(hi)]


def _rxq(rows: list[dict[str, str]]) -> dict:
    by_k: dict[int, list[dict[str, str]]] = defaultdict(list)
    for r in rows:
        if r.get("valid") != "1":
            continue
        by_k[int(r["k"])].append(r)
    out = {}
    for k, sub in sorted(by_k.items()):
        gc = np.array([float(r["gold_contained"]) for r in sub])
        em = np.array([float(r["correct_em"]) for r in sub])
        contained = gc == 1.0
        R = float(gc.mean())
        Q = float(em[contained].mean()) if contained.any() else None
        A = float(em.mean())
        out[str(k)] = {
            "n": len(sub),
            "R": R,
            "Q": Q,
            "A_em": A,
            "A_minus_RQ": (A - R * Q) if Q is not None else None,
            "accuracy_when_not_contained": float(em[~contained].mean()) if (~contained).any() else None,
        }
    return out


def _rxq_terms(curve: dict, k_lo: int = 4, k_hi: int = 32) -> dict:
    lo, hi = curve[str(k_lo)], curve[str(k_hi)]
    dR = lo["R"] - hi["R"]
    dQ = (lo["Q"] or 0.0) - (hi["Q"] or 0.0)
    return {
        "k_lo": k_lo,
        "k_hi": k_hi,
        "R_lo": lo["R"],
        "R_hi": hi["R"],
        "Q_lo": lo["Q"],
        "Q_hi": hi["Q"],
        "dR": dR,
        "dQ": dQ,
        "recall_term_Qlo_dR": lo["Q"] * dR,
        "precision_term_Rhi_dQ": hi["R"] * dQ,
        "net_delta_em": lo["A_em"] - hi["A_em"],
        "identity_residual": (lo["Q"] * dR + hi["R"] * dQ) - (lo["A_em"] - hi["A_em"]),
    }


def main() -> int:
    rng = np.random.default_rng(SEED)
    out: dict = {
        "schema_version": 1,
        "generated_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "authority": "prereg/amendments.md A-045; docs/DECISIONS.md D-107",
        "status": "exploratory/descriptive CPU analyses; no GPU job; cannot overturn G11-R",
        "bootstrap": {"seed": SEED, "resamples": B, "cluster": "question_id"},
        "runs": {},
    }
    used = [
        "p1_scenario_a_qwen8b_v2",
        "p11_scenario_a_qwen8b_v1",
        "p11_scenario_a_qwen8b_v2",
        "h200r_p12_train_qwen8b_v1",
        "h200r_p13_bm25_qwen8b_v1",
        "h200r_p16_nq_qwen8b_v1",
        "h200s_p16_k32_qwen8b_v1",
    ]
    for rid in used:
        p = ROOT / "runs" / rid / "raw.csv"
        if p.is_file():
            out["runs"][rid] = {"raw_sha256": _sha(p)}

    feats = _question_features()

    # ---------------- P4 R x Q ------------------------------------------------
    p13 = _rows("h200r_p13_bm25_qwen8b_v1")
    p12 = _rows("h200r_p12_train_qwen8b_v1")
    p16 = _rows("h200r_p16_nq_qwen8b_v1")
    p16s = _rows("h200s_p16_k32_qwen8b_v1")
    p16_curve = _rxq(p16)
    p16s_curve = _rxq(p16s)
    # supplemental k=32 replaces the 2 invalid frozen cells for the R x Q top step
    p16_full = {k: v for k, v in p16_curve.items() if k not in ("0", "32")}
    p16_full["32"] = p16s_curve["32"]
    out["p4_rxq"] = {
        "p13_dev_bm25": {"curve": _rxq(p13), "terms_4_vs_32": _rxq_terms(_rxq(p13), 4, 32)},
        "p12_train": {"curve": _rxq(p12), "terms_4_vs_32": _rxq_terms(_rxq(p12), 4, 32)},
        "p16_nq": {
            "curve_with_supp_k32": p16_full,
            "terms_4_vs_32": _rxq_terms(p16_full, 4, 32),
            "terms_4_vs_16": _rxq_terms({k: v for k, v in p16_full.items() if k in ("4", "16")}, 4, 16),
        },
        "notes": "R = mean gold_contained; Q = exact match given contained; A = mean exact match. P1/P11 primary SQuAD rows do not store gold_contained and are not imputed.",
    }

    # ---------------- G4 / G8 router on train -> dev ------------------------
    train_pairs = _pairs(p12, (4, 32))
    dev_rows = _rows("p1_scenario_a_qwen8b_v2") + _rows("p11_scenario_a_qwen8b_v2")
    dev_pairs = _pairs(dev_rows, (4, 32))
    X_parts, y_parts = [], []
    for depth in (4, 32):
        qids_d, X = _design(train_pairs, feats, depth)
        y = np.array([float(train_pairs[q][depth]["correct_em"]) for q in qids_d])
        X_parts.append(X)
        y_parts.append(y)
    X_train = np.vstack(X_parts)
    y_train = np.concatenate(y_parts)
    w = _fit_logistic(X_train, y_train)

    QIDS_DEV = sorted(dev_pairs)
    def _predict(depth: int) -> np.ndarray:
        _, X = _design(dev_pairs, feats, depth)
        z = X @ w
        return 1.0 / (1.0 + np.exp(-np.clip(z, -35, 35)))
    p4 = _predict(4)
    p32 = _predict(32)
    c4 = np.array([float(dev_pairs[q][4]["correct_em"]) for q in QIDS_DEV])
    c32 = np.array([float(dev_pairs[q][32]["correct_em"]) for q in QIDS_DEV])
    # _design skips questions missing features; align if needed
    if len(p4) != len(QIDS_DEV):
        keep = [i for i, q in enumerate(QIDS_DEV) if q in feats]
        QIDS_DEV = [QIDS_DEV[i] for i in keep]
        c4, c32 = c4[keep], c32[keep]
    router_choice32 = (p32 > p4)
    c_router = np.where(router_choice32, c32, c4)
    A4, A32 = float(c4.mean()), float(c32.mean())
    A_best = max(A4, A32)
    c_best = c32 if A32 >= A4 else c4
    c_oracle = np.maximum(c4, c32)
    A_oracle = float(c_oracle.mean())
    gain_vs4 = c_router - c4
    capture = c_router - c_best
    headroom_q = c_oracle - c_best
    g_mean, g_ci = _boot_ci(gain_vs4, rng)
    cap_mean, cap_ci = _boot_ci(capture, rng)
    head_mean, head_ci = _boot_ci(headroom_q, rng)
    rel_headroom = (A_oracle - A_best) / A_best if A_best else None
    out["g4_g8"] = {
        "features": "log1p prompt_tokens at k=4 and k=32, question word count, WH-type one-hot; plus depth indicator and depth interactions",
        "model": "logistic exact-match model fitted on P12 train (10,500 questions, 20,999 valid cells), ridge 1e-6",
        "dev_questions": len(QIDS_DEV),
        "A_4": A4,
        "A_32": A32,
        "A_best_static": A_best,
        "A_router": float(c_router.mean()),
        "A_oracle": A_oracle,
        "router_picks_k32_fraction": float(router_choice32.mean()),
        "g4_policy_gain_over_k4": {"mean_pp": 100 * g_mean, "ci95_pp": [100 * g_ci[0], 100 * g_ci[1]]},
        "g8_capture_over_best_static": {"mean_pp": 100 * cap_mean, "ci95_pp": [100 * cap_ci[0], 100 * cap_ci[1]]},
        "g8_headroom_oracle_over_best_static": {
            "mean_pp": 100 * head_mean,
            "ci95_pp": [100 * head_ci[0], 100 * head_ci[1]],
            "relative_to_best_static": rel_headroom,
        },
        "g4_reading": "upper CI bound of policy gain vs always-k=4 compared with the 5 pp margin",
        "g8_reading": "gain claimed only if capture CI lower bound > 2 pp and relative headroom >= 0.10; otherwise null documented",
    }

    # ---------------- K3 / K5 on nested full grid ----------------------------
    p1_rows = [r for r in _rows("p1_scenario_a_qwen8b_v2") if r.get("valid") == "1"]
    depths = [0, 1, 2, 4, 8, 16, 32]
    by_q: dict[str, dict[int, float]] = defaultdict(dict)
    for r in p1_rows:
        by_q[r["question_id"]][int(r["k"])] = float(r["correct_em"])
    qids = sorted(q for q, d in by_q.items() if all(k in d for k in depths))
    M = np.array([[by_q[q][k] for k in depths] for q in qids], float)

    def _kstar(means: np.ndarray) -> int:
        ref = means[-1]
        for i in range(len(depths)):
            if means[i] >= ref - MARGIN:
                return i
        return len(depths) - 1

    obs_means = M.mean(axis=0)
    obs_idx = _kstar(obs_means)
    counts = np.zeros(len(depths), int)
    n = len(qids)
    for _ in range(B):
        idx = rng.integers(0, n, n)
        counts[_kstar(M[idx].mean(axis=0))] += 1
    chosen = [i for i, c in enumerate(counts) if c > 0]
    out["k3_k5"] = {
        "frame": "P1 nested full grid, 1,000 questions, depths 0,1,2,4,8,16,32",
        "observed_curve_em": {str(k): float(v) for k, v in zip(depths, obs_means, strict=True)},
        "observed_selected_depth": depths[obs_idx],
        "k3_probability_selected_equals_observed": float(counts[obs_idx] / B),
        "k3_threshold": 0.80,
        "k5_span_steps": int(max(chosen) - min(chosen)) if chosen else 0,
        "k5_threshold_steps": 1,
        "bootstrap_selection_counts": {str(depths[i]): int(c) for i, c in enumerate(counts)},
        "reading": "diagnostic only; selection stability of the smallest depth within 5 pp of A(32)",
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
