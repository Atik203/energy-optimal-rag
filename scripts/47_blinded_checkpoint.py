"""47 - Blinded variance checkpoint for Phase 11 sessions.

Reads the sweep rows, pairs each question's ``k=4`` and ``k=32`` answers, and
counts only *how often they disagree*. It writes a variance, a design effect and
an implied sample size; it never writes a treatment effect, and it cannot change
``n``.

The output is committed before the correctness lock opens, so the sequence is
auditable: checkpoint hash first, analysis second.

Usage:
  python scripts/47_blinded_checkpoint.py --raw runs/squad_qwen4b_p11/raw.csv \
      --out analysis/p11/checkpoint.json
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rag_energy.stats.checkpoint import blinded_checkpoint  # noqa: E402


def _correctness(raw: Path, depth: int) -> dict[str, bool]:
    """Map question id to correctness at one depth, valid rows only."""
    out: dict[str, bool] = {}
    with raw.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if int(row["k"]) != depth:
                continue
            if str(row.get("valid", "1")).lower() in {"0", "false", "no"}:
                continue
            out[str(row["question_id"])] = row["correct_em"].strip() == "1"
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", required=True, help="sweep raw.csv for the sessions so far")
    parser.add_argument("--out", required=True, help="where to write the checkpoint JSON")
    parser.add_argument("--candidate", type=int, default=4)
    parser.add_argument("--reference", type=int, default=32)
    parser.add_argument("--margin-pp", type=float, default=5.0)
    parser.add_argument("--assumed-d-pp", type=float, default=-4.30)
    args = parser.parse_args(argv)

    if args.candidate == args.reference:
        raise SystemExit("candidate and reference must differ")

    raw = Path(args.raw)
    if not raw.is_file():
        raise SystemExit(f"{raw}: no sweep rows")
    candidate = _correctness(raw, args.candidate)
    reference = _correctness(raw, args.reference)
    shared = sorted(set(candidate) & set(reference))
    if not shared:
        raise SystemExit("no question has a valid row at both depths")

    discordant = sum(1 for qid in shared if candidate[qid] != reference[qid])
    result = blinded_checkpoint(
        discordant,
        len(shared),
        margin_pp=args.margin_pp,
        assumed_d_pp=args.assumed_d_pp,
    )
    payload = result.as_dict()
    payload["source_raw"] = str(raw)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    print(
        f"n_pairs {result.n_pairs}  discordant {result.discordant}  "
        f"p_disc {result.p_disc:.4f}  DE {result.design_effect:.3f}  "
        f"N(80%) {result.n_for_80pct}  clustered {result.n_for_80pct_clustered}"
    )
    print("no effect was computed; resize not permitted (prereg-p11-v1)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
