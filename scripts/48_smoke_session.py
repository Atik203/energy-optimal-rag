"""48 - End-to-end smoke of one tiny session on the real GPU.

Runs the actual session script with three questions, so every branch that
matters is exercised for real: idle baseline, 3 x 7 sweep, a 3-question block at
all seven depths, repeats at k=0/4/32, the dry-run-free registry write, the
per-session block/repeat files, and the manifest extras.

It writes into a temporary directory, never into runs/, so it cannot create a
registry row for the real study.

Usage:
  python scripts/48_smoke_session.py
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rag_energy.config import load_toml  # noqa: E402

SOURCE = ROOT / "configs" / "runs" / "p11_squad_qwen4b.toml"


def _smoke_config(dest: Path, source: Path) -> Path:
    text = source.read_text(encoding="utf-8")
    text = re.sub(r'^run_id = ".*"$', 'run_id = "squad_qwen4b_p11_smoke"', text, flags=re.M)
    text = re.sub(
        r"^grid_id = .*$",
        "# smoke: no named grid, the run file is self-contained",
        text,
        flags=re.M,
    )
    text = re.sub(r"^n_questions = .*$", "n_questions = 3", text, flags=re.M)
    text = re.sub(r"^block_size = .*$", "block_size = 3", text, flags=re.M)
    text = re.sub(r"^repeat_blocks = .*$", "repeat_blocks = 2", text, flags=re.M)
    text = re.sub(
        r"^repeat_queries_per_block = .*$", "repeat_queries_per_block = 2", text, flags=re.M
    )
    path = dest / "p11_smoke.toml"
    path.write_text(text, encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--cooldown", type=float, default=2.0)
    parser.add_argument("--config", default=str(SOURCE))
    lock_group = parser.add_mutually_exclusive_group()
    lock_group.add_argument("--lock-screen", action="store_true")
    lock_group.add_argument(
        "--manual-lock",
        action="store_true",
        help="attest that the operator locked the screen manually; do not issue a lock command",
    )
    parser.add_argument("--settle-s", type=float, default=0.0)
    parser.add_argument(
        "--allow-metrology-abort",
        action="store_true",
        help="tiny-sample gates may abort; plumbing can still pass explicitly",
    )
    args = parser.parse_args(argv)

    source_config = load_toml(Path(args.config))
    is_p11b = str(source_config.get("phase", "")).upper() == "P11B"
    with tempfile.TemporaryDirectory(prefix="p11_smoke_") as tmp:
        tmp_dir = Path(tmp)
        config = _smoke_config(tmp_dir, Path(args.config))
        out_root = tmp_dir / "runs"
        print(f"temp root {tmp_dir}")
        print(f"config    {config.name}  limit {args.limit}  cooldown {args.cooldown}s")

        completed = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "45_run_session.py"),
                "--config",
                str(config),
                "--night",
                "1",
                "--limit",
                str(args.limit),
                "--cooldown",
                str(args.cooldown),
                "--out-root",
                str(out_root),
                "--registry",
                str(out_root / "registry.csv"),
            ]
            + ["--smoke"]
            + (["--lock-screen"] if args.lock_screen else [])
            + (["--manual-lock"] if args.manual_lock else [])
            + (["--settle-s", str(args.settle_s)] if args.settle_s else []),
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        tail = (completed.stdout or "").strip().splitlines()[-1:] or [""]
        print(f"session exit {completed.returncode}: {tail[0]}")
        if completed.returncode != 0 and completed.stderr.strip():
            print(completed.stderr[-1800:])
        if completed.returncode not in (0, 1):
            return 1

        candidates = list(out_root.glob("*_n1"))
        if not candidates:
            # An idle-baseline abort happens before the sweep creates a row, so
            # the ledger is under the base run id, not the session-suffixed one.
            candidates = [
                path.parent.parent for path in out_root.glob("*/sessions/night-1/session.json")
            ]
        if not candidates:
            print("FAIL: no session directory was created")
            print(completed.stderr[-2000:])
            return 1
        run_dir = candidates[0]
        print(f"run dir   {run_dir.name}")

        failures: list[str] = []
        raw = run_dir / "raw.csv"
        blocks = run_dir / "blocks-night-1.json"
        repeat = run_dir / "repeat-night-1.json"
        session = run_dir / "sessions" / "night-1" / "session.json"
        manifest = run_dir / "manifest.json"
        context_map = run_dir / "context_map.json"
        for path in (raw, blocks, repeat, session, manifest, context_map):
            if not path.is_file():
                failures.append(f"missing {path.name}")

        if not failures:
            rows = raw.read_text(encoding="utf-8").splitlines()
            header = rows[0].split(",")
            body = [line.split(",") for line in rows[1:]]
            depths = sorted({int(row[header.index("k")]) for row in body})
            print(f"sweep     {len(body)} rows, depths {depths}")
            if len(body) != args.limit * 7:
                failures.append(f"sweep wrote {len(body)} rows, expected {args.limit * 7}")

            block_payload = json.loads(blocks.read_text(encoding="utf-8"))
            by_depth = {entry["k"]: entry for entry in block_payload["depths"]}
            print(
                "blocks    order "
                f"{block_payload.get('block_order')}  seed {block_payload.get('block_seed')}"
            )
            for depth, entry in sorted(by_depth.items()):
                print(
                    f"          k={depth:2d} J={entry['block_energy_j']:8.2f} "
                    f"correct {entry['correct']}/{entry['n']} factor {entry['factor_csv']:.3f} "
                    f"{'pass' if entry['passed'] else 'fail'}"
                )
            order = block_payload.get("block_order") or []
            if len(order) > 2 and order == sorted(order):
                failures.append("block order was left in ascending depth order")
            for depth, entry in by_depth.items():
                if "correct" not in entry or "n" not in entry:
                    failures.append(f"block k={depth} has no correctness")
                    break
            if len(by_depth) != 7:
                failures.append(f"blocks cover {len(by_depth)} depths, expected 7")
            for depth, entry in by_depth.items():
                if len(entry.get("per_query", [])) != args.limit:
                    failures.append(f"block k={depth} has no per-question audit rows")
                if not entry.get("segments"):
                    failures.append(f"block k={depth} has no 10-query segments")

            repeat_payload = json.loads(repeat.read_text(encoding="utf-8"))
            print(
                f"repeats   threshold {repeat_payload.get('threshold')}  "
                f"depths {repeat_payload.get('depths_gated')}  "
                f"all_passed {repeat_payload.get('all_depths_passed')}"
            )
            if repeat_payload.get("threshold") != 0.15:
                failures.append(
                    f"repeat threshold is {repeat_payload.get('threshold')}, expected 0.15"
                )
            if is_p11b and repeat_payload.get("gate_depths") != [4, 32]:
                failures.append(
                    f"P11B repeat gate is {repeat_payload.get('gate_depths')}, expected [4, 32]"
                )

            session_payload = json.loads(session.read_text(encoding="utf-8"))
            print(
                f"ledger    status {session_payload.get('status')}  "
                f"idle CV {session_payload.get('idle', {}).get('pre_cv')}  "
                f"reason {session_payload.get('stopped_reason') or 'none'}"
            )
            status = session_payload.get("status")
            if status == "running":
                failures.append("session ledger is non-terminal (running)")
            elif status == "aborted":
                if not session_payload.get("gates_evaluated"):
                    failures.append("session aborted by exception, not by tiny-sample metrology")
                elif not args.allow_metrology_abort:
                    failures.append(
                        "session aborted; pass --allow-metrology-abort for a tiny plumbing smoke"
                    )
                print("note      tiny-sample metrology gates aborted; plumbing checks continue")
            elif status != "completed":
                failures.append(f"unknown session status {status!r}")

            manifest_payload = json.loads(manifest.read_text(encoding="utf-8"))
            extra = manifest_payload.get("context_multiplicity") or {}
            print(
                f"manifest  session {manifest_payload.get('session')}  "
                f"split_digest {str(manifest_payload.get('split_digest'))[:16]}  "
                f"contexts {extra.get('contexts')}"
            )
            if not manifest_payload.get("split_digest"):
                failures.append("manifest has no split digest")
            if not extra.get("contexts"):
                failures.append("manifest has no context multiplicity")
            if manifest_payload.get("split_digest") != (
                "541adda9d3310018d8c66e47e3d2aac97a179e56e7758e70828978a658ec5ef5"
            ):
                failures.append("manifest split digest differs from the frozen frame")
            map_payload = json.loads(context_map.read_text(encoding="utf-8"))
            print(f"clusters  {len(map_payload.get('rows', []))} rows with context/fold map")
            if len(map_payload.get("rows", [])) != args.limit:
                failures.append("context map does not cover the session window")
            if any("fold" not in row for row in map_payload.get("rows", [])):
                failures.append("context map has no fold assignments")

        if failures:
            print("FAIL")
            for reason in failures:
                print(f"  - {reason}")
            return 1
        if session_payload.get("status") == "aborted":
            print("PLUMBING PASS: every artefact exists; metrology aborted at tiny n")
        else:
            print("PASS: the session path produces every artefact the analysis needs")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
