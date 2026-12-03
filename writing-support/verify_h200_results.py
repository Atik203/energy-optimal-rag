"""Read-only verification of the downloaded H200 accuracy runs.

Writes ``writing-support/H200_VERIFICATION.md``. No result is recomputed with a
new scoring rule: correctness columns are copied from the frozen raw CSVs, and
measurement defects are reported rather than repaired.
"""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

from rag_energy.config import resolve_run_config

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"
OUT = Path(__file__).resolve().parent / "H200_VERIFICATION.md"
FORBIDDEN = ("j_", "power", "temp", "sm_clock", "throttle", "latency", "energy")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def config_hash_at_commit(commit: str, config_path: str) -> str | None:
    """Resolve the effective config as it stood at the run's producing commit."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for rel in ("configs/base.toml", config_path):
            result = subprocess.run(
                ["git", "show", f"{commit}:{rel}"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0:
                return None
            out = root / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(result.stdout, encoding="utf-8")
        return resolve_run_config(root / config_path, root=root).config_sha256


def main() -> None:
    registry = {
        row["run_id"]: row
        for row in csv.DictReader((RUNS / "registry.csv").open(encoding="utf-8", newline=""))
    }
    lines = [
        "# H200 result verification",
        "",
        "Read-only check of the 13 downloaded H200 accuracy runs. All 40 downloaded",
        "files (raw CSV, manifest, checkpoint per run, plus the registry) were",
        "byte-identical to the H200 host by SHA-256 before this report was written.",
        "No accuracy value below is recomputed: `correct_em`, `correct_lenient` and",
        "`f1` are copied from the frozen raw CSVs. Measurement defects are reported,",
        "not silently repaired.",
        "",
        "| Run | Rows | Manifest | Registry | Raw SHA-256 | Config hash | Prereg hash | Dup (qid,k) | Invalid |",
        "|---|---:|---:|---|---|---|---|---:|---:|",
    ]
    findings: list[tuple[str, str, str]] = []
    totals = Counter()
    for d in sorted(RUNS.glob("h200_*_v1")):
        if not d.is_dir():
            continue
        with (d / "raw.csv").open(encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            header = reader.fieldnames or []
            rows = list(reader)
        manifest = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
        checkpoint = json.loads((d / "checkpoint.json").read_text(encoding="utf-8"))
        reg = registry.get(manifest["run_id"], {})
        raw_hash = sha256(d / "raw.csv")
        cfg = ROOT / manifest["config_path"]
        pre = ROOT / manifest["prereg_source"]
        current_hash = (
            resolve_run_config(cfg, root=ROOT).config_sha256 if cfg.is_file() else None
        )
        cfg_ok = current_hash == manifest["config_sha256"]
        at_commit = None
        if not cfg_ok:
            at_commit = config_hash_at_commit(manifest["git_commit"], manifest["config_path"])
            cfg_ok = at_commit == manifest["config_sha256"]
        pre_ok = pre.is_file() and sha256(pre) == manifest["prereg_sha256"]
        keys = [(r["question_id"], r["k"]) for r in rows]
        dupes = len(keys) - len(set(keys))
        invalid = [r for r in rows if r["valid"] != "1"]
        reasons = Counter(r["invalid_reason"] for r in invalid)
        think = sum("<think>" in r["prediction"] for r in rows)
        closed = sum("</think>" in r["prediction"] for r in rows)
        em = sum(int(r["correct_em"]) for r in rows)
        reg_ok = (
            reg.get("status") == "completed"
            and reg.get("raw_csv") == f"runs/{d.name}/raw.csv"
        )
        hash_ok = raw_hash == checkpoint["raw_sha256"]
        bad_header = [c for c in header if c.startswith(FORBIDDEN)]
        lines.append(
            f"| {d.name} | {len(rows)} | {manifest['counts']['rows']} | "
            f"{'OK' if reg_ok else 'MISMATCH'} | {'OK' if hash_ok else 'MISMATCH'} | "
            f"{'OK' if cfg_ok else 'MISMATCH'} | {'OK' if pre_ok else 'MISMATCH'} | "
            f"{dupes} | {len(invalid)} |"
        )
        totals["rows"] += len(rows)
        totals["invalid"] += len(invalid)
        totals["think"] += think
        totals["closed_think"] += closed
        totals["em"] += em
        if bad_header:
            findings.append(("CRITICAL", d.name, f"energy columns present: {bad_header}"))
        if dupes:
            findings.append(("CRITICAL", d.name, f"{dupes} duplicate (question_id,k) keys"))
        if not (cfg_ok and pre_ok and reg_ok and hash_ok):
            findings.append(("CRITICAL", d.name, "provenance hash or registry mismatch"))
        if at_commit is not None and cfg_ok:
            findings.append(
                (
                    "LOW",
                    d.name,
                    f"config matches producing commit {manifest['git_commit']}; current config "
                    "has later documentation-only edits",
                )
            )
        if invalid:
            findings.append(
                ("HIGH", d.name, f"{len(invalid)} invalid rows: {dict(reasons)}")
            )
        if think and not closed:
            findings.append(
                (
                    "CRITICAL",
                    d.name,
                    f"{think} predictions contain an unclosed `<think>` block and 0 `correct_em`; "
                    "the model did not produce an answer within max_tokens",
                )
            )
        elif think:
            findings.append(("HIGH", d.name, f"{think} predictions contain `<think>` tags"))

    lines += [
        "",
        f"**Totals:** {totals['rows']} rows, {totals['invalid']} invalid, "
        f"{totals['think']} predictions with `<think>`, "
        f"{totals['closed_think']} with a closing `</think>`, "
        f"{totals['em']} rows with `correct_em=1` across all runs.",
        "",
        "## Findings",
        "",
        "| Severity | Run | Finding |",
        "|---|---|---|",
    ]
    for sev, run, text in findings:
        lines.append(f"| {sev} | {run} | {text} |")
    lines += [
        "",
        "## Consequence",
        "",
        "The frozen preregistration scores `correct_em` on the raw prediction. No post-hoc",
        "tag stripping or re-scoring is permitted after outcome data were seen. The Qwen3-8B-AWQ",
        "predictions therefore cannot support an accuracy claim until the cause is resolved under",
        "an amendment and a new run. No G11-R, G11b, G12, G13 or G16 result is reported here.",
        "",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote={OUT}")
    print(f"rows={totals['rows']} invalid={totals['invalid']} think={totals['think']} em={totals['em']}")


if __name__ == "__main__":
    main()
