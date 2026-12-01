# Publishing-strengthening plan (2026-11-29)

> **Superseded 2026-11-29 by [`2026-11-29-phase11-15.md`](2026-11-29-phase11-15.md).**
> This file is kept for provenance. Its numbers (7,500 fresh, ~8,600 remaining,
> 16,500 pooled) were corrected by the final audits: only 5,870 fresh dev IDs
> exist, so P11 is 5,870 and P12 is 10,500 (pooled 16,370).

Consolidates the 1-month GPU plan and the four 80-90% additions. Nothing here is run yet.
All numbers below trace to `analysis/squad_qwen4b_p1/noninferiority.json` and
`analysis/squad_qwen4b_p1/estimates.csv` unless marked ESTIMATE.

## Where we stand

- P1: n=1,000 paired, d=-4.30pp, se=0.01137 (b=44, c=87, discordance 13.1%).
  Lower bound -6.17pp vs -5pp margin → G1/G2 fail. Saving 58.17% [56.02,60.14]
  window, 65.25% [61.27,69.11] block (block supersedes window).
- Selection P(k*=4)=0.7244 < 0.80 → K3/G2 fail; span covers k=4,k=8 → K5 fail.
- G3 pass, G5 pass via HotpotQA, G4 null twice (P3 -9.8%, router 0.54%).
- Power at observed effect: 5pp needs 7,140 pairs (50%) / 16,319 (80%).
  6pp needs 1,211/2,767. 7pp needs 480/1,097. Current n=1,000 has ~15% power at 5pp.
- SQuAD dev pool: 10,570 total, ~1,900 distinct used → ~8,600 left.
  80% power at 5pp (16,319) does NOT fit in remaining dev. 50-60% does.

## 1-month GPU plan (methodology deck keeps current results)

1. **Primary P1b: 7,500 fresh dev IDs, same 5pp/20%/0.80.** 52,500 queries,
   ~30-35h on local RTX 3060 (ESTIMATE from P1 ~4.5h per 7,000 queries).
   3 night chunks, 120s cooldowns, stop if idle CV >0.20. Pre-freeze
   `prereg-freeze-v2` + `prereg/amendments.md` + `docs/DECISIONS.md` BEFORE data.
   Primary = fresh sample only. ~52% power; bound -6.17 → ~-4.98 if point holds.
2. **Secondary: 5,000 SQuAD train IDs, same grid.** ~35k queries, ~20h (ESTIMATE).
   Report separately as "direction holds on train", never pooled with dev primary.
   Answers "dev-only" without touching the primary claim.
3. **Cheap holes, ~8h:** re-run failed P2 calibration blocks (Qwen k=0,1,2 +
   Hotpot k=0) with warmed blocks; 500 IDs x 2 order-seeds for seed robustness;
   H200 MIG accuracy-only on 1,000 fresh IDs (no power telemetry there anyway).
4. Analyse once at the end. Paper keeps 5pp margin — no re-thresholding.

## 80-90% additions (after the month)

1. **80% power primary.** 8,600 dev-fresh + 8,000 train-fresh, stratified,
   pre-frozen, reported separately + pooled with population flag. ~75h GPU (ESTIMATE).
2. **Second energy hardware + wall meter.** Any second NVIDIA card, k=4 vs k=32 x
   500 Q same blocks protocol, plus plug meter on 30-query subsets per condition.
   Wall meter = system-level cross-check only, never per-query, never GPU-only.
   Lifts waiver D-016; record meter make, resolution, AC conditions in manifest.
3. **Dense retriever arm.** E5/BGE on the same 1,000 P1 IDs, same reader,
   k=4 vs 32. Embeddings on CPU, reader on GPU (~10h ESTIMATE). Kills "BM25-only".
4. **G4 null into a bound, 0 GPU.** Formalize `Eπ/Es ≤ (a+bK)/a`: any policy
   spending >X joules on features cannot beat static k=4 at matched accuracy.
   Turns two nulls into an impossibility result using existing logs.

## Vast.ai costing (checked 2026-11-29, on-demand, +storage)

| GPU | Cheapest on-demand | 30h sweep | 100h project |
|---|---|---|---|
| RTX 3060 12GB | ~$0.048/h + ~$0.002/h disk | ~$1.50 | ~$5 |
| RTX 3090 24GB | ~$0.139/h + ~$0.006/h disk | ~$4.35 | ~$14.50 |
| RTX 4090 24GB | ~$0.366/h + ~$0.006/h disk | ~$11.20 | ~$37 |

Account balance is currently $0 — add credits at https://cloud.vast.ai/billing/ first.
Allow ~20% extra for image download, stopped-disk hours, and failed offers.
igy**Hardware rule (AGENTS.md):** Vast.ai energy is a NEW hardware condition.
Never pool Vast joules with local RTX 3060 joules. Report side-by-side only,
under a new freeze tag. Vast is best used for accuracy arms, dense embeddings,
and router work; keep the 5pp energy primary on the laptop.

## Wall-meter protocol (for item 2)

- Use on AC power, same outlet, sleep/hibernate off, no other load.
- Log idle 120s before and after each block; photograph display per block.
- 30-query blocks minimum — single queries are below meter resolution.
- Record: meter make/model, resolution, accuracy spec, voltage, plug/adapter,
  idle watts, block watts, timestamps. Keep NVML as primary; meter is the audit.
