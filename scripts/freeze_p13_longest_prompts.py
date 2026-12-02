"""Freeze the P13 long-context probe frame: 200 longest prompts at k=32.

Pre-data selection only. The 200 IDs are chosen by prompt-token count on the
frozen 1,000-question P13 nested frame, using the same frozen BM25 index, reader
prompt and chat template as the P13 runs. No reader generation is performed and
no outcome is read. The script prints JSON; it never writes a run artifact.

Usage (on the H200, CPU only, no download):
  HF_HUB_OFFLINE=1 .venv/bin/python scripts/freeze_p13_longest_prompts.py \
      --model-dir /home/mnh/energy-optimal-rag/models/Qwen3-8B-AWQ
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from rag_energy.config import REPO_ROOT
from rag_energy.data.frames import digest
from rag_energy.readers.prompts import SYSTEM_PROMPT, build_user_prompt
from rag_energy.retrieval.bm25 import build_index

# Fixed before any outcome: a 10-hex-char nonce of the configured default length,
# identical for every question so only passage/question length drives selection.
SELECTION_NONCE = "0000000000"
DEPTH = 32
N_IDS = 200


def _load_frame(root: Path) -> list[str]:
    path = root / "data/splits/replacement_h200_subsets.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    ids = document["splits"]["p13_nested_ids"]
    if document["digests"]["p13_nested_ids"] != digest(ids):
        raise ValueError("p13_nested_ids frame digest mismatch")
    if len(ids) != document["counts"]["p13_nested_ids"]:
        raise ValueError("p13_nested_ids frame count mismatch")
    return ids


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--root", default=str(REPO_ROOT))
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    model_dir = Path(args.model_dir).resolve()
    if not model_dir.is_dir():
        raise SystemExit(f"model directory not found: {model_dir}")

    import pandas as pd
    from transformers import AutoTokenizer

    ids = _load_frame(root)
    questions = pd.read_parquet(root / "data/processed/squad_questions.parquet")
    questions = questions.assign(qid=questions["qid"].astype(str)).set_index("qid")
    corpus = pd.read_parquet(root / "data/processed/squad_corpus.parquet")
    corpus = corpus.sort_values("passage_id").reset_index(drop=True)
    index = build_index(zip(corpus["passage_id"], corpus["text"], strict=True))

    tokenizer = AutoTokenizer.from_pretrained(str(model_dir), local_files_only=True)
    scored: list[tuple[int, str]] = []
    for qid in ids:
        question = str(questions.at[qid, "question"])
        passages = [p.text for p in index.search(question, DEPTH)]
        prompt = tokenizer.apply_chat_template(
            [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(question, passages, SELECTION_NONCE)},
            ],
            tokenize=False,
            add_generation_prompt=True,
            chat_template_kwargs={"enable_thinking": False},
        )
        scored.append((len(tokenizer(prompt, add_special_tokens=True)["input_ids"]), qid))
    # Longest first; qid breaks ties in frozen frame order (index of ids).
    order = {qid: i for i, qid in enumerate(ids)}
    ranked = sorted(scored, key=lambda item: (-item[0], order[item[1]]))
    selected = [qid for _, qid in ranked[:N_IDS]]
    print(
        json.dumps(
            {
                "split": "p13_longest_prompt_ids",
                "ids": selected,
                "digest": digest(selected),
                "count": len(selected),
                "selection": {
                    "source": "p13_nested_ids",
                    "depth": DEPTH,
                    "nonce": SELECTION_NONCE,
                    "retrieval": "frozen BM25 index, top_k=32, same 45,651-passage pool",
                    "prompt": "SYSTEM_PROMPT + build_user_prompt + Qwen3-8B chat template",
                    "tokenizer": str(model_dir),
                    "tie_break": "frozen p13_nested_ids frame order",
                },
                "prompt_tokens": {qid: count for count, qid in scored},
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
