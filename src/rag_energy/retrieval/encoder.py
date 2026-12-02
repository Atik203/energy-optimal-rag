"""Locally loaded BGE-base encoder for the P13 dense arm.

No weights are downloaded: both tokenizer and model are read with
``local_files_only=True`` from a pre-staged directory. Pooling follows the
model's own ``1_Pooling/config.json`` (``pooling_mode_cls_token=true``), so the
first token embedding is used. The returned callable matches the ``Encoder``
protocol expected by :mod:`rag_energy.retrieval.dense`.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

#: BGE-base CLS encoding is CPU-only. A single batch over the whole passage pool
#: would allocate an attention matrix per passage and get OOM-killed; keep the
#: batch small and deterministic instead.
ENCODE_BATCH_SIZE = 32


def chunked[T](items: Sequence[T], batch_size: int = ENCODE_BATCH_SIZE) -> list[Sequence[T]]:
    """Split a sequence into ordered, non-overlapping batches."""
    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    return [items[start : start + batch_size] for start in range(0, len(items), batch_size)]


def load_bge_encoder(model_dir: Path, expected_revision: str) -> object:
    """Load BGE-base from a local directory and return an encoder callable.

    Args:
        model_dir: Pre-staged model directory (never fetched from a hub).
        expected_revision: Pinned revision from the frozen run config, recorded
            in the returned callable's ``__p13_revision__`` attribute for the
            manifest and for audit.

    Returns:
        A callable mapping a sequence of strings to a sequence of 768-d vectors.
    """
    import torch
    from transformers import AutoModel, AutoTokenizer

    directory = Path(model_dir).resolve()
    if not directory.is_dir():
        raise FileNotFoundError(f"BGE encoder directory not found: {directory}")
    for required in ("config.json", "tokenizer.json"):
        if not (directory / required).is_file():
            raise FileNotFoundError(f"BGE encoder is missing {required}: {directory}")

    tokenizer = AutoTokenizer.from_pretrained(str(directory), local_files_only=True)
    model = AutoModel.from_pretrained(str(directory), local_files_only=True)
    model.eval()
    model.to("cpu")

    def encode(texts: Sequence[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for batch_texts in chunked(texts):
            batch = tokenizer(list(batch_texts), padding=True, truncation=True, return_tensors="pt")
            with torch.inference_mode():
                hidden = model(**batch).last_hidden_state
            vectors.extend(hidden[:, 0, :].float().tolist())
        return vectors

    encode.__p13_revision__ = expected_revision  # type: ignore[attr-defined]
    return encode
