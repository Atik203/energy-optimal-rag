"""Merge the frozen P14 500-ID frame into the prepared split file.

The tracked ``data/splits/p14_nested_500.json`` is the provenance record. The
runner reads ``data/processed/squad_splits.json`` (git-ignored), so this script
adds the same IDs there and refuses a digest or count mismatch.

Usage:
  python scripts/merge_p14_split.py
"""

from __future__ import annotations

import json
from pathlib import Path

from rag_energy.data.frames import digest

ROOT = Path(__file__).resolve().parents[1]
FRAME = ROOT / "data" / "splits" / "p14_nested_500.json"
PROCESSED = ROOT / "data" / "processed" / "squad_splits.json"
NAME = "p14_nested_500"


def main() -> int:
    frame = json.loads(FRAME.read_text(encoding="utf-8"))[NAME]
    qids = [str(qid) for qid in frame["qids"]]
    expected = str(frame["digest"])
    actual = digest(qids)
    if len(qids) != 500 or len(set(qids)) != 500:
        raise SystemExit(f"{NAME}: expected 500 unique IDs, found {len(qids)}")
    if actual != expected:
        raise SystemExit(f"{NAME}: digest {actual} != frozen {expected}")

    document = json.loads(PROCESSED.read_text(encoding="utf-8"))
    document.setdefault("splits", {})[NAME] = qids
    document.setdefault("sha256", {})[NAME] = actual
    PROCESSED.write_text(json.dumps(document, indent=1) + "\n", encoding="utf-8")
    print(f"merged {NAME}: {len(qids)} IDs, sha256 {actual}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
