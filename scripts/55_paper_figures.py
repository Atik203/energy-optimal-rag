"""55 - Reproducible paper tables and figures for the 3060 accuracy paper.

Reads the downloaded raw CSVs, computes per-depth accuracy and paired contrasts,
and writes paper/figures/*.pdf plus paper/analysis/*.csv. No result is invented:
every value comes from runs/<run_id>/raw.csv or the metrology JSON files.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "paper" / "figures"
ANALYSIS = ROOT / "paper" / "analysis"
OUT.mkdir(parents=True, exist_ok=True)
ANALYSIS.mkdir(parents=True, exist_ok=True)
SEED = 20261201
B = 10_000
Z = 1.959963984540054


def load(run_id: str) -> list[dict[str, str]]:
    path = ROOT / "runs" / run_id / "raw.csv"
    return list(csv.DictReader(path.open(encoding="utf-8")))


def wilson(p: float, n: int) -> tuple[float, float]:
    denom = 1 + Z * Z / n
    centre = (p + Z * Z / (2 * n)) / denom
    half = Z * np.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def boot(d: np.ndarray, seed: int = SEED) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(B, len(d)))
    lo, hi = np.percentile(d[idx].mean(axis=1), [2.5, 97.5])
    return float(lo), float(hi)


def paired(rows: list[dict[str, str]], column: str = "correct_em") -> np.ndarray:
    by: dict[str, dict[int, float]] = {}
    for row in rows:
        k = int(row["k"])
        if k in (4, 32):
            by.setdefault(row["question_id"], {})[k] = float(row[column])
    return np.array([v[4] - v[32] for v in by.values() if 4 in v and 32 in v])


frames = {
    "P1": load("p1_scenario_a_qwen8b_v2"),
    "P11": load("p11_scenario_a_qwen8b_v2"),
    "P1b": load("p1b_expansion1000_qwen8b_v2"),
    "P8": load("p8_padding_qwen8b_v2"),
}

# Per-depth accuracy table.
depth_rows = []
for name, rows in frames.items():
    for k in sorted({int(r["k"]) for r in rows}):
        sel = [r for r in rows if int(r["k"]) == k]
        em = float(np.mean([float(r["correct_em"]) for r in sel]))
        lo, hi = wilson(em, len(sel))
        depth_rows.append(
            {
                "frame": name,
                "k": k,
                "n": len(sel),
                "em": round(em, 6),
                "em_lo": round(lo, 6),
                "em_hi": round(hi, 6),
                "lenient": round(float(np.mean([float(r["correct_lenient"]) for r in sel])), 6),
                "f1": round(float(np.mean([float(r["f1"]) for r in sel])), 6),
            }
        )
pd.DataFrame(depth_rows).to_csv(ANALYSIS / "accuracy_by_depth.csv", index=False)

# Paired contrasts, all three metrics.
contrast_rows = []
for name, rows in (
    ("P1", frames["P1"]),
    ("P11", frames["P11"]),
    ("P1+P11", frames["P1"] + frames["P11"]),
):
    for column in ("correct_em", "correct_lenient", "f1"):
        d = paired(rows, column)
        lo, hi = boot(d)
        contrast_rows.append(
            {
                "frame": name,
                "metric": column,
                "n": len(d),
                "mean_pp": round(float(d.mean() * 100), 4),
                "ci_lo_pp": round(lo * 100, 4),
                "ci_hi_pp": round(hi * 100, 4),
            }
        )
pd.DataFrame(contrast_rows).to_csv(ANALYSIS / "paired_contrasts.csv", index=False)

# Question-type contrast (exploratory).
questions = pd.read_parquet(ROOT / "data" / "processed" / "squad_questions.parquet")[
    ["qid", "wh_type"]
]
wh = dict(zip(questions["qid"].astype(str), questions["wh_type"].astype(str), strict=False))
by_q: dict[str, dict[str, object]] = {}
for row in frames["P1"] + frames["P11"]:
    k = int(row["k"])
    if k in (4, 32):
        entry = by_q.setdefault(
            row["question_id"], {"wh": wh.get(row["question_id"], "?"), "k": {}}
        )
        entry["k"][k] = float(row["correct_em"])  # type: ignore[index]
groups: dict[str, list[dict[str, object]]] = {}
for entry in by_q.values():
    groups.setdefault(str(entry["wh"]), []).append(entry)
wh_rows = []
for name, items in groups.items():
    d = np.array([v["k"][4] - v["k"][32] for v in items if 4 in v["k"] and 32 in v["k"]])  # type: ignore[index]
    if len(d) == 0:
        continue
    lo, hi = boot(d)
    wh_rows.append(
        {
            "wh_type": name,
            "n": len(d),
            "mean_pp": round(float(d.mean() * 100), 4),
            "ci_lo_pp": round(lo * 100, 4),
            "ci_hi_pp": round(hi * 100, 4),
        }
    )
wh_rows.sort(key=lambda r: -int(r["n"]))
pd.DataFrame(wh_rows).to_csv(ANALYSIS / "question_type.csv", index=False)

# Prompt-length audit.
prompt_rows = []
for name, rows in frames.items():
    for k in sorted({int(r["k"]) for r in rows}):
        vals = [
            int(r["prompt_tokens"]) for r in rows if int(r["k"]) == k and r.get("prompt_tokens")
        ]
        if vals:
            prompt_rows.append(
                {
                    "frame": name,
                    "k": k,
                    "n": len(vals),
                    "max": max(vals),
                    "p99": int(np.percentile(vals, 99)),
                    "gt4096": sum(1 for v in vals if v > 4096),
                }
            )
pd.DataFrame(prompt_rows).to_csv(ANALYSIS / "prompt_lengths.csv", index=False)

# Metrology summaries.
metrology = {}
for rid, label in (
    ("p11m_scenario_a_qwen8b_v2_n1", "v2"),
    ("p11m_scenario_a_qwen8b_v3_n1", "v3"),
):
    blocks = json.loads((ROOT / "runs" / rid / "blocks-night-1.json").read_text(encoding="utf-8"))
    repeat = json.loads((ROOT / "runs" / rid / "repeat-night-1.json").read_text(encoding="utf-8"))
    session = json.loads(
        (ROOT / "runs" / rid / "sessions" / "night-1" / "session.json").read_text(encoding="utf-8")
    )
    metrology[label] = {
        "blocks": {str(d["k"]): d["factor_csv"] for d in blocks["depths"]},
        "all_passed": bool(blocks["all_passed"]),
        "repeat_cv": {k: v["cv_max"] for k, v in repeat["depths"].items()},
        "threshold": repeat["threshold"],
        "idle": session["idle"],
        "status": session["status"],
    }
(ANALYSIS / "metrology.json").write_text(json.dumps(metrology, indent=2) + "\n", encoding="utf-8")

# Figure 1: accuracy by depth, three metrics.
fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.15), constrained_layout=True)
for ax, metric, title in zip(
    axes, ("em", "lenient", "f1"), ("Exact match", "Lenient span", "Token F1"), strict=True
):
    p1 = [r for r in depth_rows if r["frame"] == "P1"]
    p1 = sorted(p1, key=lambda r: r["k"])
    ax.plot(
        [r["k"] for r in p1],
        [r[metric] for r in p1],
        "o-",
        color="#1f4e79",
        label="P1 nested",
        ms=3,
    )
    if metric == "em":
        ax.errorbar(
            [r["k"] for r in p1],
            [r[metric] for r in p1],
            yerr=[
                [r[metric] - r["em_lo"] for r in p1],
                [r["em_hi"] - r[metric] for r in p1],
            ],
            fmt="none",
            ecolor="#1f4e79",
            elinewidth=0.8,
            capsize=2,
        )
    p11 = [r for r in depth_rows if r["frame"] == "P11"]
    ax.plot(
        [r["k"] for r in p11], [r[metric] for r in p11], "s", color="#c55a11", label="P11 remainder"
    )
    p1b = [r for r in depth_rows if r["frame"] == "P1b"]
    ax.plot(
        [r["k"] for r in p1b],
        [r[metric] for r in p1b],
        "x--",
        color="#7f7f7f",
        label="P1b (exploratory)",
        ms=3,
        lw=0.8,
    )
    ax.set_title(title, fontsize=8)
    ax.set_xlabel("depth $k$", fontsize=7)
    ax.set_xticks([0, 1, 2, 4, 8, 16, 32])
    ax.tick_params(labelsize=6)
    ax.set_ylim(0, 0.65)
axes[0].set_ylabel("accuracy", fontsize=7)
axes[0].legend(fontsize=5.5, frameon=False)
fig.savefig(OUT / "accuracy_depth.pdf", dpi=600)
plt.close(fig)

# Figure 2: overall contrast forest.
fig, ax = plt.subplots(figsize=(3.5, 2.2), constrained_layout=True)
labels, means, los, his = [], [], [], []
for row in contrast_rows:
    if row["metric"] == "correct_em":
        labels.append(row["frame"])
        means.append(row["mean_pp"])
        los.append(row["ci_lo_pp"])
        his.append(row["ci_hi_pp"])
y = np.arange(len(labels))
ax.errorbar(
    means,
    y,
    xerr=[np.array(means) - los, np.array(his) - means],
    fmt="o",
    color="#1f4e79",
    capsize=3,
)
ax.axvline(0, color="black", lw=0.8)
ax.axvline(-5, color="#c00000", lw=0.8, ls="--")
ax.set_yticks(y, labels, fontsize=7)
ax.set_xlabel("$\\Delta A(4)$ (pp), $k=4$ minus $k=32$", fontsize=7)
ax.tick_params(labelsize=6)
ax.invert_yaxis()
fig.savefig(OUT / "contrast_forest.pdf", dpi=600)
plt.close(fig)

# Figure 3: question-type contrast.
fig, ax = plt.subplots(figsize=(3.6, 2.4), constrained_layout=True)
wh_rows_sorted = sorted(wh_rows, key=lambda r: r["mean_pp"])
labels = [str(r["wh_type"]) for r in wh_rows_sorted]
means = [r["mean_pp"] for r in wh_rows_sorted]
los = [r["ci_lo_pp"] for r in wh_rows_sorted]
his = [r["ci_hi_pp"] for r in wh_rows_sorted]
y = np.arange(len(labels))
ax.errorbar(
    means,
    y,
    xerr=[np.array(means) - los, np.array(his) - means],
    fmt="o",
    color="#c55a11",
    capsize=3,
)
ax.axvline(0, color="black", lw=0.8)
ax.axvline(-5, color="#c00000", lw=0.8, ls="--")
ax.set_yticks(y, labels, fontsize=7)
ax.set_xlabel("$\\Delta A(4)$ (pp), exploratory", fontsize=7)
ax.tick_params(labelsize=6)
fig.savefig(OUT / "question_type_forest.pdf", dpi=600)
plt.close(fig)

# Figure 4: repeat CV.
fig, ax = plt.subplots(figsize=(3.4, 2.2), constrained_layout=True)
depth_labels = ["0", "4", "32"]
x = np.arange(len(depth_labels))
width = 0.36
for i, (label, color) in enumerate((("v2", "#1f4e79"), ("v3", "#c55a11"))):
    vals = [metrology[label]["repeat_cv"][k] for k in depth_labels]
    ax.bar(x + (i - 0.5) * width, vals, width, label=label, color=color)
ax.axhline(0.15, color="#c00000", lw=0.9, ls="--", label="gate 0.15")
ax.set_xticks(x, [f"$k={k}$" for k in depth_labels], fontsize=7)
ax.set_ylabel("repeat CV", fontsize=7)
ax.tick_params(labelsize=6)
ax.legend(fontsize=6, frameon=False)
fig.savefig(OUT / "repeat_cv.pdf", dpi=600)
plt.close(fig)

# Figure 5: prompt lengths at k=32 by frame.
fig, ax = plt.subplots(figsize=(3.4, 2.1), constrained_layout=True)
for name, color in (("P1", "#1f4e79"), ("P11", "#c55a11"), ("P1b", "#7f7f7f")):
    vals = [
        int(r["prompt_tokens"])
        for r in frames[name]
        if int(r["k"]) == 32 and r.get("prompt_tokens")
    ]
    ax.hist(vals, bins=40, alpha=0.55, label=name, color=color, density=True)
ax.axvline(4096, color="#c00000", lw=0.9, ls="--", label="4,096 context")
ax.set_xlabel("prompt tokens at $k=32$", fontsize=7)
ax.set_ylabel("density", fontsize=7)
ax.tick_params(labelsize=6)
ax.legend(fontsize=6, frameon=False)
fig.savefig(OUT / "prompt_tokens.pdf", dpi=600)
plt.close(fig)

print("wrote figures to", OUT)
print("wrote analysis CSVs and metrology.json to", ANALYSIS)
