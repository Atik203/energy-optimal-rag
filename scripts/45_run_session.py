"""45 - Run one measurement session (idle -> sweep -> blocks -> repeats).

One session is one night: its own idle baseline, its own sweep, its own warmed
blocks and its own repeat triplet, never integrated with another night.

Order is fixed by the frozen protocol: block calibration runs at the sweep's
thermal state, so the sweep comes first. The idle baseline is taken before
warm-up, and a second idle reading at the end checks drift.

Gates applied here (prereg-p11-v1; P11b narrows the repeat gate to k=4/32):
  idle pre  CV <= 0.05
  idle post CV <= 0.05 and |post - pre| / pre < 0.10
  blocks    all gated depths in [0.8, 1.4]  (k=0 measured, not gated)
  repeats   max CV <= 0.15 at the configured gate depths (P11b: k=4, 32)
A failed gate writes the ledger with status "aborted" and a reason; the run is
never edited afterwards.

Usage:
  python scripts/45_run_session.py --config configs/runs/p11_squad_qwen4b.toml \
      --night 1 --limit 1957 --cooldown 120
  python scripts/45_run_session.py --dry-run          # no GPU, 2 questions
  python scripts/45_run_session.py --config configs/runs/p11b_squad_qwen4b.toml \
      --night 1 --limit 1957 --cooldown 120 --manual-lock --settle-s 30
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from rag_energy.config import load_toml
from rag_energy.data.frames import digest
from rag_energy.data.loader import load_prepared_split
from rag_energy.energy.nvml_sampler import NvmlSampler
from rag_energy.registry import update_registry_status
from rag_energy.resume import read_checkpoint, write_checkpoint
from rag_energy.runner import (
    _default_reader,
    _measure_idle,
    run_block_calibration,
    run_depth_sweep,
    run_repeat_cv,
)

ROOT = Path(__file__).resolve().parents[1]
GATE_DEPTHS = (1, 2, 4, 8, 16, 32)
REPEAT_DEPTHS = (0, 4, 32)
IDLE_MAX_CV = 0.05
IDLE_MAX_DRIFT = 0.10
REPEAT_MAX_CV = 0.15


def _calibration_depths(config: dict[str, Any]) -> tuple[int, ...]:
    """Depths the block gate may use: only depths the sweep actually measured.

    The historical default is k=1..32 because P11 runs all seven depths. A run
    with a narrower grid (P14: k=4/32) cannot gate on depths it never measured,
    so its gate is the measured grid minus the k=0 diagnostic. A config may
    pin the gate explicitly with ``[gates] calibration_depths``.
    """
    gates = config.get("gates", {})
    if "calibration_depths" in gates:
        return tuple(int(k) for k in gates["calibration_depths"])
    measured = tuple(int(k) for k in config.get("k_grid", []) if int(k) != 0)
    return measured or GATE_DEPTHS


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _hardware_condition() -> dict[str, Any]:
    """The host's recorded GPU condition, sealed into ``session.json``.

    The setup record lives at ``/root/energy_setup.json`` and is not part of the
    repository. Copying its identity fields into the session ledger (which the
    artifact manifest hashes) binds the measured GPU, count, display state and
    setup commit to the claim.
    """
    path = Path("/root/energy_setup.json")
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    keys = (
        "commit",
        "gpu",
        "gpu_mem_mib",
        "gpu_count_physical",
        "cuda_visible_devices",
        "display_active",
        "cuda_version",
        "driver",
    )
    return {key: data.get(key) for key in keys}


class _DryReader:
    """Deterministic reader for the no-GPU path.

    A short sleep gives each query a non-empty wall-clock window, because block
    windows are recorded with ``time.monotonic()``.
    """

    name = "dry"

    def generate(self, question: str, passages: list[str], nonce: str):
        from rag_energy.readers.base import ReaderResult

        time.sleep(0.02)
        return ReaderResult(
            text="alpha",
            latency_s=0.02,
            prompt_tokens=8,
            output_tokens=1,
            load_s=0.0,
            prompt_eval_s=0.001,
            eval_s=0.001,
        )


class _DrySampler:
    """Constant-power sampler on the same clock the runner uses."""

    def __init__(self, interval_ms: int) -> None:
        self.interval_ms = interval_ms
        self._samples: list[Any] = []

    def start(self) -> None:
        from rag_energy.energy.nvml_sampler import PowerSample

        step = max(self.interval_ms / 1000.0, 0.002)
        base = time.monotonic()
        self._samples = [
            PowerSample(t_s=base, power_w=30.0),
            PowerSample(t_s=base + step, power_w=30.0),
        ]

    def stop(self):
        return self._samples


def _quiet_desktop(lock_screen: bool, settle_s: float) -> None:
    """Lock the workstation and let the desktop settle before an idle window.

    Display composition is GPU work. The 2026-11-29 P11 abort showed a post-idle
    CV of 0.416 when the desktop was active, so P11b makes this an explicit
    pre-run step rather than a hope.
    """
    if lock_screen:
        import ctypes

        if not ctypes.windll.user32.LockWorkStation():
            raise RuntimeError("LockWorkStation failed; the desktop is not confirmed locked")
    if settle_s > 0:
        time.sleep(settle_s)


def _gate_ledger(
    idle_pre: Any,
    idle_post: Any,
    blocks: dict[str, Any],
    repeat: dict[str, Any],
    *,
    repeat_gate_depths: tuple[int, ...] = REPEAT_DEPTHS,
    repeat_max_cv: float = REPEAT_MAX_CV,
) -> list[str]:
    reasons: list[str] = []
    if idle_pre.cv > IDLE_MAX_CV:
        reasons.append(f"idle pre CV {idle_pre.cv:.3f} > {IDLE_MAX_CV}")
    if idle_post.cv > IDLE_MAX_CV:
        reasons.append(f"idle post CV {idle_post.cv:.3f} > {IDLE_MAX_CV}")
    if idle_pre.mean_w > 0:
        drift = abs(idle_post.mean_w - idle_pre.mean_w) / idle_pre.mean_w
        if drift >= IDLE_MAX_DRIFT:
            reasons.append(f"idle drift {drift:.3f} >= {IDLE_MAX_DRIFT}")
    if not blocks.get("all_passed"):
        failed = [
            item["k"]
            for item in blocks.get("depths", [])
            if item["k"] in blocks.get("gate_depths", GATE_DEPTHS) and not item["passed"]
        ]
        reasons.append(f"calibration failed at k={failed}")
    for depth in repeat_gate_depths:
        entry = repeat.get("depths", {}).get(str(depth), {})
        cv = entry.get("cv_max")
        if not isinstance(cv, (int, float)) or cv > repeat_max_cv:
            reasons.append(f"repeat CV at k={depth} is {cv} > {repeat_max_cv}")
    return reasons


def _interruption_status(checkpoint_path: Path) -> str:
    """A durable checkpoint with rows means a recoverable interruption, not a gate abort."""
    if not checkpoint_path.is_file():
        return "aborted"
    return "interrupted" if read_checkpoint(checkpoint_path).row_count > 0 else "aborted"


def _guard_resume_paths(
    session_dir: Path,
    session_run_dir: Path,
    config_path: Path,
    args: argparse.Namespace,
    run_id: str | None = None,
) -> None:
    """Allow pre-existing session files only for a guarded, matching resume."""
    session_json = session_dir / "session.json"
    raw_csv = session_run_dir / "raw.csv"
    if not session_json.exists() and not raw_csv.exists():
        return
    if not getattr(args, "resume", False):
        raise SystemExit(
            f"{session_json if session_json.exists() else raw_csv} already exists; "
            "aborted/terminal sessions are immutable — use --resume with a checkpoint"
        )
    checkpoint_path = session_run_dir / "checkpoint.json"
    if not checkpoint_path.is_file():
        raise SystemExit(f"{checkpoint_path} missing; a resume requires a durable checkpoint")
    checkpoint = read_checkpoint(checkpoint_path)
    expected_run = run_id or f"{config_path.stem}_n{args.night}"
    if checkpoint.run_id != expected_run:
        raise SystemExit(f"checkpoint run_id {checkpoint.run_id!r} does not match {expected_run!r}")
    config_hash = hashlib.sha256(config_path.read_bytes()).hexdigest()
    if checkpoint.config_sha256 != config_hash:
        raise SystemExit("config hash changed since the checkpoint; a resumed run must keep it")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/runs/squad_qwen4b.toml")
    parser.add_argument("--night", type=int, default=1)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--offset", type=int, default=None)
    parser.add_argument("--cooldown", type=float, default=0.0)
    parser.add_argument("--out-root", default=None)
    parser.add_argument("--registry", default=None, help="registry CSV (default: repo runs/)")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--resume", action="store_true", help="resume from a matching checkpoint")
    parser.add_argument(
        "--downtime-s",
        type=float,
        default=None,
        help="disclosed downtime before a resumed session",
    )
    parser.add_argument(
        "--smoke", action="store_true", help="tiny isolated plumbing run; skips full-frame guards"
    )
    lock_group = parser.add_mutually_exclusive_group()
    lock_group.add_argument(
        "--lock-screen", action="store_true", help="lock Windows before each idle window"
    )
    lock_group.add_argument(
        "--manual-lock",
        action="store_true",
        help="attest that the operator locked Windows manually; do not issue a lock command",
    )
    parser.add_argument(
        "--settle-s", type=float, default=0.0, help="quiet settle time before each idle window"
    )
    args = parser.parse_args(argv)

    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = ROOT / config_path
    config = load_toml(config_path)
    gates = config.get("gates", {})
    measurement = config.get("measurement", {})
    repeat_gate_depths = tuple(int(d) for d in gates.get("repeat_depths", REPEAT_DEPTHS))
    repeat_depths = tuple(int(d) for d in measurement.get("repeat_depths", REPEAT_DEPTHS))
    repeat_max_cv = float(gates.get("k7_max_cv", REPEAT_MAX_CV))
    calibration_depths = _calibration_depths(config)
    run_id = str(config.get("run_id", "session"))
    out_root = Path(args.out_root) if args.out_root else ROOT / "runs"
    if (args.dry_run or args.smoke) and args.out_root is None:
        out_root = Path(tempfile.mkdtemp(prefix="p11_dry_"))
    session_dir = out_root / f"{run_id}_n{args.night}" / "sessions" / f"night-{args.night}"
    session_run_dir = out_root / f"{run_id}_n{args.night}"
    if not args.dry_run:
        _guard_resume_paths(
            session_dir,
            session_run_dir,
            config_path,
            args,
            run_id=f"{run_id}_n{args.night}",
        )
    session_dir.mkdir(parents=True, exist_ok=True)

    interval_ms = int(config.get("energy", {}).get("sample_interval_ms", 100))
    idle_seconds = float(config.get("energy", {}).get("idle_baseline_s", 60))
    if args.dry_run:
        idle_seconds = min(idle_seconds, 1.0)
        sampler_factory: Any = _DrySampler
        reader: Any = _DryReader()
        limit = args.limit or 2
    else:
        sampler_factory = NvmlSampler
        # One session owns one reader: the sweep, blocks and repeats must reuse
        # the same engine, whose lazy load happens on the sweep's first generate.
        # A fresh reader in each stage makes the first repeat call look like a
        # model reload (D-081/A-027).
        reader = _default_reader(config)
        limit = args.limit
        if args.smoke and limit is None:
            limit = 2

    if args.offset is None:
        offset = 0 if limit is None else max(0, (args.night - 1) * limit)
    else:
        offset = args.offset

    # One session owns one run id and one question window. The window is passed
    # explicitly to the block and repeat stages, which otherwise take the head of
    # the whole split and would measure another night's questions.
    session = f"n{args.night}"
    run_id = f"{run_id}_{session}"
    # One registry for the whole flow: the sweep and the terminal status must
    # write the same file, including when --out-root redirects run artefacts.
    registry_path = (
        Path(args.registry)
        if args.registry
        else out_root / "registry.csv"
        if args.dry_run or args.smoke
        else ROOT / "runs" / "registry.csv"
    )
    if args.dry_run or args.smoke:
        real_runs = (ROOT / "runs").resolve()
        if out_root.resolve().is_relative_to(real_runs) or registry_path.resolve().is_relative_to(
            real_runs
        ):
            raise SystemExit("dry-run/smoke must use temporary out-root and registry paths")
    session_root = ROOT if not args.dry_run else Path(config_path).parents[2]
    split = load_prepared_split(
        session_root / "data" / "processed",
        str(config.get("dataset", "squad")),
        str(config.get("id_split", "")),
        limit=None if offset else limit,
    )
    stop = None if limit is None else offset + limit
    window = [str(qid) for qid in split.questions.iloc[offset:stop]["qid"].tolist()]
    if not window:
        raise SystemExit(f"night {args.night}: empty question window at offset {offset}")

    # A smoke is plumbing-only (A-030/D-085): shrink the repeat block to the
    # tiny window and do not evaluate statistical gates on two questions.
    smoke_repeat_queries = (
        min(int(measurement.get("repeat_queries_per_block", 20)), len(window))
        if args.smoke or args.dry_run
        else None
    )

    phase = str(config.get("phase", "")).upper()
    if not args.dry_run and not args.smoke and phase in {"P11", "P11B"}:
        if args.night not in {1, 2, 3}:
            raise SystemExit(f"{phase} has exactly three sessions: --night must be 1, 2 or 3")
        if limit != 1957:
            raise SystemExit(f"{phase} sessions use --limit 1957; night 3 will hold 1,956")
        if offset != (args.night - 1) * 1957:
            raise SystemExit(f"{phase} offset must be (night-1)*1957")
        if args.cooldown != 120:
            raise SystemExit(f"{phase} requires --cooldown 120")
        if int(config.get("energy", {}).get("block_size", 200)) != 200:
            raise SystemExit(f"{phase} requires 200 questions per block")
        if phase == "P11B":
            if str(config.get("run_id")) != "squad_qwen4b_p11b":
                raise SystemExit("P11B requires run_id=squad_qwen4b_p11b")
            if str(config.get("id_split")) != "p11_fresh":
                raise SystemExit("P11B requires id_split=p11_fresh")
            frame_path = ROOT / "data" / "splits" / "p11_fresh.json"
            frame = json.loads(frame_path.read_text(encoding="utf-8"))["p11_fresh"]
            if frame.get("n") != 5870 or len(frame.get("qids", [])) != 5870:
                raise SystemExit("P11B frame must contain exactly 5,870 IDs")
            computed_digest = digest(frame.get("qids", []))
            if (
                computed_digest
                != ("541adda9d3310018d8c66e47e3d2aac97a179e56e7758e70828978a658ec5ef5")
                or frame.get("digest") != computed_digest
            ):
                raise SystemExit("P11B frame IDs do not match the frozen prereg digest")
            if window != frame["qids"][offset : offset + limit]:
                raise SystemExit("P11B session window differs from the frozen frame slice")
            if not args.lock_screen and not args.manual_lock:
                raise SystemExit("P11B requires --lock-screen or --manual-lock")
            if args.settle_s < 30:
                raise SystemExit("P11B requires --settle-s 30 or more")
            if repeat_gate_depths != (4, 32):
                raise SystemExit("P11B repeat gate must be exactly k=4 and k=32")
            if repeat_max_cv != 0.15:
                raise SystemExit("P11B repeat CV threshold must be exactly 0.15")

    # P14 has one frozen host, one frame and one depth contract. Refuse a direct
    # invocation with another night/window/cooldown instead of registering a row
    # that the prereg cannot analyse.
    if not args.dry_run and not args.smoke and phase == "P14":
        if args.night != 1:
            raise SystemExit("P14 has exactly one session: --night must be 1")
        if limit != 500 or offset != 0:
            raise SystemExit("P14 uses --limit 500 at offset 0")
        if args.cooldown != 120:
            raise SystemExit("P14 requires --cooldown 120")
        if not args.manual_lock:
            raise SystemExit("P14 requires --manual-lock")
        if args.settle_s < 30:
            raise SystemExit("P14 requires --settle-s 30 or more")
        if int(config.get("n_questions", 0)) != 500:
            raise SystemExit("P14 requires n_questions=500")
        if [int(k) for k in config.get("k_grid", [])] != [4, 32]:
            raise SystemExit("P14 requires k_grid=[4,32]")
        if int(config.get("energy", {}).get("block_size", 0)) != 400:
            raise SystemExit("P14 requires block_size=400")
        if tuple(repeat_depths) != (0, 4, 32):
            raise SystemExit("P14 requires repeat_depths=[0,4,32]")
        if calibration_depths != (4, 32):
            raise SystemExit("P14 requires calibration_depths=[4,32]")
        if repeat_gate_depths != (4, 32):
            raise SystemExit("P14 requires repeat gate depths [4,32]")
        if repeat_max_cv != 0.15:
            raise SystemExit("P14 requires k7_max_cv=0.15")

    # energy-v2 has one fresh host, one frame and one protocol fix. Refuse a
    # direct invocation that would silently change the cooldown, warmups or
    # depth contract.
    if not args.dry_run and not args.smoke and phase == "ENERGY":
        if args.night != 1:
            raise SystemExit("ENERGY has exactly one session: --night must be 1")
        if args.resume:
            raise SystemExit("ENERGY does not support resume; a new host is a new condition")
        if limit != 6570 or offset != 0:
            raise SystemExit("ENERGY uses --limit 6570 at offset 0")
        if args.cooldown != 120:
            raise SystemExit("ENERGY requires --cooldown 120")
        if not args.manual_lock:
            raise SystemExit("ENERGY requires --manual-lock")
        if args.settle_s < 300:
            raise SystemExit("ENERGY requires --settle-s 300 or more")
        if int(config.get("n_questions", 0)) != 6570:
            raise SystemExit("ENERGY requires n_questions=6570")
        if [int(k) for k in config.get("k_grid", [])] != [4, 32]:
            raise SystemExit("ENERGY requires k_grid=[4,32]")
        if int(config.get("energy", {}).get("block_size", 0)) != 400:
            raise SystemExit("ENERGY requires block_size=400")
        if int(config.get("energy", {}).get("block_warmup_queries", 0)) != 6:
            raise SystemExit("ENERGY requires block_warmup_queries=6")
        if int(config.get("energy", {}).get("repeat_warmup_queries", 0)) != 6:
            raise SystemExit("ENERGY requires repeat_warmup_queries=6")
        if int(config.get("energy", {}).get("idle_baseline_s", 0)) != 120:
            raise SystemExit("ENERGY requires idle_baseline_s=120")
        if int(measurement.get("repeat_blocks", 0)) != 4:
            raise SystemExit("ENERGY requires repeat_blocks=4")
        if int(measurement.get("repeat_queries_per_block", 0)) != 30:
            raise SystemExit("ENERGY requires repeat_queries_per_block=30")
        if tuple(repeat_depths) != (0, 4, 32):
            raise SystemExit("ENERGY requires repeat_depths=[0,4,32]")
        if calibration_depths != (4, 32):
            raise SystemExit("ENERGY requires calibration_depths=[4,32]")
        if repeat_gate_depths != (4, 32):
            raise SystemExit("ENERGY requires repeat gate depths [4,32]")
        if repeat_max_cv != 0.15:
            raise SystemExit("ENERGY requires k7_max_cv=0.15")

    started = _now()
    if not args.dry_run:
        _quiet_desktop(args.lock_screen, args.settle_s)
    idle_pre = _measure_idle(sampler_factory, interval_ms, idle_seconds)
    if idle_pre.cv > IDLE_MAX_CV:
        ledger = {
            "status": "aborted",
            "stopped_reason": f"idle pre CV {idle_pre.cv:.3f} > {IDLE_MAX_CV}",
        }
        _write(session_dir / "session.json", ledger, started, config_path, args, run_id)
        print(ledger["stopped_reason"])
        return 1

    # The dry sampler reports a constant power, so idle subtraction would cancel
    # the integral; the dry path therefore subtracts nothing.
    sweep_idle = 0.0 if args.dry_run else idle_pre.mean_w
    try:
        sweep = run_depth_sweep(
            config_path,
            root=ROOT if not args.dry_run else Path(config_path).parents[2],
            out_root=out_root,
            reader=reader,
            sampler_factory=sampler_factory,
            idle_power_w=sweep_idle,
            limit_questions=limit,
            question_offset=offset,
            registry_path=registry_path,
            session=session,
            mark_completed=args.dry_run,
            resume=args.resume,
            downtime_s=args.downtime_s,
        )
        blocks = run_block_calibration(
            config_path,
            root=ROOT if not args.dry_run else Path(config_path).parents[2],
            out_root=out_root,
            reader=reader,
            sampler_factory=sampler_factory,
            idle_power_w=sweep_idle,
            cooldown_s=args.cooldown,
            gate_depths=calibration_depths,
            questions_per_block=None
            if limit is None
            else min(
                int(config.get("energy", {}).get("block_size", 200)),
                int(limit),
            ),
            question_ids=window,
            session=session,
            blocks_name=f"blocks-night-{args.night}.json",
            require_nonterminal=not args.dry_run,
        )
        repeat = run_repeat_cv(
            config_path,
            root=ROOT if not args.dry_run else Path(config_path).parents[2],
            out_root=out_root,
            reader=reader,
            sampler_factory=sampler_factory,
            idle_power_w=sweep_idle,
            cooldown_s=args.cooldown,
            depths=repeat_depths,
            queries_per_block=smoke_repeat_queries,
            question_ids=window,
            session=session,
            repeat_name=f"repeat-night-{args.night}.json",
            gate_depths=repeat_gate_depths,
            require_nonterminal=not args.dry_run,
        )
        if not args.dry_run:
            _quiet_desktop(args.lock_screen, args.settle_s)
        idle_post = _measure_idle(sampler_factory, interval_ms, idle_seconds)
        blocks_payload = json.loads(blocks.read_text(encoding="utf-8"))
        repeat_payload = json.loads(repeat.read_text(encoding="utf-8"))

    except BaseException as exc:
        reason = f"session exception: {type(exc).__name__}: {exc}"
        status = _interruption_status(session_run_dir / "checkpoint.json")
        ledger = {
            "status": status,
            "stopped_reason": reason,
            "gates_evaluated": False,
        }
        _write(session_dir / "session.json", ledger, started, config_path, args, run_id)
        if not args.dry_run:
            update_registry_status(
                registry_path,
                run_id,
                "running" if status == "interrupted" else "aborted",
                notes=reason,
                finished_utc=None if status == "interrupted" else _now(),
            )
        raise
    # A dry run validates plumbing, not metrology: the synthetic sampler cannot
    # reproduce block-vs-sweep factors or repeat CV, so gates are not evaluated.
    reasons = (
        []
        if args.dry_run or args.smoke
        else _gate_ledger(
            idle_pre,
            idle_post,
            blocks_payload,
            repeat_payload,
            repeat_gate_depths=repeat_gate_depths,
            repeat_max_cv=repeat_max_cv,
        )
    )
    raw_gate = None
    if not args.dry_run and not args.smoke:
        # The in-session protocol gate must pass before the registry can be
        # written completed. It mirrors the pre-registered 6/6/120/300 and
        # 400/4x30 geometry; a wrong protocol is an abort, not a re-analysis.
        protocol_ok = bool(
            args.cooldown == 120
            and args.settle_s >= 300
            and int(config.get("energy", {}).get("block_warmup_queries", 0)) == 6
            and int(config.get("energy", {}).get("repeat_warmup_queries", 0)) == 6
            and int(config.get("energy", {}).get("idle_baseline_s", 0)) == 120
            and int(config.get("energy", {}).get("block_size", 0)) == 400
            and int(config.get("n_questions", 0)) == 6570
            and blocks_payload.get("block_warmup_queries") == 6
            and blocks_payload.get("cooldown_s") == 120
            and repeat_payload.get("repeat_warmup_queries") == 6
            and repeat_payload.get("cooldown_s") == 120
            and sorted(int(k) for k in blocks_payload.get("gate_depths", [])) == [4, 32]
            and sorted(int(k) for k in repeat_payload.get("gate_depths", [])) == [4, 32]
            and sorted(int(d.get("k", -1)) for d in blocks_payload.get("depths", [])) == [4, 32]
            and all(int(d.get("n_queries", 0)) == 400 for d in blocks_payload.get("depths", []))
            and sorted(int(k) for k in repeat_payload.get("depths", {})) == [0, 4, 32]
            and all(
                int(d.get("n_blocks", 0)) == 4 and int(d.get("queries_per_block", 0)) == 30
                for d in repeat_payload.get("depths", {}).values()
            )
        )
        if not protocol_ok:
            reasons.append("protocol gate: session geometry does not match energy-v2b")
        try:
            expected_rows = int(config.get("n_questions", 0)) * len(config["k_grid"])
            expected_keys = {(str(qid), int(k)) for qid in window for k in config["k_grid"]}
            raw_rows = list(csv.DictReader(sweep.open(encoding="utf-8", newline="")))
            keys = {(r["question_id"], int(r["k"])) for r in raw_rows}
            valid = all(r.get("valid", "1") == "1" for r in raw_rows)
            raw_ok = (
                len(raw_rows) == expected_rows
                and len(keys) == expected_rows
                and keys == expected_keys
                and valid
            )
            raw_gate = {
                "expected_rows": expected_rows,
                "rows": len(raw_rows),
                "unique_keys": len(keys),
                "all_valid": valid,
                "passed": raw_ok,
            }
            if not raw_ok:
                reasons.append(
                    f"raw gate: {len(raw_rows)} rows, {len(keys)} unique, "
                    f"expected {expected_rows}; all_valid={valid}"
                )
        except Exception as exc:
            raw_gate = {"passed": False, "error": f"{type(exc).__name__}: {exc}"}
            reasons.append(f"raw gate exception: {type(exc).__name__}: {exc}")

    ledger = {
        "status": "completed" if not reasons else "aborted",
        "stopped_reason": "; ".join(reasons),
        "gates_evaluated": not (args.dry_run or args.smoke),
        "raw_gate": raw_gate,
        "hardware": _hardware_condition(),
        "idle": {
            "pre_w": round(idle_pre.mean_w, 4),
            "pre_cv": round(idle_pre.cv, 4),
            "post_w": round(idle_post.mean_w, 4),
            "post_cv": round(idle_post.cv, 4),
            "drift": round(abs(idle_post.mean_w - idle_pre.mean_w) / idle_pre.mean_w, 4)
            if idle_pre.mean_w
            else None,
        },
        "sweep": {"path": str(sweep.relative_to(out_root)), "limit": limit},
        "blocks": {
            "path": str(blocks.relative_to(out_root)),
            "all_passed": blocks_payload.get("all_passed"),
            "gate_depths": blocks_payload.get("gate_depths"),
        },
        "repeat": {
            "path": str(repeat.relative_to(out_root)),
            "all_depths_passed": repeat_payload.get("all_depths_passed"),
        },
    }
    _write(session_dir / "session.json", ledger, started, config_path, args, run_id)
    if not args.dry_run:
        # The registry is the analysis gate, so the session's verdict must reach
        # it; otherwise a failed calibration still looks like a completed run.
        update_registry_status(
            registry_path,
            f"{config.get('run_id', 'session')}_{session}",
            ledger["status"],
            notes=ledger["stopped_reason"] or f"session {session} gates passed",
            finished_utc=_now(),
        )
        _write_artifacts(
            session_run_dir,
            registry_path,
            run_id,
            sweep,
            blocks,
            repeat,
            session_dir / "session.json",
            config_path,
        )
    print(json.dumps({"status": ledger["status"], "reason": ledger["stopped_reason"]}))
    return 0 if ledger["status"] == "completed" else 1


def _write_artifacts(
    run_root: Path,
    registry_path: Path,
    run_id: str,
    sweep: Path,
    blocks: Path,
    repeat: Path,
    session_path: Path,
    config_path: Path,
) -> None:
    """Seal the run artifacts and bind the seal into the checkpoint.

    The raw CSV hash is not enough: a post-run edit to ``blocks``/``repeat``,
    ``session.json`` or the registry row could change the saving or turn an
    abort into a pass while the raw hash still matches. This manifest hashes
    every claim-bearing artifact, and the checkpoint stores the manifest hash,
    so editing both must also break the checkpoint binding.
    """
    registry_row: dict[str, str] = {}
    with registry_path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row.get("run_id") == run_id:
                registry_row = row
                break
    canonical = json.dumps(registry_row, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    prereg = ROOT / "prereg" / "prereg-energy-v2b.md"
    artifacts = {
        "schema_version": 1,
        "run_id": run_id,
        "raw_csv": _sha256(sweep),
        "blocks_json": _sha256(blocks),
        "repeat_json": _sha256(repeat),
        "session_json": _sha256(session_path),
        "config": _sha256(config_path),
        "prereg": _sha256(prereg) if prereg.is_file() else "",
        "registry_row_sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
    }
    artifacts_path = run_root / "artifacts.json"
    artifacts_path.write_text(
        json.dumps(artifacts, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    checkpoint_path = run_root / "checkpoint.json"
    if checkpoint_path.is_file():
        checkpoint = read_checkpoint(checkpoint_path)
        checkpoint.artifacts_sha256 = _sha256(artifacts_path)
        write_checkpoint(checkpoint_path, checkpoint)


def _write(
    path: Path,
    ledger: dict[str, Any],
    started: str,
    config_path: Path,
    args: argparse.Namespace,
    run_id: str,
) -> None:
    payload = {
        "schema_version": 1,
        "session_id": f"{run_id}-night-{args.night}",
        "night": args.night,
        "started_utc": started,
        "finished_utc": _now(),
        "dry_run": bool(args.dry_run),
        "resumed": bool(getattr(args, "resume", False)),
        "downtime_s": getattr(args, "downtime_s", None),
        "cooldown_s": args.cooldown,
        "quiet": {
            "screen_locked": bool((args.lock_screen or args.manual_lock) and not args.dry_run),
            "lock_method": "automatic"
            if args.lock_screen
            else "manual-attestation"
            if args.manual_lock
            else "none",
            "manual_lock_attested": bool(args.manual_lock),
            "settle_s": args.settle_s,
        },
        "config_path": str(config_path),
        "config_sha256": _sha256(config_path),
        **ledger,
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
