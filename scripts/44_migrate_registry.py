"""44 - Migrate runs/registry.csv to the Phase 11 schema.

Adds four columns and backfills the historical rows so that the tracked registry
still passes ``read_registry`` (which requires an exact header match).

  hardware_condition  "laptop-rtx3060-6gb" for every historical row
  population          dev / hotpot, inferred from the dataset column
  started_utc         copied from the run manifest when it is available locally
  finished_utc        idem

Idempotent: running it twice is a no-op. ``--check`` verifies without writing.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "runs" / "registry.csv"
FIELDS = (
    "run_id",
    "timestamp_utc",
    "phase",
    "dataset",
    "reader",
    "retriever",
    "k_grid",
    "n_questions",
    "seed",
    "energy_sampler",
    "status",
    "git_commit",
    "config_path",
    "config_sha256",
    "prereg_sha256",
    "model_digest",
    "raw_csv",
    "notes",
    "hardware_condition",
    "population",
    "started_utc",
    "finished_utc",
)


def _manifest_times(run_id: str) -> tuple[str, str]:
    manifest = ROOT / "runs" / run_id / "manifest.json"
    if not manifest.is_file():
        return "", ""
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return "", ""
    return str(data.get("started_utc", "")), str(data.get("finished_utc", ""))


def migrate() -> int:
    with REGISTRY.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        current = tuple(reader.fieldnames or ())
        rows = list(reader)

    if current == FIELDS:
        print("already migrated")
        return 0
    missing = [field for field in FIELDS if field not in current]
    unexpected = [field for field in current if field not in FIELDS]
    if unexpected or set(current) | set(missing) != set(FIELDS):
        raise SystemExit(f"unexpected schema: missing={missing} extra={unexpected}")

    for row in rows:
        started, finished = _manifest_times(row["run_id"])
        row.setdefault("hardware_condition", "laptop-rtx3060-6gb")
        row.setdefault("population", row.get("dataset", ""))
        row.setdefault("started_utc", started)
        row.setdefault("finished_utc", finished)

    temp = REGISTRY.with_suffix(".csv.tmp")
    with temp.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in FIELDS})
    temp.replace(REGISTRY)
    print(f"migrated {len(rows)} rows; added {missing}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    with REGISTRY.open("r", encoding="utf-8", newline="") as handle:
        header = tuple(csv.DictReader(handle).fieldnames or ())
    if args.check:
        ok = header == FIELDS
        print("check OK" if ok else f"check FAILED: header is {header}")
        return 0 if ok else 1
    return migrate()


if __name__ == "__main__":
    raise SystemExit(main())
