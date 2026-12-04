"""Run orchestration.

The runner owns the order of operations for one depth sweep:

1. load and validate the run config,
2. build the BM25 index once,
3. warm up, measure idle, run randomized blocks of questions at each depth,
4. attach the per-request nonce, record raw rows,
5. run block calibration and write ``blocks.json``,
6. register the run in ``runs/registry.csv``.
"""

from __future__ import annotations

import contextlib
import csv
import hashlib
import json
import math
import os
import platform
import random
import statistics
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from rag_energy.config import REPO_ROOT, load_toml, resolve_run_config
from rag_energy.data.frames import digest as frame_digest
from rag_energy.data.loader import SquadSplit, load_prepared_split
from rag_energy.energy.idle import IdleStats, summarize_idle
from rag_energy.energy.integrate import idle_subtract, mean_power, trapezoid_joules
from rag_energy.energy.nonce import make_nonce
from rag_energy.energy.nvml_sampler import NvmlSampler, PowerSample
from rag_energy.prereg import is_legacy, prereg_sha256
from rag_energy.readers.base import Reader, ReaderError
from rag_energy.registry import (
    append_registry_row,
    read_registry,
    update_registry_status,
)
from rag_energy.resume import (
    ResumeIdentity,
    SessionCheckpoint,
    durable_append,
    read_checkpoint,
    register_nonce,
    sha256_file,
    verify_checkpoint,
    write_checkpoint,
)
from rag_energy.retrieval.index import RetrievalIndex
from rag_energy.retrieval.proxy_energy import cpu_retrieval_joules
from rag_energy.scoring import correctness, token_f1

RAW_FIELDS: tuple[str, ...] = (
    "run_id",
    "question_id",
    "question_order",
    "k",
    "order_in_question",
    "nonce",
    "correct_em",
    "correct_lenient",
    "f1",
    "prediction",
    "gold",
    "j_gpu_raw",
    "j_gpu_calibrated",
    "j_retrieval_proxy",
    "j_total",
    "latency_s",
    "prompt_tokens",
    "output_tokens",
    "load_s",
    "prefill_s",
    "eval_s",
    "gpu_temp_c",
    "sm_clock_mhz",
    "power_mean_w",
    "valid",
    "invalid_reason",
)


@dataclass(frozen=True)
class RunSpec:
    run_id: str
    config_path: Path
    config: dict[str, Any]
    config_sha256: str = ""
    sources: tuple[Path, ...] = ()


def load_run_spec(config_path: Path, root: Path | None = None) -> RunSpec:
    """Resolve base, run, and optional grid, returning a typed spec."""
    resolved = resolve_run_config(config_path, root=root)
    return RunSpec(
        run_id=resolved.run_id,
        config_path=resolved.config_path,
        config=resolved.data,
        config_sha256=resolved.config_sha256,
        sources=resolved.sources,
    )


def _utc_now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _git_commit(root: Path) -> str:
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return ""
    return completed.stdout.strip()


def _prereg_sha256(root: Path, phase: str = "") -> str:
    """Hash the frozen preregistration that governs this run.

    Phases P0/P1/P2 keep the original pair of files and the ``frozen`` gate in
    ``configs/analysis/prereg.toml``, byte for byte, so historical registry rows
    still verify. Phase 11 and later hash their own preregistration, and a run
    with no frozen file is refused rather than recorded with an empty hash.
    """
    if not is_legacy(phase):
        return prereg_sha256(root, phase)

    config_path = root / "configs" / "analysis" / "prereg.toml"
    if not config_path.is_file():
        return ""
    try:
        config = load_toml(config_path)
    except Exception:
        return ""
    if not config.get("frozen", False):
        return ""
    digest = hashlib.sha256()
    for path in (
        root / "prereg" / "PREREGISTRATION.md",
        root / "prereg" / "analysis_plan.md",
    ):
        if path.is_file():
            digest.update(path.read_bytes())
    return digest.hexdigest()


def _default_reader(config: dict[str, Any]) -> Reader:
    reader = config.get("reader", {})
    backend = str(reader.get("backend", "ollama"))
    if backend == "hf":
        from rag_energy.readers.hf_reader import HFConfig, HFReader

        return HFReader(
            HFConfig(
                model=str(reader.get("model", "Qwen/Qwen2.5-1.5B-Instruct")),
                device=str(reader.get("device", "cuda")),
                dtype=str(reader.get("dtype", "float16")),
                num_ctx=int(reader.get("num_ctx", 4096)),
                num_predict=int(reader.get("num_predict", 24)),
                temperature=float(reader.get("temperature", 0.0)),
                top_k=int(reader.get("top_k", 1)),
                seed=int(reader.get("seed", 42)),
            )
        )
    if backend == "vllm":
        from rag_energy.readers.vllm_reader import VLLMConfig, VLLMReader

        return VLLMReader(
            VLLMConfig(
                model=str(reader.get("model", "")),
                revision=str(reader.get("revision", "")),
                max_model_len=int(reader.get("num_ctx", 4096)),
                max_tokens=int(reader.get("max_tokens", 24)),
                temperature=float(reader.get("temperature", 0.0)),
                top_k=int(reader.get("top_k", 1)),
                max_num_seqs=int(reader.get("max_num_seqs", reader.get("batch_size", 1))),
                gpu_memory_utilization=float(reader.get("gpu_memory_utilization", 0.90)),
                seed=int(reader.get("seed", 20261201)),
                limit_mm_per_prompt=(
                    {"image": 0, "audio": 0} if reader.get("text_only", False) else None
                ),
            )
        )
    if backend != "ollama":
        raise NotImplementedError(f"unsupported reader backend: {backend!r}")
    from rag_energy.readers.ollama_reader import OllamaConfig, OllamaReader

    return OllamaReader(
        OllamaConfig(
            model=str(reader.get("model", "qwen3.5:4b")),
            host=str(reader.get("host", "http://127.0.0.1:11434")),
            num_ctx=int(reader.get("num_ctx", 4096)),
            num_predict=int(reader.get("num_predict", 24)),
            temperature=float(reader.get("temperature", 0.0)),
            top_k=int(reader.get("top_k", 1)),
            seed=int(reader.get("seed", 42)),
            think=bool(reader.get("think", False)),
            keep_alive=str(reader.get("keep_alive", "2h")),
            timeout_s=float(reader.get("timeout_s", 120.0)),
        )
    )


def load_default_reader(config: dict[str, Any]) -> Reader:
    """Build the configured reader and load its model once before any row.

    Scripts that call :func:`run_depth_sweep` without an explicit reader must use
    this helper; the runner itself does not load a reader it did not create.
    """
    reader = _default_reader(config)
    load = getattr(reader, "load", None)
    if load is not None:
        load()
    return reader


def _model_digest(reader: Reader, config: dict[str, Any]) -> str:
    if str(config.get("reader", {}).get("backend", "ollama")) == "vllm":
        # The pinned revision is the model identity; there is no local server to query.
        return str(config.get("reader", {}).get("revision", "") or "unknown")
    if str(config.get("reader", {}).get("backend", "ollama")) == "hf":
        revision = getattr(reader, "revision", None)
        if revision:
            return str(revision)
        model = str(config.get("reader", {}).get("model", ""))
        try:
            from huggingface_hub import scan_cache_dir

            for repo in scan_cache_dir().repos:
                if repo.repo_id == model:
                    revisions = list(repo.revisions)
                    if revisions:
                        return str(revisions[0].commit_hash)
        except Exception:
            pass
        return "unknown"
    host = str(config.get("reader", {}).get("host", "http://127.0.0.1:11434"))
    model = str(config.get("reader", {}).get("model", ""))
    try:
        import requests

        response = requests.get(f"{host.rstrip('/')}/api/tags", timeout=5)
        response.raise_for_status()
        payload = response.json()
    except Exception:
        return "unknown"
    for item in payload.get("models", []):
        if item.get("name") == model or item.get("model") == model:
            return str(item.get("digest", "unknown"))
    return "unknown"


def _split_path(root: Path, split_name: str) -> Path:
    """Locate a split list, preferring the live tree over the legacy quarantine."""
    name = f"{split_name}.json"
    live = Path(root) / "data" / "splits" / name
    if live.is_file():
        return live
    return Path(root) / "legacy" / "splits" / name


def _split_digest(root: Path, split_name: str) -> str:
    """The ID-list digest cited by the prereg, not the JSON-file checksum.

    ``frames.digest`` is SHA-256 over the sorted qid set. The JSON file can be
    reformatted without changing the frame, so hashing its bytes would give a
    different number from the one frozen in the protocol.
    """
    path = _split_path(root, split_name)
    if not path.is_file():
        return ""
    data = json.loads(path.read_text(encoding="utf-8"))
    if split_name in data and isinstance(data[split_name], dict):
        qids = data[split_name].get("qids", [])
        if qids:
            return frame_digest(qids)
    return ""


def _split_file_sha256(root: Path, split_name: str) -> str:
    path = _split_path(root, split_name)
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ""


def _context_multiplicity(split: SquadSplit) -> dict[str, Any]:
    """Questions per context, so the cluster design is auditable after the run."""
    questions = split.questions
    if "context_id" not in questions:
        return {}
    counts = questions["context_id"].astype(str).value_counts()
    return {
        "contexts": int(counts.size),
        "questions": int(counts.sum()),
        "mean_per_context": round(float(counts.mean()), 4),
        "max_per_context": int(counts.max()),
        "histogram": {str(int(k)): int(v) for k, v in counts.value_counts().sort_index().items()},
    }


def _write_context_sidecar(run_dir: Path, split: SquadSplit) -> None:
    """Record the joinable cluster key and the deterministic context-fold map.

    ``data/processed`` is git-ignored, so the cluster map must travel with the
    run. Folding by SHA-256 of context_id keeps siblings on one side of the
    split; the qid-hash fold used by Phase 6 leaked siblings.
    """
    if "context_id" not in split.questions:
        return
    rows = [
        {
            "question_id": str(row.qid),
            "context_id": str(row.context_id),
            "fold": int(hashlib.sha256(str(row.context_id).encode("utf-8")).hexdigest(), 16) % 5,
        }
        for row in split.questions.itertuples(index=False)
    ]
    _write_json_atomic(
        run_dir / "context_map.json",
        {
            "schema_version": 1,
            "fold_rule": "SHA-256(context_id) modulo 5; all siblings share a fold",
            "n_questions": len(rows),
            "rows": rows,
        },
    )


def _measure_idle(
    sampler_factory: Callable[[int], Any],
    interval_ms: int,
    seconds: float,
) -> IdleStats:
    if seconds <= 0:
        raise ValueError("idle_baseline_s must be positive")
    sampler = sampler_factory(interval_ms)
    sampler.start()
    try:
        time.sleep(seconds)
    finally:
        samples = sampler.stop()
    return summarize_idle([sample.power_w for sample in samples])


def _integrate(samples: Sequence[PowerSample], idle_power_w: float) -> tuple[float, float, float]:
    points = [(sample.t_s, sample.power_w) for sample in samples]
    gross = trapezoid_joules(points)
    duration = points[-1][0] - points[0][0] if len(points) >= 2 else 0.0
    raw = idle_subtract(gross, duration, idle_power_w)
    average = mean_power(gross, duration) if duration > 0 else 0.0
    return raw, average, duration


def _completed_rows(raw_path: Path) -> set[tuple[str, int]]:
    """Rows that count as done. An invalid row is not done: it can be retried."""
    if not raw_path.is_file():
        return set()
    with raw_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        return {
            (row["question_id"], int(row["k"]))
            for row in reader
            if str(row.get("valid", "1")).lower() in {"1", "true", "yes"}
        }


def _write_json_atomic(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    with temp.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2)
        handle.write("\n")
    temp.replace(path)


def _relative(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve())).replace("\\", "/")
    except ValueError:
        return str(path)


def _assert_nonterminal_run(root: Path, run_id: str) -> None:
    """Refuse to add block/repeat evidence to a terminal run."""
    path = Path(root) / "runs" / "registry.csv"
    if not path.is_file():
        return
    row = next((item for item in read_registry(path) if item["run_id"] == run_id), None)
    if row is not None and row.get("status") in {"completed", "aborted"}:
        raise ValueError(f"{run_id}: terminal run is immutable; use a new run id")


def _effective_run_id(spec: RunSpec, session: str | None) -> str:
    """One session is one run id, so three nights cannot share one registry row."""
    return f"{spec.run_id}_{session}" if session else spec.run_id


def _write_sweep_checkpoint(
    path: Path,
    checkpoint: SessionCheckpoint,
    raw_path: Path,
    row_count: int,
    last_key: dict[str, Any] | None,
) -> None:
    """Persist durable sweep state; atomic write and fsync live in ``resume``."""
    # Verification compares against the physical CSV, which may include invalid rows that a
    # resume will retry. The valid-only completed set must not be used as the row count.
    checkpoint.row_count = len(_read_raw_rows(raw_path))
    checkpoint.raw_sha256 = sha256_file(raw_path)
    checkpoint.last_completed = last_key
    write_checkpoint(path, checkpoint)


def _registry_row(
    spec: RunSpec,
    split: SquadSplit,
    raw_path: Path,
    root: Path,
    git_commit: str,
    prereg_sha256: str,
    model_digest: str,
) -> dict[str, Any]:
    config = spec.config
    return {
        "run_id": spec.run_id,
        "timestamp_utc": _utc_now(),
        "phase": config.get("phase", ""),
        "dataset": config.get("dataset", ""),
        "reader": config.get("reader", {}).get("model", ""),
        "retriever": config.get("retrieval", {}).get("backend", ""),
        "k_grid": list(config.get("k_grid", [])),
        "n_questions": len(split.questions),
        "seed": int(config.get("seed", 0)),
        "energy_sampler": config.get("energy", {}).get("sampler", ""),
        "status": "planned",
        "git_commit": git_commit,
        "config_path": _relative(spec.config_path, root),
        "config_sha256": spec.config_sha256,
        "prereg_sha256": prereg_sha256,
        "model_digest": model_digest,
        "raw_csv": _relative(raw_path, root),
        "notes": f"{config.get('phase', '')} sweep; split={config.get('id_split', '')}",
        "hardware_condition": str(config.get("hardware_condition", "laptop-rtx3060-6gb")),
        "population": str(config.get("population", config.get("dataset", "dev"))),
        "started_utc": "",
        "finished_utc": "",
    }


def run_depth_sweep(
    config_path: Path,
    *,
    root: Path | None = None,
    processed_dir: Path | None = None,
    out_root: Path | None = None,
    registry_path: Path | None = None,
    reader: Reader | None = None,
    sampler_factory: Callable[[int], Any] | None = None,
    idle_power_w: float | None = None,
    limit_questions: int | None = None,
    question_offset: int = 0,
    model_digest: str | None = None,
    resume: bool = False,
    session: str | None = None,
    mark_completed: bool = True,
    host_id: str | None = None,
    checkpoint_interval: int = 25,
    downtime_s: float | None = None,
) -> Path:
    """Execute one depth sweep and return the raw CSV path.

    ``host_id`` pins the hardware condition for a guarded resume; it defaults to the local node
    name. Nonces and completed ``(question_id, k)`` pairs are never duplicated on resume.
    """
    root = (root or REPO_ROOT).resolve()
    host_id = host_id or platform.node()
    spec = load_run_spec(config_path, root=root)
    config = spec.config
    processed_dir = Path(processed_dir or root / "data" / "processed")
    out_root = Path(out_root or root / "runs")
    registry_path = Path(registry_path or root / "runs" / "registry.csv")
    sampler_factory = sampler_factory or NvmlSampler
    # One session is one registered run, so three nights cannot share a row.
    spec = replace(spec, run_id=_effective_run_id(spec, session))
    split_name = str(config.get("id_split", ""))
    if not split_name:
        raise ValueError(f"{config_path}: id_split is required")

    frame_split = load_prepared_split(
        processed_dir,
        str(config.get("dataset", "squad")),
        split_name,
        limit=None,
    )
    frame_spec = config.get("frame", {}) or {}
    frozen_frame = str(frame_spec.get("digest", ""))
    if frozen_frame:
        actual_frame = frame_digest([str(qid) for qid in frame_split.questions["qid"].tolist()])
        if actual_frame != frozen_frame:
            raise ValueError(
                f"split {split_name!r} digest {actual_frame[:16]}... does not match "
                f"the frozen frame {frozen_frame[:16]}...; refusing to run"
            )
        expected_count = frame_spec.get("count")
        if expected_count is not None and int(expected_count) != len(frame_split.questions):
            raise ValueError(
                f"split {split_name!r} has {len(frame_split.questions)} questions, "
                f"the frozen frame has {int(expected_count)}; refusing to run"
            )
        frozen_order = frame_spec.get("order_sha256")
        if frozen_order:
            ordered = "\n".join(str(qid) for qid in frame_split.questions["qid"].tolist())
            actual_order = hashlib.sha256(ordered.encode()).hexdigest()
            if actual_order != frozen_order:
                raise ValueError(
                    f"split {split_name!r} order hash {actual_order[:16]}... does not match "
                    f"the frozen seeded order {str(frozen_order)[:16]}...; refusing to run"
                )
    if question_offset or limit_questions is not None:
        start = question_offset
        stop = None if limit_questions is None else question_offset + limit_questions
        split = replace(
            frame_split,
            questions=frame_split.questions.iloc[start:stop].reset_index(drop=True),
        )
    else:
        split = frame_split
    k_grid = [int(k) for k in config["k_grid"]]
    run_dir = out_root / spec.run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    raw_path = run_dir / str(config.get("output", {}).get("raw_csv", "raw.csv"))
    checkpoint_path = run_dir / "checkpoint.json"
    if raw_path.exists() and not resume:
        raise FileExistsError(f"{raw_path} already exists; use resume=True or a new run_id")
    if registry_path.is_file():
        early_row = next(
            (item for item in read_registry(registry_path) if item["run_id"] == spec.run_id),
            None,
        )
        if early_row is not None and early_row.get("status") in {"completed", "aborted"}:
            raise ValueError(f"{spec.run_id}: terminal run is immutable; use a new run id")
    _write_context_sidecar(run_dir, split)

    completed = _completed_rows(raw_path) if resume else set()
    rows_written = 0
    started = _utc_now()

    index_started = time.perf_counter()
    index: RetrievalIndex = RetrievalIndex.from_corpus(split.corpus)
    index_build_s = time.perf_counter() - index_started

    reader = reader or _default_reader(config)
    digest = model_digest if model_digest is not None else _model_digest(reader, config)
    # The replacement rerun is governed by one frozen prereg, not the historical
    # per-phase file that the phase label happens to match (D-081/D-082).
    prereg_phase = (
        "RERUN" if str(config.get("study", "")) == "replacement-rerun-v1" else ""
    ) or str(config.get("phase", ""))
    prereg_hash = _prereg_sha256(root, prereg_phase)
    git_commit = _git_commit(root)
    registry_row = _registry_row(spec, split, raw_path, root, git_commit, prereg_hash, digest)
    checkpoint: SessionCheckpoint
    if resume:
        checkpoint = read_checkpoint(checkpoint_path)
        # One sweep uses one idle baseline: reuse the stored value instead of a fresh estimate.
        if checkpoint.idle_power_w is not None:
            idle_power_w = checkpoint.idle_power_w
    identity = ResumeIdentity(
        run_id=spec.run_id,
        config_sha256=spec.config_sha256,
        model_digest=digest,
        prereg_sha256=prereg_hash,
        host_id=host_id,
        git_commit=git_commit,
        question_offset=str(question_offset),
        limit_questions="" if limit_questions is None else str(limit_questions),
        split_digest=_split_digest(root, split_name),
        idle_power_w="" if idle_power_w is None else str(idle_power_w),
    )
    if resume:
        verify_checkpoint(checkpoint, identity, raw_path)
        checkpoint.resumed = True
        checkpoint.downtime_s = downtime_s
        for prior in _read_raw_rows(raw_path):
            if prior.get("nonce"):
                register_nonce(checkpoint, prior["nonce"])
    else:
        checkpoint = SessionCheckpoint(
            run_id=spec.run_id,
            session=session,
            config_sha256=spec.config_sha256,
            model_digest=digest,
            prereg_sha256=prereg_hash,
            host_id=host_id,
            git_commit=git_commit,
            question_offset=question_offset,
            limit_questions=limit_questions,
            split_digest=_split_digest(root, split_name),
            idle_power_w=idle_power_w,
        )
    last_key = checkpoint.last_completed
    existing_row = None
    if resume:
        existing_row = next(
            (row for row in read_registry(registry_path) if row["run_id"] == spec.run_id),
            None,
        )
        if existing_row is not None and existing_row.get("status") in {"aborted", "completed"}:
            raise ValueError(f"{spec.run_id}: terminal run is immutable; use a new run id")
        if existing_row is not None and existing_row.get("config_sha256") not in (
            "",
            spec.config_sha256,
        ):
            raise ValueError(
                f"{spec.run_id}: config hash changed since the run started "
                f"({existing_row['config_sha256'][:12]}... != {spec.config_sha256[:12]}...); "
                "a resumed run must keep the original config"
            )
    if existing_row is None:
        append_registry_row(registry_path, registry_row)
    update_registry_status(registry_path, spec.run_id, "running", started_utc=started)

    interval_ms = int(config.get("energy", {}).get("sample_interval_ms", 100))
    warmup_queries = int(config.get("energy", {}).get("warmup_queries", 20))
    nonce_hex_chars = int(config.get("energy", {}).get("nonce_hex_chars", 10))
    proxy_watts = float(config.get("energy", {}).get("cpu_retrieval_proxy_watts", 20.0))
    tail_s = float(config.get("energy", {}).get("post_query_tail_s", 0.0))
    idle_max_cv = float(config.get("energy", {}).get("idle_max_cv", 0.20))
    seed = int(config.get("seed", 0))
    idle_stats: IdleStats | None = None

    try:
        if split.questions.empty:
            raise ValueError(f"split {split_name!r} is empty")
        # Measure idle before warm-up: warm-up heats the GPU and inflates the
        # idle CV, which is a pre-run baseline in the protocol.
        if idle_power_w is None:
            idle_seconds = float(config.get("energy", {}).get("idle_baseline_s", 60))
            idle_stats = _measure_idle(sampler_factory, interval_ms, idle_seconds)
            if idle_stats.cv > idle_max_cv:
                raise ValueError(
                    f"idle CV {idle_stats.cv:.4f} exceeds {idle_max_cv:.2f}; "
                    "stop and stabilize the baseline"
                )
            idle_power_w = idle_stats.mean_w
        if idle_power_w < 0:
            raise ValueError("idle_power_w must be non-negative")
        checkpoint.idle_power_w = idle_power_w

        first = split.questions.iloc[0]
        first_qid = str(first["qid"])
        first_question = str(first["question"])
        for index_number in range(max(0, warmup_queries)):
            depth = k_grid[index_number % len(k_grid)]
            retrieved = index.search(first_qid, first_question, depth)
            reader.generate(
                first_question,
                [passage.text for passage in retrieved],
                make_nonce(nonce_hex_chars),
            )

        with raw_path.open("a" if resume else "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=RAW_FIELDS, lineterminator="\n")
            if not resume:
                writer.writeheader()
            for question_order, question_row in enumerate(split.questions.itertuples(index=False)):
                qid = str(question_row.qid)
                question = str(question_row.question)
                gold = str(question_row.gold)
                depths = list(k_grid)
                random.Random(seed + question_order).shuffle(depths)
                for order_in_question, depth in enumerate(depths):
                    if (qid, depth) in completed:
                        continue
                    nonce = make_nonce(nonce_hex_chars)
                    while not register_nonce(checkpoint, nonce):
                        nonce = make_nonce(nonce_hex_chars)
                    retrieval_started = time.perf_counter()
                    retrieved = index.search(qid, question, depth)
                    retrieval_s = time.perf_counter() - retrieval_started
                    retrieval_j = cpu_retrieval_joules(retrieval_s, proxy_watts)

                    sampler = sampler_factory(interval_ms)
                    sampler.start()
                    result = None
                    reader_error: str | None = None
                    try:
                        result = reader.generate(
                            question,
                            [passage.text for passage in retrieved],
                            nonce,
                        )
                        if tail_s > 0:
                            time.sleep(tail_s)
                    except ReaderError as exc:
                        reader_error = str(exc)
                    finally:
                        samples = sampler.stop()

                    raw_j, average_w, _duration = _integrate(samples, idle_power_w)
                    valid = 1
                    invalid_reason = ""
                    if reader_error is not None:
                        valid = 0
                        invalid_reason = "reader_error"
                    elif len(samples) < 2:
                        valid = 0
                        invalid_reason = "sampler_error"
                    elif result is not None and result.load_s is not None and result.load_s > 1.0:
                        valid = 0
                        invalid_reason = "model_reload"

                    prediction = result.text if result is not None else ""
                    row = {
                        "run_id": spec.run_id,
                        "question_id": qid,
                        "question_order": question_order,
                        "k": depth,
                        "order_in_question": order_in_question,
                        "nonce": nonce,
                        "correct_em": correctness(prediction, gold, "normalized_em"),
                        "correct_lenient": correctness(prediction, gold, "lenient_span"),
                        "f1": round(token_f1(prediction, gold), 6),
                        "prediction": prediction,
                        "gold": gold,
                        "j_gpu_raw": round(raw_j, 6),
                        "j_gpu_calibrated": round(raw_j, 6),
                        "j_retrieval_proxy": round(retrieval_j, 6),
                        "j_total": round(raw_j + retrieval_j, 6),
                        "latency_s": round(result.latency_s, 6) if result else 0.0,
                        "prompt_tokens": result.prompt_tokens if result else "",
                        "output_tokens": result.output_tokens if result else "",
                        "load_s": round(result.load_s, 6)
                        if result and result.load_s is not None
                        else "",
                        "prefill_s": round(result.prompt_eval_s, 6)
                        if result and result.prompt_eval_s is not None
                        else "",
                        "eval_s": round(result.eval_s, 6)
                        if result and result.eval_s is not None
                        else "",
                        "gpu_temp_c": samples[-1].temperature_c if samples else "",
                        "sm_clock_mhz": samples[-1].sm_clock_mhz if samples else "",
                        "power_mean_w": round(average_w, 3),
                        "valid": valid,
                        "invalid_reason": invalid_reason,
                    }
                    writer.writerow(row)
                    rows_written = durable_append(
                        handle, "", rows_written, fsync_every=checkpoint_interval
                    )
                    last_key = {"question_id": qid, "k": depth}
                    if checkpoint_interval > 0 and rows_written % checkpoint_interval == 0:
                        _write_sweep_checkpoint(
                            checkpoint_path,
                            checkpoint,
                            raw_path,
                            rows_written + len(completed),
                            last_key,
                        )
            handle.flush()
            os.fsync(handle.fileno())

        _write_sweep_checkpoint(
            checkpoint_path,
            checkpoint,
            raw_path,
            rows_written + len(completed),
            last_key,
        )
        finished = _utc_now()
        manifest = {
            "run_id": spec.run_id,
            "phase": config.get("phase", ""),
            "dataset": config.get("dataset", ""),
            "id_split": split_name,
            "k_grid": k_grid,
            "n_questions": len(split.questions),
            "seed": seed,
            "started_utc": started,
            "finished_utc": finished,
            "config_path": _relative(spec.config_path, root),
            "config_sha256": spec.config_sha256,
            "prereg_sha256": prereg_hash,
            "model_digest": digest,
            "git_commit": git_commit,
            "sources": [_relative(path, root) for path in spec.sources],
            "session": session,
            "mark_completed": mark_completed,
            "split_digest": _split_digest(root, split_name),
            "split_file_sha256": _split_file_sha256(root, split_name),
            "context_multiplicity": _context_multiplicity(frame_split),
            "hardware_condition": str(config.get("hardware_condition", "")),
            "population": str(config.get("population", "")),
            "counts": {
                "rows": rows_written + len(completed),
                "questions": len(split.questions),
                "depths": len(k_grid),
                "corpus_passages": len(split.corpus),
            },
            "index_build_s": round(index_build_s, 6),
            "idle": None
            if idle_stats is None
            else {
                "mean_w": round(idle_stats.mean_w, 6),
                "sd_w": round(idle_stats.sd_w, 6),
                "cv": round(idle_stats.cv, 6),
                "n": idle_stats.n,
            },
            "environment": {
                "python": sys.version.split()[0],
                "executable": sys.executable,
                "platform": platform.platform(),
            },
        }
        _write_json_atomic(run_dir / "manifest.json", manifest)
        # A session's gates are evaluated after this returns, so a sweep alone
        # is not "completed" when it belongs to a multi-stage session.
        update_registry_status(
            registry_path,
            spec.run_id,
            "completed" if mark_completed else "running",
            finished_utc=finished if mark_completed else None,
        )
    except BaseException as exc:
        # An infrastructure interruption AFTER a durable checkpoint is recoverable: keep the
        # registry non-terminal so --resume is allowed. Gate/provenance failures happen before
        # any checkpoint exists and remain terminal aborts.
        resumable = (
            checkpoint_path.is_file() and raw_path.is_file() and bool(_read_raw_rows(raw_path))
        )
        with contextlib.suppress(Exception):
            update_registry_status(
                registry_path,
                spec.run_id,
                "running" if resumable else "aborted",
                notes=(
                    "interrupted after durable checkpoint; resume with --resume"
                    if resumable
                    else str(exc)
                ),
                finished_utc=None if resumable else _utc_now(),
            )
        raise

    return raw_path


def _read_raw_rows(raw_path: Path) -> list[dict[str, str]]:
    if not raw_path.is_file():
        raise FileNotFoundError(f"raw CSV not found: {raw_path}")
    with raw_path.open("r", encoding="utf-8", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def _apply_block_factors(
    raw_path: Path, factors: dict[int, float], only_qids: set[str] | None = None
) -> None:
    """Write calibrated joules from the raw column, optionally for one session.

    ``only_qids`` keeps a later session's factors off an earlier session's rows:
    one ``raw.csv`` holds every night, and each night has its own block
    calibration. ``None`` preserves the historical single-session behaviour.
    """
    rows = _read_raw_rows(raw_path)
    for row in rows:
        if only_qids is not None and row["question_id"] not in only_qids:
            continue
        factor = factors[int(row["k"])]
        calibrated = float(row["j_gpu_raw"]) * factor
        row["j_gpu_calibrated"] = round(calibrated, 6)
        row["j_total"] = round(calibrated + float(row["j_retrieval_proxy"]), 6)
    temp = raw_path.with_name(raw_path.name + ".tmp")
    with temp.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=RAW_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        handle.flush()
    temp.replace(raw_path)


def _last_power_at_or_before(samples: Sequence[PowerSample], t_s: float) -> float:
    """Causal zero-order hold; never borrow a sample from the next query."""
    if not samples:
        raise ValueError("at least one sample is required")
    power = samples[0].power_w
    for sample in samples:
        if sample.t_s <= t_s:
            power = sample.power_w
        else:
            break
    return power


def _window_energy(
    samples: Sequence[PowerSample],
    start_s: float,
    end_s: float,
    idle_power_w: float,
    *,
    clip: bool = True,
) -> float:
    """Integrate exactly ``[start_s, end_s]`` without leaking into a neighbor."""
    if end_s <= start_s:
        raise ValueError("end_s must be greater than start_s")
    if len(samples) < 2:
        raise ValueError("at least two samples are required for a window")
    points: list[tuple[float, float]] = [(start_s, _last_power_at_or_before(samples, start_s))]
    points.extend(
        (sample.t_s, sample.power_w) for sample in samples if start_s < sample.t_s < end_s
    )
    points.append((end_s, _last_power_at_or_before(samples, end_s)))
    gross = trapezoid_joules(points)
    net = gross - float(idle_power_w) * (end_s - start_s)
    return max(0.0, net) if clip else net


def _calibration_gate(blocks: Sequence[dict[str, Any]], gate_depths: Sequence[int]) -> bool:
    """True only if every gated depth was measured and its factor passed.

    Depths outside ``gate_depths`` are still measured and recorded, but they do
    not participate in the all-or-nothing decision.
    """
    by_depth = {block["k"]: block for block in blocks}
    return all(depth in by_depth and by_depth[depth]["passed"] for depth in gate_depths)


def run_block_calibration(
    config_path: Path,
    *,
    root: Path | None = None,
    processed_dir: Path | None = None,
    out_root: Path | None = None,
    reader: Reader | None = None,
    sampler_factory: Callable[[int], Any] | None = None,
    idle_power_w: float | None = None,
    cooldown_s: float = 0.0,
    gate_depths: Sequence[int] | None = None,
    questions_per_block: int | None = None,
    block_warmup_queries: int | None = None,
    question_ids: Sequence[str] | None = None,
    session: str | None = None,
    blocks_name: str | None = None,
    require_nonterminal: bool = False,
) -> Path:
    """Run back-to-back block calibration and write ``blocks.json``.

    ``gate_depths`` selects which depths participate in the all-or-nothing gate.
    The default keeps the historical behaviour (every measured depth). Phase 11
    passes ``[1, 2, 4, 8, 16, 32]`` so that ``k=0`` is still measured and its
    factor recorded, but cannot fail a run on a depth where accuracy is ~0 and
    ``E(0)`` is not reported (D-041 / prereg-p11-v1).

    ``question_ids`` pins the block to the session's own question window; without
    it the block takes the head of the whole split, which on a later night would
    borrow another night's sweep rows as the calibration denominator.

    Each block's answers are scored, because the frozen primary estimand is
    ``E(k) = sum_b J_b / sum_b C_b``: energy without correctness cannot form it.

    ``blocks_name`` keeps one file per session. The default stays ``blocks.json``
    so a single-session run is unchanged.
    """
    root = (root or REPO_ROOT).resolve()
    spec = load_run_spec(config_path, root=root)
    config = spec.config
    processed_dir = Path(processed_dir or root / "data" / "processed")
    out_root = Path(out_root or root / "runs")
    run_id = _effective_run_id(spec, session)
    if require_nonterminal:
        _assert_nonterminal_run(root, run_id)
    run_dir = out_root / run_id
    raw_path = run_dir / str(config.get("output", {}).get("raw_csv", "raw.csv"))
    rows = _read_raw_rows(raw_path)
    split_name = str(config.get("id_split", ""))
    split = load_prepared_split(processed_dir, str(config.get("dataset", "squad")), split_name)
    k_grid = [int(k) for k in config["k_grid"]]
    block_size = int(
        questions_per_block
        if questions_per_block is not None
        else config.get("energy", {}).get("block_size", 20)
    )
    interval_ms = int(config.get("energy", {}).get("sample_interval_ms", 100))
    nonce_hex_chars = int(config.get("energy", {}).get("nonce_hex_chars", 10))
    tail_s = float(config.get("energy", {}).get("post_query_tail_s", 0.0))
    idle_max_cv = float(config.get("energy", {}).get("idle_max_cv", 0.20))
    sampler_factory = sampler_factory or NvmlSampler
    reader = reader or _default_reader(config)

    if idle_power_w is None:
        idle_seconds = float(config.get("energy", {}).get("idle_baseline_s", 60))
        idle_stats = _measure_idle(sampler_factory, interval_ms, idle_seconds)
        if idle_stats.cv > idle_max_cv:
            raise ValueError(
                f"idle CV {idle_stats.cv:.4f} exceeds {idle_max_cv:.2f}; "
                "stop and stabilize the baseline"
            )
        idle_power_w = idle_stats.mean_w
        idle_record = {
            "mean_w": round(idle_stats.mean_w, 6),
            "sd_w": round(idle_stats.sd_w, 6),
            "cv": round(idle_stats.cv, 6),
            "n": idle_stats.n,
        }
    else:
        idle_record = {"mean_w": float(idle_power_w), "sd_w": None, "cv": None, "n": 0}

    questions = split.questions.set_index("qid")["question"].to_dict()
    index = RetrievalIndex.from_corpus(split.corpus)
    warmup_queries = int(config.get("energy", {}).get("warmup_queries", 20))
    block_warmup = int(
        block_warmup_queries
        if block_warmup_queries is not None
        else config.get("energy", {}).get("block_warmup_queries", 2)
    )
    first_qid = str(split.questions.iloc[0]["qid"])
    first_question = str(split.questions.iloc[0]["question"])
    for index_number in range(max(0, warmup_queries)):
        warmup_depth = k_grid[index_number % len(k_grid)]
        retrieved = index.search(first_qid, first_question, warmup_depth)
        reader.generate(
            first_question,
            [passage.text for passage in retrieved],
            make_nonce(nonce_hex_chars),
        )

    blocks: list[dict[str, Any]] = []
    factors: dict[int, float] = {}
    pool = (
        list(question_ids)
        if question_ids is not None
        else [str(row.qid) for row in split.questions.itertuples(index=False)]
    )
    first_qids = pool[:block_size]
    if len(first_qids) < block_size:
        raise ValueError(f"block needs {block_size} question IDs, only {len(first_qids)} available")
    # The frozen protocol requires a randomised block order, recorded with its
    # seed. Fixed ascending order would put k=4 fourth and k=32 last on every
    # night, confounding depth with thermal position for the primary contrast.
    night = int(session[1:]) if session and session.startswith("n") else 0
    block_seed = int(config.get("seed", 0)) + night * 1009
    block_order = list(k_grid)
    random.Random(block_seed).shuffle(block_order)
    gold_by_qid = {str(row.qid): str(row.gold) for row in split.questions.itertuples(index=False)}
    valid_rows = {
        (str(row["question_id"]), int(row["k"])): row
        for row in rows
        if row.get("valid", "1") == "1"
    }
    for depth in block_order:
        depth_rows = []
        for qid in first_qids:
            row = valid_rows.get((qid, depth))
            if row is None:
                raise ValueError(f"k={depth}: no valid raw row for question {qid}")
            depth_rows.append(row)
        raw_sum_csv = sum(float(row["j_gpu_raw"]) for row in depth_rows)
        if raw_sum_csv <= 0:
            raise ValueError(f"k={depth}: sweep raw energy sum must be positive")
        if cooldown_s > 0:
            time.sleep(cooldown_s)
        # A cooldown leaves the first short query at a cold, low-power state;
        # the configured discarded warmups restore the measured steady state.
        warmup_qid = str(depth_rows[0]["question_id"])
        warmup_question = str(questions[warmup_qid])
        for _ in range(block_warmup):
            retrieved = index.search(warmup_qid, warmup_question, depth)
            reader.generate(
                warmup_question,
                [passage.text for passage in retrieved],
                make_nonce(nonce_hex_chars),
            )

        sampler = sampler_factory(interval_ms)
        sampler.start()
        started = _utc_now()
        windows: list[tuple[float, float]] = []
        correct_flags: list[bool] = []
        correct = 0
        try:
            for row in depth_rows:
                qid = row["question_id"]
                retrieved = index.search(qid, str(questions[qid]), depth)
                query_started = time.monotonic()
                result = reader.generate(
                    str(questions[qid]),
                    [passage.text for passage in retrieved],
                    make_nonce(nonce_hex_chars),
                )
                if tail_s > 0:
                    time.sleep(tail_s)
                query_finished = time.monotonic()
                windows.append((query_started, query_finished))
                is_correct = correctness(result.text, gold_by_qid.get(qid, ""), "normalized_em")
                correct_flags.append(is_correct)
                if is_correct:
                    correct += 1
                if result.load_s is not None and result.load_s > 1.0:
                    raise RuntimeError(f"k={depth}: model reloaded inside the block")
        finally:
            samples = sampler.stop()
        finished = _utc_now()
        block_energy, average_w, duration = _integrate(samples, idle_power_w)
        per_query = [
            _window_energy(samples, start, end, idle_power_w, clip=False) for start, end in windows
        ]
        per_query_records = [
            {
                "question_id": row["question_id"],
                "correct": int(ok),
                "energy_j": round(energy, 6),
            }
            for row, ok, energy in zip(depth_rows, correct_flags, per_query, strict=True)
        ]
        # One 200-query block per depth per night gives only three clusters for
        # a bootstrap. Ten-query contiguous segments are the recorded cluster
        # unit: they tile the block timeline exactly, so their energies sum to
        # the block energy and no generation, ordering or estimand changes.
        segments: list[dict[str, Any]] = []
        segment_start = samples[0].t_s
        for start in range(0, len(windows), 10):
            stop = min(start + 10, len(windows))
            # Segment boundaries are contiguous. Segment 0 begins at the first
            # sampler point, every next segment starts where the previous one
            # ended, and the final segment ends at the last sampler point. The
            # segment energies therefore sum to the block integral exactly.
            segment_end = samples[-1].t_s if stop == len(windows) else windows[stop - 1][1]
            segment_energy = _window_energy(
                samples, segment_start, segment_end, idle_power_w, clip=False
            )
            segments.append(
                {
                    "index": start // 10,
                    "question_ids": [row["question_id"] for row in depth_rows[start:stop]],
                    "correct": sum(correct_flags[start:stop]),
                    "n": stop - start,
                    "energy_j": round(segment_energy, 6),
                    "started_s": segment_start,
                    "finished_s": segment_end,
                }
            )
            segment_start = segment_end
        raw_sum_block = sum(per_query)
        if raw_sum_block <= 0:
            raise ValueError(f"k={depth}: block-window energy sum must be positive")
        factor_csv = block_energy / raw_sum_csv
        factor_block = block_energy / raw_sum_block
        consistency = factor_block / factor_csv if factor_csv > 0 else float("inf")
        passed = 0.8 <= factor_csv <= 1.4
        factors[depth] = factor_csv
        blocks.append(
            {
                "k": depth,
                "n_queries": len(depth_rows),
                "correct": correct,
                "n": len(depth_rows),
                "accuracy": round(correct / len(depth_rows), 6) if depth_rows else None,
                "per_query": per_query_records,
                "segments": segments,
                "segment_size": 10,
                "raw_sum_j": round(raw_sum_csv, 6),
                "raw_sum_csv_j": round(raw_sum_csv, 6),
                "raw_sum_block_j": round(raw_sum_block, 6),
                "block_energy_j": round(block_energy, 6),
                "block_duration_s": round(duration, 6),
                "power_mean_w": round(average_w, 3),
                "factor": round(factor_csv, 6),
                "factor_csv": round(factor_csv, 6),
                "factor_block": round(factor_block, 6),
                "consistency": round(consistency, 6),
                "passed": passed,
                "fail_reason": "" if passed else f"factor_csv {factor_csv:.4f} outside [0.8, 1.4]",
                "started_utc": started,
                "finished_utc": finished,
            }
        )

    gate_set = sorted(set(k_grid) if gate_depths is None else set(gate_depths))
    all_passed = _calibration_gate(blocks, gate_set)
    # All-or-nothing calibration: mixing calibrated and uncalibrated depths would
    # make the ratio estimand depend on which depths happened to pass.
    if all_passed:
        _apply_block_factors(
            raw_path, factors, only_qids=set(pool) if question_ids is not None else None
        )
        # The sweep checkpoint was written before calibration. Refresh its hash
        # and row count after the rewrite so a completed calibrated run does not
        # look like the P11m hash-mismatch defect.
        checkpoint_path = run_dir / "checkpoint.json"
        if checkpoint_path.is_file():
            checkpoint = read_checkpoint(checkpoint_path)
            checkpoint.row_count = len(_read_raw_rows(raw_path))
            checkpoint.raw_sha256 = sha256_file(raw_path)
            write_checkpoint(checkpoint_path, checkpoint)
    payload = {
        "run_id": run_id,
        "session": session,
        "created_utc": _utc_now(),
        "block_size": block_size,
        "block_warmup_queries": block_warmup,
        "block_order": block_order,
        "block_seed": block_seed,
        "question_ids": first_qids,
        "cooldown_s": cooldown_s,
        "idle_power_w": round(float(idle_power_w), 6),
        "idle": idle_record,
        "depths": blocks,
        "gate_depths": gate_set,
        "k0_diagnostic_only": 0 not in gate_set,
        "all_passed": bool(all_passed),
        "applied": bool(all_passed),
        "calibration_note": (
            "All depth factors passed the [0.8, 1.4] gate; j_gpu_calibrated is primary."
            if all_passed
            else "At least one depth factor failed the [0.8, 1.4] gate; no factor was "
            "applied and j_gpu_calibrated equals j_gpu_raw. Primary savings are reported "
            "as the calibration-invariant ratio; absolute J is not claimed."
        ),
    }
    blocks_path = run_dir / (
        blocks_name or str(config.get("output", {}).get("blocks_json", "blocks.json"))
    )
    _write_json_atomic(blocks_path, payload)
    return blocks_path


def _repeat_threshold(root: Path, config: dict[str, Any] | None = None) -> float:
    """The CV gate for this run, not the P1 default.

    A run's own frozen config wins; the historical P1 file is only a fallback so
    that pre-Phase-11 runs keep grading against the threshold they were frozen
    with.
    """
    value = (config or {}).get("gates", {}).get("k7_max_cv")
    if isinstance(value, (int, float)):
        return float(value)
    path = root / "configs" / "analysis" / "prereg.toml"
    if path.is_file():
        try:
            config_file = load_toml(path)
        except Exception:
            config_file = {}
        value = config_file.get("gates", {}).get("k7_max_cv", 0.20)
        if isinstance(value, (int, float)):
            return float(value)
    return 0.20


def run_repeat_cv(
    config_path: Path,
    *,
    root: Path | None = None,
    processed_dir: Path | None = None,
    out_root: Path | None = None,
    reader: Reader | None = None,
    sampler_factory: Callable[[int], Any] | None = None,
    idle_power_w: float | None = None,
    cooldown_s: float = 0.0,
    depths: Sequence[int] | None = None,
    queries_per_block: int | None = None,
    repeat_warmup_queries: int | None = None,
    question_ids: Sequence[str] | None = None,
    session: str | None = None,
    repeat_name: str | None = None,
    gate_depths: Sequence[int] | None = None,
    require_nonterminal: bool = False,
) -> Path:
    """Run repeat blocks and write ``repeat.json``.

    ``depths`` selects which depths get a repeat triplet. The default is the
    single ``repeat_depth`` from the config, which preserves historical
    behaviour; Phase 11 passes ``(0, 4, 32)`` so repeatability is measured where
    the fixed overhead (k=0) and the claimed contrast (k=4, 32) live.

    ``question_ids`` pins the repeat set to the session's window; ``repeat_name``
    keeps one file per session so a later night cannot overwrite an earlier one.

    ``gate_depths`` selects which measured depths decide the repeat gate. Phase
    11b measures k=0 for diagnostics but gates only k=4 and k=32, because k=0
    sits at the idle floor and its CV is dominated by baseline noise.
    """
    root = (root or REPO_ROOT).resolve()
    spec = load_run_spec(config_path, root=root)
    config = spec.config
    processed_dir = Path(processed_dir or root / "data" / "processed")
    out_root = Path(out_root or root / "runs")
    run_id = _effective_run_id(spec, session)
    if require_nonterminal:
        _assert_nonterminal_run(root, run_id)
    run_dir = out_root / run_id
    split_name = str(config.get("id_split", ""))
    split = load_prepared_split(processed_dir, str(config.get("dataset", "squad")), split_name)
    measurement = config.get("measurement", {})
    n_blocks = int(measurement.get("repeat_blocks", 3))
    n_queries = int(
        queries_per_block
        if queries_per_block is not None
        else measurement.get("repeat_queries_per_block", 20)
    )
    repeat_warmup = int(
        repeat_warmup_queries
        if repeat_warmup_queries is not None
        else config.get("energy", {}).get("repeat_warmup_queries", 2)
    )
    default_depth = int(measurement.get("repeat_depth", 8))
    depth_list = [int(d) for d in (depths if depths is not None else (default_depth,))]
    if not depth_list:
        raise ValueError("depths must not be empty")
    k_grid = [int(k) for k in config["k_grid"]]
    # k=0 is the no-retrieval diagnostic and is measurable even when the sweep
    # grid starts at k=4 (P14). It is not a sweep depth and is never gated, but
    # the repeat floor still belongs in the session.
    missing = [d for d in depth_list if d not in k_grid and d != 0]
    if missing:
        raise ValueError(f"repeat depths {missing} are not in k_grid")
    if n_blocks <= 0 or n_queries <= 0:
        raise ValueError("repeat block counts must be positive")
    pool = (
        list(question_ids)
        if question_ids is not None
        else [str(row.qid) for row in split.questions.itertuples(index=False)]
    )
    if n_queries > len(pool):
        raise ValueError(f"repeat block needs {n_queries} questions, only {len(pool)} available")
    interval_ms = int(config.get("energy", {}).get("sample_interval_ms", 100))
    nonce_hex_chars = int(config.get("energy", {}).get("nonce_hex_chars", 10))
    tail_s = float(config.get("energy", {}).get("post_query_tail_s", 0.0))
    idle_max_cv = float(config.get("energy", {}).get("idle_max_cv", 0.20))
    sampler_factory = sampler_factory or NvmlSampler
    reader = reader or _default_reader(config)
    if idle_power_w is None:
        idle_seconds = float(config.get("energy", {}).get("idle_baseline_s", 60))
        idle_stats = _measure_idle(sampler_factory, interval_ms, idle_seconds)
        if idle_stats.cv > idle_max_cv:
            raise ValueError(
                f"idle CV {idle_stats.cv:.4f} exceeds {idle_max_cv:.2f}; "
                "stop and stabilize the baseline"
            )
        idle_power_w = idle_stats.mean_w

    index = RetrievalIndex.from_corpus(split.corpus)
    questions = split.questions[split.questions["qid"].astype(str).isin(set(pool[:n_queries]))]
    by_depth: dict[str, dict[str, Any]] = {}

    for depth in depth_list:
        per_query: dict[str, list[float]] = {
            str(row.qid): [] for row in questions.itertuples(index=False)
        }
        for _block in range(n_blocks):
            if cooldown_s > 0:
                time.sleep(cooldown_s)
                # A cooldown leaves the first query at a cold, low-power state.
                # The configured warmups put the block back at the measured steady
                # state, matching run_block_calibration (D-086/A-031).
                first = questions.iloc[0]
                warmup_qid = str(first["qid"])
                warmup_question = str(first["question"])
                for _ in range(repeat_warmup):
                    warmed = index.search(warmup_qid, warmup_question, depth)
                    reader.generate(
                        warmup_question,
                        [passage.text for passage in warmed],
                        make_nonce(nonce_hex_chars),
                    )
            for row in questions.itertuples(index=False):
                qid = str(row.qid)
                question = str(row.question)
                retrieved = index.search(qid, question, depth)
                sampler = sampler_factory(interval_ms)
                sampler.start()
                try:
                    result = reader.generate(
                        question,
                        [passage.text for passage in retrieved],
                        make_nonce(nonce_hex_chars),
                    )
                    if tail_s > 0:
                        time.sleep(tail_s)
                    if result.load_s is not None and result.load_s > 1.0:
                        raise RuntimeError("model reloaded inside the repeat block")
                finally:
                    samples = sampler.stop()
                raw_j, _average, _duration = _integrate(samples, idle_power_w)
                per_query[qid].append(raw_j)

        records: list[dict[str, Any]] = []
        cvs: list[float] = []
        for qid, values in per_query.items():
            mean = sum(values) / len(values)
            if len(values) > 1 and mean > 0:
                variance = sum((value - mean) ** 2 for value in values) / (len(values) - 1)
                sd = math.sqrt(variance)
                cv = sd / mean
            else:
                sd = 0.0
                cv = 0.0 if mean > 0 else float("inf")
            cvs.append(cv)
            records.append(
                {
                    "question_id": qid,
                    "mean_j": round(mean, 6),
                    "sd_j": round(sd, 6),
                    "cv": round(cv, 6) if math.isfinite(cv) else None,
                }
            )
        by_depth[str(depth)] = {
            "k": depth,
            "n_blocks": n_blocks,
            "queries_per_block": n_queries,
            "cv_median": round(statistics.median(cvs), 6),
            "cv_max": round(max(cvs), 6) if math.isfinite(max(cvs)) else None,
            "per_query": records,
        }

    threshold = _repeat_threshold(root, config)
    repeat_gate = sorted(set(depth_list) if gate_depths is None else set(gate_depths))
    missing = [depth for depth in repeat_gate if str(depth) not in by_depth]
    if missing:
        raise ValueError(f"repeat gate depths {missing} were not measured")
    all_cv_ok = all(
        isinstance(by_depth[str(depth)]["cv_max"], (int, float))
        and math.isfinite(by_depth[str(depth)]["cv_max"])
        and by_depth[str(depth)]["cv_max"] <= threshold
        for depth in repeat_gate
    )
    first = by_depth[str(depth_list[0])]
    cv_median = first["cv_median"]
    cv_max = first["cv_max"]
    payload = {
        "run_id": run_id,
        "session": session,
        "created_utc": _utc_now(),
        "k": depth_list[0] if len(depth_list) == 1 else None,
        "n_blocks": n_blocks,
        "queries_per_block": n_queries,
        "repeat_warmup_queries": repeat_warmup,
        "cooldown_s": cooldown_s,
        "cv_median": cv_median,
        "cv_max": cv_max,
        "depths_gated": repeat_gate,
        "depths_measured": [int(d) for d in depth_list],
        "mde_approx": round(2 * cv_median, 6) if isinstance(cv_median, (int, float)) else None,
        "threshold": threshold,
        "gate_depths": repeat_gate,
        "passed": bool(all_cv_ok),
        "per_query": first["per_query"],
        "depths": by_depth,
        "all_depths_passed": bool(all_cv_ok),
        "all_measured_depths_passed": bool(
            all(
                isinstance(entry["cv_max"], (int, float))
                and math.isfinite(entry["cv_max"])
                and entry["cv_max"] <= threshold
                for entry in by_depth.values()
            )
        ),
    }
    repeat_path = run_dir / (repeat_name or "repeat.json")
    _write_json_atomic(repeat_path, payload)
    return repeat_path
