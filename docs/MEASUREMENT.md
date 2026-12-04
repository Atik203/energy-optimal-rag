# Measurement protocol — replacement study

**Status:** design for the zero-based Phase 1–16 study. **Authoritative plan:** [`UPDATE_PLAN.md`](../UPDATE_PLAN.md).
The frozen Study 1 protocol is preserved at
[`legacy/docs/HISTORICAL_MEASUREMENT.md`](../legacy/docs/HISTORICAL_MEASUREMENT.md). No measurement
result exists yet.

## 1. What is measured

For a query `q` at depth `k`:

```
J_k(q) = J_ret_k(q) + J_pre_k(q) + J_dec_k(q) + J_fix(q)
```

- `J_ret` — BM25 scoring, index lookup and fetch (CPU; a time-to-joules proxy reported as an
  upper bound because NVML cannot see it).
- `J_pre` — prefill of the query plus `k` passages.
- `J_dec` — decoding of the answer.
- `J_fix` — amortized model load and fixed per-query overhead.

The measured system is the whole call. Retrieval must run as measured: a cached or skipped
retrieval changes the CPU proxy and timing and is forbidden on the primary energy arm.

## 2. Primary sensor

- Library: `pynvml` (`nvidia-ml-py`), field `power.draw`.
- Sample period: 100 ms, with a 0.3 s tail after the call.
- Integral: trapezoidal; subtract `idle_power × duration`; clip at zero.
- Record per query: raw joules, calibrated joules, retrieval proxy, total joules, latency, mean
  power, temperature, SM clock, throttle fraction, prompt/output tokens, validity code.
- Wall meter stays waived. It is not part of the primary estimator.

## 3. Engine and run control

- One model, one quantization, one engine per energy dataset. vLLM batch 1 with
  `--max-num-seqs 1`. The engine is fixed to vLLM 0.34.0 by owner decision D-054/A-012; the
  200-question pilot verifies metrology but does not choose an engine. Never mix engines.
- No prefix caching, no speculative decoding, temperature 0, 4,096 context, fixed max tokens.
- **120 s cooldown** before every block; record temperature, clocks and throttling.
- Fresh nonce per request; shuffled depth order within each question; retrieve once at `k=32`.
- H200 accuracy-only work may batch, but no joules are claimed there. A future batched energy arm
  needs a new estimand and a batch-level NVML integrator; it cannot be mixed with batch 1.

## 4. Idle baseline

- Pre-idle and post-idle windows with the operator-controlled workstation state settled.
- Idle CV ≤ 0.05 and drift < 0.10. Idle power is subtracted from every raw integral.
- A failed idle gate is terminal `aborted`. No re-threshold after seeing the outcome.

**energy-v2 scope note (A-037/D-094, 2026-12-04).** The fresh `energy-v2` session uses the fixed
120 s cooldown, six discarded warmups, four repeat blocks of 30, 120 s idle windows with a 300 s
settle, a 400-question block, and the 6,570-question P1+P11 frame. Thresholds are unchanged. The
sections below describe the earlier P11/P14 protocol; they are not silently rewritten.

## 5. Block calibration

- Per gated depth, 20 back-to-back queries in one warmed block.
- `factor_k = block_J / Σ raw_J`, gate `[0.8, 1.4]`.
- The gate uses `factor_csv`, not the within-block factor: a within-block factor is structurally
  near one and can hide a cold/warm sweep mismatch. Record both plus consistency.
- **All-or-nothing** across the gated depths. If any depth fails, apply no factor, use raw energy,
  report the failure with all measured factors, withhold absolute `J`, `E`, `N*` and `S(k)`, and
  keep the calibration-invariant ratio `1 − E(4)/E(32)` (D-022). Mixing calibrated and uncalibrated
  depths is forbidden.

## 6. Repeats and stability

- Repeats at `k=0/4/32`, 3 blocks × 20 identical queries.
- Repeat gate: max CV ≤ 0.15 at `k=4/32` only; `k=0` is diagnostic.
- Session-stability CV ≤ 0.10 across sessions; neighbour-invariance check; saving CI bootstrapped
  over 10-query segments inside blocks.
- All seven depths are measured before any gate is evaluated.

## 7. Estimands

- `E(k) = Σ_q J_qk / Σ_q C_qk` — joules per correct answer, a ratio of sums.
- `S(k) = 1 − E(k)/E(32)` — fraction of the `k=32` cost no longer spent. The `1 −` makes it
  bounded (0 = no saving, 1 = free), level-independent under a common scale factor, and
  calibration-invariant.
- Accuracy contrast: paired per-question differences, question-clustered bootstrap; McNemar only
  for the separate nonzero check.
- G11-R: one-sided non-inferiority bound > −5 pp **and** block saving ≥ 20 %. Both must pass.
  A 5 pp margin is a scientific tolerance, not an error rate; the α = 0.05 controls the chance of a
  wrong safety claim.

## 8. Reporting

- Report CIs and run IDs with every number. An uncalibrated arm is labelled uncalibrated.
- No absolute joules, `E(0)`, `N*` or intercept as claims without a passed calibration.
- No energy claim from H200, from the 16k probe, or from the P13 dense arm.
- Old Study 1 numbers are historical only and cited from `legacy/`; never pooled with new data.
