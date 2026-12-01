"""49 - Advance P11B from a completed session 1 to session 2.

The script is intended to run unattended after session 1. It refuses to advance
unless both the session ledger and registry row are ``completed`` and every
required artefact exists. An aborted or inconsistent session is recorded and
never rerun. On success it updates the live Markdown evidence, commits and
pushes it, re-verifies the terminal evidence and clean tree, runs the CPU-only
test/lint/format/config gates, then launches session 2 with manual-lock
attestation only.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rag_energy.config import resolve_run_config  # noqa: E402

RUN1 = "squad_qwen4b_p11b_n1"
RUN2 = "squad_qwen4b_p11b_n2"
SESSION1 = ROOT / "runs" / RUN1
SESSION2 = ROOT / "runs" / RUN2
LEDGER1 = SESSION1 / "sessions" / "night-1" / "session.json"
MARKER = ROOT / "runs" / "p11b_session1_handoff.json"
PID2 = ROOT / "runs" / "p11b_session2.pid"
LOG2 = ROOT / "runs" / "p11b_session2.log"
REPORT = ROOT / "docs" / "P11B_SESSION1.md"
CONFIG = ROOT / "configs" / "runs" / "p11b_squad_qwen4b.toml"
FRAME = ROOT / "data" / "splits" / "p11_fresh.json"
PREREG = ROOT / "prereg" / "prereg-p11b-v1.md"
FRAME_DIGEST = "541adda9d3310018d8c66e47e3d2aac97a179e56e7758e70828978a658ec5ef5"
PREREG_DIGEST = "ecddab85764337ad26894059229dbc2e3082e8c6dab39add07c063b64800b93a"
CONFIG_DIGEST = "568e2ed096b135a120084abfbdf1cf4a96db4a483526dbcf29b43886383d9636"
GATE_DEPTHS = [1, 2, 4, 8, 16, 32]
REQUIRED = (
    "raw.csv",
    "blocks-night-1.json",
    "repeat-night-1.json",
    "manifest.json",
    "context_map.json",
    "sessions/night-1/session.json",
)


def can_advance(ledger_status: str | None, registry_status: str | None) -> bool:
    """Only two independent completed records authorize the next session."""
    return ledger_status == "completed" and registry_status == "completed"


def ledger_gate_errors(ledger: dict[str, Any]) -> list[str]:
    """Re-check every session-1 gate and the manual-lock attestation."""
    errors: list[str] = []
    if ledger.get("status") != "completed":
        errors.append(f"ledger status is {ledger.get('status')!r}")
    if ledger.get("gates_evaluated") is not True:
        errors.append("ledger gates were not evaluated")
    idle = ledger.get("idle", {})
    for key in ("pre_cv", "post_cv"):
        value = idle.get(key)
        if not isinstance(value, (int, float)) or not math.isfinite(value) or value > 0.05:
            errors.append(f"idle {key} is {value!r}")
    drift = idle.get("drift")
    if not isinstance(drift, (int, float)) or not math.isfinite(drift) or drift >= 0.10:
        errors.append(f"idle drift is {drift!r}")
    blocks = ledger.get("blocks", {})
    if blocks.get("all_passed") is not True:
        errors.append("block calibration did not pass")
    if blocks.get("gate_depths") != GATE_DEPTHS:
        errors.append(f"block gate depths are {blocks.get('gate_depths')!r}")
    if ledger.get("repeat", {}).get("all_depths_passed") is not True:
        errors.append("repeat gate did not pass")
    quiet = ledger.get("quiet", {})
    if quiet.get("screen_locked") is not True:
        errors.append("screen lock was not attested")
    if quiet.get("lock_method") != "manual-attestation":
        errors.append(f"lock method is {quiet.get('lock_method')!r}")
    if quiet.get("manual_lock_attested") is not True:
        errors.append("manual lock attestation is missing")
    settle = quiet.get("settle_s")
    if not isinstance(settle, (int, float)) or settle < 30:
        errors.append(f"settle time is {settle!r}")
    return errors


def config_errors(config: dict[str, Any]) -> list[str]:
    """Re-check the frozen P11B run configuration before session 2."""
    expected: dict[str, Any] = {
        "phase": "P11B",
        "run_id": "squad_qwen4b_p11b",
        "dataset": "squad",
        "split": "dev",
        "n_questions": 5870,
        "k_grid": [0, 1, 2, 4, 8, 16, 32],
        "seed": 20261130,
        "id_split": "p11_fresh",
        "hardware_condition": "laptop-rtx3060-6gb",
        "population": "dev",
    }
    errors = [
        f"config {key} is {config.get(key)!r}"
        for key, value in expected.items()
        if config.get(key) != value
    ]
    energy = config.get("energy", {})
    for key, value in {
        "sampler": "nvml",
        "sample_interval_ms": 100,
        "idle_baseline_s": 60,
        "block_size": 200,
        "warmup_queries": 20,
        "nonce_hex_chars": 10,
        "idle_max_cv": 0.05,
        "post_query_tail_s": 0.3,
    }.items():
        if energy.get(key) != value:
            errors.append(f"config energy.{key} is {energy.get(key)!r}")
    gates = config.get("gates", {})
    if gates.get("repeat_depths") != [4, 32]:
        errors.append(f"config repeat depths are {gates.get('repeat_depths')!r}")
    if gates.get("k7_max_cv") != 0.15:
        errors.append(f"config repeat threshold is {gates.get('k7_max_cv')!r}")
    reader = config.get("reader", {})
    for key, value in {"model": "qwen3.5:4b", "num_ctx": 4096, "temperature": 0.0}.items():
        if reader.get(key) != value:
            errors.append(f"config reader.{key} is {reader.get(key)!r}")
    return errors


def update_roadmap(text: str, stamped: str) -> str:
    """Mark session 1 complete and leave session 2 unticked."""
    text = re.sub(
        r"\*\*P11 ❌ aborted twice; P11B .*?last updated [^\n]+",
        "**P11 ❌ aborted twice; P11B ⏳ session 1 completed / session 2 next "
        f"(D-042/D-043)** · last updated {stamped}",
        text,
        count=1,
    )
    text = re.sub(
        r"(\| \*\*P11B — confirmatory replication\*\* \| )[^|]+(\| \*\*G11-R\*\* \|)",
        r"\1⏳ session 1 completed; session 2 next\2",
        text,
        count=1,
    )
    text = re.sub(
        r"- \[[ x]\] Session 1: questions 1–1,957 \(13,699 rows\)[^\n]*",
        "- [x] Session 1: questions 1–1,957 (13,699 rows) — completed and verified",
        text,
        count=1,
    )
    return text


def update_readme(text: str) -> str:
    """Refresh the README programme-status paragraph."""
    paragraph = (
        "**Current programme status (2026-11-30):** P1 remains the first pre-specified "
        "negative. P11 was aborted twice for protocol/metrology reasons and supplies no "
        "confirmatory verdict. **P11B** is a new, separately frozen confirmatory replication "
        "(D-042; manual-lock procedure A-010/D-043) on the same 5,870-question frame. "
        "Session 1 is completed and verified; session 2 is next. The live plan and per-item "
        "status are in [`ROADMAP.md`](ROADMAP.md) §4."
    )
    return re.sub(
        r"\*\*Current programme status \([^\n]+\):\*\*.*?(?=\n\n)",
        paragraph,
        text,
        count=1,
        flags=re.S,
    )


def update_results(text: str, report_path: str) -> str:
    """Add a session-1 completion note without exposing accuracy outcomes."""
    heading = "## P11B session 1 — completed"
    if heading in text:
        return text
    note = (
        f"{heading}\n\n"
        "Session 1 completed with a terminal `completed` ledger and all required artefacts. "
        "The registered evidence is summarised in "
        f"[`{report_path}`]({report_path.removeprefix('docs/')}). "
        "No accuracy outcome is reported here; the frozen single analysis pass remains after "
        "session 3.\n\n"
    )
    return text.replace("## Claim boundary", note + "## Claim boundary", 1)


def update_changelog(text: str) -> str:
    """Add one Unreleased entry for the completed session."""
    entry = (
        "- **P11B session 1 completed** (2026-11-30): terminal ledger and registry row "
        "verified; all required artefacts exist. Session 2 is next, using manual-lock "
        "attestation (A-010/D-043).\n"
    )
    if "**P11B session 1 completed**" in text:
        return text
    return text.replace("### Added\n", "### Added\n" + entry, 1)


def read_json(path: Path) -> dict[str, Any]:
    """Read one JSON object."""
    return json.loads(path.read_text(encoding="utf-8"))


def registry_row(run_id: str) -> dict[str, str] | None:
    """Return the full registry row for a run id, if present."""
    path = ROOT / "runs" / "registry.csv"
    if not path.is_file():
        return None
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row.get("run_id") == run_id:
                return row
    return None


def registry_status(run_id: str) -> str | None:
    """Return the registered status for a run id, if present."""
    row = registry_row(run_id)
    return row.get("status") if row is not None else None


def raw_counts(path: Path) -> tuple[int, int]:
    """Return data-row and invalid-row counts without retaining raw text."""
    rows = 0
    invalid = 0
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            rows += 1
            value = str(row.get("valid", "")).strip().lower()
            if value in {"false", "0", "no"}:
                invalid += 1
    return rows, invalid


def raw_identity_errors(path: Path, expected_qids: list[str]) -> list[str]:
    """Verify the exact question-by-depth grid without reading outcomes."""
    expected_depths = [0, 1, 2, 4, 8, 16, 32]
    seen: dict[str, set[int]] = {}
    rows = 0
    invalid = 0
    errors: list[str] = []
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            rows += 1
            qid = str(row.get("question_id", ""))
            try:
                depth = int(row.get("k", ""))
            except ValueError:
                errors.append(f"invalid depth on raw row {rows}")
                continue
            seen.setdefault(qid, set()).add(depth)
            if str(row.get("valid", "")).strip().lower() in {"false", "0", "no"}:
                invalid += 1
    if rows != len(expected_qids) * len(expected_depths):
        errors.append(f"raw row count is {rows}")
    if invalid:
        errors.append(f"raw invalid rows are {invalid}")
    if set(seen) != set(expected_qids):
        errors.append("raw question IDs differ from the frozen session window")
    for qid in expected_qids:
        if seen.get(qid) != set(expected_depths):
            errors.append(f"raw depth grid is incomplete for {qid}")
    return errors


def prelaunch_commands() -> list[list[str]]:
    """Return the CPU-only verification commands required before session 2."""
    return [
        [sys.executable, "-m", "pytest", "-q"],
        [sys.executable, "-m", "ruff", "check", "--no-cache", "src", "scripts", "tests"],
        [
            sys.executable,
            "-m",
            "ruff",
            "format",
            "--check",
            "--no-cache",
            "src",
            "scripts",
            "tests",
        ],
        [sys.executable, "-m", "rag_energy.cli", "validate"],
    ]


def missing_artifacts(run_dir: Path) -> list[str]:
    """List required session artefacts that are absent."""
    return [name for name in REQUIRED if not (run_dir / name).is_file()]


def sha256(path: Path) -> str:
    """Return a file SHA-256 digest."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frame_digest(qids: list[str]) -> str:
    """Match the frozen frame digest: sorted unique IDs joined by newlines."""
    return hashlib.sha256("\n".join(sorted(set(qids))).encode("utf-8")).hexdigest()


def verify_session1(row: dict[str, str] | None, ledger: dict[str, Any]) -> list[str]:
    """Perform the full deterministic session-1 evidence check."""
    errors = ledger_gate_errors(ledger)
    errors.extend(missing_artifacts(SESSION1))
    if row is None:
        return [*errors, "registry row is missing"]
    expected_row = {
        "run_id": RUN1,
        "phase": "P11B",
        "dataset": "squad",
        "reader": "qwen3.5:4b",
        "retriever": "bm25",
        "k_grid": "0|1|2|4|8|16|32",
        "n_questions": "1957",
        "seed": "20261130",
        "energy_sampler": "nvml",
        "status": "completed",
        "config_path": "configs/runs/p11b_squad_qwen4b.toml",
        "raw_csv": f"runs/{RUN1}/raw.csv",
        "hardware_condition": "laptop-rtx3060-6gb",
        "population": "dev",
    }
    for key, value in expected_row.items():
        if row.get(key) != value:
            errors.append(f"registry {key} is {row.get(key)!r}")
    if not row.get("git_commit"):
        errors.append("registry git_commit is empty")
    if not row.get("started_utc") or not row.get("finished_utc"):
        errors.append("registry start/finish timestamps are incomplete")

    resolved = resolve_run_config(CONFIG, ROOT)
    config = resolved.data
    errors.extend(config_errors(config))
    if resolved.config_sha256 != CONFIG_DIGEST:
        errors.append("effective config hash differs from the frozen P11B config")
    if row.get("config_sha256") != CONFIG_DIGEST:
        errors.append("registry config hash differs from the frozen effective config")
    if row.get("prereg_sha256") != PREREG_DIGEST or sha256(PREREG) != PREREG_DIGEST:
        errors.append("P11B prereg hash mismatch")

    frame = read_json(FRAME).get("p11_fresh", {})
    qids = [str(item) for item in frame.get("qids", [])]
    if frame.get("n") != 5870 or len(qids) != 5870:
        errors.append("frozen frame does not contain 5,870 IDs")
    if frame_digest(qids) != FRAME_DIGEST or frame.get("digest") != FRAME_DIGEST:
        errors.append("frozen frame digest mismatch")
    expected_qids = qids[:1957]
    errors.extend(raw_identity_errors(SESSION1 / "raw.csv", expected_qids))

    manifest = read_json(SESSION1 / "manifest.json")
    expected_manifest = {
        "run_id": RUN1,
        "phase": "P11B",
        "n_questions": 1957,
        "seed": 20261130,
        "k_grid": [0, 1, 2, 4, 8, 16, 32],
        "session": "n1",
        "split_digest": FRAME_DIGEST,
        "hardware_condition": "laptop-rtx3060-6gb",
        "population": "dev",
        "config_sha256": row.get("config_sha256"),
        "prereg_sha256": PREREG_DIGEST,
        "git_commit": row.get("git_commit"),
    }
    for key, value in expected_manifest.items():
        if manifest.get(key) != value:
            errors.append(f"manifest {key} is {manifest.get(key)!r}")
    if manifest.get("counts") != {
        "rows": 13699,
        "questions": 1957,
        "depths": 7,
        "corpus_passages": manifest.get("counts", {}).get("corpus_passages"),
    }:
        errors.append(f"manifest counts are {manifest.get('counts')!r}")

    blocks = read_json(SESSION1 / "blocks-night-1.json")
    if blocks.get("run_id") != RUN1 or blocks.get("session") != "n1":
        errors.append("block artefact identity mismatch")
    if blocks.get("block_size") != 200 or sorted(blocks.get("block_order", [])) != [
        0,
        1,
        2,
        4,
        8,
        16,
        32,
    ]:
        errors.append("block size/order does not match the frozen design")
    if blocks.get("block_seed") != 20262139:
        errors.append(f"block seed is {blocks.get('block_seed')!r}")
    if blocks.get("question_ids") != expected_qids:
        errors.append("block question window differs from session 1")
    if blocks.get("all_passed") is not True or blocks.get("gate_depths") != GATE_DEPTHS:
        errors.append("block artefact gate mismatch")

    repeat = read_json(SESSION1 / "repeat-night-1.json")
    if repeat.get("run_id") != RUN1 or repeat.get("session") != "n1":
        errors.append("repeat artefact identity mismatch")
    if repeat.get("depths_measured") != [0, 4, 32] or repeat.get("gate_depths") != [4, 32]:
        errors.append("repeat depth/gate mismatch")
    if repeat.get("threshold") != 0.15 or repeat.get("all_depths_passed") is not True:
        errors.append("repeat threshold/result mismatch")
    for depth in (4, 32):
        cv = repeat.get("depths", {}).get(str(depth), {}).get("cv_max")
        if not isinstance(cv, (int, float)) or not math.isfinite(cv) or cv > 0.15:
            errors.append(f"repeat CV at k={depth} is {cv!r}")

    context_map = read_json(SESSION1 / "context_map.json")
    if context_map.get("n_questions") != 1957:
        errors.append("context map question count mismatch")
    mapped = [str(item.get("question_id")) for item in context_map.get("rows", [])]
    if mapped != expected_qids:
        errors.append("context map question window mismatch")
    return errors


def run_prelaunch_checks() -> list[str]:
    """Run the CPU-only test, lint, format and config gates."""
    errors: list[str] = []
    for command in prelaunch_commands():
        completed = subprocess.run(
            command,
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
            timeout=900,
        )
        if completed.returncode != 0:
            tail = (completed.stdout + completed.stderr)[-2000:]
            errors.append(f"prelaunch command failed: {' '.join(command)}\n{tail}")
    return errors


def session_report(ledger: dict[str, Any], rows: int, invalid: int, commit: str) -> str:
    """Render a metrology-only session completion record."""
    idle = ledger.get("idle", {})
    blocks = ledger.get("blocks", {})
    repeat = ledger.get("repeat", {})
    return (
        "# P11B session 1 — completed\n\n"
        f"- **Run ID:** `{RUN1}`\n"
        f"- **Producing commit:** `{commit}`\n"
        f"- **Status:** `completed`\n"
        f"- **Started UTC:** `{ledger.get('started_utc', '')}`\n"
        f"- **Finished UTC:** `{ledger.get('finished_utc', '')}`\n"
        f"- **Raw rows:** {rows}\n"
        f"- **Invalid rows:** {invalid}\n"
        f"- **Raw SHA-256:** `{sha256(SESSION1 / 'raw.csv')}`\n"
        f"- **Pre-idle CV:** {idle.get('pre_cv', '')}\n"
        f"- **Post-idle CV:** {idle.get('post_cv', '')}\n"
        f"- **Idle drift:** {idle.get('drift', '')}\n"
        f"- **Block calibration passed:** {blocks.get('all_passed', '')}\n"
        f"- **Repeat gate passed:** {repeat.get('all_passed', repeat.get('all_depths_passed', ''))}\n"
        "- **Lock method:** manual attestation; no automatic lock command\n\n"
        "All required session artefacts exist and the registry row is `completed`. "
        "No accuracy outcome is reported in this record. The single frozen P11B analysis "
        "remains scheduled after session 3.\n"
    )


def append_ledger() -> None:
    """Register the session-1 report in the artifact ledger."""
    path = ROOT / "artifacts" / "ledger.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    ids = [int(re.search(r"A-(\d+)", row["artifact_id"]).group(1)) for row in rows]
    artifact_id = f"A-{max(ids, default=0) + 1:04d}"
    created = datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    size = REPORT.stat().st_size
    with path.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            [
                artifact_id,
                RUN1,
                "document",
                "docs/P11B_SESSION1.md",
                sha256(REPORT),
                size,
                created,
                "CC-BY-4.0",
                "P11B session 1 terminal completion record; no accuracy outcome",
            ]
        )


def git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    """Run one Git command from the repository root."""
    return subprocess.run(
        ["git", *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=check,
    )


def commit_and_push() -> str:
    """Commit the handoff evidence, if changed, and push update."""
    expected = {
        "ROADMAP.md",
        "README.md",
        "docs/RESULTS.md",
        "docs/P11B_SESSION1.md",
        "CHANGELOG.md",
        "artifacts/ledger.csv",
        "runs/registry.csv",
    }
    porcelain = git("status", "--porcelain").stdout.splitlines()
    unexpected = []
    for line in porcelain:
        name = line[3:].strip().strip('"')
        if name not in expected:
            unexpected.append(name)
    if unexpected:
        raise RuntimeError(f"refusing to commit unrelated changes: {unexpected}")
    if porcelain:
        git(
            "add",
            "ROADMAP.md",
            "README.md",
            "docs/RESULTS.md",
            "docs/P11B_SESSION1.md",
            "CHANGELOG.md",
            "artifacts/ledger.csv",
            "runs/registry.csv",
        )
        git(
            "commit",
            "-m",
            "exp: close P11B session 1 and queue session 2",
            "-m",
            "Verified the terminal session-1 ledger, completed registry row and all required "
            "artefacts. Updated the live Markdown evidence without reporting accuracy outcomes. "
            "Session 2 remains unticked until its own terminal ledger exists.",
        )
    git("push", "origin", "update")
    return git("rev-parse", "HEAD").stdout.strip()


def session2_already_started() -> bool:
    """Detect any prior session-2 launch or artefact."""
    return (
        PID2.exists()
        or (SESSION2 / "raw.csv").exists()
        or (SESSION2 / "sessions/night-2/session.json").exists()
    )


def start_session2() -> int:
    """Launch session 2 detached with manual-lock attestation only."""
    if session2_already_started():
        raise RuntimeError("session 2 artefacts already exist; refusing a duplicate launch")
    command = [
        sys.executable,
        str(ROOT / "scripts" / "45_run_session.py"),
        "--config",
        "configs/runs/p11b_squad_qwen4b.toml",
        "--night",
        "2",
        "--limit",
        "1957",
        "--cooldown",
        "120",
        "--manual-lock",
        "--settle-s",
        "30",
    ]
    flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
    with LOG2.open("ab") as handle:
        process = subprocess.Popen(
            command,
            cwd=ROOT,
            stdout=handle,
            stderr=subprocess.STDOUT,
            creationflags=flags,
            close_fds=True,
        )
    PID2.write_text(f"{process.pid}\n", encoding="utf-8")
    return process.pid


def write_marker(payload: dict[str, Any]) -> None:
    """Write the one-shot handoff marker."""
    MARKER.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    """Run the one-shot handoff check."""
    argparse.ArgumentParser(description=__doc__).parse_args(argv)
    if MARKER.exists():
        print(f"HANDOFF ALREADY RECORDED: {MARKER}")
        return 0
    if not LEDGER1.is_file():
        print("WAITING: session 1 ledger is not terminal yet")
        return 0

    ledger = read_json(LEDGER1)
    ledger_status = str(ledger.get("status", ""))
    row = registry_row(RUN1)
    registered = row.get("status") if row is not None else None
    if not can_advance(ledger_status, registered):
        write_marker(
            {
                "status": "stopped",
                "ledger_status": ledger_status,
                "registry_status": registered,
                "session2_started": False,
                "recorded_utc": datetime.now(UTC).isoformat(),
            }
        )
        print(f"STOPPED: ledger={ledger_status!r}, registry={registered!r}; session 2 not started")
        return 2

    missing = missing_artifacts(SESSION1)
    if missing:
        write_marker(
            {
                "status": "stopped",
                "reason": "missing artefacts",
                "missing": missing,
                "session2_started": False,
                "recorded_utc": datetime.now(UTC).isoformat(),
            }
        )
        print(f"STOPPED: missing artefacts: {missing}")
        return 3

    if session2_already_started():
        write_marker(
            {
                "status": "already-started",
                "session2_started": True,
                "recorded_utc": datetime.now(UTC).isoformat(),
            }
        )
        print("SESSION 2 ALREADY STARTED: duplicate launch refused")
        return 0

    producing_commit = str((row or {}).get("git_commit", "")).strip()
    if not producing_commit:
        write_marker(
            {
                "status": "stopped",
                "reason": "registry row has no producing git commit",
                "session2_started": False,
                "recorded_utc": datetime.now(UTC).isoformat(),
            }
        )
        print("STOPPED: registry row has no producing git commit")
        return 4

    verification_errors = verify_session1(row, ledger)
    if verification_errors:
        write_marker(
            {
                "status": "stopped",
                "reason": "session 1 verification failed",
                "errors": verification_errors,
                "session2_started": False,
                "recorded_utc": datetime.now(UTC).isoformat(),
            }
        )
        print(f"STOPPED: session 1 verification failed: {verification_errors}")
        return 5

    rows, invalid = raw_counts(SESSION1 / "raw.csv")
    stamped = datetime.now(ZoneInfo("Asia/Dhaka")).strftime("%Y-%m-%d %H:%M")
    roadmap_path = ROOT / "ROADMAP.md"
    roadmap_path.write_text(
        update_roadmap(roadmap_path.read_text(encoding="utf-8"), stamped), encoding="utf-8"
    )
    readme_path = ROOT / "README.md"
    readme_path.write_text(update_readme(readme_path.read_text(encoding="utf-8")), encoding="utf-8")
    results_path = ROOT / "docs" / "RESULTS.md"
    results_path.write_text(
        update_results(results_path.read_text(encoding="utf-8"), "docs/P11B_SESSION1.md"),
        encoding="utf-8",
    )
    changelog_path = ROOT / "CHANGELOG.md"
    changelog_path.write_text(
        update_changelog(changelog_path.read_text(encoding="utf-8")), encoding="utf-8"
    )
    REPORT.write_text(
        session_report(ledger, rows, invalid, producing_commit),
        encoding="utf-8",
    )
    append_ledger()
    commit = commit_and_push()

    # Second gate: re-read terminal evidence after the documentation commit,
    # require a clean tree, then run the CPU-only preflight suite. Session 2
    # cannot start if any check fails.
    final_row = registry_row(RUN1)
    final_ledger = read_json(LEDGER1)
    final_errors = verify_session1(final_row, final_ledger)
    if git("status", "--porcelain").stdout.strip():
        final_errors.append("working tree is not clean after handoff commit")
    final_errors.extend(run_prelaunch_checks())
    if final_errors:
        write_marker(
            {
                "status": "stopped",
                "reason": "second verification failed",
                "errors": final_errors,
                "session2_started": False,
                "handoff_commit": commit,
                "recorded_utc": datetime.now(UTC).isoformat(),
            }
        )
        print(f"STOPPED: second verification failed: {final_errors}")
        return 6

    pid = start_session2()
    write_marker(
        {
            "status": "started",
            "session1_status": "completed",
            "session2_pid": pid,
            "session2_log": str(LOG2),
            "handoff_commit": commit,
            "recorded_utc": datetime.now(UTC).isoformat(),
        }
    )
    print(f"SESSION 2 STARTED: pid={pid}, log={LOG2}, handoff_commit={commit}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
