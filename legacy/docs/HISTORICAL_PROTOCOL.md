# Experimental Protocol

**Status:** frozen for P1 (`prereg-freeze-v1`, 2026-11-15) · revised 2026-11-15 for the P0 D-019 protocol · v0.1.1
**Applies to:** SQuAD primary run, 1.5B replication, exploratory Llama 3B panel, HotpotQA
distractor run, boundary probe, 16k context-budget probe, and energy-tax conditions.

This protocol is the operational companion to `docs/MEASUREMENT.md` and
`prereg/PREREGISTRATION.md`. Where they disagree, the preregistration wins for analysis and
this document wins for execution.

> **Current confirmatory execution:** none. P11B session 1 is terminal `aborted` and the study is
> closed. The P1 protocol below remains historical. P11B used per-session run ids and files; the
> operator locked the desktop manually and the runner settled it before each idle window
> (`--manual-lock`, A-010/D-043). P11B measured k=0 repeats but gated only k=4/32. No session 2,
> session 3 or G11-R analysis was started. See `docs/P11B_SESSION1_ABORT.md`.

## 1. Design summary

| Condition | Dataset | n | Depths | Reader | Purpose |
|---|---|---:|---|---|---|
| Primary | SQuAD v1.1 dev | 1,000 | 0,1,2,4,8,16,32 | qwen3.5:4b | 5 pp non-inferiority |
| Replication | SQuAD v1.1 dev | 500 | 0,1,2,4,8,16,32 | Qwen2.5-1.5B-Instruct | H7 replication |
| Exploratory reader | SQuAD v1.1 dev | 500 | 0,1,2,4,8,16,32 | llama3.2:3b Q4 | Reader-family robustness; no gate |
| Distractor | HotpotQA distractor dev | 500 | 0,1,2,4,8,10 | qwen3.5:4b | Multi-hop/distractor stress |
| Boundary | SQuAD v1.1 dev | 200 | 32,48,64 | qwen3.5:4b, 8k | Resolve K2 without truncation |
| Context-budget probe | SQuAD v1.1 dev | 200 | 32,48,64 | qwen3.5:4b, 16k | Truncation/context diagnostic |
| Context control | SQuAD v1.1 dev | 200 | 32 | qwen3.5:4b, 4k | Paired control for the probe |
| Fixed tax | SQuAD subset | 150 | full grid | qwen3.5:4b | `k*` increases |
| Per-passage tax | SQuAD subset | 150 | full grid | qwen3.5:4b | `k*` decreases |

The primary estimand is `E(k) = E[J_k] / E[C_k]`. The primary decision is 5 pp EM
non-inferiority at `k = 4` versus `k = 32`, with at least 20% energy savings. The 2 pp
margin is estimation-only.

## 2. Pre-run checklist

1. Confirm no other GPU job is running (`nvidia-smi`; no `DONE_*` flags from another run).
2. Confirm AC power, screen off, batch size 1, and the fixed power mode.
3. Record GPU model, driver, CUDA runtime, Ollama version, model digest, Python version, and
   the hardware class (local RTX 3060 or shared H200).
4. Record `num_ctx`, `top_k`, and the maximum `k`; confirm `top_k >= max(k_grid)`.
5. Confirm the model tag, quantization, and context match the run config.
6. Record the prereg hash and the config hash in `runs/registry.csv`.
7. Build the BM25 index once and record its build time and passage count.
8. Run the 5-query smoke test; a failed smoke test aborts the run.
9. Measure the 60 s pre-run idle baseline.
10. Run 20 warm-up queries and discard them.
11. Check temperature and SM clock; if the GPU is already throttled, cool to the idle
    temperature before starting.
12. For the 16k probe, confirm `ollama ps` reports 100% GPU and >300 MB headroom; record
    `prompt_tokens` and reject any row where `prompt_tokens + num_predict > num_ctx`.
13. For the H200 accuracy check, confirm power telemetry is unavailable and mark energy
    `not measured`; do not write an energy row.

## 3. Run order and randomization

Questions are processed in a fixed order from the sampled ID list. Within each question, the
depth order is shuffled with the run seed. This makes thermal drift a within-question
nuisance rather than a between-depth confound.

Every request carries a unique 10-hex nonce at the start of the user message. The nonce is
generated per request, not per question. A request without a nonce is a protocol violation and
the row is marked invalid.

The run is split into two halves of 500 questions for the primary condition, with a forced
cooldown between halves. The halves are analyzed together; the split is an operational
break, not a design factor. If the GPU throttles, the block calibration runs at the throttled
steady state, which is the conservative deployment condition.

## 4. Per-query record

Each row in `runs/<run_id>/raw.csv` contains at minimum:

| Field | Meaning |
|---|---|
| `run_id` | Registered run identifier |
| `question_id` | Dataset question ID |
| `k` | Retrieval depth |
| `order_in_question` | Position after shuffling |
| `nonce` | Per-request nonce |
| `correct_em` | Normalized EM (0/1) |
| `correct_lenient` | Lenient span match (0/1) |
| `f1` | Token F1 |
| `prediction` | Model output |
| `gold` | Gold answer (git-ignored file only) |
| `j_gpu_raw` | Raw trapezoidal GPU integral, J |
| `j_gpu_calibrated` | Block-calibrated GPU integral, J |
| `j_retrieval_proxy` | CPU BM25 proxy, J |
| `j_total` | Calibrated GPU + proxy, J |
| `latency_s` | Wall time of the model call |
| `prompt_tokens` | Prompt tokens, if reported |
| `output_tokens` | Output tokens, if reported |
| `gpu_temp_c` | Temperature at call end |
| `sm_clock_mhz` | SM clock at call end |
| `power_mean_w` | Mean power over the call |
| `valid` | 0 if a protocol violation occurred |
| `invalid_reason` | Short code when `valid = 0` |

Raw predictions and gold answers stay in the git-ignored run directory. Aggregate rows go to
`artifacts/ledger.csv`.

## 5. Block calibration

After the main sweep, for each depth in ascending order:

1. Bring the GPU to the sweep's steady thermal state and record temperature and SM clock.
2. Run 20 back-to-back queries using the first 20 question IDs at that depth, with the same
   `post_query_tail_s` as the sweep.
3. Integrate the block as one window and subtract the pre-block idle baseline.
4. Compute `factor_csv = block_total / sum(j_gpu_raw)` over the sweep rows; also record
   `factor_block = block_total / sum(block_windows)` and
   `consistency = factor_block / factor_csv`.
5. Write `factor_csv`, `factor_block`, `consistency`, block duration/energy, temperature,
   clock, and idle power to `blocks.json`. Gate on `factor_csv` in [0.8, 1.4].

All seven depths are measured before the gate is evaluated. If every depth passes, the factors
are applied and the calibrated energy is primary. If any depth fails, no factor is applied
(all-or-nothing; mixing calibrated and uncalibrated depths would make the ratio depend on which
depths passed), `j_gpu_calibrated = j_gpu_raw`, and the run continues to analysis. A completed
sweep is never discarded because a post-sweep block failed; the failure is recorded and the
absolute-energy claim is withheld (D-022).

The calibrated per-query energy is `j_gpu_raw * factor`. Both raw and calibrated values are
retained. The analysis reports both; the calibrated value is primary.

## 6. Repeat and noise block

Three repetitions of 20 identical queries at `k = 8`, with the cooldown at the **start** of
every block, including the first. The coefficient of variation is computed per query across
repetitions (median and maximum). The minimum detectable effect is approximated as `2 × CV`;
if the observed energy effect is smaller, the curve is reported as "not measurable" and K7
fires.

## 7. Energy-tax conditions

Each tax condition reuses the same questions and depths as the primary run's first 150
questions.

**Fixed tax.** A calibrated dummy matmul runs before generation, adding 20% of `a = 15.74 J`
(config: 3.148 J). It touches no prompt token and does not change the answer.

**Per-passage tax.** The same dummy work runs once per retrieved passage, adding 20% of
`b = 2.283 J` per passage (config: 0.457 J/passage).

Calibration is by repeated timing and energy integration until the target is within ±5%.
The tax is applied identically at every depth. The predicted direction is recorded before the
run: fixed tax increases `k*`, per-passage tax decreases it. The test is on the sign, with the
gated and unconstrained optima both reported.

## 8. Exclusions and invalidity

The unit is a question. A **valid row** requires a non-empty nonce, a completed request, and a
power window with no sampler error. A failed or empty generation after a completed request is a
**wrong answer** (`correct = 0`) and is retained, not invalidated; a row is **invalid** only for
a protocol violation: missing nonce, request/backend failure, or sampler error. Descriptive
`A(k)`, `J(k)`, and `E(k)` use every sampled question with a valid row at depth `k`, and
`n_valid(k)` and `n_invalid(k)` are reported at each depth. A question is not dropped from
depth `k` because it has no row at another depth. The primary paired test uses questions with
valid rows at both `k = 4` and `k = 32`; the paired `n`, the discordant counts, and the invalid
counts are reported. There are no outcome-based exclusions: no winsorizing, trimming, or
imputation, and wrong, slow, and throttled answers stay in.

- Do not exclude a slow or wrong answer. Wrongness is data.
- Do not exclude a throttled block. Throttling is recorded and analyzed as a covariate.
- A run aborted before completion is registered with status `aborted`; it is not deleted.
- A context row with `prompt_tokens + num_predict > num_ctx` is invalid, not a wrong answer.
- A 16k row that offloads to CPU is invalid for the local arm; report the hardware limit.
- H200 rows are accuracy-only. Energy = `not measured`; never `0` and never pooled.

## 9. Stop rules

Stop the run and diagnose if:

- more than 2% of rows are invalid,
- the repeat CV exceeds 20%,
- the GPU clock drops below 50% of the starting clock and stays there,
- Ollama reports a prefix-cache hit on a nonce-bearing request,
- a **pre-run** block check falls outside [0.8, 1.4],
- the wall meter disagrees with the integrated energy by more than 2×.

A post-sweep `factor_csv` outside [0.8, 1.4] is not a stop rule. All seven depths are recorded,
no factor is applied, and the run continues under the uncalibrated rule (D-022): the primary
savings and accuracy contrast are reported, and absolute `J`, `E`, `N*`, and `S(k)` are not
claimed.

## 10. Post-run checklist

1. Confirm row counts: `n_questions × n_depths` plus repeats.
2. Confirm every depth has rows for every question, and record any missing rows with their
   invalidity reason.
3. Write `blocks.json`, `raw.csv`, and the run manifest.
4. Add the registry row with the config hash and git commit.
5. Copy the run directory to an external backup once one exists; the backup is deferred
   (D-020), so the P1 run is local-only until then.
6. Verify the checksums in `artifacts/ledger.csv`.
7. Only then run the analysis script.
