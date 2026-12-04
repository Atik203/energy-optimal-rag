# P14 (3080 Ti) verification — 2026-12-04

**Run:** `p14_3080ti_qwen8b_v1_n1` · **Config:** `configs/runs/p14_3080ti_qwen8b_v1.toml` ·
**Commit:** `f98b0ed` · **Host:** Vast offer `59438739`, instance `64067433`, `$0.1646/h`.
**Data:** `runs/p14_3080ti_qwen8b_v1_n1/` (raw CSV, blocks, repeat, session ledger).

## Result

| Check | Value | Gate | Outcome |
|---|---:|---:|---|
| Sweep rows | 1,000 | 1,000 | pass |
| Valid rows | 1,000 | 1,000 | pass |
| Block factors $k=4$ / $k=32$ | 1.019 / 1.250 | $[0.8,1.4]$ | pass |
| Idle pre | 15.632 W, CV 0.0077 | CV ≤ 0.05 | pass |
| Idle post | 17.452 W, CV 0.0213 | CV ≤ 0.05 | pass |
| Idle drift | **0.1164** | < 0.10 | **fail** |
| Repeat CV $k=4$ | **0.2120** | ≤ 0.15 | **fail** |
| Repeat CV $k=32$ | 0.0892 | ≤ 0.15 | pass |
| Session status | `aborted` | completed | fail |

**Accuracy (descriptive):** $k=4$ 0.502, $k=32$ 0.536 on 500 paired questions; paired
$\Delta A(4) = -3.40$~pp, question-clustered bootstrap 95% CI $[-7.00, 0.20]$ (10,000 draws, seed
20261201).

**No energy or saving claim is made.** The idle-drift and repeat gates are terminal; the session is
immutable and was not re-thresholded or re-run. The 3080 Ti joules are never pooled with the 3060.
The host was destroyed after download/verification (D-095).

## Raw energy audit (not a claim)

For transparency, the raw block-factor-applied sweep gives $E(4)=181.47$~J per correct answer and
$E(32)=424.22$~J per correct answer, a raw ratio of $1-181.47/424.22=0.572$ (segment bootstrap
95\% CI 0.495--0.627). **This is not a saving**: the session failed idle drift and the $k=4$ repeat
gate, so the denominator is not stable enough for the preregistered claim. The raw ratio is recorded
only to show why the gate matters; it must not be quoted as a result.

## Source files

- `runs/p14_3080ti_qwen8b_v1_n1/raw.csv` — 1,000 rows, all `valid=1`.
- `runs/p14_3080ti_qwen8b_v1_n1/blocks-night-1.json` — `all_passed=true`, factors above.
- `runs/p14_3080ti_qwen8b_v1_n1/repeat-night-1.json` — `all_depths_passed=false`, CVs above.
- `runs/p14_3080ti_qwen8b_v1_n1/sessions/night-1/session.json` — `status=aborted`,
  `stopped_reason="idle drift 0.116 >= 0.1; repeat CV at k=4 is 0.212049 > 0.15"`.
- `runs/registry.csv` — row `p14_3080ti_qwen8b_v1_n1`, status `aborted`.
