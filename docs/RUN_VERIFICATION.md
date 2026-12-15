# 3060 run verification — 2026-12-04

**Scope:** every RTX 3060 replacement-study run, verified from the downloaded raw CSVs, local
checkpoints and `runs/registry.csv` after the P8 tail. **P14 (3080 Ti)** is separate, aborted and
its host destroyed (D-093/D-095); it is not part of this table. **H200** rows are accuracy-only and
outside this scope.

**Evidence base:** `runs/registry.csv` (38 rows), `runs/<run_id>/raw.csv`, `checkpoint.json`,
`blocks-night-1.json`, `repeat-night-1.json`, `sessions/night-1/session.json`, and the frozen split
files. The 3060 instance `63891410` was **destroyed** after this download (D-092).

## 1. Run inventory

| Run | Purpose | Questions | Depths | Rows | Valid | Registry | Commit |
|---|---|---:|---|---:|---:|---|---|
| `p0_pilot_qwen8b_v2` | pilot, excluded from analysis | 200 | 0,1,2,4,8,16,32 | 1,400 | 1,400 | completed | `712370d` |
| `p1_scenario_a_qwen8b_v2` | P1 nested accuracy/energy sweep | 1,000 | 0,1,2,4,8,16,32 | 7,000 | 7,000 | completed | `712370d` |
| `p11_scenario_a_qwen8b_v2` | P11 remainder, k=4/32 | 5,570 | 4,32 | 11,140 | 11,140 | completed | `712370d` |
| `p11m_scenario_a_qwen8b_v2_n1` | metrology, first repeat attempt | 200 | 0,1,2,4,8,16,32 | 1,400 | 1,400 | aborted | `115bfc9` |
| `p11m_scenario_a_qwen8b_v3_n1` | metrology, warmed repeats | 200 | 0,1,2,4,8,16,32 | 1,400 | 1,400 | aborted | `b9f2e00` |
| `p1b_expansion1000_qwen8b_v2` | nested expansion | 1,000 | 0,1,2,4,8,16,32 | 7,000 | 6,999 | completed | `d89ae26` |
| `p8_padding_qwen8b_v2` | padding energy, descriptive | 120 | 2,3,4,5,6 | 600 | 600 | completed | `d89ae26` |
| `p1b_overflow_qwen8b_v2` | one over-context cell, 4,608 ctx | 1 | 32 | 1 | 1 | completed | `d89ae26` |

All `_v2` primary rows carry prereg hash `6f2fa7d6…` (`replacement-rerun-v1`) and hardware
condition `vast-rtx3060-12gb`. `_v1` rows are excluded: P0/P1/P11 `_v1` were invalidated as
`valid=0`, `invalid_reason=model_reload` (D-081), and no `_v1` row is reused.

## 2. Integrity checks

- Every **completed** run's local `raw.csv` SHA-256 matches its `checkpoint.json` `raw_sha256`
  (P0, P1, P11, P1b, P8, overflow).
- The two **aborted** P11m runs have 1,400/1,400 valid rows but a checkpoint hash mismatch. Cause:
  `run_block_calibration` applied the block factors to `raw.csv` after the sweep checkpoint was
  written; `blocks-night-1.json` records `applied=true`, `all_passed=true`. The rows are valid,
  the session is terminal `aborted`, and no energy claim is made from it.
- The expansion has exactly one invalid row: question `5725f7cd38643c19005acf27`, `k=32`,
  `invalid_reason=reader_error`. The exact prompt is **4,194 tokens**, 98 over the frozen 4,096
  context; the same question at `k=16` used 2,504 tokens. It is not imputed or merged.
- The supplemental `p1b_overflow_qwen8b_v2` measured that one cell at 4,608 context: `valid=1`,
  prompt 4,194, prediction `4,404.5`, `correct_em=0`. It is reported separately (A-036/D-091).
- The earlier `p1b_overflow_qwen8b_v1` attempt is registry `aborted` (engine load failed because the
  ad-hoc command omitted `VLLM_USE_FLASHINFER_SAMPLER=0`); it wrote no data row.

## 3. Verified accuracy (descriptive; no energy claim)

**Method:** normalized exact match (`correct_em`), paired by question; 95% percentile bootstrap,
10,000 question-clustered resamples, seed `20261201`. The primary G11-R gate is **not evaluated**
because P11m failed its frozen repeat-CV gate.

| Frame | n | A(4) | A(32) | ΔA(4) | 95% CI |
|---|---:|---:|---:|---:|---|
| P1 nested | 1,000 | 0.417 | 0.451 | **−3.40 pp** | [−5.90, −1.10] |
| P11 remainder | 5,570 | 0.398 | 0.4294 | **-3.14 pp** | [-4.11, -2.17] |
| Combined | 6,570 | — | — | **−3.18 pp** | [−4.09, −2.27] |

P1 accuracy by depth: k=0 **0.004**, k=1 **0.354**, k=2 **0.400**, k=4 **0.417**, k=8 **0.419**,
k=16 **0.423**, k=32 **0.451**. The combined accuracy contrast would meet a 5 pp margin
(lower bound −4.09 pp), but the 1,000-question nested frame alone would not (lower bound −5.90 pp).
This heterogeneity is reported; it is not a G11-R verdict.

## 4. Metrology outcome

| Session | Idle pre (W / CV) | Idle post (W / CV) | Drift | Blocks | Repeat CV k=0 | k=4 | k=32 | Verdict |
|---|---|---|---:|---|---:|---:|---:|---|
| v2 | 17.885 / 0.0017 | 18.316 / 0.0104 | 0.0241 | all passed | 0.6447 | **0.5249** | 0.0664 | aborted |
| v3 | 17.846 / 0.0019 | 18.380 / 0.0083 | 0.0299 | all passed | 0.6549 | **0.1754** | 0.0214 | aborted |

The frozen repeat gate is `CV ≤ 0.15` at k=4/32. The A-031 two-warmup fix reduced k=4 from 0.525 to
0.175 but did not clear it; per A-032 the gate is terminal and not re-thresholded. No energy,
savings or G11-R result is claimed.

## 5. Bottom line

- **18,140/18,140 valid primary rows** across P1+P11 (6,570 questions); P0 pilot excluded.
- **603/603** descriptive P8 rows; expansion **6,999/7,000** (exploratory only, one over-context
  cell); supplemental cell **1/1** (separate).
- **Accuracy:** k=4 is about 3.2 pp below k=32 on the combined frame; the nested-only frame is
  borderline against the 5 pp margin. Reported descriptively.
- **Energy/metrology:** failed at repeat CV; **no G11-R**, no savings claim, no universal `k*`.
- **P14:** aborted on the 3080 Ti (idle drift 0.1164, repeat CV 0.2120); host destroyed; see
  `docs/P14_VERIFICATION.md`.

## 6. H200 rerun (accuracy-only, 2026-12-06)

**Scope:** the corrected `h200r_*` Qwen-only rerun after the unclosed-`<think>` defect, plus three
single-purpose supplements. H200 samples no energy and makes no joule claim. Downloaded as one
archive from `uiu-h200`, SHA-256 `3e441ca0ca720a8df036b84a4760091e9ec017d2babed9fa230e96b1d466e512`;
all **26** `runs/h200*/raw.csv` files matched the host `sha256sum` byte for byte.

| Run | Purpose | Rows | Valid | Registry |
|---|---|---:|---:|---|
| `h200r_p2a_hotpot_qwen8b_v1` | P2a transport, 6 depths | 3,000 | 3,000 | completed |
| `h200r_p2b_qwen14b_v1` | P2b dev, `k=4/32` | 21,140 | 21,139 | completed |
| `h200r_p12_train_qwen8b_v1` | P12 train, `k=4/32` | 21,000 | 20,999 | completed |
| `h200r_p12b_seeds_qwen8b_v1` | seed replicate 1 | 1,000 | 1,000 | completed |
| `h200r_p12b_seeds2_qwen8b_v1` | seed replicate 2 | 1,000 | 1,000 | completed |
| `h200r_p12d_train_k0_qwen8b_v1` | `k=0` floor | 1,000 | 1,000 | completed |
| `h200r_p13_bm25_qwen8b_v1` | dense-vs-BM25, BM25 arm | 2,000 | 2,000 | completed |
| `h200r_p13_dense_qwen8b_v1` | dense-vs-BM25, dense arm | 2,000 | 2,000 | completed |
| `h200r_p13_probe_4k_qwen8b_v1` | 4k probe, `k=32` | 200 | 200 | completed |
| `h200r_p13_probe_16k_qwen8b_v1` | 16k probe, `k=64` | 200 | 200 | completed |
| `h200r_p16_nq_qwen8b_v1` | NQ-open, 7 depths | 7,000 | 6,002 | completed |
| `h200s_p2b_fill_qwen14b_v1` | P2b overflow cell at 4,608 ctx | 1 | 1 | completed |
| `h200s_p12_fill_qwen8b_v1` | P12 overflow cell at 4,608 ctx | 1 | 1 | completed |
| `h200s_p16_k32_qwen8b_v1` | P16 `k=32` depth at 12,288 ctx | 1,000 | 1,000 | completed |

Two arms are **not** all-valid and stay descriptive: P2b misses one `k=32` cell and P12 train misses
one; both were re-measured separately at 4,608 context (`valid=1`, prompts 4,191 and 4,177) and are
**not merged** (A-042/A-043, D-101/D-102). P16 is a different case: **998 of 1,000** questions fail
`k=32` with `reader_error`, so the depth itself exceeds the frozen context; that depth is re-measured
separately at 12,288 context (`h200s_p16_k32_qwen8b_v1`, A-044/D-103) and is not merged.

**Analysis:** `scripts/58_analyze_h200_rerun.py` → `paper/analysis/h200_rerun.json` (per-run hashes,
per-depth accuracy, question-clustered paired deltas, seed 20261206, 4,000 resamples).

The P16 depth re-measure completed **1,000/1,000 valid** (raw SHA-256 `03af32bb…`) and gives the
depth curve's top step: exact match rises from **0.066** at `k=16` to **0.079** at `k=32` (lenient
span 0.110 → 0.140), so the NQ knee is a context artifact, not a depth collapse. It stays a separate
descriptive artifact and is never merged into the frozen 7,000-row arm.

## 7. Tail gates (descriptive, 2026-12-15)

**Scope:** descriptive tail gates G12, G13 and G16 plus the P13 R×Q diagnostics, computed from the
registered raw CSVs by `scripts/60_gate_tail.py` → `paper/analysis/gate_tail.json` (SHA-256
`a57bc7f0…`, 6,627 bytes). Accuracy rule is normalized exact match (EM); paired by question; 95%
percentile bootstrap, 10,000 question-clustered resamples, seed `20261201`. Descriptive only: no
significance test, no energy claim and no confirmatory pooling.

| Gate | Comparison | Estimate (EM) | 95% CI | n | Verdict |
|---|---|---|---:|---:|---|
| G12 | P12 train A(4) − A(32) | **−2.71 pp** | [−3.41, −2.00] | 10,499 | same sign as dev (−3.18 pp): YES |
| G12 | seed DiD (seeds vs seeds2) | **−1.00 pp** | [−2.20, 0.00] | 500 | CI covers zero (upper bound touches 0.00): YES |
| G13 | dense-vs-BM25 paired DiD | **−2.10 pp** | [−5.10, +0.90] | 1,000 | CI includes zero: NULL (descriptive, not a failure) |
| G16 | SQuAD nested smallest k within 5 pp of A(32) | k=**4** (A(32)=0.451, threshold 0.401) | — | 1,000 | PASS (k ≤ 4) |
| G16 | NQ-open smallest k within 5 pp of A(32) | k=**1** (A(32)=0.079, threshold 0.029) | — | 1,000 | PASS with A-044 supplemental `k=32` disclosed |

**G12 (PASSED descriptively):** train `h200r_p12_train_qwen8b_v1`, 10,499 paired questions, EM
−2.71 pp [−3.41, −2.00], same sign as dev −3.18 pp (the docs' dev CI [−4.09, −2.27] is unchanged;
`gate_tail.json` gives [−4.09, −2.25] from Monte Carlo ordering and only the sign is used for G12).
Seed DiD (seeds vs seeds2, 500 shared questions): seed1 delta −3.2 pp, seed2 delta −2.2 pp, DiD
**−1.00 pp** [−2.20, 0.00], CI covers zero. Contamination kill-gate inputs: train `k=0` EM 0.010
vs dev `k=0` EM 0.004 (gap +0.6 pp ≤ +3 pp); train `k=32` EM 0.4268 vs dev `k=32` EM 0.4327 (gap
−0.59 pp, not > +10 pp) → kill-gate **NOT triggered**, so the G11b pooled sensitivity is
admissible as an estimate only, never confirmatory; no pooled G11b number is computed or claimed.

**G13 (descriptive NULL):** P13 dense and BM25 arms, 1,000 questions, EM. Dense A4 0.445,
A32 0.485, dense arm depth delta (4−32) **−4.0 pp** [−6.3, −1.6]; BM25 A4 0.415, A32 0.434, BM25
arm delta **−1.9 pp** [−4.1, 0.3]. Paired DiD = [dense(4)−dense(32)] − [bm25(4)−bm25(32)] =
**−2.10 pp** [−5.10, +0.90]; CI includes zero → NULL finding (descriptive, not a failure).
Lenient-span DiD = **−0.70 pp** [−3.90, +2.40].

**P13 R×Q diagnostics (EM):** BM25 k=4 R=0.767, Q=0.540; k=32 R=0.895, Q=0.485; dense k=4
R=0.815, Q=0.544; k=32 R=0.926, Q=0.524 (R = mean `gold_contained`, Q = accuracy among rows with
`gold_contained=1`).

**G16 (PASSED descriptively, supplemental disclosed):** SQuAD nested full grid (P1, 1,000
questions) EM curve k=1..32 = 0.354, 0.400, 0.417, 0.419, 0.423, 0.451; A(32)=0.451, threshold
0.401, smallest k=**4**. NQ-open: the frozen arm `h200r_p16_nq_qwen8b_v1` has only 2 scored
`k=32` cells of 1,000 (998 `reader_error`), so A_NQ(32) requires the disclosed 12,288-context
supplemental `h200s_p16_k32_qwen8b_v1` (A-044/D-103): EM curve k=1..32 = 0.042, 0.044, 0.054,
0.061, 0.066, 0.079; A(32)=0.079, threshold 0.029, smallest k=**1**. Both ≤ 4 → G16 criterion met
with the explicit disclosure that NQ `k=32` uses the supplemental arm. Heterogeneity check:
SQuAD delta(4−32) −3.18 pp, NQ delta(4−32) −2.50 pp, same sign, no pre-frozen heterogeneity.

**Not evaluated (no values invented):**

- **G4** (conditional no-gain bound) — NOT EVALUATED: no P3/P6 feature-run or registered feature
  analysis exists in this replacement study.
- **G8** (router capture) — NOT EVALUATED: no replacement-study router run exists; the registry's
  `squad_qwen4b_qc_router` is a Study 1 legacy run and must not be reused.
- **K3/K5** — NOT EVALUATED: the frozen plan explicitly does not carry the old
  thresholds/definitions, and the replacement prereg does not define `k*` or the resampling
  procedure; definitions not carried and not frozen.
- **G15** (clean-room repro/DOI) remains TBD. P14/G14 remains aborted, no change.

## 8. Exploratory CPU tail (A-045/D-107, 2026-12-16)

**Scope:** exploratory/descriptive CPU analyses of **existing registered rows only** (no new GPU job,
no H200 job, no Vast.ai spend; no new raw rows). Source: new `scripts/61_exploratory_tail.py` →
`paper/analysis/exploratory_tail.json` (SHA-256 `2f73cedf…`, 7,898 bytes; hashes of the six input
raw CSVs are recorded inside it). Definitions were fixed in `prereg/amendments.md` A-045; results are
descriptive, carry no confirmatory weight, change no threshold or verdict, and cannot overturn
G11-R. This section supersedes the §7 `Not evaluated` note for G4, G8, K3 and K5; G15 remains TBD.

### 8.1 P4 R×Q decomposition (EM)

R = mean `gold_contained`; Q = exact-match accuracy given contained; A = mean EM. Recall term =
`Q(4)·ΔR`; precision term = `R(32)·ΔQ`; net `ΔA = A(4) − A(32)`; residual = `ΔA − (recall +
precision)`.

| Frame | n | k | R | Q | A (EM) |
|---|---:|---:|---:|---:|---:|
| P13 SQuAD dev BM25, Qwen3-8B | 1,000 | 4 | 0.767 | 0.540 | 0.415 |
| P13 SQuAD dev BM25, Qwen3-8B | 1,000 | 32 | 0.895 | 0.485 | 0.434 |
| P12 train, Qwen3-8B | 10,500 / 10,499 | 4 / 32 | 0.7543 / 0.8745 | 0.5277 / 0.4865 | 0.3998 / 0.4268 |
| P16 NQ-open, Qwen3-8B (k32 A-044 supplemental) | 1,000 | 4 | 0.174 | 0.2701 | 0.054 |
| P16 NQ-open, Qwen3-8B (k32 A-044 supplemental) | 1,000 | 32 | 0.357 | 0.2157 | 0.079 |

| Frame | Comparison | ΔR | ΔQ | Recall term | Precision term | Net ΔA | Residual |
|---|---|---:|---:|---:|---:|---:|---:|
| P13 SQuAD dev BM25 | 4 vs 32 | −0.128 | +0.0548 | −6.91 pp | +4.91 pp | −1.90 pp | −0.10 pp |
| P12 train | 4 vs 32 | −0.1202 | +0.0411 | −6.34 pp | +3.59 pp | −2.70 pp | −0.05 pp |
| P16 NQ-open | 4 vs 32 | −0.183 | +0.0544 | −4.94 pp | +1.94 pp | −2.50 pp | −0.50 pp |
| P16 NQ-open | 4 vs 16 | −0.118 | +0.0612 | −3.19 pp | +1.79 pp | −1.20 pp | −0.20 pp |

The primary P1/P11 SQuAD rows do not store `gold_contained` and are not imputed. (P13 dense R×Q was
already reported in §7 / `gate_tail.json`.)

### 8.2 G4 / G8 router (dev P1+P11, 6,570 paired questions)

Features: `log1p` prompt tokens at k=4 and k=32, question word count, WH-type one-hot, depth
indicator and interactions. Logistic exact-match model fitted on P12 train (10,500 questions,
20,999 valid cells; ridge 1e-6). Router picks k=32 when predicted probability exceeds k=4.

| Metric | Value |
|---|---:|
| A(4) | 0.4009 |
| A(32) = A_best_static | 0.4327 |
| A_router | 0.4253 |
| A_oracle | 0.4881 |
| Router picks k=32 (fraction of dev questions) | 79.51 % |
| G4 policy gain over always-k=4 | +2.44 pp [1.63, 3.26] |
| G8 headroom (oracle − best static) | +5.54 pp [4.99, 6.10] |
| Headroom relative to best static | 12.8 % (≥ 10 % criterion met) |
| G8 capture over best static | −0.75 pp [−1.17, −0.32] |

- **G4 (descriptive):** the 95 % upper bound of the policy gain over always-k=4 is **3.26 pp < 5 pp**
  margin, so within this fitted feature class no gain exceeds the 5 pp margin. This is a conditional
  bound, never an impossibility claim.
- **G8 (descriptive):** capture CI lower bound −1.17 pp is below the 2 pp bar → router gain is **not
  claimed**; the null (router does not beat always-k=32) is documented.

### 8.3 K3 / K5 depth-selection stability diagnostics

P1 nested full grid, 1,000 questions, depths 0,1,2,4,8,16,32; `k*` = smallest depth within 5 pp of
A(32); 10,000 question-clustered bootstrap resamples, seed 20261201.

| Diagnostic | Observed | Threshold | Result |
|---|---:|---:|---|
| Observed `k*` | k=4 | — | — |
| K3: `P(k*_b = observed)` | 0.4272 | ≥ 0.80 | **below threshold** (unstable) |
| K5: span of `k*_b` in depth steps | 5 | ≤ 1 | **below threshold** (unstable) |

Observed EM curve: k=0 0.004, k=1 0.354, k=2 0.400, k=4 0.417, k=8 0.419, k=16 0.423, k=32 0.451.
Bootstrap selection counts: k=0 0, k=1 16, k=2 4,774, k=4 4,272, k=8 688, k=16 212, k=32 38
(selections 1,2,4,8,16,32; span 5 steps). Both diagnostics are observed below threshold: selecting
the smallest depth within 5 pp of A(32) is unstable at 1,000 questions. Reported honestly as an
unstable diagnostic; not confirmatory and not re-thresholded.

**Caveat:** all of §8 is exploratory/descriptive CPU work on existing rows under A-045/D-107. No
threshold, frame, gate verdict or primary claim changes; no confirmatory status is conferred; G11-R
is untouched. Primary source files: `prereg/amendments.md` (A-045), `docs/DECISIONS.md` (D-107),
`scripts/61_exploratory_tail.py`, `paper/analysis/exploratory_tail.json`.
