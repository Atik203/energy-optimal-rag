"""Generate results figures for the compact results presentation.

Reads only registered analysis outputs under paper/analysis/ and writes
PNG figures into Slides/figures/.  Figures are generated at their exact
on-slide size so no text falls below 14 pt after placement.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ANALYSIS = ROOT / "paper" / "analysis"
FIGDIR = ROOT / "Slides" / "figures"

# Palette from the methodology deck
DARK_GREEN = "#1F5134"
DEEP_GREEN = "#123524"
TEAL = "#0F766E"
AMBER = "#8A4B00"
GREY = "#8C8C8C"
LIGHT_GREY = "#BFBFBF"
GRID = "#D9E2DC"
INK = "#14241B"
MUTED = "#4A5A52"
CARD = "#EEF5F1"

plt.rcParams.update(
    {
        "font.family": "Calibri",
        "font.size": 14,
        "axes.titlesize": 15,
        "axes.labelsize": 14,
        "xtick.labelsize": 14,
        "ytick.labelsize": 14,
        "legend.fontsize": 14,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": MUTED,
        "axes.labelcolor": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "text.color": INK,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def accuracy_curve() -> None:
    rows = [r for r in load_csv(ANALYSIS / "accuracy_by_depth.csv") if r["frame"] == "P1"]
    k = np.array([int(r["k"]) for r in rows])
    em = np.array([float(r["em"]) for r in rows])
    lo = np.array([float(r["em_lo"]) for r in rows])
    hi = np.array([float(r["em_hi"]) for r in rows])
    x = np.arange(len(k), dtype=float)

    fig, ax = plt.subplots(figsize=(386 / 72, 288 / 72))
    fig.subplots_adjust(left=0.195, right=0.965, top=0.94, bottom=0.195)

    # 5 pp band below A(32)=0.451 -> threshold 0.401
    a32 = float(em[-1])
    thresh = a32 - 0.05
    ax.axhspan(thresh, a32, color=CARD, zorder=0)
    ax.axhline(thresh, color=TEAL, lw=1.4, ls=(0, (5, 4)), zorder=1)

    ax.errorbar(
        x,
        em,
        yerr=[em - lo, hi - em],
        fmt="none",
        ecolor=LIGHT_GREY,
        elinewidth=1.4,
        capsize=3,
        zorder=2,
    )
    ax.plot(x, em, color=DARK_GREEN, lw=2.2, marker="o", markersize=5.2, zorder=3)
    idx4 = int(np.where(k == 4)[0][0])
    ax.plot(x[idx4], em[idx4], marker="o", markersize=9.5, color=AMBER, zorder=4)
    ax.annotate(
        "k=4: 0.417",
        xy=(x[idx4], em[idx4]),
        xytext=(1.55, 0.495),
        fontsize=14,
        color=AMBER,
        fontweight="bold",
        ha="left",
        va="center",
        arrowprops=dict(arrowstyle="-", color=AMBER, lw=1.1, shrinkA=0, shrinkB=3),
    )
    ax.annotate(
        "k=32: 0.451",
        xy=(x[-1], a32),
        xytext=(x[-1] - 1.6, 0.49),
        fontsize=14,
        color=DARK_GREEN,
        fontweight="bold",
        ha="center",
        va="bottom",
    )
    ax.text(
        6.55,
        0.115,
        "dashed: 5 pp below k=32 (0.401)",
        ha="right",
        va="center",
        color=TEAL,
        fontsize=14,
    )
    ax.set_xlim(-0.5, len(k) - 0.35)
    ax.set_ylim(0, 0.56)
    ax.set_xticks(x)
    ax.set_xticklabels([str(v) for v in k])
    ax.set_yticks([0, 0.1, 0.2, 0.3, 0.4, 0.5])
    ax.set_xlabel("depth k (passages in prompt)", labelpad=4)
    ax.set_ylabel("normalized exact match", labelpad=4)
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    fig.savefig(FIGDIR / "results_accuracy_curve.png", dpi=220)
    plt.close(fig)


def accuracy_forest() -> None:
    frames = [
        ("Nested frame (1,000)", -3.40, -5.90, -1.10, DARK_GREEN),
        ("Remainder frame (5,570)", -3.14, -4.11, -2.17, DARK_GREEN),
        ("Combined frame (6,570)", -3.18, -4.09, -2.27, DARK_GREEN),
        ("Energy session (6,570)", -2.65, -3.61, -1.71, TEAL),
    ]

    fig, ax = plt.subplots(figsize=(442 / 72, 288 / 72))
    fig.subplots_adjust(left=0.355, right=0.74, top=0.90, bottom=0.195)
    y = np.arange(len(frames))[::-1]

    ax.axvline(-5, color=AMBER, lw=1.5, ls=(0, (5, 4)), zorder=1)
    ax.text(
        -5.08,
        len(frames) - 0.62,
        "−5 pp margin",
        color=AMBER,
        fontsize=14,
        ha="left",
        va="bottom",
    )
    for yi, (label, mean, lo, hi, color) in zip(y, frames):
        ax.plot([lo, hi], [yi, yi], color=color, lw=2.6, solid_capstyle="round", zorder=2)
        ax.plot([lo, lo], [yi - 0.10, yi + 0.10], color=color, lw=2.0, zorder=2)
        ax.plot([hi, hi], [yi - 0.10, yi + 0.10], color=color, lw=2.0, zorder=2)
        ax.plot(mean, yi, marker="o", markersize=7, color=color, zorder=3)
        ax.text(
            -0.55,
            yi + 0.10,
            f"{mean:+.2f}".replace("-", "−"),
            ha="left",
            va="bottom",
            fontsize=15,
            color=color,
            fontweight="bold" if color == TEAL else "normal",
        )
        ax.text(
            -0.55,
            yi - 0.12,
            f"[{lo:.2f}, {hi:.2f}]".replace("-", "−"),
            ha="left",
            va="top",
            fontsize=14,
            color=color,
            fontweight="bold" if color == TEAL else "normal",
        )

    ax.set_yticks(y)
    ax.set_yticklabels([f[0] for f in frames])
    ax.set_xlim(-6.6, 0.5)
    ax.set_ylim(-0.65, len(frames) - 0.35)
    ax.set_xticks([-5, -4, -3, -2, -1, 0])
    ax.set_xticklabels(["−5", "−4", "−3", "−2", "−1", "0"])
    ax.set_xlabel("accuracy change, k=4 minus k=32 (percentage points)", labelpad=4)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    fig.savefig(FIGDIR / "results_accuracy_forest.png", dpi=220)
    plt.close(fig)


def energy_figure() -> None:
    ev2 = json.loads((ANALYSIS / "energy_v2.json").read_text(encoding="utf-8"))
    saving = 100 * ev2["saving_block"]
    ci = [100 * x for x in ev2["saving_ci95"]]
    e4 = float(ev2["block_e"]["4"])
    e32 = float(ev2["block_e"]["32"])

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(852 / 72, 170 / 72), gridspec_kw={"width_ratios": [1.0, 1.25]}
    )
    fig.subplots_adjust(left=0.085, right=0.985, top=0.86, bottom=0.24, wspace=0.30)

    # Panel 1: energy per correct
    labels = ["k=4", "k=32"]
    vals = [e4, e32]
    colors = [TEAL, "#B9C4BC"]
    bars = ax1.bar(labels, vals, width=0.52, color=colors, edgecolor="none", zorder=2)
    for bar, v in zip(bars, vals):
        ax1.text(
            bar.get_x() + bar.get_width() / 2,
            v + 22,
            f"{v:.1f} J",
            ha="center",
            va="bottom",
            fontsize=15,
            fontweight="bold",
            color=INK,
        )
    ax1.set_ylim(0, 720)
    ax1.set_yticks([0, 200, 400, 600])
    ax1.set_ylabel("J per correct answer", labelpad=2)
    ax1.set_title("Energy per correct answer", fontsize=14, color=INK, pad=4)
    ax1.tick_params(axis="x", length=0)
    ax1.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    ax1.set_axisbelow(True)

    # Panel 2: saving vs 20% floor
    ax2.axvline(20, color=AMBER, lw=1.5, ls=(0, (5, 4)), zorder=1)
    ax2.text(21, 0.86, "20% floor", color=AMBER, fontsize=14, ha="left", va="center")
    ax2.plot([ci[0], ci[1]], [0.5, 0.5], color=TEAL, lw=3.0, solid_capstyle="round", zorder=2)
    ax2.plot([ci[0], ci[0]], [0.40, 0.60], color=TEAL, lw=2.2, zorder=2)
    ax2.plot([ci[1], ci[1]], [0.40, 0.60], color=TEAL, lw=2.2, zorder=2)
    ax2.plot(saving, 0.5, marker="o", markersize=8, color=TEAL, zorder=3)
    ax2.text(
        saving,
        0.82,
        f"{saving:.2f}%",
        ha="center",
        va="bottom",
        fontsize=17,
        fontweight="bold",
        color=TEAL,
    )
    ax2.text(
        (ci[0] + ci[1]) / 2,
        0.22,
        f"95% CI {ci[0]:.2f}–{ci[1]:.2f}",
        ha="center",
        va="center",
        fontsize=14,
        color=INK,
    )
    ax2.set_xlim(0, 100)
    ax2.set_ylim(0, 1.0)
    ax2.set_yticks([])
    ax2.set_xticks([0, 20, 40, 60, 80, 100])
    ax2.set_xlabel("block energy saving (%)", labelpad=2)
    ax2.set_title("Block energy saving vs 20% floor", fontsize=14, color=INK, pad=4)
    ax2.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax2.set_axisbelow(True)
    ax2.spines["left"].set_visible(False)

    fig.savefig(FIGDIR / "results_energy.png", dpi=220)
    plt.close(fig)


def main() -> None:
    FIGDIR.mkdir(parents=True, exist_ok=True)
    accuracy_curve()
    accuracy_forest()
    energy_figure()
    print("wrote results figures to", FIGDIR)


if __name__ == "__main__":
    main()
