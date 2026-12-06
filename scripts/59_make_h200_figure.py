"""59 - H200 panel figure (accuracy by depth and paired contrasts).

Reads ``paper/analysis/h200_rerun.json`` only. Panel A plots lenient span and exact
match at k=4 and k=32 for the three development readers. Panel B plots the paired
lenient contrasts with their question-clustered bootstrap intervals. No number is
recomputed here beyond what the analysis file records.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
ANALYSIS = ROOT / "paper" / "analysis" / "h200_rerun.json"
OUT = ROOT / "paper" / "figures" / "h200_panel.pdf"

PANEL = {
    "h200r_p2b_qwen14b_v1": ("Qwen3-14B", "#1f4e79", "o"),
    "h200_p2b_llama8b_v1": ("Llama-3.1-8B", "#c0504d", "s"),
    "h200_p2b_gemma12b_v1": ("Gemma-4-12B", "#4f7f3f", "^"),
}

CONTRASTS = [
    ("h200r_p13_dense_qwen8b_v1 - h200r_p13_bm25_qwen8b_v1", "Dense $-$ BM25"),
    ("h200_p2b_gemma12b_v1 - h200_p2b_llama8b_v1", "Gemma $-$ Llama"),
    ("h200_p2b_gemma12b_v1 - h200r_p2b_qwen14b_v1", "Qwen3-14B $-$ Gemma"),
    ("h200_p2b_llama8b_v1 - h200r_p2b_qwen14b_v1", "Qwen3-14B $-$ Llama"),
]


def _entry(doc: dict, run_id: str) -> dict:
    return doc["runs"].get(run_id) or doc["retained"][run_id]


def main() -> int:
    doc = json.loads(ANALYSIS.read_text(encoding="utf-8"))
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    fig, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(7.2, 3.4), gridspec_kw={"width_ratios": [1, 1.15]})

    offsets = {"Qwen3-14B": 0.55, "Llama-3.1-8B": 0.0, "Gemma-4-12B": -0.55}
    for run_id, (label, colour, marker) in PANEL.items():
        entry = _entry(doc, run_id)
        dx = offsets[label]
        for rule, style in (("lenient", "-"), ("em", "--")):
            ks, vals = [], []
            for k in ("4", "32"):
                point = entry["by_k"].get(k)
                if point is None:
                    continue
                ks.append(int(k) + dx)
                vals.append(point[rule])
            ax_a.plot(ks, vals, style, color=colour, marker=marker, ms=4.5, lw=1.5,
                      markerfacecolor=colour if style == "-" else "white")
        last = entry["by_k"]["32"]["lenient"]
        dy = {"Qwen3-14B": 0.004, "Gemma-4-12B": 0.009, "Llama-3.1-8B": -0.008}[label]
        ax_a.text(33.4, last + dy, label, color=colour, fontsize=7.4, va="center")
    ax_a.set_xticks([4, 32])
    ax_a.set_xlim(2, 47)
    ax_a.set_ylim(0.35, 0.71)
    ax_a.set_xlabel("depth $k$")
    ax_a.set_ylabel("accuracy (10,570 dev questions)")
    ax_a.set_title("(a) reader panel", fontsize=9.5)
    ax_a.grid(axis="y", color="0.9", lw=0.6)

    labels, deltas, lows, highs = [], [], [], []
    for key, label in CONTRASTS:
        if key not in doc["paired"]:
            raise SystemExit(f"missing paired entry: {key}")
        row = doc["paired"][key]
        labels.append(label)
        deltas.append(100 * row["delta_lenient"])
        lows.append(100 * row["ci95"][0])
        highs.append(100 * row["ci95"][1])
    ypos = range(len(labels))
    for y, d, lo, hi in zip(ypos, deltas, lows, highs, strict=True):
        ax_b.plot([lo, hi], [y, y], color="0.35", lw=1.4)
        ax_b.plot([d], [y], "o", color="#1f4e79", ms=5)
    ax_b.axvline(0.0, color="0.6", lw=0.9, ls=":")
    ax_b.set_yticks(list(ypos))
    ax_b.set_yticklabels(labels, fontsize=7.6)
    ax_b.set_xlabel("paired lenient-span difference (pp)")
    ax_b.set_title("(b) paired contrasts", fontsize=9.5)
    ax_b.grid(axis="x", color="0.9", lw=0.6)
    ax_b.set_xlim(-2.0, 7.0)
    ax_b.set_ylim(len(labels) - 0.5, -0.7)
    ax_b.margins(y=0.12)

    fig.tight_layout(pad=0.4)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, bbox_inches="tight")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
