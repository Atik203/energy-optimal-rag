# Results — replacement study

**Status (2026-12-06): energy-v2 G11-R PASSED; H200 Qwen accuracy rerun complete (descriptive).** The fresh RTX 3060 session `energy_3060_6570_qwen8b_v1_n1` completed **13,140/13,140 valid** rows on 6,570 questions. Accuracy contrast **-2.65 pp** [-3.61, -1.71], one-sided lower **-3.45 pp** (> -5); block saving **72.56 %** [69.97, 74.83] (>= 20 %); repeat CV **0.1456 / 0.0665** (<= 0.15); idle drift **1.49 %**. The host was verified locally and **destroyed**. P11m remains a negative metrology result; P14 is aborted. The corrected H200 rerun (`h200r_*`, 59,540 rows plus two 4,608-context cells) replaced the unclosed-`<think>` Qwen predictions; P16's `k=32` depth is still incomplete (998 `reader_error`) and is re-measured separately at 12,288 context.
**Tail gates (2026-12-15):** G12, G13 and G16 were evaluated descriptively from `paper/analysis/gate_tail.json` (G12 passed, G13 null finding, G16 passed with the A-044 supplemental `k=32` disclosed).
**Exploratory CPU tail (2026-12-16):** under A-045/D-107, `scripts/61_exploratory_tail.py` → `paper/analysis/exploratory_tail.json` evaluated P4 R×Q, G4, G8 and K3/K5 on existing registered rows (CPU-only; no GPU/H200/Vast spend; descriptive only, no confirmatory weight, cannot overturn G11-R): G4 policy-gain upper bound **3.26 pp < 5 pp** margin; G8 router **NULL** documented (capture **−0.75 pp**, headroom **5.54 pp / 12.8 %**); K3 **0.427 < 0.80** and K5 span **5 > 1 step**, both unstable diagnostics. G15 remains TBD.

Every value below remains `TBD` unless stated. This file is the live results index for the zero-based Phase 1–16
study in [`UPDATE_PLAN.md`](../UPDATE_PLAN.md). The 13 rerun H200 run directories plus the retained
Llama/Gemma arms were downloaded locally; all 26 `runs/h200*/raw.csv` files were byte-identical to
the host. The earlier `h200_*` Qwen rows (58,540 unclosed-`<think>` predictions) are superseded and
are not used. Full verification: [`docs/RUN_VERIFICATION.md`](RUN_VERIFICATION.md). No H200 number
supports an energy claim.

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
| P2a | Does the direction transport to HotpotQA? | DESCRIPTIVE — `h200r_p2a_hotpot_qwen8b_v1` 3,000/3,000 valid; lenient span 0.032 → 0.534 from `k=0` to `k=10` |
| P2b | Is the depth contrast reader-conditional across the H200 panel? | DESCRIPTIVE — Qwen3-14B `21,139/21,140`; lenient `k=32 − k=4` **+4.0 pp**; Qwen3-14B beats Llama-3.1-8B by **+2.9 pp** [2.3, 3.5] and Gemma-4-12B by **+0.6 pp** [0.0, 1.2]; one `k=32` cell re-measured separately (A-042) |
| P12 / G12 | Does the train arm agree with dev? Is G11b pooled sensitivity admissible? | **G12 PASSED descriptively** — train 10,499 paired EM A(4)−A(32) **−2.71 pp** [−3.41, −2.00], same sign as dev −3.18 pp; seed DiD **−1.00 pp** [−2.20, 0.00] covers zero; kill-gate not triggered (k=0 gap +0.6 pp ≤ +3 pp; k=32 gap −0.59 pp, not > +10 pp), so pooled G11b is admissible as an estimate only, never confirmatory (no pooled number claimed). Train `20,999/21,000`; lenient `k=32 − k=4` **+1.9 pp**; seed replicates 0.536/0.582 and 0.538/0.576; one `k=32` cell separate (A-043); source `paper/analysis/gate_tail.json` |
| P13 / G13 | Does the dense-vs-BM25 paired DiD differ from zero? | DESCRIPTIVE **NULL** — paired EM DiD **−2.10 pp** [−5.10, +0.90] includes zero (not a failure), 1,000 questions; dense A4/A32 0.445/0.485, Δ **−4.0 pp** [−6.3, −1.6]; BM25 A4/A32 0.415/0.434, Δ **−1.9 pp** [−4.1, 0.3]; lenient DiD **−0.70 pp** [−3.90, +2.40]; dense − BM25 lenient **+4.05 pp** [1.75, 6.25]; probes 4k 0.645 / 16k 0.640; source `paper/analysis/gate_tail.json` |
| P14 / G14 | Does the 3080 Ti saving keep the same sign? | ❌ **ABORTED** — sweep 1,000/1,000 valid, blocks pass; idle drift **0.116**, repeat CV k=4 **0.212 > 0.15**; accuracy 0.502/0.536 (Δ **−3.40 pp** [−7.00, 0.20]); **no energy claim** (D-093) |
| P16 / G16 | Does NQ-open reproduce the knee shape or pre-frozen heterogeneity? | **G16 PASSED descriptively** — SQuAD nested A(32)=0.451, threshold 0.401, smallest k=**4**; NQ-open A(32)=0.079, threshold 0.029, smallest k=**1**, using the disclosed 12,288-context supplemental `k=32` (A-044/D-103) because the frozen arm has only 2 scored `k=32` cells of 1,000 (998 `reader_error`); both ≤ 4; heterogeneity same sign (SQuAD Δ(4−32) −3.18 pp, NQ −2.50 pp), no pre-frozen heterogeneity. Frozen arm **6,002/7,000** valid; supplemental EM **0.079** / lenient **0.140** vs EM 0.066 / lenient 0.110 at `k=16`; not merged; source `paper/analysis/gate_tail.json` |
| P4 / R×Q | Do `ΔR` and `ΔQ` explain the sign and heterogeneity? | DESCRIPTIVE exploratory (EM; A-045/D-107; R = mean `gold_contained`, Q = accuracy among rows with `gold_contained=1`, A = mean EM). **P13 SQuAD dev BM25, 1,000 q:** k4 R 0.767, Q 0.540, A 0.415; k32 R 0.895, Q 0.485, A 0.434; ΔR −0.128, ΔQ +0.0548, recall term −6.91 pp, precision term +4.91 pp, net ΔA(4−32) −1.90 pp, residual −0.10 pp. **P12 train, 10,500 q:** k4 R 0.7543, Q 0.5277, A 0.3998; k32 (n=10,499) R 0.8745, Q 0.4865, A 0.4268; ΔR −0.1202, ΔQ +0.0411, recall −6.34 pp, precision +3.59 pp, net −2.70 pp, residual −0.05 pp. **P16 NQ-open, 1,000 q (k=32 A-044 supplemental):** k4 R 0.174, Q 0.2701, A 0.054; k32 R 0.357, Q 0.2157, A 0.079; ΔR −0.183, ΔQ +0.0544, recall −4.94 pp, precision +1.94 pp, net −2.50 pp, residual −0.50 pp; 4→16 ΔR −0.118, ΔQ +0.0612, net −1.20 pp. P13 dense (gate_tail): k4 R 0.815, Q 0.544; k32 R 0.926, Q 0.524. Sources `paper/analysis/exploratory_tail.json`, `paper/analysis/gate_tail.json` |
| G4 / router | Conditional no-gain bound within the fitted feature class? | DESCRIPTIVE exploratory (A-045/D-107) — logistic EM router fitted on P12 train 10,500 q / 20,999 valid cells (ridge 1e-6), dev P1+P11 6,570 paired q: A(4) 0.4009, A(32) 0.4327, A_best_static 0.4327, A_router 0.4253, A_oracle 0.4881; router picks k=32 for 79.51 % of dev questions. Policy gain over always-k=4 **+2.44 pp** [1.63, 3.26]; upper bound **3.26 pp < 5 pp** margin → within this fitted feature class no gain exceeding the 5 pp margin (never an impossibility claim); source `paper/analysis/exploratory_tail.json` |
| P8 / G8 | Does routing capture headroom above 2 pp with ≥10 % margin? | DESCRIPTIVE exploratory **NULL** (A-045/D-107) — headroom oracle − best static **+5.54 pp** [4.99, 6.10], relative **12.8 %** (≥ 10 % criterion met); capture over best static **−0.75 pp** [−1.17, −0.32], CI lower −1.17 pp < 2 pp → router gain **NOT claimed** (router does not beat always-k=32); same router fit and dev frame as G4; source `paper/analysis/exploratory_tail.json` |
| K3 | Is the selected depth stable at 1,000 questions (`P(k*) ≥ 0.80`)? | EXPLORATORY diagnostic **below threshold / unstable** — P1 nested full grid, 1,000 q, `k*` = smallest depth within 5 pp of A(32); observed `k*=4`, `P(k*_b = 4)` = **0.4272 < 0.80** (10,000 question-clustered bootstrap resamples, seed 20261201); not confirmatory, not re-thresholded; source `paper/analysis/exploratory_tail.json` |
| K5 | Is the `k*` span ≤ 1 depth? | EXPLORATORY diagnostic **below threshold / unstable** — bootstrap span **5 depth steps > 1** (selections 1, 2, 4, 8, 16, 32; counts k1 16, k2 4,774, k4 4,272, k8 688, k16 212, k32 38); same frame and bootstrap as K3; not confirmatory, not re-thresholded; source `paper/analysis/exploratory_tail.json` |
| P15 / G15 | Clean-room repro, secret scan and DOI recorded? | TBD |

## What may not be claimed yet

- No “5 pp established”, no “5 pp falsified”, no universal `k*`, no 2 pp optimum.
- No absolute joules, `E(0)`, `N*`, `S(k)` or intercept as results without passing calibration.
- No energy claim from H200 or the 16k context probe.
- No confirmatory accuracy claim from the H200 panel: the corrected `h200r_*` rows are descriptive
  only, P2b and P12 train each miss one `k=32` cell, and P16's `k=32` depth is incomplete.
- No pooled cloud/laptop/3080 Ti joules, and no pooled dev+train confirmatory claim.
- No policy gain, no coverage-theory prediction, no dense-retriever energy claim.
- G12, G13 and G16 are descriptive only: no significance test, no energy claim; G13's null is a
  descriptive finding, not a failure, and G16 is not a universal `k*`.
- No confirmatory pooled dev+train G11b claim: the contamination kill-gate was not triggered, so
  the pooled sensitivity is admissible as an estimate only, never confirmatory; no pooled number is
  claimed here.
- G4, G8 and K3/K5 were evaluated only as exploratory/descriptive under A-045/D-107 (existing
  registered rows, CPU-only): the G4 bound's upper limit is **3.26 pp < 5 pp** margin; G8 is a
  documented **null** (router capture **−0.75 pp**, no router gain claimed); K3 is **0.427 < 0.80**
  and K5 span is **5 > 1 depth step** (unstable diagnostics); all carry no confirmatory weight and
  cannot overturn G11-R. G15 remains `TBD`.

A G11-R non-rejection at the planned ~0.64 power is reported as:

> “G11-R did not clear 5 pp at 64 % power; this is not evidence that the true loss exceeds 5 pp.”

## How to fill this file

After a registered analysis, replace `TBD` with the statistic, its CI and the run ID, and add the
row to `artifacts/ledger.csv` and `artifacts/claims_evidence.csv`. Every number must trace to
`runs/<run_id>/raw.csv` or to a registered analysis output derived from it (`AGENTS.md` §5). Tick
the matching item in `ROADMAP.md` §4 in the same commit.
