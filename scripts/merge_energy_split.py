"""Merge the frozen energy-v2 6,570-ID frame into the prepared split file."""

from __future__ import annotations

import json
from pathlib import Path

from rag_energy.data.frames import digest

ROOT = Path(__file__).resolve().parents[1]
FRAME = ROOT / "data" / "splits" / "energy_6570.json"
PROCESSED = ROOT / "data" / "processed" / "squad_splits.json"
NAME = "energy_6570"


def main() -> int:
    frame = json.loads(FRAME.read_text(encoding="utf-8"))[NAME]
    qids = [str(qid) for qid in frame["qids"]]
    expected = str(frame["digest"])
    actual = digest(qids)
    if len(qids) != 6570 or len(set(qids)) != 6570:
        raise SystemExit(f"{NAME}: expected 6,570 unique IDs, found {len(qids)}")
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
