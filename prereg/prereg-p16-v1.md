# Preregistration — P16 NQ-open second corpus v1

**Tag:** `p16-v1` · **Date:** 2026-12-01 · **Status:** frozen design intent.
**Authority:** D-050 (D-F resolved: NQ-open). **Plan:** [`UPDATE_PLAN.md`](../UPDATE_PLAN.md) §4, §5, §12.

## 1. Purpose

P16 tests whether the depth shape reproduces on a second corpus. It is **accuracy-only** on H200,
secondary and descriptive. It makes no energy claim and cannot overturn G11-R.

## 2. Corpus and index

- Corpus: **NQ-open**, 1,000 questions, over a fixed 1M-passage scoped Wikipedia snapshot.
- The snapshot is fixed before indexing; exact corpus SHA-256, sparse-index SHA-256, passage count,
  storage size and licence are **pre-data** in `data/manifest.json`. Licence is CC BY-SA; the index
  is built once and reused by every P16 model. No magnitude pooling across corpora.
- If the corpus or index hash is missing or mismatched, indexing stops; rebuilding is allowed only
  from the fixed snapshot with the same recorded hash.

## 3. Design

- Reader Qwen3-8B AWQ, vLLM, 4,096 context, greedy, thinking disabled, same prompt and nonce policy
  as P11. Exact revision, engine version and batch size: **pre-data** in the manifest.
- Seven depths `k ∈ {0,1,2,4,8,16,32}`; `k=0` diagnostic; 1,000 × 7 = **7,000** rows.
- Metrics: **normalized EM** (primary for this phase) and **token F1**. No answer-style
  normalisation chosen after seeing outputs.

## 4. Estimands and G16

- `A(k)` = normalized EM per depth; paired per-question contrasts with a question-clustered
  bootstrap, 10,000 draws, fixed seed `20261201`; report A(k), contrasts with CI and the depth curve.
- **G16** is reported as observed: the smallest depth whose `A(k)` is within 5 pp of `A(32)` is
  ≤ 4 on both SQuAD and NQ, **or** pre-frozen heterogeneity is reported. Heterogeneity is defined
  in advance as a depth-contrast sign difference between corpora or a 95 % CI width that prevents
  a within-5 pp statement. G16 is descriptive, not an alpha test.
- No pooling of NQ with SQuAD point estimates into a confirmatory claim. No joules from H200.

## 5. Integrity

Record prereg hash, corpus and index hashes, manifest hash, config hash and git commit. Every number
traces to new registered H200 rows. Deviations go to `prereg/amendments.md` with date, original
text, replacement, reason and whether outcome data had been seen, mirrored in `docs/DECISIONS.md`.
