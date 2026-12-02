"""Accuracy-only depth sweeps for the free H200 slice.

This runner mirrors :func:`rag_energy.runner.run_depth_sweep` for accuracy-only
phases (P2a, P2b, P12 and the SQuAD-based successors). It deliberately has no
NVML, power, temperature, latency or joule path: an H200 row cannot support an
energy claim, so those columns are forbidden in the raw CSV.

Question IDs always come from a frozen ``data/splits/replacement_*.json``
frame. The historical ``data/processed/*_splits.json`` frames and the
``legacy/`` tree are never read. The caller injects a loaded ``Reader`` (the
pinned vLLM reader in production); no model is loaded or downloaded here.
"""

from __future__ import annotations

import contextlib
import csv
import hashlib
import json
import os
import platform
import random
import subprocess
import sys
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from rag_energy.config import REPO_ROOT, resolve_run_config
from rag_energy.data.frames import digest
from rag_energy.data.loader import SquadSplit
from rag_energy.energy.nonce import make_nonce
from rag_energy.readers.base import Reader, ReaderError
from rag_energy.registry import append_registry_row, read_registry, update_registry_status
from rag_energy.resume import (
    SessionCheckpoint,
    completed_keys,
    durable_append,
    nonce_digest,
    sha256_file,
    write_checkpoint,
)
from rag_energy.retrieval.digest import verify_index_pins
from rag_energy.retrieval.index import build_index_for_config
from rag_energy.scoring import correctness, lenient_span_match, token_f1

ACCURACY_RAW_FIELDS: tuple[str, ...] = (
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
    "prompt_tokens",
    "output_tokens",
    "valid",
    "invalid_reason",
    "retrieved_passage_ids",
    "gold_contained",
)

# Defensive list: a H200 accuracy row must never carry an energy measurement.
# The prefix check in ``_assert_no_energy_fields`` catches new spellings too.
FORBIDDEN_RAW_FIELDS: tuple[str, ...] = (
    "j_gpu_raw",
    "j_gpu_calibrated",
    "j_gpu",
    "j_total",
    "j_retrieval_proxy",
    "power_mean_w",
    "gpu_temp_c",
    "temperature",
    "latency_s",
    "sm_clock_mhz",
    "throttle_fraction",
    "energy_j",
)
_FORBIDDEN_PREFIXES: tuple[str, ...] = (
    "j_",
    "power",
    "temp",
    "gpu_temp",
    "sm_clock",
    "throttle",
    "latency",
    "energy",
)

FRAME_PREFIX = "data/splits/replacement_"
LEGACY_SPLITS: frozenset[str] = frozenset(
    {
        "p0_golden",
        "p1_primary",
        "p11_fresh",
        "replication",
        "boundary",
        "context",
        "tax",
        "qc_fresh",
        "qc_distractor",
        "qc_dense",
        "qc_router_eval",
        "hotpot",
        "p12_train",
    }
)
SQUAD_TRAIN_SPLITS: frozenset[str] = frozenset(
    {"train_10500", "pilot_200", "p12b_train_ids", "p12d_train_k0_ids"}
)

# NQ-open supplies qid/question/gold and wiki id/text/title only. These local
# defaults fill the SQuAD-shaped columns the accuracy runner does not consume;
# no question text, passage text or hash is invented.
NQ_QUESTION_DEFAULTS: dict[str, str] = {"wh_type": "unknown", "context_id": "", "title": ""}
NQ_CORPUS_CONTEXT_ID = ""
NQ_QUESTIONS_FILE = "nq_open_questions.parquet"
NQ_CORPUS_FILE = "nq_wiki_1m.parquet"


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


def _relative(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve())).replace("\\", "/")
    except ValueError:
        return str(path)


def _write_json_atomic(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    with temp.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2)
        handle.write("\n")
    temp.replace(path)


def _assert_no_energy_fields(fields: tuple[str, ...]) -> None:
    """Fail loudly if a new column reintroduces an energy measurement."""
    for field in fields:
        lowered = field.lower()
        if field in FORBIDDEN_RAW_FIELDS or lowered.startswith(_FORBIDDEN_PREFIXES):
            raise ValueError(f"accuracy-only raw CSV cannot contain energy field {field!r}")


def _accuracy_config(config: dict[str, Any]) -> dict[str, Any]:
    """Refuse a config that would add an energy claim or lose provenance."""
    energy = config.get("energy", {})
    if bool(energy.get("claim", False)):
        raise ValueError("accuracy-only runner refuses energy.claim=true")
    sampler = str(energy.get("sampler", "none"))
    if sampler not in {"", "none"}:
        raise ValueError(
            f"accuracy-only sweep requires energy.sampler='none', found {sampler!r}; "
            "no NVML, power, temperature or latency column is allowed"
        )
    hardware = str(config.get("hardware_condition", ""))
    if not hardware.startswith("h200"):
        raise ValueError(
            f"{hardware!r}: the accuracy-only runner is restricted to h200 hardware_condition"
        )
    reader = config.get("reader", {})
    revision = str(reader.get("revision", ""))
    engine_version = str(reader.get("engine_version", ""))
    batch_size = reader.get("batch_size")
    if not revision or not engine_version:
        raise ValueError("reader.revision and reader.engine_version must be pinned")
    if not isinstance(batch_size, int) or isinstance(batch_size, bool) or batch_size < 1:
        raise ValueError("reader.batch_size must be a positive integer")
    return reader


def _load_frame(root: Path, config: dict[str, Any]) -> tuple[list[str], str, str]:
    """Load IDs from the frozen replacement frame, never from a legacy split."""
    split_name = str(config.get("id_split", ""))
    if split_name in LEGACY_SPLITS:
        raise ValueError(f"{split_name}: legacy split is not allowed in the replacement study")
    frame = config.get("frame", {})
    source = str(frame.get("source", ""))
    if not source.startswith(FRAME_PREFIX) or not source.endswith(".json"):
        raise ValueError(f"{source!r}: frame source must be a data/splits/replacement_*.json file")
    path = root / source
    if not path.is_file():
        raise FileNotFoundError(f"replacement frame not found: {path}")
    document = json.loads(path.read_text(encoding="utf-8"))
    splits = document.get("splits") if isinstance(document, dict) else None
    if not isinstance(splits, dict) or split_name not in splits:
        raise ValueError(f"{source}: split {split_name!r} is not in the frame")
    raw_ids = splits[split_name]
    if not isinstance(raw_ids, list) or not raw_ids:
        raise ValueError(f"{source}: split {split_name!r} is empty")
    ids = [str(value) for value in raw_ids]
    if any(not value for value in ids) or len(set(ids)) != len(ids):
        raise ValueError(f"{source}: split {split_name!r} has empty or duplicate IDs")
    actual_digest = digest(ids)
    declared_digests = document.get("digests")
    if isinstance(declared_digests, dict) and split_name in declared_digests:
        declared = str(declared_digests[split_name])
        if declared and declared != actual_digest:
            raise ValueError(
                f"{source}: frame declares digest {declared[:12]}... for {split_name!r} "
                f"but its IDs hash to {actual_digest[:12]}..."
            )
    expected_count = frame.get("count")
    if not isinstance(expected_count, int) or expected_count != len(ids):
        raise ValueError(
            f"{source}: frame.count={expected_count!r} but split {split_name!r} has {len(ids)} IDs"
        )
    expected_digest = str(frame.get("digest", ""))
    if not expected_digest or expected_digest == "TBD":
        raise ValueError(f"{source}: frame.digest must be pinned before a sweep")
    if expected_digest != actual_digest:
        raise ValueError(
            f"{source}: frame digest mismatch for {split_name!r}: "
            f"config {expected_digest[:12]}..., frame {actual_digest[:12]}..."
        )
    return ids, source, actual_digest


def _resolve_prereg(root: Path, config: dict[str, Any]) -> tuple[str, str]:
    """Hash the frozen prereg named by the config and verify its witness."""
    tag = str(config.get("provenance", {}).get("prereg", ""))
    if not tag:
        raise ValueError("provenance.prereg must name the frozen preregistration")
    filename = tag if tag.endswith(".md") else f"{tag}.md"
    path = root / "prereg" / filename
    if not path.is_file():
        raise FileNotFoundError(f"no frozen preregistration for {tag!r}: {path}")
    value = hashlib.sha256(path.read_bytes()).hexdigest()
    for witness in (path.with_name(path.name + ".sha256"), path.with_suffix(".sha256")):
        if not witness.is_file():
            continue
        recorded = witness.read_text(encoding="utf-8").strip().split()
        if not recorded or recorded[0] != value:
            raise ValueError(
                f"{witness.name} disagrees with the frozen prereg {filename}: "
                "the protocol changed after it was frozen"
            )
        break
    return value, _relative(path, root)


def _load_nq_split(processed_dir: Path, split_name: str, ids: list[str]) -> SquadSplit:
    """Select frozen NQ-open IDs from the prepared questions and wiki corpus.

    ``ids`` comes only from ``data/splits/replacement_nq.json`` via
    :func:`_load_frame`. Question text and gold come from the questions parquet;
    passage IDs, text and titles come from the pinned 1M-passage parquet. The
    corpus is sorted by passage ID so BM25 ties break deterministically.
    """
    import pandas as pd

    questions_path = processed_dir / NQ_QUESTIONS_FILE
    corpus_path = processed_dir / NQ_CORPUS_FILE
    for path in (questions_path, corpus_path):
        if not path.is_file():
            raise FileNotFoundError(f"prepared file not found: {path}")

    questions = pd.read_parquet(questions_path)
    missing_columns = [column for column in ("qid", "question", "gold") if column not in questions]
    if missing_columns:
        raise ValueError(f"{questions_path}: missing columns {missing_columns}")
    questions = questions.assign(qid=questions["qid"].astype(str))
    if not questions["qid"].is_unique:
        raise ValueError(f"{questions_path}: duplicate qids")
    available = set(questions["qid"])
    missing = [qid for qid in ids if qid not in available]
    if missing:
        raise ValueError(
            f"{questions_path}: {len(missing)} replacement frame IDs are missing "
            f"(first: {missing[:5]}); prepare the full frame before this sweep"
        )
    ordered = questions.set_index("qid").loc[ids].reset_index()
    for column, default in NQ_QUESTION_DEFAULTS.items():
        ordered[column] = ordered[column].fillna(default) if column in ordered else default

    corpus = pd.read_parquet(corpus_path)
    missing_columns = [column for column in ("id", "text", "title") if column not in corpus]
    if missing_columns:
        raise ValueError(f"{corpus_path}: missing columns {missing_columns}")
    corpus = corpus.assign(
        passage_id=corpus["id"].astype(str),
        context_id=NQ_CORPUS_CONTEXT_ID,
    )
    if not corpus["passage_id"].is_unique:
        raise ValueError(f"{corpus_path}: duplicate passage IDs")
    corpus = corpus.sort_values("passage_id").reset_index(drop=True)
    return SquadSplit(name=split_name, ids=tuple(ids), questions=ordered, corpus=corpus)


def _load_split(
    processed_dir: Path,
    dataset: str,
    split_name: str,
    ids: list[str],
) -> SquadSplit:
    """Select the replacement IDs from the matching processed parquet files."""
    if dataset == "nq_open":
        return _load_nq_split(processed_dir, split_name, ids)
    if dataset not in {"squad", "hotpot"}:
        raise ValueError(f"unsupported dataset: {dataset!r}")

    import pandas as pd

    if dataset == "hotpot":
        questions_path = processed_dir / "hotpot_questions.parquet"
        corpus_path = processed_dir / "hotpot_corpus.parquet"
        corpus_columns = ("passage_id", "qid", "text")
    else:
        questions_name = (
            "squad_train_questions.parquet"
            if split_name in SQUAD_TRAIN_SPLITS
            else "squad_questions.parquet"
        )
        questions_path = processed_dir / questions_name
        corpus_path = processed_dir / "squad_corpus.parquet"
        corpus_columns = ("passage_id", "text")
    for path in (questions_path, corpus_path):
        if not path.is_file():
            raise FileNotFoundError(f"prepared file not found: {path}")

    questions = pd.read_parquet(questions_path)
    missing_columns = [column for column in ("qid", "question", "gold") if column not in questions]
    if missing_columns:
        raise ValueError(f"{questions_path}: missing columns {missing_columns}")
    questions = questions.assign(qid=questions["qid"].astype(str))
    if not questions["qid"].is_unique:
        raise ValueError(f"{questions_path}: duplicate qids")
    available = set(questions["qid"])
    missing = [qid for qid in ids if qid not in available]
    if missing:
        raise ValueError(
            f"{questions_path}: {len(missing)} replacement frame IDs are missing "
            f"(first: {missing[:5]}); prepare the full frame before this sweep"
        )
    ordered = questions.set_index("qid").loc[ids].reset_index()

    corpus = pd.read_parquet(corpus_path)
    missing_columns = [column for column in corpus_columns if column not in corpus]
    if missing_columns:
        raise ValueError(f"{corpus_path}: missing columns {missing_columns}")
    if dataset == "hotpot":
        corpus = corpus[corpus["qid"].astype(str).isin(ids)]
        counts = corpus.groupby(corpus["qid"].astype(str)).size()
        short = [qid for qid in ids if int(counts.get(qid, 0)) == 0]
        if short:
            raise ValueError(f"{corpus_path}: no passages for replacement IDs (first: {short[:5]})")
    corpus = corpus.sort_values("passage_id").reset_index(drop=True)
    return SquadSplit(name=split_name, ids=tuple(ids), questions=ordered, corpus=corpus)


def build_accuracy_index(
    config_path: Path,
    *,
    root: Path | None = None,
    processed_dir: Path | None = None,
    encoder: Callable[[Sequence[str]], Sequence[Sequence[float]]] | None = None,
    limit_questions: int | None = None,
    question_offset: int = 0,
) -> object:
    """Build a run's retrieval index before any GPU reader is loaded.

    The dense encoder runs on CPU and can take minutes over the fixed passage
    pool. Building it first avoids holding an idle vLLM engine on the shared H200
    slice while the host's idle-job policy is active. No weights are downloaded
    here: the caller injects the locally loaded encoder.
    """
    base = (root or REPO_ROOT).resolve()
    proc = Path(processed_dir or base / "data" / "processed")
    spec = resolve_run_config(config_path, root=base)
    config = spec.data
    ids, _, _ = _load_frame(base, config)
    stop = None if limit_questions is None else question_offset + limit_questions
    split = _load_split(
        proc,
        str(config.get("dataset", "")),
        str(config.get("id_split", "")),
        ids[question_offset:stop],
    )
    if str(config.get("phase", "")) == "P13":
        verify_index_pins(split.corpus, config)
    return build_index_for_config(split.corpus, config, encoder=encoder)


def _fresh_nonce(used: set[str], hex_chars: int) -> str:
    for _ in range(100):
        nonce = make_nonce(hex_chars)
        if nonce not in used:
            used.add(nonce)
            return nonce
    raise RuntimeError("could not generate a fresh nonce")


def _registry_row(
    spec: Any,
    config: dict[str, Any],
    raw_path: Path,
    root: Path,
    git_commit: str,
    prereg_hash: str,
    n_questions: int,
) -> dict[str, Any]:
    reader = config.get("reader", {})
    return {
        "run_id": spec.run_id,
        "timestamp_utc": _utc_now(),
        "phase": config.get("phase", ""),
        "dataset": config.get("dataset", ""),
        "reader": reader.get("model", ""),
        "retriever": config.get("retrieval", {}).get("backend", ""),
        "k_grid": [int(k) for k in config.get("k_grid", [])],
        "n_questions": n_questions,
        "seed": int(config.get("seed", 0)),
        "energy_sampler": "none",
        "status": "planned",
        "git_commit": git_commit,
        "config_path": _relative(spec.config_path, root),
        "config_sha256": spec.config_sha256,
        "prereg_sha256": prereg_hash,
        "model_digest": reader.get("revision", ""),
        "raw_csv": _relative(raw_path, root),
        "notes": (
            f"{config.get('phase', '')} accuracy-only sweep; no energy claim; "
            f"split={config.get('id_split', '')}"
        ),
        "hardware_condition": str(config.get("hardware_condition", "")),
        "population": str(config.get("population", "")),
        "started_utc": "",
        "finished_utc": "",
    }


def run_accuracy_sweep(
    config_path: Path,
    *,
    root: Path | None = None,
    processed_dir: Path | None = None,
    out_root: Path | None = None,
    registry_path: Path | None = None,
    reader: Reader | None = None,
    encoder: Callable[[Sequence[str]], Sequence[Sequence[float]]] | None = None,
    index: object | None = None,
    limit_questions: int | None = None,
    question_offset: int = 0,
    resume: bool = False,
    mark_completed: bool = True,
) -> Path:
    """Run one accuracy-only depth sweep and return its raw CSV path.

    No energy sample is taken and no power, temperature, latency or joule field
    is written. The reader must already be loaded by the caller. For the dense
    retrieval backend the caller must also inject a locally loaded ``encoder``;
    no weights are downloaded here. Invalid reader calls are recorded as rows
    with ``valid=0`` rather than retried silently.
    """
    _assert_no_energy_fields(ACCURACY_RAW_FIELDS)
    if reader is None:
        raise ValueError("an injected Reader is required; this runner never loads a model")
    if question_offset < 0:
        raise ValueError("question_offset must be non-negative")
    if limit_questions is not None and limit_questions <= 0:
        raise ValueError("limit_questions must be a positive integer when given")

    root = (root or REPO_ROOT).resolve()
    processed_dir = Path(processed_dir or root / "data" / "processed")
    out_root = Path(out_root or root / "runs")
    registry_path = Path(registry_path or root / "runs" / "registry.csv")

    spec = resolve_run_config(config_path, root=root)
    config = spec.data
    reader_config = _accuracy_config(config)
    ids, frame_source, frame_digest = _load_frame(root, config)
    stop = None if limit_questions is None else question_offset + limit_questions
    window_ids = ids[question_offset:stop]
    if not window_ids:
        raise ValueError("the requested question window is empty")
    split = _load_split(
        processed_dir,
        str(config.get("dataset", "")),
        str(config.get("id_split", "")),
        window_ids,
    )
    prereg_hash, prereg_source = _resolve_prereg(root, config)
    git_commit = _git_commit(root)

    k_grid = [int(k) for k in config["k_grid"]]
    if not k_grid or len(set(k_grid)) != len(k_grid):
        raise ValueError("k_grid must be non-empty and free of duplicates")
    seed = int(config.get("seed", 0))
    nonce_hex_chars = int(config.get("energy", {}).get("nonce_hex_chars", 10))
    fsync_every = int(config.get("output", {}).get("fsync_every", 25))
    run_dir = out_root / spec.run_id
    raw_path = run_dir / str(config.get("output", {}).get("raw_csv", "raw.csv"))
    if raw_path.exists() and not resume:
        raise FileExistsError(f"{raw_path} already exists; use resume=True or a new run_id")
    if resume and not raw_path.is_file():
        raise FileNotFoundError(f"{raw_path} is required for a resumed run")
    completed = completed_keys(raw_path) if resume else set()
    prior_nonces: set[str] = set()
    if resume:
        with raw_path.open("r", encoding="utf-8", newline="") as handle:
            prior_nonces = {
                nonce_digest(row["nonce"]) for row in csv.DictReader(handle) if row.get("nonce")
            }
    if registry_path.is_file():
        existing = next(
            (row for row in read_registry(registry_path) if row["run_id"] == spec.run_id), None
        )
        if existing is not None and existing.get("status") in {"completed", "aborted"}:
            raise ValueError(f"{spec.run_id}: terminal run is immutable; use a new run id")
    # Build before any directory or registry write: a missing local encoder or a
    # mismatched index pin must leave no run artifacts behind.
    if str(config.get("phase", "")) == "P13":
        verify_index_pins(split.corpus, config)
    if index is None:
        index = build_index_for_config(split.corpus, config, encoder=encoder)
    run_dir.mkdir(parents=True, exist_ok=True)

    started = _utc_now()
    if registry_path.is_file() and any(
        row["run_id"] == spec.run_id for row in read_registry(registry_path)
    ):
        row = None
    else:
        row = _registry_row(spec, config, raw_path, root, git_commit, prereg_hash, len(window_ids))
        append_registry_row(registry_path, row)
    update_registry_status(registry_path, spec.run_id, "running", started_utc=started)

    questions = split.questions.set_index("qid")
    used_nonces: set[str] = set(prior_nonces)
    rows_written = 0
    invalid_rows = 0
    try:
        with raw_path.open("a" if resume else "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=ACCURACY_RAW_FIELDS, lineterminator="\n")
            if not resume:
                writer.writeheader()
            for question_order, qid in enumerate(window_ids):
                question = str(questions.at[qid, "question"])
                gold = str(questions.at[qid, "gold"])
                retrieved = index.search(qid, question, max(k_grid))
                depths = list(k_grid)
                random.Random(seed + question_order).shuffle(depths)
                for order_in_question, depth in enumerate(depths):
                    if (qid, depth) in completed:
                        continue
                    chosen = retrieved[:depth]
                    passages = [passage.text for passage in chosen]
                    passage_ids = "|".join(passage.passage_id for passage in chosen)
                    contained = int(bool(passages) and lenient_span_match(" ".join(passages), gold))
                    nonce = _fresh_nonce(used_nonces, nonce_hex_chars)
                    valid = 1
                    invalid_reason = ""
                    result = None
                    try:
                        result = reader.generate(question, passages, nonce)
                    except ReaderError:
                        valid = 0
                        invalid_reason = "reader_error"
                        invalid_rows += 1
                    prediction = result.text if result is not None else ""
                    writer.writerow(
                        {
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
                            "prompt_tokens": result.prompt_tokens if result else "",
                            "output_tokens": result.output_tokens if result else "",
                            "valid": valid,
                            "invalid_reason": invalid_reason,
                            "retrieved_passage_ids": passage_ids,
                            "gold_contained": contained,
                        }
                    )
                    rows_written = durable_append(handle, "", rows_written, fsync_every)
            handle.flush()
            os.fsync(handle.fileno())
        write_checkpoint(
            run_dir / "checkpoint.json",
            SessionCheckpoint(
                run_id=spec.run_id,
                config_sha256=spec.config_sha256,
                model_digest=str(reader_config.get("revision", "")),
                prereg_sha256=prereg_hash,
                host_id=platform.node(),
                git_commit=git_commit,
                row_count=rows_written + len(completed),
                raw_sha256=sha256_file(raw_path),
                resumed=resume,
                question_offset=question_offset,
                limit_questions=limit_questions,
                split_digest=frame_digest,
            ),
        )
    except BaseException as exc:
        with contextlib.suppress(Exception):
            update_registry_status(
                registry_path,
                spec.run_id,
                "aborted",
                notes=f"accuracy-only sweep interrupted: {exc}",
                finished_utc=_utc_now(),
            )
        raise

    finished = _utc_now()
    manifest = {
        "schema_version": 1,
        "run_id": spec.run_id,
        "phase": config.get("phase", ""),
        "dataset": config.get("dataset", ""),
        "id_split": config.get("id_split", ""),
        "frame_source": frame_source,
        "frame_digest": frame_digest,
        "frame_window_digest": digest(window_ids),
        "question_offset": question_offset,
        "limit_questions": limit_questions,
        "k_grid": k_grid,
        "n_questions": len(window_ids),
        "seed": seed,
        "started_utc": started,
        "finished_utc": finished,
        "config_path": _relative(spec.config_path, root),
        "config_sha256": spec.config_sha256,
        "prereg_sha256": prereg_hash,
        "prereg_source": prereg_source,
        "model_repo": reader_config.get("model", ""),
        "model_revision": reader_config.get("revision", ""),
        "engine": str(config.get("provenance", {}).get("engine", reader_config.get("backend", ""))),
        "engine_version": reader_config.get("engine_version", ""),
        "batch_size": int(reader_config["batch_size"]),
        "max_num_seqs": int(reader_config.get("max_num_seqs", reader_config["batch_size"])),
        "num_ctx": int(reader_config.get("num_ctx", 4096)),
        "temperature": float(reader_config.get("temperature", 0.0)),
        "enable_thinking": bool(reader_config.get("enable_thinking", False)),
        "hardware_condition": str(config.get("hardware_condition", "")),
        "population": str(config.get("population", "")),
        "energy_claim": False,
        "energy_sampler": "none",
        "mark_completed": mark_completed,
        "resumed": resume,
        "scoring": {
            "primary": "normalized_em",
            "secondary": ("lenient_span", "token_f1"),
        },
        "retrieval_backend": str(config.get("retrieval", {}).get("backend", "bm25")),
        "retrieval_scope": index.scope,
        "nonce_hex_chars": nonce_hex_chars,
        "git_commit": git_commit,
        "sources": [_relative(path, root) for path in spec.sources],
        "counts": {
            "rows": rows_written + len(completed),
            "questions": len(window_ids),
            "depths": len(k_grid),
            "corpus_passages": len(split.corpus),
            "invalid_rows": invalid_rows,
        },
        "invalid_rows": invalid_rows,
        "environment": {
            "python": sys.version.split()[0],
            "executable": sys.executable,
            "platform": platform.platform(),
        },
    }
    if manifest["retrieval_backend"] == "dense":
        retrieval = config["retrieval"]
        manifest["retrieval_encoder"] = {
            "repo": str(retrieval.get("encoder_repo", "")),
            "revision": str(retrieval.get("encoder_revision", "")),
            "dimensions": int(retrieval.get("dimensions", 0)),
            "normalize": bool(retrieval.get("normalize", False)),
            "similarity": str(retrieval.get("similarity", "")),
            "query_instruction": str(retrieval.get("query_instruction", "")),
            "passage_instruction": str(retrieval.get("passage_instruction", "")),
            "index_sha256_declared": str(retrieval.get("index_sha256", "TBD")),
        }
    _write_json_atomic(run_dir / "manifest.json", manifest)
    update_registry_status(
        registry_path,
        spec.run_id,
        "completed" if mark_completed else "running",
        finished_utc=finished if mark_completed else None,
    )
    return raw_path
