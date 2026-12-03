# Preregistration — replacement rerun v1

**Tag:** `replacement-rerun-v1` · **Date:** 2026-12-04 · **Status:** frozen before any rerun row.
**Authority:** D-082/A-026/A-027, owner instruction 2026-12-04.
**Plan:** [`UPDATE_PLAN.md`](../UPDATE_PLAN.md). This file defines analysis intent; it is not a result.

## 1. Purpose

The 1,400 P0, 7,000 P1 and 11,140 P11 rows collected 2026-12-03 are **immutable and invalid**:
all carry `valid=0`, `invalid_reason=model_reload` (D-081). No result may be claimed from them.
This prereg freezes a rerun under a **new study tag** after the two code fixes (A-026, A-027).

## 2. Frozen design (unchanged)

All hypotheses, estimands, frames, digests, model/engine pins and gates of
`prereg-replacement-master-v1` apply unchanged:
- 5 pp non-inferiority margin, 20 % savings floor, 120 s cooldown, idle `CV <= 0.05`,
  block factor `[0.8, 1.4]`, repeat `CV <= 0.15`, no re-thresholding.
- Frames reused with disclosure: A-020 P1 1,000 nested IDs (`18a08ae6…`), A-021 P11
  `dev_remainder` 5,570 / P11m first 200, A-024 expansion IDs 1,001–2,000
  (`b5d4cefe…`), A-023 P8 first 120 `dev_all` (`c0920cf6…`).
- Reader Qwen3-8B official AWQ 4-bit, revision `4da05a8e…`, vLLM `0.34.0`, batch 1,
  thinking disabled; one paid RTX 3060 12 GB host, instance `63891410`.

## 3. New run IDs

`p0_pilot_qwen8b_v2`, `p1_scenario_a_qwen8b_v2`, `p11_scenario_a_qwen8b_v2`,
`p11m_scenario_a_qwen8b_v2_n1`, `p1b_expansion1000_qwen8b_v2`, `p8_padding_qwen8b_v2`.
No prefix glob may match an old or invalid run. Expected sweep rows: 1,400 / 7,000 / 11,140 /
1,400 / 7,000 / 600; P11m also writes block and repeat artefacts to JSON.

## 4. Execution and integrity

Each stage has a tiny temporary-registry smoke and a row-count gate. No stage is retried
automatically; a failure stops the chain and is reported. The code commit producing the data
is `96aa08a` or later, recorded in each run sidecar. After local download and verification,
stop (do not destroy) instance `63891410`; destroy only on explicit owner permission (D-078).

## 5. Claim boundary

No universal `k*`; no result claimed from the invalid `_v1` rows. G11-R and every gate remain
unevaluated until the rerun rows exist and pass their frozen checks. Deviations go to
`prereg/amendments.md` and `docs/DECISIONS.md`.
