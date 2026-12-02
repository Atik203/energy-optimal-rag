"""Run one free H200 accuracy-only sweep with the pinned vLLM reader.

No energy is sampled and no power/temperature/latency/joule field is written. The model must
already be present in a local git-ignored directory; this script never downloads weights.

Usage:
  python scripts/01b_run_h200_accuracy.py --config configs/runs/h200_p2a_hotpot_qwen8b.toml \
      --model-dir /home/mnh/energy-optimal-rag/models/Qwen3-8B-AWQ
"""

from __future__ import annotations

import argparse
from pathlib import Path

from rag_energy.readers.vllm_reader import VLLMConfig, VLLMReader
from rag_energy.runner import load_run_spec
from rag_energy.runner_accuracy import build_accuracy_index, run_accuracy_sweep

ROOT = Path(__file__).resolve().parents[1]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    parser.add_argument("--model-dir", required=True)
    parser.add_argument(
        "--encoder-dir",
        default=None,
        help="pre-staged BGE-base directory; required for retrieval.backend='dense'",
    )
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--out-root", default=None, help="temporary root for smoke runs")
    parser.add_argument("--registry", default=None, help="temporary registry for smoke runs")
    parser.add_argument("--resume", action="store_true", help="resume from an existing raw CSV")
    parser.add_argument(
        "--no-mark-completed",
        action="store_true",
        help="leave the registry non-terminal so a later resume is allowed",
    )
    args = parser.parse_args(argv)

    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = ROOT / config_path
    spec = load_run_spec(config_path, root=ROOT)
    reader_config = spec.config.get("reader", {})
    model_dir = Path(args.model_dir).resolve()
    if not model_dir.is_dir():
        raise SystemExit(f"model directory not found: {model_dir}")

    # A dense index is encoded on CPU and can take minutes. Build it before the
    # vLLM engine is loaded so the shared slice never holds an idle GPU job.
    encoder = None
    prebuilt_index = None
    retrieval = spec.config.get("retrieval", {})
    if str(retrieval.get("backend", "bm25")) == "dense":
        if not args.encoder_dir:
            raise SystemExit(
                "dense retrieval requires --encoder-dir pointing at a pre-staged BGE-base model"
            )
        from rag_energy.retrieval.encoder import load_bge_encoder

        encoder = load_bge_encoder(
            Path(args.encoder_dir),
            str(retrieval.get("encoder_revision", "")),
        )
        prebuilt_index = build_accuracy_index(
            config_path,
            root=ROOT,
            encoder=encoder,
            limit_questions=args.limit,
            question_offset=args.offset,
        )

    reader = VLLMReader(
        VLLMConfig(
            model=str(model_dir),
            revision=str(reader_config.get("revision", "")),
            max_model_len=int(reader_config.get("num_ctx", 4096)),
            max_tokens=int(reader_config.get("max_tokens", 24)),
            temperature=float(reader_config.get("temperature", 0.0)),
            top_k=int(reader_config.get("top_k", 1)),
            max_num_seqs=int(reader_config.get("max_num_seqs", 1)),
            gpu_memory_utilization=float(reader_config.get("gpu_memory_utilization", 0.85)),
            seed=int(spec.config.get("seed", 20261201)),
            limit_mm_per_prompt=(
                {"image": 0, "audio": 0}
                if "gemma" in str(reader_config.get("model", "")).lower()
                else None
            ),
        )
    )
    reader.load()

    out_root = Path(args.out_root).resolve() if args.out_root else ROOT / "runs"
    registry_path = (
        Path(args.registry).resolve() if args.registry else ROOT / "runs" / "registry.csv"
    )
    raw_path = run_accuracy_sweep(
        config_path,
        root=ROOT,
        processed_dir=ROOT / "data" / "processed",
        out_root=out_root,
        registry_path=registry_path,
        reader=reader,
        encoder=encoder,
        index=prebuilt_index,
        limit_questions=args.limit,
        question_offset=args.offset,
        resume=args.resume,
        mark_completed=not args.no_mark_completed,
    )
    print(f"accuracy_rows={raw_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
