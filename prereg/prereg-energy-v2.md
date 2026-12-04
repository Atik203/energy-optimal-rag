# Preregistration — fresh 3060 energy session (`energy-v2`)

**Tag:** `energy-v2` · **Date:** 2026-12-04 · **Status:** frozen before the new host is rented.
**Authority:** owner instruction 2026-12-04 ("new 3060 campaign; saving must be possible");
A-037/D-094. **Plan:** `UPDATE_PLAN.md` §5–§7. This is a **new study tag**, not a re-analysis of
P11m v2/v3 or P14.

## 1. Why a new session

P11m v2 and v3 failed the frozen repeat gate at `k=4` (0.525 and 0.175 against 0.15), and P14
failed the same gate on the 3080 Ti (0.212) plus idle drift (0.116). Both failures are consistent
with a cold first post-cooldown window. The failed sessions are immutable and are **not** re-used
for a saving claim. This prereg records a pre-specified protocol fix and a fresh, self-contained
session; the 5 pp margin, 20 % saving floor, 0.15 repeat gate, 0.05 idle CV and 0.10 drift limit
are unchanged.

## 2. Condition and frame

- One paid RTX 3060 12 GB host, full GPU, ≥6 effective cores, display inactive; selected offer
  `49418523` at `$0.0812/h` base, live `$0.0916/h` with 50 GB disk. One host for this session only.
- Frame: **6,570** SQuAD v1.1 dev questions = P1 first 1,000 nested + P11 5,570 remainder,
  `data/splits/energy_6570.json`, digest
  `5bf17b33c5dc5ac1e8e0cf1bfea4c23ead1e12f724291d09569eb8ded51c1ec7`.
- Depths `k=4` and `k=32`; batch 1; `max_num_seqs=1`; no prefix cache; eager; 4,096 context;
  temperature 0; `top_k=1`; 24 output tokens; thinking disabled; seed `20261201`.
- 13,140 raw sweep rows; 400-question blocks at `k=4/32` (800 windows); four repeat blocks of 30
  questions at `k=0/4/32` (360 windows); 14,300 measurement windows total.

## 3. Post-failure protocol revision (all changes listed)

This is a **post-failure revision**, selected after the P11m v2/v3 and P14 cold-start/idle failures.
It is a new study tag, not a re-threshold. All changes from the failed sessions are:

1. The **120 s cooldown is unchanged**; it remains the frozen master value.
2. **Six discarded warm-up queries** after each cooldown in block calibration and repeats (was
   two). This targets the cold first measured window directly; the measured query count is
   unchanged.
3. **Four repeat blocks of 30 queries** (was three blocks of 20) at `k=0/4/32`.
4. **120 s idle windows and a 300 s quiet settle** before the post-session idle, with the same
   CV ≤0.05 and drift <0.10 gates.
5. The frame changes from the 200/500-question metrology windows to the **6,570-question** P1+P11
   evaluation frame; the block is 400 questions, and the 6,570 IDs are in a seeded random order
   (`20261201`) so the first 400/30 are not a sorted head. The host is a fresh 3060.

No threshold changes: repeat CV 0.15, idle CV 0.05, drift 0.10, block `[0.8,1.4]`, 5 pp and 20 %
remain fixed. No further tuning or rerun follows this prereg.

## 4. Primary analysis

For each question, `y_ik ∈ {0,1}` is normalized exact match. The accuracy contrast is the paired
mean `ΔA = A(4) − A(32)` with a **context-clustered** one-sided 95 % lower bound (resampling the
question's `context_id`, seed `20261201`, 10,000 draws). The 6,570-question accuracy contrast was
already observed on the existing `_v2` rows (**−3.18 pp** [−4.09, −2.27]); the new accuracy branch is
therefore a **consistency/replication check**, not an independent confirmation of accuracy. The new
contribution is the saving branch. Energy per correct answer is `E(k)=ΣJ_block/ΣC_block` from the
400-question block records (the sweep ratio is diagnostic only); the block saving is
`S(4)=1−E(4)/E(32)`, with a 10-query-segment bootstrap interval inside the block records.

**G11-R passes only if** the context-clustered one-sided lower bound on `ΔA` is greater than
`−5 pp` **and** `S(4) ≥ 0.20`. Both branches are required. If either fails, the result is reported
as observed; the gate is not moved and the session is not re-run.

## 5. Integrity and stopping

- New run ID `energy_3060_6570_qwen8b_v1`; no old run ID or prefix glob is reused.
- The run sidecar records the config hash, this prereg hash, model revision, host ID, and commit.
- Temporary-registry smoke first; every stage checks row count and all-rows-`valid=1`; a failed
  gate is terminal `aborted` and immutable.
- The 3060 host is stopped after download/verification; destroy only on explicit owner permission.
- The 3080 Ti and 3060 joules are never pooled; H200 makes no energy claim.
