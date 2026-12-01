# Preregistration — P12 train secondary v1

**Tag:** `p12-v1` · **Date:** 2026-12-01 · **Status:** frozen design intent.
**Parent:** `prereg/prereg-replacement-master-v1.md` · **Plan:** [`UPDATE_PLAN.md`](../UPDATE_PLAN.md) §4–§6, §12.

## 1. Purpose

SQuAD train is a **separate population** used as a secondary check and for the G11b stratified
sensitivity estimate. It is accuracy-only on the free H200 slice. It makes no energy claim and
cannot overturn the dev-only confirmatory H1/G11-R.

## 2. Frame

- SQuAD v1.1 train: fixed sample of **10,500** questions from 87,599, seed `20261201`.
- P12: 10,500 × `k=4/32` = **21,000** rows at `k=4/32`.
- P12b: seed robustness, 500 IDs × 2 order-seeds at `k=4/32` ≈ **2,000** rows, accuracy only.
- P12d: contamination arm, 1,000 train IDs at `k=0` = **1,000** rows.
- Reader Qwen3-8B AWQ, vLLM, 4,096 context, greedy, thinking disabled, same prompt and nonce policy
  as P11. No energy measurement; no joules reported.
- Exact split IDs, frame digests, model revision and engine version: **pre-data** in
  `data/manifest.json`. No old train split or run ID is reused.

## 3. G11b pooled sensitivity design

- Stratum 1: SQuAD dev 10,570; stratum 2: SQuAD train 10,500; total **21,070 pairs**.
- Pre-specified population flag; inverse-variance fixed effect; one-sided CI with the same 5 pp
  margin reported as an estimate, **not** a confirmatory pass/fail threshold.
- Contamination kill-gate, evaluated before pooling: if `A_train(k=0) − A_dev(k=0) > +3 pp`, or
  train `A(32)` exceeds dev `A(32)` by more than `+10 pp`, **G11b is void** and no pooled number is
  reported. P12d supplies the train `k=0` arm.
- Heterogeneity test: if `p < 0.10`, report dev and train side by side and no pooled number.
- G11b cannot overturn G11-R. Making the pooled estimate primary would require a new prereg and
  would change the claim from dev-only to dev+train (not authorised).

## 4. G12 criterion

G12 is reported as observed: the train point estimate has the same sign as dev, and the seed DiD
interval covers zero. It is a descriptive acceptance check, not an alpha test. A sign disagreement
or a seed interval excluding zero is a finding, not a tuning target.

## 5. Estimands and analysis

- `A_r(k)` = normalized EM on population `r`; paired per-question contrasts with a question-clustered
  bootstrap, fixed seed `20261201`, 10,000 draws; McNemar only for the nonzero check.
- Report A_train(4), A_train(32), the depth contrast with CI, the seed DiD with CI, and the pooled
  stratified estimate with CI when the kill-gate and heterogeneity conditions allow.
- No magnitude pooling of joules; no H200 energy; no pooling with HotpotQA or NQ-open.

## 6. Integrity

Analysis records prereg hash, manifest hash, config hash and git commit. Every number traces to a
new registered H200 row set. Deviations go to `prereg/amendments.md` with date, original text,
replacement, reason and whether outcome data had been seen, mirrored in `docs/DECISIONS.md`.
