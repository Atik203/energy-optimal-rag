"""49 - Advance P11B from a completed session 1 to session 2.

The script is intended to run unattended after session 1. It refuses to advance
unless both the session ledger and registry row are ``completed`` and every
required artefact exists. An aborted or inconsistent session is recorded and
never rerun. On success it updates the live Markdown evidence, commits and
pushes it, then launches session 2 with manual-lock attestation only.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
RUN1 = "squad_qwen4b_p11b_n1"
RUN2 = "squad_qwen4b_p11b_n2"
SESSION1 = ROOT / "runs" / RUN1
SESSION2 = ROOT / "runs" / RUN2
LEDGER1 = SESSION1 / "sessions" / "night-1" / "session.json"
MARKER = ROOT / "runs" / "p11b_session1_handoff.json"
PID2 = ROOT / "runs" / "p11b_session2.pid"
LOG2 = ROOT / "runs" / "p11b_session2.log"
REPORT = ROOT / "docs" / "P11B_SESSION1.md"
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


def missing_artifacts(run_dir: Path) -> list[str]:
    """List required session artefacts that are absent."""
    return [name for name in REQUIRED if not (run_dir / name).is_file()]


def sha256(path: Path) -> str:
    """Return a file SHA-256 digest."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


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


def start_session2() -> int:
    """Launch session 2 detached with manual-lock attestation only."""
    if (SESSION2 / "raw.csv").exists() or (SESSION2 / "sessions/night-2/session.json").exists():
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

    if (SESSION2 / "raw.csv").exists() or (SESSION2 / "sessions/night-2/session.json").exists():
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
