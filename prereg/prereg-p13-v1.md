# Preregistration — P13 dense-vs-BM25 accuracy 2x2 v1

**Tag:** `p13-v1` · **Date:** 2026-12-01 · **Status:** frozen design intent.
**Authority:** D-046 (paired accuracy-only 2×2). **Plan:** [`UPDATE_PLAN.md`](../UPDATE_PLAN.md) §5.

## 1. Purpose

P13 is a **paired, accuracy-only** retriever check on the H200. It measures no joules and makes no
dense-energy claim. G13 is descriptive, not an alpha test.

## 2. Frame and conditions

- Frame: the same **1,000** nested P1 question IDs used by the full grid. Disclosed reuse; not a
  fresh sample. Seed `20261201`.
- BM25 arm: the P1/P11 implementation, tokenizer and passage pool, top-32.
- Dense arm: `BAAI/bge-base-en-v1.5`, 768-d, L2-normalised cosine top-32; query instruction
  `Represent this sentence for searching relevant passages: `; passages encoded with no
  instruction. Exact encoder revision: **pre-data** in `data/manifest.json`.
- Both retrievers use the **same passage pool, the same 70-word chunks and the same passage IDs** as
  the new primary BM25 index. The Study 1 pool had 45,651 passages; the new index must match the
  new manifest, not old rows. BM25 and dense index SHA-256 and passage counts are recorded;
  **a mismatch stops P13**.
- Reader: Qwen3-8B AWQ, vLLM, 4,096 context, greedy, thinking disabled, same chat template and nonce
  policy as P11. Same engine version and batch size in both arms; engine version and batch size are
  **pre-data** in the manifest.
- Depths `k=4` and `k=32`. Rows: 1,000 × 2 retrievers × 2 depths = **4,000**.
- Run order randomised within question; both arms run in the same H200 session.

## 3. Long-context probe (diagnostic only)

The 200 longest-prompt P1 IDs, selected by prompt-token count at `k=32` **before any outcome**,
BM25 only, same reader and engine: `k=32` at 4,096 context and `k=64` at 16,384 context = **400**
rows. Record actual prompt tokens. This is a context-budget manipulation check, not a 16k
saturation claim and not a new `k*`.

## 4. Estimand

For retriever `r`, question `q`, depth `k`, let `A_r(q,k)` be exact match. The paired DiD is

```
Δ = [A_dense(4) − A_dense(32)] − [A_bm25(4) − A_bm25(32)]
```

Resample questions with replacement, both arms together, **10,000 draws**, fixed seed `20261201`;
report the 95 % paired bootstrap CI. Also report `A_r(4)`, `A_r(32)`, each arm's depth contrast,
`R(k)`, `Q(k)` and the R×Q terms. McNemar is used only within an arm; Holm applies only if more
than one secondary contrast is added.

## 5. Reading rules fixed in advance

- G13 is descriptive. A CI including zero is a null finding, not a failure. A CI excluding zero is
  reported with sign and magnitude, without a universal retriever claim.
- If dense recall at `k=32` is more than 10 pp below BM25, label the arm a **weak-retriever check**
  and do not generalise a negative DiD to dense retrieval.
- No energy claim, no joules, no hardware comparison. Old dense runs are not reused.

## 6. Integrity

Record prereg hash, encoder and index hashes, manifest hash, engine version, batch size and git
commit. Every number traces to new registered H200 rows. Deviations go to `prereg/amendments.md`
with date, original text, replacement, reason and whether outcome data had been seen, mirrored in
`docs/DECISIONS.md`.
