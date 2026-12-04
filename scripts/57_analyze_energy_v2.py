"""57 - energy-v2 G11-R analysis.

The saving is the **block** ratio (blocks.depths[k].block_energy_j / correct),
not the sweep ratio. Accuracy uses a context-clustered one-sided bootstrap.
The script fails closed: no gate is reported unless the session is completed
with the exact frame, 13,140 valid rows, both depths per question and all
metrology gates passed. It records the config/prereg/raw/git hashes.
"""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from rag_energy.config import load_toml
from rag_energy.data.frames import digest
from rag_energy.prereg import prereg_sha256, verify_sidecar
from rag_energy.runner import load_run_spec

ROOT = Path(__file__).resolve().parents[1]
RUN_ID = "energy_3060_6570_qwen8b_v1_n1"
RUN = ROOT / "runs" / RUN_ID
CONFIG = ROOT / "configs" / "runs" / "energy_3060_6570_qwen8b_v1.toml"
OUT = ROOT / "paper" / "analysis" / "energy_v2.json"
B = 10_000


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _context_map() -> dict[str, str]:
    q = pd.read_parquet(ROOT / "data" / "processed" / "squad_questions.parquet")
    return dict(zip(q["qid"].astype(str), q["context_id"].astype(str), strict=False))


def _block_e(blocks: dict, k: int) -> tuple[float, int, float] | None:
    for depth in blocks.get("depths", []):
        if int(depth["k"]) != k:
            continue
        correct = int(depth["correct"])
        if correct <= 0:
            return None
        j = float(depth["block_energy_j"])
        return j, correct, j / correct
    return None


def _segment_saving(blocks: dict, seed: int) -> tuple[float | None, list[float | None]]:
    segs = {
        int(d["k"]): d.get("segments", [])
        for d in blocks.get("depths", [])
        if int(d["k"]) in (4, 32)
    }
    if not segs.get(4) or not segs.get(32):
        return None, [None, None]
    s4 = np.array([s["energy_j"] for s in segs[4]], float)
    c4 = np.array([s["correct"] for s in segs[4]], float)
    s32 = np.array([s["energy_j"] for s in segs[32]], float)
    c32 = np.array([s["correct"] for s in segs[32]], float)
    if len(s4) != len(s32) or len(s4) == 0:
        return None, [None, None]
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(B):
        idx = rng.integers(0, len(s4), len(s4))
        vals.append(1 - (s4[idx].sum() / c4[idx].sum()) / (s32[idx].sum() / c32[idx].sum()))
    return float(np.mean(vals)), [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def main() -> int:
    cfg = load_toml(CONFIG)
    seed = int(cfg.get("seed", 20261201))
    expected_n = int(cfg["n_questions"])
    expected_rows = expected_n * len(cfg["k_grid"])
    frame_path = ROOT / "data" / "splits" / "energy_6570.json"
    frame = json.loads(frame_path.read_text(encoding="utf-8"))["energy_6570"]
    frame_qids = [str(qid) for qid in frame["qids"]]
    frame_ok = (
        len(frame_qids) == expected_n
        and len(set(frame_qids)) == expected_n
        and digest(frame_qids) == str(cfg["frame"]["digest"])
    )
    order_ok = hashlib.sha256("\n".join(frame_qids).encode()).hexdigest() == str(
        cfg["frame"]["order_sha256"]
    )

    raw = list(csv.DictReader((RUN / "raw.csv").open(encoding="utf-8")))
    blocks = json.loads((RUN / "blocks-night-1.json").read_text(encoding="utf-8"))
    repeat = json.loads((RUN / "repeat-night-1.json").read_text(encoding="utf-8"))
    session = json.loads(
        (RUN / "sessions" / "night-1" / "session.json").read_text(encoding="utf-8")
    )
    checkpoint_path = RUN / "checkpoint.json"
    checkpoint = (
        json.loads(checkpoint_path.read_text(encoding="utf-8")) if checkpoint_path.is_file() else {}
    )
    config_hash = _sha(CONFIG)
    # The checkpoint/registry hash the resolved (merged) config; session.json hashes
    # the config file bytes. Both are checked against their own definition.
    spec_hash = load_run_spec(CONFIG, root=ROOT).config_sha256
    prereg_hash = prereg_sha256(ROOT, "ENERGY")
    raw_hash = _sha(RUN / "raw.csv")
    try:
        witness = verify_sidecar(ROOT, "ENERGY")
    except Exception:
        witness = None
    launch_path = ROOT / "configs" / "runs" / "energy_3060_6570_qwen8b_v1.launch.json"
    launch = json.loads(launch_path.read_text(encoding="utf-8")) if launch_path.is_file() else {}
    artifacts_path = RUN / "artifacts.json"
    artifacts = (
        json.loads(artifacts_path.read_text(encoding="utf-8")) if artifacts_path.is_file() else {}
    )
    registry_status = ""
    registry_row: dict[str, str] = {}
    registry_path = ROOT / "runs" / "registry.csv"
    if registry_path.is_file():
        for row in csv.DictReader(registry_path.open(encoding="utf-8")):
            if row.get("run_id") == RUN_ID:
                registry_status = row.get("status", "")
                registry_row = row
                break
    registry_row_sha = hashlib.sha256(
        json.dumps(registry_row, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
            "utf-8"
        )
    ).hexdigest()
    artifacts_ok = bool(
        artifacts
        and checkpoint.get("artifacts_sha256") == _sha(artifacts_path)
        and artifacts.get("schema_version") == 1
        and artifacts.get("run_id") == RUN_ID
        and artifacts.get("raw_csv") == raw_hash
        and artifacts.get("blocks_json") == _sha(RUN / "blocks-night-1.json")
        and artifacts.get("repeat_json") == _sha(RUN / "repeat-night-1.json")
        and artifacts.get("session_json") == _sha(RUN / "sessions" / "night-1" / "session.json")
        and artifacts.get("config") == config_hash
        and artifacts.get("prereg") == prereg_hash
        and artifacts.get("registry_row_sha256") == registry_row_sha
    )
    run_commit = str(checkpoint.get("git_commit") or "")
    launch_commit = str(launch.get("commit") or "")
    commit_ok = bool(
        run_commit
        and launch_commit
        and (
            run_commit == launch_commit
            or (len(run_commit) >= 7 and launch_commit.startswith(run_commit))
        )
    )
    identity_ok = bool(
        launch
        and launch.get("run_id") == RUN_ID
        and commit_ok
        and checkpoint.get("model_digest") == str(cfg["reader"]["revision"])
        and checkpoint.get("split_digest") == str(cfg["frame"]["digest"])
        and checkpoint.get("host_id")
    )
    hardware = session.get("hardware", {})
    hardware_ok = bool(
        hardware
        and hardware.get("commit") == launch.get("commit")
        and hardware.get("cuda_visible_devices") == "0"
        and hardware.get("display_active") == "Disabled"
        and int(hardware.get("gpu_count_physical") or 0) == 2
        and hardware.get("gpu") == "NVIDIA GeForce RTX 3060"
    )
    checkpoint_ok = bool(
        checkpoint.get("config_sha256") == spec_hash
        and checkpoint.get("prereg_sha256") == prereg_hash
        and checkpoint.get("raw_sha256") == raw_hash
        and int(checkpoint.get("row_count", -1)) == len(raw)
        and session.get("config_sha256") == config_hash
        and witness == prereg_hash
    )
    valid = [r for r in raw if r.get("valid") == "1"]
    raw_gate_passed = bool(session.get("raw_gate", {}).get("passed"))

    by_q: dict[str, dict[int, int]] = {}
    for r in valid:
        by_q.setdefault(r["question_id"], {})[int(r["k"])] = int(float(r["correct_em"]))
    complete_qids = [qid for qid, v in by_q.items() if 4 in v and 32 in v]
    ctx = _context_map()
    context_ok = (
        all(qid in ctx for qid in complete_qids) and len({ctx[qid] for qid in complete_qids}) > 1
    )
    grouped: dict[str, list[int]] = {}
    for qid in complete_qids:
        grouped.setdefault(ctx.get(qid, f"missing:{qid}"), []).append(by_q[qid][4] - by_q[qid][32])
    diffs_by_context = {key: np.array(vals, float) for key, vals in grouped.items()}
    context_ids = list(diffs_by_context)
    rng = np.random.default_rng(seed)
    boot = []
    for _ in range(B):
        chosen = rng.choice(len(context_ids), size=len(context_ids), replace=True)
        boot.append(np.concatenate([diffs_by_context[context_ids[i]] for i in chosen]).mean())
    boot = np.array(boot)
    accuracy = {
        "n_questions": len(complete_qids),
        "n_contexts": len(context_ids),
        "mean_pp": float(np.mean([by_q[q][4] - by_q[q][32] for q in complete_qids]) * 100),
        "ci95_pp": [float(np.percentile(boot, 2.5) * 100), float(np.percentile(boot, 97.5) * 100)],
        "one_sided_lower_pp": float(np.percentile(boot, 5) * 100),
    }

    e4 = _block_e(blocks, 4)
    e32 = _block_e(blocks, 32)
    sweep_e = {}
    for k in (4, 32):
        rows = [r for r in valid if int(r["k"]) == k]
        j = sum(float(r["j_gpu_calibrated"]) for r in rows)
        c = sum(int(float(r["correct_em"])) for r in rows)
        sweep_e[str(k)] = {"j": j, "correct": c, "e": j / c if c else None}
    saving = None if not (e4 and e32) else 1 - e4[2] / e32[2]
    seg_saving, seg_ci = _segment_saving(blocks, seed)

    repeat_cv = {k: v.get("cv_max") for k, v in repeat.get("depths", {}).items()}
    expected_map = {index: qid for index, qid in enumerate(frame_qids)}
    order_rows_ok = all(
        {int(r["question_order"]): r["question_id"] for r in valid if int(r["k"]) == k}
        == expected_map
        for k in (4, 32)
    )
    segment_ok = True
    for depth in blocks.get("depths", []):
        segments = depth.get("segments", [])
        if int(depth.get("segment_size", 0)) != 10:
            segment_ok = False
        if sum(int(s.get("n", 0)) for s in segments) != int(depth.get("n_queries", -1)):
            segment_ok = False
        if sum(int(s.get("correct", 0)) for s in segments) != int(depth.get("correct", -1)):
            segment_ok = False
        block_energy = float(depth.get("block_energy_j", 0.0))
        segment_energy = sum(float(s.get("energy_j", 0.0)) for s in segments)
        # Segment boundaries and per-segment rounding leave a sub-Joule tail;
        # require agreement to 0.1 % of the block energy (min 0.5 J).
        if abs(segment_energy - block_energy) > max(0.5, 0.001 * abs(block_energy)):
            segment_ok = False
    protocol_ok = bool(
        session.get("cooldown_s") == 120
        and session.get("quiet", {}).get("settle_s") == 300
        and blocks.get("block_warmup_queries") == 6
        and blocks.get("cooldown_s") == 120
        and repeat.get("repeat_warmup_queries") == 6
        and repeat.get("cooldown_s") == 120
        and sorted(int(d["k"]) for d in blocks.get("depths", [])) == [4, 32]
        and all(int(d.get("n_queries", 0)) == 400 for d in blocks.get("depths", []))
        and all(len(d.get("segments", [])) == 40 for d in blocks.get("depths", []))
        and sorted(int(k) for k in repeat.get("depths", {})) == [0, 4, 32]
        and all(
            int(d.get("n_blocks", 0)) == 4 and int(d.get("queries_per_block", 0)) == 30
            for d in repeat.get("depths", {}).values()
        )
        and sorted(int(k) for k in blocks.get("gate_depths", [])) == [4, 32]
        and sorted(int(k) for k in repeat.get("gate_depths", [])) == [4, 32]
    )
    claimable = bool(
        session.get("status") == "completed"
        and session.get("gates_evaluated") is True
        and len(raw) == expected_rows
        and len(valid) == expected_rows
        and len(complete_qids) == expected_n
        and len(by_q) == expected_n
        and frame_ok
        and order_ok
        and order_rows_ok
        and context_ok
        and checkpoint_ok
        and identity_ok
        and artifacts_ok
        and hardware_ok
        and protocol_ok
        and segment_ok
        and raw_gate_passed
        and registry_status == "completed"
        and set(by_q) == set(frame_qids)
        and blocks.get("all_passed") is True
        and repeat.get("all_depths_passed") is True
        and repeat.get("threshold") == 0.15
        and seg_ci[0] is not None
    )
    provenance_ok = bool(
        session.get("status") == "completed"
        and session.get("gates_evaluated") is True
        and len(raw) == expected_rows
        and len(valid) == expected_rows
        and len(complete_qids) == expected_n
        and len(by_q) == expected_n
        and frame_ok
        and order_ok
        and order_rows_ok
        and context_ok
        and checkpoint_ok
        and identity_ok
        and artifacts_ok
        and hardware_ok
        and protocol_ok
        and segment_ok
        and raw_gate_passed
        and registry_status == "completed"
        and set(by_q) == set(frame_qids)
    )
    accuracy_pass = claimable and accuracy["one_sided_lower_pp"] > -5.0
    saving_pass = claimable and saving is not None and saving >= 0.20

    payload = {
        "run_id": RUN_ID,
        "analysis_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "config_sha256": config_hash,
        "prereg_sha256": prereg_hash,
        "prereg_witness_sha256": witness,
        "manifest_sha256": _sha(ROOT / "data" / "manifest.json"),
        "git_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "run_git_commit": checkpoint.get("git_commit"),
        "raw_csv_sha256": raw_hash,
        "checkpoint_sha256": _sha(checkpoint_path) if checkpoint_path.is_file() else "",
        "status": session.get("status"),
        "gates_evaluated": session.get("gates_evaluated"),
        "rows": len(raw),
        "valid": len(valid),
        "complete_qids": len(complete_qids),
        "expected_rows": expected_rows,
        "frame_ok": frame_ok,
        "order_ok": order_ok,
        "order_rows_ok": order_rows_ok,
        "context_ok": context_ok,
        "checkpoint_ok": checkpoint_ok,
        "identity_ok": identity_ok,
        "artifacts_ok": artifacts_ok,
        "hardware_ok": hardware_ok,
        "protocol_ok": protocol_ok,
        "segment_ok": segment_ok,
        "raw_gate_passed": raw_gate_passed,
        "registry_status": registry_status,
        "provenance_ok": provenance_ok,
        "claimable": claimable,
        "idle": session.get("idle"),
        "blocks_all_passed": blocks.get("all_passed"),
        "block_e": {"4": e4[2] if e4 else None, "32": e32[2] if e32 else None},
        "sweep_e_diagnostic_only": sweep_e,
        "saving_block": saving,
        "saving_segment_bootstrap_mean": seg_saving,
        "saving_ci95": seg_ci,
        "repeat_cv": repeat_cv,
        "repeat_threshold": repeat.get("threshold"),
        "repeat_passed": repeat.get("all_depths_passed"),
        "accuracy": accuracy,
        "g11r_accuracy_pass": accuracy_pass,
        "g11r_saving_pass": saving_pass,
        "g11r_pass": bool(claimable and accuracy_pass and saving_pass),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0 if provenance_ok else 3


if __name__ == "__main__":
    raise SystemExit(main())
