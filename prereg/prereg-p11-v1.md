# prereg-p11-v1 — second pre-specified 5 pp test on the fresh dev tail

- **Frozen:** 2026-11-29, before any P11 outcome data exist.
- **Status:** confirmatory. This is a **new study**, not an amendment to
  `prereg-freeze-v1`. P1 keeps its own frozen verdict.
- **Authorising decision:** `docs/DECISIONS.md` D-041 (owner, 2026-11-29).
- **Plan of record:** `docs/archive/plans/2026-11-29-phase11-15.md`.
- **Hash recorded in:** `docs/DECISIONS.md` (D-041 addendum) and the run manifest.

## 1. Question

On SQuAD v1.1 dev with BM25 and `qwen3.5:4b` (Q4, 4096 context, one RTX 3060
Laptop 6 GB), does `k=4` meet a one-sided 5 pp non-inferiority margin against
`k=32` on **never-used** questions, with at least 20% energy saving per correct
answer?

## 2. Frame

- Population: SQuAD v1.1 dev, 10,570 questions.
- Consumed before P11: 4,700 (1,200 by P0/P1; 3,500 by the Phase-8 frames).
- **P11 frame: all 5,870 never-used IDs**, `data/splits/p11_fresh.json`,
  digest `541adda9d3310018d8c66e47e3d2aac97a179e56e7758e70828978a658ec5ef5`.
- No sampling choice remains: the frame is the whole tail. If fewer than 5,870
  IDs are available at run time, P11 shrinks and power is recomputed **before**
  any outcome is read.

## 3. Design (frozen)

| Item | Value |
|---|---|
| Depths | 0, 1, 2, 4, 8, 16, 32 |
| Candidate / reference | k=4 / k=32 |
| Margin | 5 pp, one-sided alpha = 0.05 |
| Savings floor | 20% |
| Sessions | 3 nights of ~1,957 questions, each self-contained |
| Per night | idle → sweep → 7 blocks of 200 → repeats at k=0,4,32 |
| Block order | randomised by recorded seed |
| Cooldown | 120 s before every block |
| Discard | first 2 queries of each block |
| Nonce | unique 10-hex per request; missing nonce invalidates the row |
| Tail | 0.3 s post-query |

## 4. Estimands

- Primary energy: **block ratio** `E(k) = Σ_b J_b / Σ_b C_b` (A-007). The sweep
  per-query ratio is a diagnostic only.
- Primary accuracy: paired difference `d = A(4) − A(32)` over questions with
  valid rows at both depths.
- Bound: context-clustered one-sided 95% bound, `context_id` as cluster.
- Savings: `1 − E(4)/E(32)` with a bootstrap over the 10-query segments
  recorded inside each block (A-009).

## 5. Gates (not to be re-thresholded)

| Gate | Rule |
|---|---|
| G11 | clustered bound > −5 pp **and** block saving ≥ 20% |
| G11c | pre-specified inverse-variance combination of P1 + P11, bound > −5 pp |
| Idle | pre-warm-up CV ≤ 0.05 and \|post − pre\|/pre < 0.10, else session aborted |
| Calibration | all of k ∈ {1,2,4,8,16,32} `factor_csv` in [0.8, 1.4]; k=0 measured, not gated |
| Repeat | max CV ≤ 0.15 at k=0, 4, 32 |
| Stability | 5 context-fold cross-fit; k* ≤ 4 on all folds and held-out saving ≥ 20% (descriptive) |

A non-rejection is reported as: "G11 did not clear 5 pp at 44% power; this is not
evidence that the true loss exceeds 5 pp."

## 6. Power (stated in advance)

At the P1 variance (v = 0.1293) and d = −4.30 pp: **power 0.44** at n = 5,870.
The dev universe caps power at 0.595 (all 9,370). Power is reported as a curve
over d ∈ {−0.060, −0.055, −0.050, −0.045, −0.040, −0.035}. No resize is
permitted; the 25,000 cap and 15% inflation are withdrawn.

## 7. Analysis discipline

- One analysis pass after all three sessions are terminal.
- The analyst sees only J, idle, nonce and n_valid per night; correctness is
  locked until the registry shows every session terminal.
- `scripts/05_analyze.py` must refuse on a prereg-hash mismatch.
- Aborted sessions are immutable. A-008 voids attempt 1 before its block phase and
  permits one replacement night on the same ID list despite partial sweep rows;
  the archive stays unanalysed and is never pooled.

## 8. What P11 cannot claim

No universal `k*`. No 2 pp optimum. No certified 5 pp guarantee unless G11 (or
G11c) passes. No absolute joule figure as a deployment guarantee. No adaptive
gain. Llama 3.2 3B and the 16k probe remain exploratory.

## 9. Deviations

Any change after this freeze goes to `prereg/amendments.md` with the date, the
original text, the replacement, the reason, and whether outcome data had been
seen. Mirror it in `docs/DECISIONS.md`.
