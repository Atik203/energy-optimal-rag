# Preregistration — P2 transport and H200 reader panel v1

**Tag:** `p2-v1` · **Date:** 2026-12-02 · **Status:** frozen design intent.
**Parent:** `prereg/prereg-replacement-master-v1.md` · **Plan:** `UPDATE_PLAN.md` §5/§9/§10.
This closes the P2a/P2b coverage gap found in the H200 readiness audit. No P2 row has been collected.

## 1. P2a — HotpotQA transport

- Frame: the locked `hotpot_transport` 500 IDs from `data/splits/replacement_dev.json`, seed
  `20261201`. Reader Qwen3-8B AWQ, pinned revision in the manifest.
- Depths `k ∈ {0,1,2,4,8,10}`, fixed by the 10-paragraph HotpotQA corpus; `k=0` diagnostic.
  Rows: 500 × 6 = **3,000**.
- Metric normalized EM; secondary lenient span and token F1. Report the depth curve and contrast
  with CI using a question-clustered bootstrap, 10,000 draws, seed `20261201`. HotpotQA is a
  **transport** check, not a replication; no pooling with SQuAD estimates.
- H200 accuracy only: no NVML energy, no joules, no hardware comparison.

## 2. P2b — H200 reader panel

- Frame: the locked `dev_all` 10,570 SQuAD dev IDs. Depths `k=4/32`.
- Readers (accuracy only): Llama 3.1 8B AWQ-INT4 (`db1f81ad…`), Qwen3-14B AWQ (`31c69efc…`),
  Gemma 4 12B QAT W4A16 (`1d2c2d7f…`); exact revisions in the manifest. Qwen3-8B AWQ is the
  primary reader and may reuse P11 rows for H3; do not rerun the same model/question/depth.
- Rows: 10,570 × 2 depths × 3 secondary readers = **63,420**.
- Engine vLLM `0.34.0` (D-054/A-012), thinking disabled, 4,096 context, greedy, fresh nonce.
  Batch size is fixed by the 200-question P0 pilot **before the first P2b row**; the resulting value
  is recorded in `data/manifest.json` and the run sidecar. It is not chosen after seeing outcomes.
- Gemma runs with text-only flags: `--max-model-len 4096`, `--gpu-memory-utilization 0.90`,
  `--limit-mm-per-prompt {"image":0,"audio":0}`.
- H3 reports whether the depth contrast is reader-conditional, descriptively. No energy claim and
  no universal reader-independence claim. Four readers form an unbalanced panel.

## 3. Integrity

Record prereg hash, manifest hash, engine version, batch size, config hash and git commit. Every
number traces to new registered H200 rows. Deviations go to `prereg/amendments.md` with date,
original text, replacement, reason and whether outcome data had been seen, mirrored in
`docs/DECISIONS.md`. No gate is re-thresholded after an outcome.
