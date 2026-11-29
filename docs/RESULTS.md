# Results

One page per phase, in the order the study ran. Every number here traces to a registered run or
a registered analysis output; the full write-ups, tables, and caveats are in
[`archive/results/`](archive/results/). Nothing in this file is a deployment guarantee.

| Phase | Question | Verdict |
|---|---|---|
| Pilot (200 q) | Is the energy effect large enough to be worth measuring? | yes: 3.45× between `k=1` and `k=32` |
| P0 | Does the harness reproduce the pilot anchors? | **failed** block calibration at `k=0` |
| P1 (1,000 q) | Is `k=4` non-inferior at a 5 pp margin? | **not supported**; saving 58.17% |
| P2 | Does the direction replicate on a second reader and a multi-hop set? | **HotpotQA yes, Qwen1.5B inconclusive** |
| P3 | Can a learned policy capture the oracle gap? | **no** |
| Router | Does a second, independent router do better? | **no** (0.54% capture) |
| P4 | Does the theory travel across arms? | **local only**; coverage model rejected |
| Phase 6 | Are the inferences robust to clustering, tokens, and selection? | yes; conclusion unchanged |
| Phase 7 | Which energy estimator is stable? | block estimator; saving 65.25% |
| Phase 8 | Is the mechanism reader-side? | yes: dose-response and padding tests |

## Pilot — 200 questions

`E(32) = 157.1` vs `E(1) = 45.5` J/correct (3.45×), and `J(k) = 15.74 + 2.283k` with
`R² = 0.9990`. Accuracy rises from 0.395 to 0.570 and is flat between 0.520 and 0.535 for
`k = 4` to `16`. The context-side share rises from 36.3% at `k=2` to 85.1% at `k=32`, so the
lever is the context the reader must prefill, not BM25. The identity gap is `+0.044`
(95% CI `[-0.050, +0.128]`) at `k=2` and `+0.700` at `k=32`, which is the signature of
over-retrieval. Repeat CV at `k=8` is 3.80% median, 9.24% maximum. The 2 pp rule is dead
(`k*=32` at the boundary, `P = 0.61`); the 5 pp rule is a signal only (69.3% saving,
`N* = 876`, `P = 0.537`); 78.8% oracle gain is a hindsight upper bound. Full write-up:
[`PILOT_EVIDENCE.md`](archive/results/PILOT_EVIDENCE.md).

## P0 — harness check (failed)

1,400/1,400 rows, 0 invalid, unique nonces, prompt ceiling 3,532 tokens, idle 15.573 W at
1.12% CV. Block calibration failed at `k=0` with `factor_csv = 0.7944`, below the fixed 0.8
floor, so no factor was applied, no `blocks.json` was produced, and the run is registered
`invalid`. This is a calibration and thermal-state failure, not a row-collection failure.
[`P0_HARNESS_REPORT.md`](archive/results/P0_HARNESS_REPORT.md)

## P1 — confirmatory (5 pp not supported)

7,000/7,000 rows, 0 invalid; all seven block factors passed (0.8089–1.3111) and were applied;
the `k=0` factor is only 1.1% above the floor.

`A(4) - A(32) = -4.30` pp, one-sided lower bound **-6.17 pp**, `p = 0.2691`, so the 5 pp
non-inferiority criterion is not met by 1.17 pp. The same contrast is clearly nonzero
(two-sided 95% CI `[-6.53, -2.07]`, McNemar `p = 0.0002`), so depth reduction has a measurable
accuracy cost. Saving is **58.17%** `[56.02, 60.14]` on the window estimator and **65.25%**
`[61.27, 69.11]` on the block estimator. `E(1) = 73.71` → `E(32) = 192.59` J/correct;
`R² = 0.9714`; context share 0.209 → 0.807. Selection probability at `k=4` is 0.7244, and
`N* = 6,189` queries. H1 and H4 supported; H3 fails; K3, K5, G1, G2 fail.
[`P1_RESULTS.md`](archive/results/P1_RESULTS.md)

## P2 — replication

Qwen2.5-1.5B: `A(4) - A(32) = +2.00` pp, upper bound `+4.90`, so H7 is **not supported**
(inconclusive, not reversed). HotpotQA: `A(4) - A(10) = -10.80` pp, upper bound `-8.00`, so H7
**is supported** and G5 passes via HotpotQA. Energy is uncalibrated on both arms because at
least one block factor failed, so P2 joules are reported as a range.
[`P2_RESULTS.md`](archive/results/P2_RESULTS.md),
[`P2_RESULTS_HOTPOT.md`](archive/results/P2_RESULTS_HOTPOT.md),
[`P2_RESULTS_LLAMA.md`](archive/results/P2_RESULTS_LLAMA.md),
[`P2_RESULTS_TAXES.md`](archive/results/P2_RESULTS_TAXES.md)

## P3 — learned policy (negative)

Static `k=1` is the validation energy minimum. On test, the policy reaches 0.4194 accuracy at
59.99 J/correct against static 0.4194 at 59.57 J/correct, a saving of **-0.71%**. Against the
matched no-abstention gap of 7.21% that is a capture of **-9.8%** (95% CI `-22.8` to `-1.8`).
Most of the apparent oracle advantage is abstention, not depth routing. G4 fails.
[`P3_RESULTS.md`](archive/results/P3_RESULTS.md)

## Router — second confirmatory null

Under `prereg-qc-router-v1`: capture **0.54%** `[-1.99, +3.29]` at `+0.00` pp accuracy
difference `[-0.30, +0.30]`. 995 of 1,000 questions were routed to `k=4`, so the policy
reproduces the static baseline. The fresh oracle gap was 3.80 pp, below the preregistered 10%
headroom stop rule, which fired.
[`PHASE8_ROUTER_RESULTS.md`](archive/results/PHASE8_ROUTER_RESULTS.md)

## P4 — theory (local)

The coverage model fits poorly on three of four arms (`R²` 0.10–0.88) and the Qwen and Llama
curves are non-monotone, so it is rejected as a general description. Identity gaps are positive
at `k ≥ 4` on P1, Qwen, and Llama (up to +0.70), which flags over-retrieval without certifying a
global optimum. The recall × precision decomposition explains the plateau: recall rises while
conditional reader precision falls, and the two-stage model fits with RMSE 0.015–0.024 against
0.062–0.149 for the one-stage model.
[`P4_RESULTS.md`](archive/results/P4_RESULTS.md),
[`RECALL_PRECISION.md`](archive/results/RECALL_PRECISION.md)

## Phase 6 — inference repair (no new data)

Context clustering: 806 clusters, design effect 0.98, clustered 95% CI `[-6.51, -2.09]`, so the
negative result stands. Energy is affine in prompt tokens (`R²` 0.902) better than in depth
(0.888); conditional on tokens the depth coefficient is -0.11 J/passage (SE 0.11). Cross-fitted
selection picks `k=4` in all five folds with a 58.13% held-out saving, while the preregistered
stability gate stays failed at 0.7244. Holding the gold passage at rank 1 and adding 31
distractors costs 3.73 pp `[0.73, 6.72]`.
[`PHASE6_RESULTS.md`](archive/results/PHASE6_RESULTS.md)

## Phase 7 — block estimator

1,000 disjoint questions per depth, five randomized blocks, 120 s cooldown. Saving **65.25%**
`[61.27, 69.11]` at `k=4` against `k=32`; block-to-block CV 1.2–7.0%; affine slope 2.131 J per
passage `[2.043, 2.219]`. Accuracy reproduces the confirmatory sample within 0.9 pp at every
depth, so the disagreement with the window estimator is an estimator effect, not sampling.
Session variance is negligible under cooldown separation, and the saving reproduces to about one
percentage point while the joule level moves 3–6%.
[`PHASE7_RESULTS.md`](archive/results/PHASE7_RESULTS.md)

## Phase 8 — mechanism (reader-side)

Holding the gold passage at rank 1 and appending 0–31 distractors raises accuracy monotonically
(0.382 → 0.528, +14.6 pp) on fresh rank-1 questions, while the same manipulation lowers it by
3.73 pp where gold alone already suffices: overload is not uniform. Deterministic padding of
`k=4` prompts to `k=32` length recovers 87% of `k=32` energy (75.93 vs 87.22 J/query), and P1
timing gives `J = 13.88 + 0.02549 T_pre + 1.135 T_dec` (`R² = 0.9575` vs 0.8965), pricing
prompt tokens at about 25 mJ each.
[`PHASE8_RESULTS.md`](archive/results/PHASE8_RESULTS.md)

## P11 - aborted confirmatory attempts

Two attempts were made under `prereg-p11-v1`. Neither supplies a confirmatory verdict.

- **Attempt 1:** stopped before the block phase after 3,754 sweep rows (537 questions). The block
  arm did not randomise depth order and recorded no correctness, so the primary block estimand
  could not be formed. Rows are archived at
  `runs/squad_qwen4b_p11/aborted/night-1-attempt-1/`.
- **Restart (`squad_qwen4b_p11_n1`):** completed 13,699 valid sweep rows (zero invalid), seven
  200-question blocks, 20 ten-query segments per depth, and repeats at k=0/4/32. All six gated
  calibration factors passed: k=1 1.182, k=2 1.290, k=4 1.349, k=8 1.347, k=16 1.359,
  k=32 1.128. The session then **aborted**: post-idle CV 0.416, idle drift 0.114, and k=0 repeat
  CV 0.336; k=4 repeat CV 0.121 and k=32 0.101 passed.

The two attempts cover 1,957 unique frame IDs; 3,913 remain untouched. No P11 row is pooled into
P11B. **P11B** was a new study under D-042 with k=0 diagnostic-only for repeats and a manually
locked, settled desktop before each idle window. Its prereg was `prereg/prereg-p11b-v1.md`;
power remained 0.44 at d=-4.30pp and no gate threshold or sample size changed.

## P11B - session 1 terminal abort

P11B session 1 (`squad_qwen4b_p11b_n1`) completed 13,699 valid sweep rows over 1,957 questions,
with zero invalid rows, seven 200-question blocks and repeats at k=0/4/32. All six gated block
calibration factors passed. The session then aborted on two frozen metrology gates:

- idle drift **0.3055** (required `< 0.10`), despite pre-idle CV 0.0083 and post-idle CV 0.0073;
- k=4 repeat CV **1.261399** (required `≤ 0.15`); k=32 repeat CV 0.036015 passed.

P11B is closed as `aborted`. Session 2, session 3 and the G11-R analysis were not started. No
confirmatory accuracy or energy verdict is claimed, and no P11B row is pooled with P1 or P11.
Any continuation requires a new study tag, new frozen preregistration and owner decision.
The immutable terminal record is [`P11B_SESSION1_ABORT.md`](P11B_SESSION1_ABORT.md).

## Claim boundary

No universal `k*`. No 2 pp optimum. No certified 5 pp guarantee: the bound missed by 1.17 pp.
No adaptive-policy gain: two independent designs returned nulls. No absolute joule figure as a
deployment guarantee; the saving is the reproducible quantity. Llama 3.2 3B and the 16k
context-budget probe are exploratory and satisfy no gate. The H200 check is accuracy-only and
never enters an energy table.
