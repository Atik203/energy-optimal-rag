# Results — replacement study

**Status (2026-12-05): energy-v2 G11-R PASSED.** The fresh RTX 3060 session `energy_3060_6570_qwen8b_v1_n1` completed **13,140/13,140 valid** rows on 6,570 questions. Accuracy contrast **-2.65 pp** [-3.61, -1.71], one-sided lower **-3.45 pp** (> -5); block saving **72.56 %** [69.97, 74.83] (>= 20 %); repeat CV **0.1456 / 0.0665** (<= 0.15); idle drift **1.49 %**. The host was verified locally and **destroyed**. P11m remains a negative metrology result; P14 is aborted; H200 Qwen accuracy data remain invalid.
Every value below remains `TBD` unless stated. This file is the live results index for the zero-based Phase 1–16
study in [`UPDATE_PLAN.md`](../UPDATE_PLAN.md). The 13 H200 run directories were downloaded locally;
all 40 downloaded files were byte-identical to the host and passed row-count, registry, raw-hash and
provenance checks. Verification found 58,540 predictions with an unclosed `<think>` block (all
Qwen3-8B and Qwen3-14B rows, `correct_em=0`) and 998 `reader_error` rows in P16. Full finding:
[`writing-support/H200_VERIFICATION.md`](../writing-support/H200_VERIFICATION.md). No number from
these rows supports a claim.

Historical Study 1 results are quarantined in
[`legacy/analysis/`](../legacy/analysis/) and [`legacy/docs/archive/results/`](../legacy/docs/archive/results/).
They are immutable, explicitly historical, and **excluded** from this analysis (D-045). Do not copy
a historical number into a replacement table without labelling it historical and citing the
evidence map.

## Live results index

| Phase | Question | Verdict |
|---|---|---|
| P0 | Does the chosen engine pass the 200-question pilot and metrology gates? | TBD — `_v2` complete, 1,400/1,400 valid; no result claimed |
| P1 | Does the 5,000-question nested grid retain R and Q for the mechanism? | TBD — Scenario A `_v2` 7,000/7,000 valid; analysis pending |
| P1b | Does the 2,000-nested expansion add precision? | ❌ INCOMPLETE — **6,999/7,000** valid; one over-context `reader_error`; supplemental 4,608-context cell `valid=1` but not merged; **exploratory only** (A-035/A-036) |
| P11 / G11-R | Is Qwen3-8B at `k=4` non-inferior at 5 pp with >=20 % block saving? | **PASS** - `energy_3060_6570_qwen8b_v1_n1` 13,140/13,140 valid; delta A **-2.65 pp** [-3.61, -1.71], one-sided lower **-3.45 pp** > -5; block saving **72.56 %** [69.97, 74.83] >= 20 %; repeat CV **0.1456 / 0.0665** <= 0.15; idle drift **1.49 %** |
| P1/P11 accuracy (descriptive) | What is the paired `k=4` minus `k=32` accuracy contrast? | **−3.18 pp** [−4.09, −2.27] on 6,570 questions; P1 **−3.40** [−5.90, −1.10], P11 **-3.14** [-4.11, -2.17]; see `docs/RUN_VERIFICATION.md` |
| P11m | Do idle, calibration, repeat and stability gates pass? | ❌ FAILED — repeat CV at k=4 **0.175 > 0.15**; not re-thresholded (A-032/D-087) |
| P2a | Does the direction transport to HotpotQA? | TBD |
| P2b | Is the depth contrast reader-conditional across the H200 panel? | TBD |
| P12 / G12 | Does the train arm agree with dev? Is G11b pooled sensitivity admissible? | TBD |
| P13 / G13 | Does the dense-vs-BM25 paired DiD differ from zero? | TBD |
| P14 / G14 | Does the 3080 Ti saving keep the same sign? | ❌ **ABORTED** — sweep 1,000/1,000 valid, blocks pass; idle drift **0.116**, repeat CV k=4 **0.212 > 0.15**; accuracy 0.502/0.536 (Δ **−3.40 pp** [−7.00, 0.20]); **no energy claim** (D-093) |
| P16 / G16 | Does NQ-open reproduce the knee shape or pre-frozen heterogeneity? | TBD |
| P4 / R×Q | Do `ΔR` and `ΔQ` explain the sign and heterogeneity? | TBD |
| P8 / G8 | Does routing capture headroom above 2 pp with ≥10 % margin? | TBD |
| P15 / G15 | Clean-room repro, secret scan and DOI recorded? | TBD |

## What may not be claimed yet

- No “5 pp established”, no “5 pp falsified”, no universal `k*`, no 2 pp optimum.
- No absolute joules, `E(0)`, `N*`, `S(k)` or intercept as results without passing calibration.
- No energy claim from H200 or the 16k context probe.
- No accuracy claim from the completed Qwen3-8B-AWQ or Qwen3-14B-AWQ H200 rows: the reader emitted
  an unclosed `<think>` block within `max_tokens=24`, so `correct_em=0` for those rows under the
  frozen scoring rule. This is a measurement defect, not a result.
- No pooled cloud/laptop/3080 Ti joules, and no pooled dev+train confirmatory claim.
- No policy gain, no coverage-theory prediction, no dense-retriever energy claim.

A G11-R non-rejection at the planned ~0.64 power is reported as:

> “G11-R did not clear 5 pp at 64 % power; this is not evidence that the true loss exceeds 5 pp.”

## How to fill this file

After a registered analysis, replace `TBD` with the statistic, its CI and the run ID, and add the
row to `artifacts/ledger.csv` and `artifacts/claims_evidence.csv`. Every number must trace to
`runs/<run_id>/raw.csv` or to a registered analysis output derived from it (`AGENTS.md` §5). Tick
the matching item in `ROADMAP.md` §4 in the same commit.
