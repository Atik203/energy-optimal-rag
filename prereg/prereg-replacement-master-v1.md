# Preregistration — replacement study master v1

**Tag:** `replacement-master-v1` · **Date:** 2026-12-01 · **Status:** frozen design intent.
**Authority:** D-045 (replacement study, $8 cap), D-049 (title), D-050 (NQ-open).
**Title:** Energy-Optimal Retrieval Depth in Retrieval-Augmented Generation.
**Plan:** [`UPDATE_PLAN.md`](../UPDATE_PLAN.md). This file defines analysis intent; it is not a result.

## 1. Starting point

Only code and repository infrastructure exist. No replacement run ID, raw row, split, frame,
outcome or registry row is reused. Historical Study 1 material is in `legacy/` and excluded.
No data may be collected until the `data/manifest.json` fields named "pre-data" below exist and the
manifest hash is written into the run sidecar. Recording those fields is not a preregistration edit.

## 2. Claim boundary

- **Confirmatory:** Qwen3-8B AWQ on a paid RTX 3060 12 GB; interior depth versus `k=32`.
- **Secondary, descriptive:** H200 accuracy panel, SQuAD train secondary, G11b pooled sensitivity,
  P13 density check, P16 NQ-open, P14 3080 Ti. None can overturn G11-R.
- No universal `k*`. No 2 pp optimum. No certification beyond the stated 5 pp non-inferiority
  criterion. Cloud, laptop and 3080 Ti joules are never pooled. H200 makes no energy claim.
- 5 pp margin, 20 % savings floor and 120 s cooldown are fixed and not re-thresholded after an
  outcome. A failed metrology gate is terminal `aborted`.

## 3. Hypotheses

| ID | Hypothesis | Role |
|---|---|---|
| **H1** | Qwen3-8B at `k=4` is non-inferior to `k=32` at 5 pp with ≥20 % block saving | **Confirmatory** |
| H2 | R×Q decomposition explains sign and heterogeneity of the depth effect | Mechanism, descriptive |
| H3 | Depth contrast and saving are reader-conditional across Qwen8/Llama8/Qwen14/Gemma12 | Secondary, descriptive |
| H4 | SQuAD train direction agrees with dev; G11b is sensitivity only | Secondary |
| H5 | NQ-open reproduces the knee shape or pre-frozen heterogeneity | Secondary, descriptive |
| H6 | 3080 Ti saving keeps the sign and does not reverse accuracy | Secondary hardware sensitivity |
| **H7** | `k=4` vs `k=32` contrast does not reverse under a dense retriever; DiD reported with CI | Secondary, descriptive |

## 4. Primary estimand and decision

```
E(k) = Σ_q J_qk / Σ_q C_qk          (ratio of sums, never mean of ratios)
S(k) = 1 − E(k)/E(32)
Δ    = A(4) − A(32)                 (paired per question, normalized EM)
```

**G11-R passes only if** the context-clustered one-sided 95 % lower bound on `Δ` is greater than
−5 pp **and** the block saving `S(4)` is at least 20 %. Both branches are required.

If G11-R is not rejected at the planned ~0.64 dev-only power, the report says:

> “G11-R did not clear 5 pp at 64 % power; this is not evidence that the true loss exceeds 5 pp.”

Sensitivity only: 2 pp margin, lenient span and token F1, throttle-excluded subset, raw versus
calibrated energy, and the 21,070-pair dev+train stratified estimate (G11b). G11b is an estimate
with CI, no pass/fail threshold, no contamination gate failure, and cannot overturn G11-R.

## 5. Frame and design

- SQuAD dev 10,570 confirmatory; 5,000 nested full-grid (Scenario B) plus remaining 5,570 at
  `k=4/32`. Unique primary sweep rows 46,140. Scenario A (1,000 nested) is a fallback only if B
  cannot fit the $8 cap, chosen before any outcome.
- Depths `k ∈ {0,1,2,4,8,16,32}` on the nested grid; `k ∈ {4,32}` elsewhere; `k=0` diagnostic.
- Retrieve once at `k=32`; depth selects how many passages enter the prompt. Shuffle depth order
  per question; fresh nonce per request; temperature 0; 4,096 context.
- Seeds: frame and bootstrap seed `20261201`. Exact frame digests and split IDs: **pre-data** in
  `data/manifest.json`.

## 6. Model and measurement

- Primary reader Qwen3-8B official AWQ 4-bit; engine chosen once by the 200-question pilot
  (vLLM batch 1 or Ollama). Exact revision, tokenizer, chat template, quant format and engine
  version: **pre-data** in the manifest.
- H200 panel (accuracy only): Llama 3.1 8B AWQ-INT4, Qwen3-14B Q4/AWQ, Gemma 4 12B QAT W4A16;
  thinking disabled; batch from pilot. No energy claim from H200.
- NVML `power.draw` at 100 ms plus 0.3 s tail, trapezoidal, idle-subtracted, clipped at zero;
  CPU BM25 is a time-to-joules upper bound; 120 s cooldown; block `factor_csv ∈ [0.8,1.4]`,
  all-or-nothing; repeat CV ≤ 0.15 at `k=4/32`; idle CV ≤ 0.05 and drift < 0.10; session CV ≤ 0.10.

## 7. Gates reported as observed

G11-R primary; K3/K5 stability diagnostics; G4 conditional no-gain; G8 router capture against 2 pp
and ≥10 % headroom (router null stays documented); G12 train direction; G13 dense DiD; G14 3080 Ti;
G15 release; G16 smallest depth ≤ 4 on SQuAD and NQ or pre-frozen heterogeneity. G13/G14/G16 are
descriptive acceptance checks, not alpha tests. No gate is re-thresholded after an outcome.

## 8. Analysis integrity

- Analysis script records the prereg hash, manifest hash, config hash and git commit.
- Every number traces to a new `runs/<run_id>/raw.csv` or a registered analysis output derived
  from it; run IDs are registered exactly before the first row, never globbed, never reused.
- Reuse is allowed only inside the new study (P1 rows by P11 at `k=4/32`; P2b outputs by H3;
  NQ index across P16; dense embeddings across depths; checkpointed rows after guarded resume).
- Recoverable infrastructure failure may resume; metrology, protocol, model or provenance failure
  aborts. No duplicate `(question_id,k)` or nonce; no silent retry.

## 9. Deviations

Any deviation goes into `prereg/amendments.md` with date, original text, replacement, reason and
whether outcome data had been seen, and is mirrored in `docs/DECISIONS.md`. No silent edit to this
file.
