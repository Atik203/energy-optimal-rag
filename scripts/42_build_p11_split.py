"""42 - Build the P11 fresh split and the used-ID ledger.

Why this exists: the earlier plan assumed ~8,600 unused SQuAD dev questions.
The real accounting is 10,570 total minus 1,200 used by P0/P1 (the other four
original splits nest inside P1) minus 3,500 used by the Phase-8 frames, which
leaves 5,870. This script makes that number a tracked artifact instead of a
claim in a document.

Outputs (both tracked):
  data/splits/p11_fresh.json   the 5,870 IDs, their digest, and the accounting
  data/splits/used_ids.json    the union of everything consumed so far (4,700)

Usage:
  python scripts/42_build_p11_split.py            # write both files
  python scripts/42_build_p11_split.py --check    # verify only, no write
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from rag_energy.data.frames import (
    FrameError,
    collect_question_ids,
    digest,
    fresh_ids,
    qids_from,
    union_ids,
)

ROOT = Path(__file__).resolve().parents[1]
RAW_DEV = ROOT / "data" / "raw" / "dev-v1.1.json"
TRACKED_SPLITS = ROOT / "data" / "splits" / "squad_splits.json"
QC_FRAMES = ROOT / "data" / "splits" / "qc_frames.json"
OUT_FRESH = ROOT / "data" / "splits" / "p11_fresh.json"
OUT_USED = ROOT / "data" / "splits" / "used_ids.json"

SPLIT_NAMES = ("p0_golden", "p1_primary", "replication", "boundary", "context", "tax")
FRAME_NAMES = ("qc_fresh", "qc_distractor", "qc_dense", "qc_router_eval")


def _read_json(path: Path) -> object:
    if not path.is_file():
        raise SystemExit(f"missing {path.relative_to(ROOT)}")
    return json.loads(path.read_text(encoding="utf-8"))


def build() -> dict[str, object]:
    universe = collect_question_ids(_read_json(RAW_DEV))
    tracked = qids_from(_read_json(TRACKED_SPLITS), SPLIT_NAMES)
    qc = qids_from(_read_json(QC_FRAMES), FRAME_NAMES)

    consumed = union_ids([tracked, qc])
    try:
        fresh = fresh_ids(universe, consumed)
    except FrameError as exc:
        raise SystemExit(str(exc)) from exc

    return {
        "schema_version": 1,
        "dataset": "squad-v1.1-dev",
        "purpose": "P11 fresh confirmatory frame (Phase 11)",
        "n_population": len(universe),
        "n_consumed": len(consumed),
        "n_fresh": len(fresh),
        "consumed": {
            "p0_p1_splits": len(tracked),
            "phase8_frames": len(qc),
            "union": len(consumed),
            "digest": digest(consumed),
        },
        "p11_fresh": {"n": len(fresh), "digest": digest(fresh), "qids": fresh},
        "used_ids": {"n": len(consumed), "digest": digest(consumed), "qids": sorted(consumed)},
    }


def _write(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    temp.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify without writing")
    args = parser.parse_args()

    data = build()
    fresh = data["p11_fresh"]
    consumed = data["used_ids"]
    assert isinstance(fresh, dict) and isinstance(consumed, dict)

    print(f"population      {data['n_population']}")
    print(f"consumed        {data['n_consumed']}")
    print(f"fresh           {data['n_fresh']}")
    print(f"fresh digest    {fresh['digest']}")

    if args.check:
        ok = OUT_FRESH.is_file() and OUT_USED.is_file()
        if not ok:
            print("check FAILED: outputs missing")
            return 1
        saved = json.loads(OUT_FRESH.read_text(encoding="utf-8"))
        if saved["p11_fresh"]["digest"] != fresh["digest"]:
            print("check FAILED: digest differs from the file on disk")
            return 1
        print("check OK")
        return 0

    _write(OUT_FRESH, {"schema_version": 1, **data, "qids": fresh["qids"]})
    _write(OUT_USED, {"schema_version": 1, **consumed})
    _merge_into_processed(fresh["qids"])
    print(f"wrote {OUT_FRESH.relative_to(ROOT)} and {OUT_USED.relative_to(ROOT)}")
    return 0


def _merge_into_processed(qids: list[str]) -> None:
    """Add the frame to data/processed/squad_splits.json when it exists.

    The processed splits file is git-ignored and is what the loader reads, so a
    run configured with ``id_split = "p11_fresh"`` needs the list there too.
    """
    processed = ROOT / "data" / "processed" / "squad_splits.json"
    if not processed.is_file():
        print(f"note: {processed.relative_to(ROOT)} absent; skipped loader merge")
        return
    payload = json.loads(processed.read_text(encoding="utf-8"))
    payload.setdefault("splits", {})["p11_fresh"] = qids
    payload.setdefault("sha256", {})["p11_fresh"] = digest(qids)
    _write(processed, payload)
    print(f"merged p11_fresh into {processed.relative_to(ROOT)}")


if __name__ == "__main__":
    raise SystemExit(main())
