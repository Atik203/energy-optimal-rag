# Preregistration — fresh 3060 energy session (`energy-v2b`)

**Tag:** `energy-v2b` · **Date:** 2026-12-04 · **Status:** frozen before any session row; the host is
rented but no data exists.
**Authority:** owner instruction 2026-12-04 ("new 3060 campaign; saving must be possible");
A-037, A-038, A-039 and A-040; D-094, D-096, D-097 and D-098. **Plan:** `UPDATE_PLAN.md` §5–§7.
This is a **new study tag**, not a re-analysis of P11m v2/v3 or P14. It supersedes the interim
`energy-v2` text, which is retained as immutable history.

## 1. Why a new session

P11m v2 and v3 failed the frozen repeat gate at `k=4` (0.525 and 0.175 against 0.15), and P14
failed the same gate on the 3080 Ti (0.212) plus idle drift (0.116). Both failures are consistent
with a cold first post-cooldown window. The failed sessions are immutable and are **not** re-used
for a saving claim. This prereg records a pre-specified protocol fix and a fresh, self-contained
session; the 5 pp margin, 20 % saving floor, 0.15 repeat gate, 0.05 idle CV and 0.10 drift limit
are unchanged.

## 2. Condition and frame

- One paid RTX 3060 12 GB host, full GPU, ≥6 effective cores, display inactive; selected offer
  `63860547` (16 effective cores, 32 GB RAM, 312 Mbps, 50 GB disk, `$0.1559/h` all-in), instance
  `64090852` under A-038. One host for this session only.
- Frame: **6,570** SQuAD v1.1 dev questions = P1 first 1,000 nested + P11 5,570 remainder,
  `data/splits/energy_6570.json`, digest
  `5bf17b33c5dc5ac1e8e0cf1bfea4c23ead1e12f724291d09569eb8ded51c1ec7`, seeded random order
  (`20261201`) with order hash
  `9658d75ae597963d85ccb861c31b0c279f68566925f40c92642a994acd67ed97`.
- Depths `k=4` and `k=32`; batch 1; `max_num_seqs=1`; no prefix cache; eager; 4,096 context;
  temperature 0; `top_k=1`; 24 output tokens; thinking disabled; seed `20261201`.
- 13,140 raw sweep rows; 400-question blocks at `k=4/32` (800 windows); four repeat blocks of 30
  questions at `k=0/4/32` (360 windows); 14,300 measurement windows total.

## 3. Pre-specified protocol fix

The measured protocol is fixed as follows. The master **120 s cooldown is unchanged**; the changes
from the failed sessions are the warm-up and repeat geometry:

1. **120 s cooldown** before every block and repeat stage (the master value; unchanged).
2. **Six discarded warm-up queries** after each cooldown in block calibration and repeats (was
   two). This targets the cold first window directly; the measured query count is unchanged.
3. **Four repeat blocks of 30 queries** (was three blocks of 20) at `k=0/4/32`.
4. **120 s idle windows with a 300 s quiet settle** before the post-session idle, with the same
   CV ≤0.05 and drift <0.10 gates.

The run records `block_warmup_queries=6`, `repeat_warmup_queries=6`, both cooldowns as 120 s, and
`block_size=400`; the analysis fails closed if any of these differ.

The repeat gate remains **max CV ≤0.15 at `k=4/32`**; `k=0` is measured but not gated. The block
gate remains `factor_csv ∈ [0.8,1.4]` at `k=4/32`, all-or-nothing. No threshold is changed.

## 4. Primary analysis

For each question, `y_ik ∈ {0,1}` is normalized exact match. The accuracy contrast is the paired
mean `ΔA = A(4) − A(32)` with a **context-clustered** one-sided 95 % lower bound (questions that
share a SQuAD context are one cluster), seed `20261201`, 10,000 bootstrap draws. Energy per correct
answer is `E(k)=ΣJ/ΣC` computed from the **block** records; the block saving is
`S(4)=1−E(4)/E(32)`, with a paired 10-query-segment bootstrap interval inside the block records
(the same segment indices are used for both depths). Sweep-row energy is diagnostic only and does
not enter the gate.

**G11-R passes only if** the one-sided lower bound on `ΔA` is greater than `−5 pp` **and**
`S(4) ≥ 0.20`. Both branches are required. If either fails, the result is reported as observed; the
gate is not moved and the session is not re-run.

**Prior-accuracy consistency check.** The completed P1/P11 rows give a 6,570-question accuracy
contrast of −3.18 pp [−4.09, −2.27] on the same question frame. That earlier run is **not
independent** of this session and is not a gate input; it is disclosed only as a consistency check
on the new measurement. No energy claim is made from it.

## 5. Integrity and stopping

- New run ID `energy_3060_6570_qwen8b_v1`; no old run ID or prefix glob is reused.
- The run checkpoints and sidecar bind the config hash, this prereg hash and its `.sha256` witness,
  model revision, host, commit, split digest, order hash and raw-file hash. The analysis recomputes
  and compares every one; a missing or mismatched checkpoint is not claimable.
- The raw gate requires exactly 13,140 rows over the exact `6,570 × {4,32}` key set, all
  `valid=1`; a protocol or raw failure is terminal `aborted` and immutable.
- Temporary-registry smoke first; the registry must read `completed` before the claim gate opens.
- The 3060 host is stopped after download/verification; destroy only on explicit owner permission.
- The 3080 Ti and 3060 joules are never pooled; H200 makes no energy claim.
