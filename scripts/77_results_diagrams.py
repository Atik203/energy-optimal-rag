"""Generate setup/method/result diagrams for the results presentation.

Each diagram is written as SVG source and as a PNG rendered at the exact
on-slide size (so 14-16 pt labels remain 14-16 pt after placement).
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

ROOT = Path(__file__).resolve().parents[1]
FIGDIR = ROOT / "Slides" / "figures"

DARK = "#1F5134"
DEEP = "#123524"
TEAL = "#0F766E"
AMBER = "#8A4B00"
INK = "#14241B"
MUTED = "#4A5A52"
CARD = "#EEF5F1"
LINE = "#A9B8AF"
ARROW = "#98A79E"
GRID = "#D9E2DC"

plt.rcParams.update(
    {
        "font.family": "Calibri",
        "font.size": 14,
        "text.color": INK,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    }
)


def canvas(width: float, height: float):
    fig = plt.figure(figsize=(width / 72, height / 72), dpi=220)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, fc=CARD, ec="none", color=INK, fs=14, weight="normal", lw=0):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=2))
    ax.text(
        x + w / 2,
        y + h / 2,
        text,
        ha="center",
        va="center",
        color=color,
        fontsize=fs,
        fontweight=weight,
        linespacing=1.12,
        zorder=3,
    )


def text(ax, x, y, s, color=INK, fs=14, weight="normal", ha="left", va="top"):
    ax.text(x, y, s, color=color, fontsize=fs, fontweight=weight, ha=ha, va=va, linespacing=1.15, zorder=4)


def arrow(ax, x1, y1, x2, y2, color=ARROW, lw=2.4, ms=11):
    ax.add_patch(
        FancyArrowPatch(
            (x1, y1),
            (x2, y2),
            arrowstyle="-|>",
            mutation_scale=ms,
            linewidth=lw,
            color=color,
            shrinkA=0,
            shrinkB=0,
            zorder=2,
        )
    )


def setup_diagram() -> None:
    W, H = 852, 270
    fig, ax = canvas(W, H)

    text(ax, 0, 0, "Primary energy condition · one cloud RTX 3060 12 GB", DARK, 16, "bold")
    y0, h = 34, 58
    boxes = [
        (0, 108, "SQuAD\nquestion"),
        (134, 134, "BM25 top-k\n70-word passages"),
        (294, 116, "Prompt\nk passages"),
        (436, 236, "Qwen3-8B AWQ 4-bit\nvLLM 0.34.0 · batch 1"),
        (698, 146, "Exact-match\nscore"),
    ]
    for i, (x, w, t) in enumerate(boxes):
        if i == 3:
            box(ax, x, y0, w, h, t, fc=DARK, color="white", fs=15, weight="bold")
        else:
            box(ax, x, y0, w, h, t, fc=CARD, fs=14)
    for x1, x2 in [(110, 132), (270, 292), (412, 434), (674, 696)]:
        arrow(ax, x1 + 1, y0 + h / 2, x2 - 2, y0 + h / 2)

    text(ax, 134 + 67, 100, "CPU retrieval", MUTED, 14, ha="center")
    text(ax, 436 + 118, 100, "GPU device 0 only · NVML 100 ms", TEAL, 14, "bold", ha="center")
    text(ax, 436 + 118, 120, "second GPU idle; excluded", MUTED, 14, ha="center")

    # lower lane
    text(ax, 0, 150, "Accuracy-only panel · NVIDIA H200 18 GB MIG slice", DARK, 16, "bold")
    y1, h1 = 182, 60
    box(ax, 0, y1, 130, h1, "NVIDIA H200\naccuracy only", fc=CARD, fs=14)
    box(ax, 160, y1, 386, h1, "Readers (all 4-bit): Qwen3-8B · Qwen3-14B\nLlama-3.1-8B · Gemma-4-12B", fc=CARD, fs=14)
    box(ax, 576, y1, 276, h1, "Dense BGE-base vs BM25\n1,000 questions · no energy sampling", fc=CARD, fs=14)
    arrow(ax, 132, y1 + h1 / 2, 158, y1 + h1 / 2)
    arrow(ax, 548, y1 + h1 / 2, 574, y1 + h1 / 2)

    text(ax, 0, 250, "RTX 3080 Ti arm: aborted on metrology checks; no energy claim", AMBER, 14, "bold")
    fig.savefig(FIGDIR / "results_setup_diagram.png", dpi=220)
    fig.savefig(FIGDIR / "results_setup_diagram.svg")
    plt.close(fig)


def energy_protocol_diagram() -> None:
    W, H = 852, 266
    fig, ax = canvas(W, H)

    # power trace
    low = 62
    high = 20
    xs = [8, 96, 168, 470, 690, 844]
    # baseline
    ax.plot([8, 844], [low, low], color=GRID, lw=1.2, zorder=1)
    # cooldown
    ax.plot([8, 92], [low, low], color=DARK, lw=2.8, zorder=3)
    # warmup segment (spiky)
    ax.plot([92, 104, 112, 124, 134, 146, 158, 168], [low, 46, 28, 40, 34, 48, 38, high], color=AMBER, lw=2.4, zorder=3)
    # block k=4
    ax.plot([168, 246, 300, 360, 430, 470], [high, high, high + 3, high, high, high], color=TEAL, lw=3.2, zorder=3)
    # block k=32
    ax.plot([470, 492, 560, 630, 690], [high, high, high + 2, high + 1, high], color=TEAL, lw=3.2, zorder=3)
    # return to idle
    ax.plot([690, 730, 760, 844], [high, 44, low, low], color=DARK, lw=2.4, zorder=3)

    # vertical separators
    for x in (96, 168, 470, 690):
        ax.plot([x, x], [14, low], color=LINE, lw=1.0, ls=(0, (4, 4)), zorder=1)

    text(ax, 8, 6, "Power trace of one energy session (schematic)", DARK, 15, "bold")
    text(ax, 8 + 42, 84, "120 s\ncooldown", MUTED, 14, ha="center")
    text(ax, 96 + 36, 84, "6 warm-ups\ndiscarded", AMBER, 14, ha="center")
    text(ax, 168 + 151, 84, "400-question block · k=4", TEAL, 14, "bold", ha="center")
    text(ax, 470 + 110, 84, "400-question block · k=32", TEAL, 14, "bold", ha="center")
    text(ax, 690 + 77, 84, "idle read", MUTED, 14, ha="center")
    text(ax, 844, 60, "time", MUTED, 14, ha="right", va="bottom")
    text(ax, 12, 124, "Idle baseline subtracted; NVML power sampled every 100 ms plus a 0.3 s tail.", MUTED, 14)

    # lower cards
    y = 158
    box(ax, 0, y, 484, 104, "", fc=CARD)
    text(ax, 16, y + 12, "Energy per correct answer", DARK, 15, "bold")
    text(ax, 16, y + 38, "E_block(k) = J_block,k ÷ C_block,k", INK, 15)
    text(ax, 16, y + 60, "Block energy saving S(4) = 1 − E_block(4) ÷ E_block(32)", INK, 15)
    text(ax, 16, y + 82, "Saving interval: paired 10-query segment bootstrap", MUTED, 14)

    box(ax, 502, y, 350, 104, "", fc=CARD)
    text(ax, 518, y + 12, "Gates that must pass", DARK, 15, "bold")
    text(ax, 518, y + 36, "Repeat CV ≤ 0.15 at k=4 and k=32", INK, 14)
    text(ax, 518, y + 56, "Idle CV ≤ 0.05 before/after; drift < 0.10", INK, 14)
    text(ax, 518, y + 76, "Block factor gate [0.8, 1.4]", INK, 14)

    fig.savefig(FIGDIR / "results_energy_protocol.png", dpi=220)
    fig.savefig(FIGDIR / "results_energy_protocol.svg")
    plt.close(fig)


def primary_gate_diagram() -> None:
    W, H = 852, 312
    fig, ax = canvas(W, H)

    cards = [
        (4, "Accuracy branch", "One-sided 95% lower bound of A(4) − A(32)\nabove −5 percentage points", TEAL),
        (102, "Energy branch", "Block energy saving S(4) = 1 − E(4) ÷ E(32)\nat least 20%", TEAL),
        (200, "Metrology and validity", "Block factor 0.8–1.4 · repeat CV ≤ 0.15\nidle CV ≤ 0.05 · drift < 0.10 · 13,140 valid rows", TEAL),
    ]
    for top, title, body, color in cards:
        box(ax, 0, top, 508, 84, "", fc=CARD)
        text(ax, 18, top + 10, title, color, 16, "bold")
        text(ax, 18, top + 36, body, MUTED, 14)
        ax.plot([508, 534], [top + 42, top + 42], color=LINE, lw=2.2, zorder=2)

    # collector line and arrow into AND box
    ax.plot([534, 534], [46, 242], color=LINE, lw=2.4, zorder=2)
    arrow(ax, 534, 144, 564, 144, color=ARROW, lw=2.8, ms=13)
    box(ax, 568, 104, 92, 80, "ALL\n3", fc=DARK, color="white", fs=18, weight="bold")
    arrow(ax, 662, 144, 692, 144, color=ARROW, lw=2.8, ms=13)
    box(ax, 696, 96, 156, 96, "Gate passes\nonly if all 3", fc=CARD, color=DARK, fs=17, weight="bold")

    text(ax, 0, 308, "A(k) = exact-match accuracy at depth k. All checks must pass on the same valid session; thresholds are frozen.", MUTED, 14, va="bottom")
    fig.savefig(FIGDIR / "results_primary_gate.png", dpi=220)
    fig.savefig(FIGDIR / "results_primary_gate.svg")
    plt.close(fig)


def margins_diagram() -> None:
    W, H = 852, 156
    fig, ax = canvas(W, H)

    # Row 1: energy saving
    text(ax, 0, 8, "Energy saving", DARK, 16, "bold")
    text(ax, 0, 32, "floor 20%", AMBER, 14)
    x0, tw = 160, 400
    yb = 30
    ax.add_patch(Rectangle((x0, yb), tw, 10, facecolor="#E7EEE9", edgecolor="none", zorder=1))
    ax.add_patch(Rectangle((x0, yb), tw * 0.7256, 10, facecolor=TEAL, edgecolor="none", zorder=2))
    # floor line at 20%
    fx = x0 + tw * 0.20
    ax.plot([fx, fx], [10, 48], color=AMBER, lw=1.6, ls=(0, (4, 3)), zorder=3)
    # CI whisker 69.97–74.83 sits just above the bar
    lo, hi = 0.6997, 0.7483
    xlo, xhi = x0 + tw * lo, x0 + tw * hi
    yc = 18
    ax.plot([xlo, xhi], [yc, yc], color=DARK, lw=3.0, solid_capstyle="round", zorder=5)
    ax.plot([xlo, xlo], [yc - 5, yc + 5], color=DARK, lw=2.2, zorder=5)
    ax.plot([xhi, xhi], [yc - 5, yc + 5], color=DARK, lw=2.2, zorder=5)
    ax.plot([x0 + tw * 0.7256], [yc], marker="o", markersize=6, color=DARK, zorder=6)
    text(ax, 590, 2, "72.56%", TEAL, 24, "bold")
    text(ax, 590, 36, "95% CI 69.97–74.83", INK, 14)
    text(ax, 590, 56, "ratio 0.274 vs 0.80 allowed", MUTED, 14)

    # Row 2: accuracy change
    yb2 = 108
    text(ax, 0, 84, "Accuracy change", DARK, 16, "bold")
    text(ax, 0, 108, "limit −5 pp", AMBER, 14)
    ax.add_patch(Rectangle((x0, yb2), tw, 10, facecolor="#E7EEE9", edgecolor="none", zorder=1))
    ax.add_patch(Rectangle((x0 + tw * (5 / 7), yb2), tw * (1 / 7), 10, facecolor=CARD, edgecolor="none", zorder=1))
    def mapx(v: float) -> float:  # range -6..+1
        return x0 + tw * ((v + 6.0) / 7.0)
    ax.plot([mapx(-5), mapx(-5)], [90, 128], color=AMBER, lw=1.6, ls=(0, (4, 3)), zorder=3)
    ax.plot([mapx(0), mapx(0)], [94, 122], color=LINE, lw=1.2, zorder=3)
    lo2, hi2 = mapx(-3.61), mapx(-1.71)
    yc2 = 96
    ax.plot([lo2, hi2], [yc2, yc2], color=TEAL, lw=3.0, solid_capstyle="round", zorder=5)
    ax.plot([lo2, lo2], [yc2 - 5, yc2 + 5], color=TEAL, lw=2.2, zorder=5)
    ax.plot([hi2, hi2], [yc2 - 5, yc2 + 5], color=TEAL, lw=2.2, zorder=5)
    mx = mapx(-2.65)
    ax.plot([mx], [yc2], marker="o", markersize=6, color=TEAL, zorder=6)
    text(ax, 590, 80, "−2.65 pp", TEAL, 24, "bold")
    text(ax, 590, 112, "95% CI [−3.61, −1.71]", INK, 14)
    text(ax, 590, 132, "one-sided lower −3.45", MUTED, 14)

    fig.savefig(FIGDIR / "results_margins_diagram.png", dpi=220)
    fig.savefig(FIGDIR / "results_margins_diagram.svg")
    plt.close(fig)


def main() -> None:
    FIGDIR.mkdir(parents=True, exist_ok=True)
    setup_diagram()
    energy_protocol_diagram()
    primary_gate_diagram()
    margins_diagram()
    print("wrote diagrams to", FIGDIR)


if __name__ == "__main__":
    main()
