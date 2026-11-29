# prereg-p11b-v1 — confirmatory replication after two metrology aborts

- **Frozen:** 2026-11-29, before any P11B outcome data exist.
- **Status:** confirmatory **new study**, not an amendment to `prereg-p11-v1`.
- **Authorising decision:** `docs/DECISIONS.md` D-042 (owner, 2026-11-29).
- **Plan of record:** `ROADMAP.md` §4, P11B entry.
- **Hash witness:** `prereg/prereg-p11b-v1.sha256`, also recorded in D-042.

## 1. Why this study exists

P11 attempt 1 was stopped before its block phase because the block arm could not
form the frozen estimand. The restarted P11 night 1 completed its sweep, blocks
and repeats, but its session gates aborted it: post-idle CV 0.416, idle drift
0.114, and k=0 repeat CV 0.336. The block calibration itself passed at every
gated depth.

Those are findings, not results to tune away. P11B is a separately frozen
replication with two procedural corrections decided **before** new data:

1. k=0 remains measured but is diagnostic-only for the repeat gate, as it already
   is for calibration; the repeat gate covers k=4 and k=32.
2. The workstation is locked and allowed to settle before each idle window,
   because display composition is GPU work and caused the post-idle failure.

No accuracy threshold, margin, sample size or energy floor changes.

## 2. Prior exposure (disclosed, not hidden)

The frame is the same 5,870 SQuAD dev IDs, digest
`541adda9d3310018d8c66e47e3d2aac97a179e56e7758e70828978a658ec5ef5`.

- Attempt 1 wrote 3,754 rows covering **537** IDs, then stopped before blocks.
- P11 night 1 wrote 13,699 rows covering **1,957** IDs, then aborted on gates.
- The 537 are a subset of the 1,957, so **1,957 unique IDs have prior model
  outputs** and **3,913 remain untouched**.
- One auditor computed accuracy on the 537 while checking the scorer:
  A(4)=0.5653, A(32)=0.5877, d=-2.24 pp. This is disclosed as partial unblinding.
- The reader is deterministic (temperature 0), there was no adaptive training,
  and no frame, gate or threshold was changed in response to those numbers.

P11B is therefore a **replication on a previously measured frame**, not a claim
that all questions are never-used. The aborted rows stay archived, are never
pooled into P11B, and are not used to choose the frame.

## 3. Question

On SQuAD v1.1 dev with BM25 and `qwen3.5:4b` (Q4, 4096 context, one RTX 3060
Laptop 6 GB), does `k=4` meet a one-sided 5 pp non-inferiority margin against
`k=32`, with at least 20% energy saving per correct answer?

## 4. Design (frozen)

| Item | Value |
|---|---|
| Frame | all 5,870 IDs in `data/splits/p11_fresh.json` |
| Depths | 0, 1, 2, 4, 8, 16, 32 |
| Candidate / reference | k=4 / k=32 |
| Margin | 5 pp, one-sided alpha = 0.05 |
| Savings floor | 20% |
| Sessions | 3 self-contained sessions: 1,957 / 1,957 / 1,956 questions |
| Run ids | `squad_qwen4b_p11b_n1`, `_n2`, `_n3` |
| Per session | quiet idle → sweep → 7 blocks of 200 → repeats at k=0,4,32 → quiet post-idle |
| Block order | shuffled by `seed + 1009 × night`, recorded with the seed |
| Cooldown | 120 s before every block and every repeat block |
| Discard | first 2 queries of each block |
| Nonce | unique 10-hex per request; missing nonce invalidates the row |
| Tail | 0.3 s post-query |
| Quiet desktop | lock workstation + 30 s settle before pre-idle and post-idle |
| Bootstrap unit | contiguous 10-query segments inside each 200-query block |

## 5. Estimands

- Primary energy: **block ratio** `E(k) = Σ_b J_b / Σ_b C_b`.
- Primary accuracy: paired difference `d = A(4) − A(32)` over questions with
  valid rows at both depths.
- Bound: context-clustered one-sided 95% bound, `context_id` as cluster.
- Savings: `1 − E(4)/E(32)` with a bootstrap over the 10-query segments recorded
  inside each block (60 segments per depth across three sessions).
- Per-session files: `raw.csv`, `manifest.json`, `blocks-night-N.json`,
  `repeat-night-N.json`, `context_map.json`, and `sessions/night-N/session.json`.

## 6. Gates (not to be re-thresholded)

| Gate | Rule |
|---|---|
| **G11-R** | context-clustered bound > −5 pp **and** block saving ≥ 20% |
| Idle | pre-warm-up CV ≤ 0.05; post CV ≤ 0.05; \|post−pre\|/pre < 0.10 |
| Calibration | all k ∈ {1,2,4,8,16,32} `factor_csv` in [0.8, 1.4]; k=0 measured, not gated |
| Repeat | max CV ≤ 0.15 at **k=4 and k=32**; k=0 measured and reported, not gated |
| Session stability | block-mean energy at k=4 and k=32 across sessions CV ≤ 0.10 |
| Cross-fit | 5 context-fold cross-fit; k* ≤ 4 on all folds and held-out saving ≥ 20% (descriptive) |

A non-rejection is reported as: "G11-R did not clear 5 pp at 44% power; this is
not evidence that the true loss exceeds 5 pp."

## 7. Power (stated in advance)

At the P1 variance (v = 0.1293) and d = −4.30 pp: **power 0.44** at n = 5,870.
No resize, inflation or cap is permitted. Power is reported as a curve over
d ∈ {−0.060, −0.055, −0.050, −0.045, −0.040, −0.035}.

## 8. Analysis discipline

- One analysis pass after all three sessions are terminal.
- The analyst sees only J, idle, nonce and n_valid per session; correctness is
  locked until every session ledger is terminal.
- The analysis script records the prereg hash, config hash and run commit, and
  refuses on a prereg-hash mismatch.
- The blinded variance checkpoint after session 2 writes only discordance,
  v̂, design effect and N; it cannot change n.
- Aborted sessions are immutable. A further abort requires a new study tag and
  a new owner decision; it is never repaired by editing a ledger or threshold.

## 9. What P11B cannot claim

No universal `k*`. No 2 pp optimum. No certified 5 pp guarantee unless G11-R
passes. No absolute joule figure as a deployment guarantee. No adaptive gain.
No claim that the frame is entirely never-used. Llama 3.2 3B and the 16k probe
remain exploratory. Cloud/H200 joules are separate hardware conditions and are
never pooled with laptop joules.

## 10. Relationship to earlier studies

- P1 remains the first pre-specified test and keeps its verdict.
- P11 remains an aborted study, reported as a metrology finding.
- P11B is the confirmatory replication authorised by D-042.
- P12 remains the train secondary study; its pooled sensitivity is G11b and
  cannot overturn G11-R.
