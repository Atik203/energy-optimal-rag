# Phase plans

> **Superseded 2026-11-29:** the current plan of record is
> [`2026-11-29-phase11-15.md`](archive/plans/2026-11-29-phase11-15.md) (Phases 11–16).
> The Phase 7/8 sections below are kept as history only.

## Contents

- [Phase 7 plan - Metrology identification (block estimator and falsified windows)](#phase-7-plan---metrology-identification-(block-estimator-and-falsified-windows))
- [Phase 8 plan — causal mechanism: distractor dose-response + dense 2×2 (no router)](#phase-8-plan-—-causal-mechanism:-distractor-dose-response-+-dense-2×2-(no-router))
- Q1 strengthening plan

---

## Phase 7 plan - Metrology identification (block estimator and falsified windows)

**Precondition:** Phase 6 complete (`docs/archive/results/PHASE6_RESULTS.md`, D-029).
**Exit gate:** G7 in `ROADMAP.md` section 5.
**Budget:** 5-8 GPU-h on the local RTX 3060, batch 1, no concurrent jobs.
**New prereg required:** `prereg/measurement_hardening_prereg.md`, frozen and tagged before any
Phase 7 outcome is read. This is a new study; it cannot amend `prereg-freeze-v1`.

### 1. Why the phase is needed

The Q1 audit established that the per-query energy estimator is not a partition of the run:

- replay total `7,336.9 J`, constant-depth block sum `7,195.7 J` (ratio 1.020);
- **per-query window sum `5,996.7 J` = 81.7% of the replay total**;
- `k=0` energy depends on the preceding depth by +24% (P1), +48% (Qwen1.5B), +22% (HotpotQA),
  +82% (Llama);
- the calibration factor is not depth-common (`k=0` 0.8089, `k=32` 1.0587).

A single replay/block ratio is one equation for seven unknown per-depth biases, and a global
factor cancels in the savings ratio while leaving the depth-specific bias intact. Phase 7
therefore replaces the estimator instead of correcting it.

### 2. Estimand

For depth `k` with `B` blocks of `Q` questions:

```
E(k)   = sum_b J_block(k, b) / sum_b C(k, b)
Sav    = 1 - E(4) / E(32)
```

`J_block(k, b)` is the integrated GPU energy over the block window minus the idle baseline
measured over the same window. `C(k, b)` is the number correct in that block. The interval is a
cluster bootstrap over blocks, with questions resampled inside blocks for the accuracy term.

Per-query windows remain diagnostic only.

### 3. Design

| Item | Value |
|---|---|
| Depths | `0, 1, 2, 4, 8, 16, 32` |
| Blocks per depth `B` | 5 (minimum), 7 if time allows |
| Questions per block `Q` | 20, the same 20 questions in every block |
| Block order | Randomized, fixed by a recorded seed |
| Cooldown | 120 s at the start of every block, logged |
| Discard | First 2 queries of each block, pre-specified |
| Replays `R` | 10 (exact sweep permutation plus different permutations) |
| Sessions | At least 3 sessions on the `k in {1,4,32}` subset for an ICC estimate |

Total: 7 depths x 5 blocks x 20 queries = 700 queries for the block design, plus 10 replays over
the 140-query permutation, plus the session and meter subsets. Estimated 5-8 GPU-h including
cooldowns.

### 4. Steps, in order

1. **Manifest schema first (0 GPU-h).** Add driver, CUDA, power mode, clocks, Ollama
   version/digest, model digest, HF cache revision, ambient temperature, throttle reasons,
   screen/AC state, batch size, and concurrency to the run manifest. Backfill a P1 sidecar with
   `unknown` for fields that were never recorded. Never fabricate a value.
2. **Freeze the prereg.** Write `prereg/measurement_hardening_prereg.md` with the estimand,
   design, exclusions, stop rule, and decision rules below; tag it.
3. **Smoke block (2 min).** `--smoke` runs one block of 3 questions at the first depth in a
   separate `_smoke` run directory, with no cooldown. This executes the measurement path
   end-to-end (sampler, integrator, JSON, manifest) before committing GPU hours.
4. **Pilot block (0.5 GPU-h).** One depth, two blocks, confirm the harness writes block windows
   and idle baselines correctly.
5. **Block sweep (2-3 GPU-h).** 7 depths x 5 blocks, randomized order, cooldown, discard rule.
6. **Replays (1-1.5 GPU-h).** `R = 10`; report the distributions of `replay/block` and
   `per-query sum/replay` with 95% CIs. Do not apply a global factor.
7. **Carryover regression (0 GPU-h, existing rows).** Fit
   `J_i = a + b k_i + g k_{i-1} + d temp_i + e clock_i` with cluster-robust SEs by question;
   report `g`. Add a crossed subset varying the predecessor over `{0,4,32}` for one target depth.
8. **Session variance (1 GPU-h).** Three sessions on `n = 200`, `k in {1,4,32}`; report ICC.
   The wall meter is waived (D-031): no meter will be purchased, so only GPU energy is reported.
9. **Analysis and report.** Block estimator, convergence table, CV distributions, affine fit on
    `k >= 1`; write `analysis/measurement_hardening/<run_id>/`.

### 5. Decision rules (frozen before the run)

| Outcome | Action |
|---|---|
| Block estimator CI excludes 0 and clears 20% on the savings ratio | This becomes the primary energy result |
| Block estimator and replay disagree by more than the pre-specified tolerance (3 pp) | Report the disagreement; demote all absolute `J` to a range |
| Per-depth CV exceeds 20% at `k >= 4` | Report the depth as not measurable; do not gate the paper on it |
| `k=0` factor again within 2% of the 0.8 floor | Report `k=0` as a floor only; exclude from every fit |

### 6. What Phase 7 must not do

- Do not patch P1 or P2 rows.
- Do not re-threshold K7 or any frozen gate.
- Do not quote an absolute joule figure as a result until the convergence rule passes.
- Do not run the Phase 8 sweep on the old estimator; the Phase 8 sample must be measured with
  whatever estimator Phase 7 certifies.

### 7. Deliverables

1. `prereg/measurement_hardening_prereg.md` + freeze tag.
2. `runs/<block_run_id>/raw.csv`, `blocks.json`, `manifest.json`, registry row.
3. `runs/<replay_run_id>/` and `runs/<session_run_id>/`.
4. `analysis/measurement_hardening/<run_id>/` JSON + report; updated validity figure.
5. `docs/archive/results/PHASE7_RESULTS.md`; `docs/DECISIONS.md` entry; claims rows.
6. `paper/main.tex` energy-language pass (the deferred 6b edits): every absolute `J/E/N*/S(k)/a`
   becomes a range or a diagnostic.

### 8. Risks

| Risk | Mitigation |
|---|---|
| Thermal drift across a 3 h run | Randomized block order, cooldown, log clock/temperature, drop-first-2 rule, session ICC |
| NVML ~1 Hz update under 100 ms sampling | Blocks are 20 queries, far above the sensor period |
| Time overrun | Reduce `B` from 7 to 5 and replays from 10 to 6 before touching the design |

## Phase 8 plan — causal mechanism: distractor dose-response + dense 2×2 (no router)

**Status:** plan for approval, 2026-11-26. No GPU run starts until `prereg/qc_prereg.md`
is frozen and tagged.
**Budget:** ~4.5 h measured + ~1 h contingency = **~5.5 h GPU**, single RTX 3060 Laptop,
batch size 1, no concurrent jobs. No wall meter (D-031). No downloads (dense models cached).
**Claim boundary:** unchanged. No universal `k*`, no adaptive-policy claim (router dropped),
no absolute joule figure as a guarantee, GPU energy only.

### Why this is the Q1 bet

Phase 7 established the knee (`E(k)` minimised at `k=1`–`k=2`, flat to `k=4`, steep after)
and the R/Q cancellation (recall +2.4 to +6.9 pp, precision −12.0 to +8.4 pp) as descriptions.
Phase 8 tests the mechanism causally:

- **H-overload:** at fixed gold rank 1, adding distractors lowers accuracy (reader overload,
  not retrieval failure). Causal test of the precision term `Q`.
- **H-dense:** the precision collapse is a BM25-rank artifact; dense retrieval restores
  monotonicity or shifts the knee. Tests whether the knee travels with the retriever.

The router is **dropped** (owner decision 2026-11-26, following the audit: real headroom is
22.5% vs static `k=4`, but routing is not the Q1 argument). No H-route, no policy capture
claim, no Adaptive-RAG baseline needed.

### Energy method (Phase 7 lessons are binding)

- Block estimator is primary: randomized block order, 120 s cooldown, idle sampled from the
  **tail of each block's cooldown**, `PROTOCOL` tag in the resume ledger, per-run analysis
  directories. Per-query windows are diagnostic only.
- Every joule is **GPU energy from NVML**. Absolute `J` is a range; the **ratio** is the
  reportable quantity (sessions held it to 0.92 pp across a 3–6% level shift).
- Smoke first on every GPU script; resume-safe ledgers; `df -h` before runs.

### Step 0 — prereg freeze (CPU, gating)

Write `prereg/qc_prereg.md` with estimands, hypotheses, sample frames, decision rules, and
the G8 acceptance below. Freeze and tag **before any GPU run** (pattern:
`prereg-measurement-v1` → tag `prereg-qc-v1`, record SHA-256). Any later change goes in
`prereg/amendments.md` + `docs/DECISIONS.md`, never by editing the frozen file.

### Step 1 — fresh `k=4` gap (GPU ~0.8 h, gating)

- **Frame:** fresh sample of **1,000 SQuAD dev questions not in P1/P3 or any earlier split**
  (10,570 total; 2,250 used across p0/p1/replication/boundary/context/tax; P3 is a hashed
  subset of P1, so excluding P1 excludes P3). Deterministic exclusion by qid, seed
  `20261115`, recorded in the prereg.
- **Design:** `k ∈ {1,4}`, 5 blocks × 200 disjoint questions per depth (same protocol as
  run 2), ~2,000 generations. Reuses `scripts/22_run_blocks_design.py` with a new
  `configs/runs/squad_qwen4b_qc_fresh.toml`.
- **Report first:** the `k=4` oracle gap on this sample. **Stop rule: gap < 10% → halt the
  dose-response position conditions** (the mechanism test needs headroom to be meaningful).
- **Time:** decode ~17 min (k=1 ≈ 92 s + k=4 ≈ 109 s per 200-block × 5) + 10 × 120 s
  cooldowns ≈ 37 min + startup/baselines ≈ **45 min**.

### Step 2 — distractor dose-response (GPU ~1.5 h, THE causal test)

- **Frame:** 500 questions (owner decision), disjoint from Step 1, with gold at rank 1 at
  `k=1` under BM25.
- **Doses:** hold gold first, append 0/1/3/7/15/31 distractors after it (6 levels ≈
  k=1/2/4/8/16/32 in prompt length). Paired by question across doses.
- **Position condition:** gold at rank 1/8/32 at fixed total length (only if the Step 1
  stop rule passes). Separates position sensitivity from pure length.
- **Analysis:** paired McNemar/GLMM per dose vs dose 0 + trend test over dose. Estimand is
  the accuracy dose curve; energy per dose is reported as a range. New script
  `scripts/30_qc_distractor.py` (block protocol, smoke first).
- **Time:** decode ≈ 41 min (0.46+0.47+0.54+0.70+0.96+1.81 s/q × 500) + cooldowns ≈
  12 min + position conditions ≈ 35 min ≈ **~1.5 h**.

### Step 3 — dense 2×2 (GPU ~1 h + CPU precompute)

- **Encoder:** `sentence-transformers/all-MiniLM-L6-v2` (cached in `G:\SmartScan-Cache\hf\hub`;
  verified 2026-11-26). No download. Cross-encoder reranker stays out of scope.
- **Precompute (CPU):** dense rankings over the same 45,651 passages, same 70-word chunks,
  frozen before any reader run. New script `scripts/31_qc_dense_precompute.py`. Record the
  model revision hash in the prereg.
- **Reader (GPU):** 1,000 fresh questions (disjoint from Steps 1–2) × `k ∈ {4,32}` under
  dense rankings. The BM25 arm is **reused from run 2** — no new BM25 GPU time.
- **Estimand:** `Δ = [A_d(4) − A_d(32)] − [A_b(4) − A_b(32)]` with a paired bootstrap, and
  the **R/Q decomposition before the accuracy claim**. Retriever energy measured separately
  and reported, never folded into the reader comparison silently.
- **Direction rule:** `n=500` would be direction-only; with `n=1,000` the DiD is adjudicated.
- **Time:** decode ≈ 39 min (0.54 s/q × 1000 + 1.81 s/q × 1000) + 10 × 120 s cooldowns ≈
  **~1 h**.

### Step 4 — token-matched padding (GPU ~0.2 h)

~600 generations of length-matched padding at fixed `k` to separate prompt-length energy
from passage-count effects. Small, runs last among GPU work.

### Frozen decision rules (go in the prereg, not here)

- G8 needs: fresh gap reported; causal contrast confirms direction (distractor trend
  negative with CI excluding flat); dense DiD with CI **and** R/Q decomposition.
- Nulls are findings: flat dose curve, dense DiD including zero, or a dense knee at the
  same place (mechanism is reader-side, not rank-artifact) are all reported, not tuned away.
- Equivalence (TOST) for any null claim; no re-thresholding after outcomes (AGENTS.md §4).

### Outputs and acceptance

- `prereg/qc_prereg.md` + freeze tag + SHA-256.
- `runs/<qc_fresh|qc_distractor|qc_dense>/`, `analysis/qc_*/` (per-run dirs), registry rows,
  `artifacts/ledger.csv` rows, `artifacts/claims_evidence.csv` rows (C-070+), `docs/DECISIONS.md`
  (D-034+), `docs/archive/results/PHASE8_RESULTS.md`.
- **Acceptance (G8):** fresh gap reported; causal contrast direction confirmed with trend CI;
  dense DiD with CI and R/Q decomposition; token-padding contrast reported. Router items are
  out of scope by decision, not by omission.

### Risks

| Risk | Mitigation |
|---|---|
| Thermal/idle drift (Phase 7 replay lesson) | Cooldown-separated blocks, idle from cooldown tail, protocol-tagged ledger, smoke first |
| Fresh sample overlaps P1/P3 | Deterministic qid exclusion, recorded before the freeze |
| Dense rankings shift mid-phase | Precompute once, freeze, hash the revision |
| Scope creep (reranker, bge, router) | Explicitly out; each needs a new decision + prereg amendment |
| Absolute-J overclaim | Ratios only; level reported as a range with the 3–6% occasion component |

### Timeline

1. Prereg freeze + tag (CPU, ~1 h with review).
2. Step 1 GPU (~0.8 h) + analysis (CPU) — stop-rule checkpoint.
3. Step 2 GPU (~1.5 h) + Step 3 precompute (CPU, parallel-safe: no GPU).
4. Step 3 GPU (~1 h) + Step 4 (~0.2 h) + close-out (CPU).

## Q1 strengthening plan

Status: working plan, 2026-11-19. The experimental program is complete; this
plan strengthens the paper without changing the preregistered claim boundary.

### Already done

1. Reframed the P1 result as a **measurable accuracy cost** (two-sided 95% CI
   [-6.53, -2.07] pp; McNemar p = 0.0002) alongside the failed 5 pp bound.
2. Added the **margin-indexed certification frontier**: 5 pp needs ~7,100 pairs;
   only 10 pp clears at n = 1,000.
3. Added the **measurement-validity audit**: NVML per-query windows are
   sequence-dependent; replay is within 2% of constant-depth blocks; P2 energy is
   reported as a sweep/block range.
4. Released **sanitized per-query tables** (no text, gold answers, predictions,
   or nonces) so readers can rebuild the energy/accuracy tables.
5. Published the archive at DOI `10.5281/zenodo.24352803`; tag `v0.2.0`.

### Highest-value remaining work

#### 1. Related work and framing (paper-only)

Add a Related Work section with verified citations for: adaptive/iterative
retrieval, context-length/distractor sensitivity, inference-time energy
measurement, GPU power-measurement methodology, preregistration/reproducibility
in ML, non-inferiority/equivalence, post-selection inference, selective
prediction/adaptive computation, and IR recall@k vs answer accuracy.

Rewrite the abstract to six moves and ~250 words; retitle away from
"Energy-Optimal" because the paper does not claim a universal optimum. Restructure
Results by claim (measurement validity, energy curve, decision, transportability,
adaptive bound, theory limits) rather than by project phase.

#### 2. Theory: proofs and simulation

- State the identity and comparative statics as propositions with assumptions.
- Add a simulation study: synthetic `J(k)=a+bk` and `A(k)` curves, paired
  sampling, calibration bias, and selection; report coverage of the identity,
  bias of `E(k)`, and false-positive rate of the gate.
- Formalize the depth-common-factor invariance lemma: a multiplicative
  calibration error common to all depths cancels in `E(k)` and in depth ratios.

#### 3. P3 diagnostic

Add per-depth AUC/calibration for the correctness model, a permutation baseline,
and one stronger policy class on identical features. If a fresh 500-question
SQuAD split is added, run a new sweep and use it as a clean P3 test; do not reuse
the existing test split.

#### 4. Measurement follow-up

Run the probe/replay on P1, HotpotQA, and Llama to make the validity audit
multi-arm. Report the bounded savings table for every arm. Do not apply a
post-hoc factor to any registered run.

#### 5. Optional new evidence

- Dense-retriever arm on the same 500 questions (needs explicit approval for a
  model download).
- Fresh 500-question SQuAD split for a clean adaptive-policy test.
- Larger-n replication (~7,100 pairs) is a registered follow-up, not this paper.

### Do not

- Do not re-threshold the 5 pp gate or promote exploratory margins.
- Do not apply a post-hoc calibration factor to registered runs.
- Do not reuse the P3 test split for a tuned policy.
- Do not claim a universal `k*`, adaptive gain, or 16k/H200 energy result.
