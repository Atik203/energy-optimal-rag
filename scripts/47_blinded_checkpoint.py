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

from rag_energy.prereg import assert_p11b_run_id  # noqa: E402
from rag_energy.registry import read_registry  # noqa: E402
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
    parser.add_argument(
        "--run-id",
        action="append",
        required=True,
        help="completed registered run to read; repeat for multiple sessions",
    )
    parser.add_argument("--out", required=True, help="where to write the checkpoint JSON")
    parser.add_argument("--registry", default=str(ROOT / "runs" / "registry.csv"))
    parser.add_argument("--candidate", type=int, default=4)
    parser.add_argument("--reference", type=int, default=32)
    parser.add_argument("--margin-pp", type=float, default=5.0)
    parser.add_argument("--assumed-d-pp", type=float, default=-4.30)
    args = parser.parse_args(argv)

    if args.candidate == args.reference:
        raise SystemExit("candidate and reference must differ")

    rows = read_registry(Path(args.registry))
    candidate: dict[str, bool] = {}
    reference: dict[str, bool] = {}
    sources: list[str] = []
    for run_id in args.run_id:
        row = next((item for item in rows if item["run_id"] == run_id), None)
        if row is None:
            raise SystemExit(f"{run_id}: not registered")
        if row.get("status") != "completed":
            raise SystemExit(
                f"{run_id}: registered {row.get('status')!r}; the blinded checkpoint "
                "may read completed sessions only"
            )
        if str(row.get("phase", "")).upper() == "P11B":
            try:
                assert_p11b_run_id(run_id)
            except ValueError as exc:
                raise SystemExit(str(exc)) from None
        raw = ROOT / str(row["raw_csv"])
        if not raw.is_file():
            raise SystemExit(f"{run_id}: raw file not found at {raw}")
        for target, depth in ((candidate, args.candidate), (reference, args.reference)):
            for qid, correct in _correctness(raw, depth).items():
                if qid in target:
                    raise SystemExit(f"{run_id}: duplicate question {qid} across sessions")
                target[qid] = correct
        sources.append(str(raw))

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
    payload["source_runs"] = list(args.run_id)
    payload["source_raw"] = sources
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    print(
        f"n_pairs {result.n_pairs}  discordant {result.discordant}  "
        f"p_disc {result.p_disc:.4f}  DE {result.design_effect:.3f}  "
        f"N(80%) {result.n_for_80pct}  clustered {result.n_for_80pct_clustered}"
    )
    print("no effect was computed; resize not permitted (prereg-p11b-v1)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
