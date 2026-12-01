# Preregistration — P14 secondary energy (RTX 3080 Ti 12 GB) v1

**Tag:** `p14-v1` · **Date:** 2026-12-01 · **Status:** frozen design intent; **gate label pending owner decision**.
**Plan:** [`UPDATE_PLAN.md`](../UPDATE_PLAN.md) §5, §7, §12. **Authority:** D-045.

## 1. Purpose

P14 measures the same primary reader on a **different hardware tier** as a secondary energy
sensitivity. It is not the old same-family 3060 6→12 GB comparison and cannot satisfy the old G14
wording unchanged. A new gate label is required by the owner before P14 may run.

## 2. Condition

- Device: RTX 3080 Ti 12 GB, Vast offer `62344929`, $0.1747/h, 8 h cap ($1.40). One host for this
  arm only; no CPU or accuracy work on it.
- Reader Qwen3-8B official AWQ 4-bit, same quant and pinned revision as the primary; engine chosen
  once by the pilot. Exact revision, engine version and quant format: **pre-data** in the manifest.
- Frame: **500** paired IDs from the nested P1 set; disclosed reuse, not a fresh sample. Seed
  `20261201`. Depths `k=4/32` plus warmed blocks and repeats; ~**3,980** rows.
- Batch size 1, `--max-num-seqs 1`, no prefix cache, no speculative decoding, temperature 0,
  4,096 context, **120 s cooldown**, fresh nonce, shuffled depth order.

## 3. Measurement and gate

- NVML `power.draw` at 100 ms plus 0.3 s tail, trapezoidal, idle-subtracted, clipped; block
  `factor_csv ∈ [0.8,1.4]` all-or-nothing; repeats at `k=4/32` with max CV ≤ 0.15; idle CV ≤ 0.05
  and drift < 0.10; session CV ≤ 0.10.
- `E(k) = ΣJ/ΣC`; `S(k) = 1 − E(k)/E(32)`; paired accuracy contrast with a question-clustered
  bootstrap, 10,000 draws, seed `20261201`.
- **G14 (new label, pending owner):** saving CI lower bound > 0 and the accuracy contrast does not
  reverse. Reported as descriptive; it cannot overturn G11-R.

## 4. Separation rule

3080 Ti joules are **never pooled** with RTX 3060 or laptop joules. P14 is a same-generation,
different-tier sensitivity, not a replication. If same-family is mandatory, P14 is cancelled and
this prereg is superseded by a decision, not silently edited.

## 5. Integrity

Record prereg hash, manifest hash, config hash, hardware condition and git commit. Every number
traces to new registered 3080 Ti rows. Deviations go to `prereg/amendments.md` with date, original
text, replacement, reason and whether outcome data had been seen, mirrored in `docs/DECISIONS.md`.
