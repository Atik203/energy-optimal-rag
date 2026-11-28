"""43 - Build the P12 train question frame (10,500 IDs + parquet).

The P12 arm needs SQuAD *train* questions. The tracked prep path only collects
dev questions, and using train as corpus text is not the same thing. This script
builds a separate, self-contained frame:

  data/splits/p12_train.json                 IDs, digest, stratum counts
  data/processed/squad_train_questions.parquet  questions + gold + context_id

The retrieval corpus is NOT rebuilt: train contexts are already part of the
tracked 45,651-passage corpus (the manifest records contexts from dev+train).

Sampling is stratified by wh-type with a recorded seed and is deterministic, so
a rebuild reproduces the same IDs.

Usage:
  python scripts/43_build_p12_split.py --n 10500
  python scripts/43_build_p12_split.py --check
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
from collections import defaultdict
from pathlib import Path

import pandas as pd

from rag_energy.data.frames import digest

ROOT = Path(__file__).resolve().parents[1]
RAW_TRAIN = ROOT / "data" / "raw" / "train-v1.1.json"
OUT_IDS = ROOT / "data" / "splits" / "p12_train.json"
OUT_PARQUET = ROOT / "data" / "processed" / "squad_train_questions.parquet"
SEED = 20261129
DEFAULT_N = 10_500
WH_RE = re.compile(r"\b(what|when|where|which|who|why|how)\b", re.IGNORECASE)


def _collect(document: dict) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    seen: set[str] = set()
    for article in document.get("data", []):
        title = str(article.get("title", ""))
        for paragraph in article.get("paragraphs", []):
            context = str(paragraph.get("context", ""))
            context_id = "squad:" + hashlib.sha256(context.encode("utf-8")).hexdigest()[:16]
            for qa in paragraph.get("qas", []):
                qid = qa.get("id")
                if not isinstance(qid, str) or qid in seen:
                    continue
                answers = qa.get("answers") or []
                gold = str(answers[0].get("text", "")) if answers else ""
                question = str(qa.get("question", ""))
                match = WH_RE.search(question)
                seen.add(qid)
                rows.append(
                    {
                        "qid": qid,
                        "question": question,
                        "gold": gold,
                        "wh_type": match.group(1).lower() if match else "other",
                        "context_id": context_id,
                        "title": title,
                    }
                )
    return rows


def _stratified(rows: list[dict[str, str]], n: int, seed: int) -> list[dict[str, str]]:
    if n > len(rows):
        raise SystemExit(f"requested {n} but train has only {len(rows)} questions")
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        groups[row["wh_type"]].append(row)
    for name, items in groups.items():
        items.sort(key=lambda item: item["qid"])
        random.Random(f"{seed}:{name}").shuffle(items)

    names = sorted(groups)
    target = {name: n * len(groups[name]) / len(rows) for name in names}
    taken = {name: 0 for name in names}
    for _ in range(n):
        candidates = [name for name in names if taken[name] < len(groups[name])]
        name = max(
            candidates,
            key=lambda c: (target[c] - taken[c], len(groups[c]), c),
        )
        taken[name] += 1
    out: list[dict[str, str]] = []
    for name in names:
        out.extend(groups[name][: taken[name]])
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=DEFAULT_N)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    if not RAW_TRAIN.is_file():
        raise SystemExit(f"missing {RAW_TRAIN.relative_to(ROOT)}")
    if args.check:
        if not OUT_IDS.is_file():
            raise SystemExit("check failed: p12_train.json missing")
        saved = json.loads(OUT_IDS.read_text(encoding="utf-8"))
        print(f"check OK: {saved['n']} IDs, digest {saved['digest']}")
        return 0

    rows = _collect(json.loads(RAW_TRAIN.read_text(encoding="utf-8")))
    chosen = _stratified(rows, args.n, SEED)
    ids = sorted(row["qid"] for row in chosen)

    OUT_IDS.parent.mkdir(parents=True, exist_ok=True)
    OUT_IDS.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "dataset": "squad-v1.1-train",
                "seed": SEED,
                "n": len(ids),
                "strata": {
                    name: sum(1 for row in chosen if row["wh_type"] == name)
                    for name in sorted({row["wh_type"] for row in chosen})
                },
                "digest": digest(ids),
                "qids": ids,
            },
            indent=1,
        )
        + "\n",
        encoding="utf-8",
    )

    OUT_PARQUET.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        chosen, columns=["qid", "question", "gold", "wh_type", "context_id", "title"]
    ).to_parquet(OUT_PARQUET, index=False)

    print(f"train population {len(rows)}")
    print(f"selected         {len(ids)}")
    print(f"digest           {digest(ids)}")
    print(f"wrote {OUT_IDS.relative_to(ROOT)} and {OUT_PARQUET.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
