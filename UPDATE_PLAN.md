# UPDATE_PLAN — zero-based Phase 1–16 replan

**Status:** planning document, 2026-11-30. Not a preregistration and not a result.
**Purpose:** define a complete Phase 1–16 experiment from a zero-data starting point, keep the paid
Vast.ai cost near **$5–$7**, and use the free H200 18 GB slice for accuracy-only work.

This document does **not** change the claim boundary, frozen historical preregistrations, or any
existing registry row. It is a proposal for a new study programme. A new preregistration must be
frozen before any new GPU row is written.

---

## 1. Starting assumptions

- Only code and repository infrastructure exist.
- No prior run IDs, raw rows, splits, outcomes, or registry rows are reused.
- All old P0–P16 runs are historical and excluded from the new analysis.
- New run IDs, new splits, new preregistration, new registry rows.
- SQuAD dev has **10,570** questions; SQuAD train has **10,500** usable questions.
- H200 is a shared `1g.18gb` slice, free but not dedicated. One job at a time.
- Paid cloud is the only cash cost. Local CPU is used for analysis, figures and paper work.
- All cost figures are estimates from live Vast.ai offers checked 2026-11-30. They are not
  reservations.

---

## 2. Claim boundary

The study still asks whether an interior depth can replace `k=32` at a stated accuracy margin with
a real energy saving. It does not claim a universal `k*`.

**Primary energy claim:** only the Qwen3-8B reader on the RTX 3060 12 GB condition.
**Accuracy-only secondary claims:** Llama 3.1 8B, Qwen3-14B and Gemma 4 12B on H200.
**P14 energy condition:** Qwen3-8B on the RTX 3080 Ti 12 GB condition, reported separately.

Rules:

- Cloud and laptop/other-hardware joules are never pooled.
- Energy is GPU NVML integral only; wall meter stays waived.
- 5 pp margin, 20% savings floor and 120 s cooldown are not re-thresholded after outcomes.
- A failed metrology gate is `aborted`, never relabelled `completed`.
- H200 cannot supply an energy claim (no usable per-instance power telemetry).

---

## 3. Model panel

| Role | Model | Quantization / revision | Hardware | Energy? |
|---|---|---|---|---:|
| **Primary** | Qwen3-8B | AWQ 4-bit, pinned HF revision | RTX 3060 12 GB | **Yes** |
| Secondary family | Llama 3.1 8B Instruct | AWQ-INT4, pinned revision | H200 18 GB | No |
| Secondary size | Qwen3-14B | Q4/AWQ, pinned revision | H200 18 GB | No |
| Secondary generality | Gemma 4 12B | official QAT W4A16 (`google/gemma-4-12B-it-qat-w4a16-ct`) | H200 18 GB | No |

Do not use Qwen3.5-9B community “AWQ” as the primary energy model. It is not a true 4-bit model and
its effective bits-per-weight vary across community repos. Qwen3.5 has no 8B member.

Gemma 4 12B H200 settings:

```text
--max-model-len 4096
--gpu-memory-utilization 0.90
--limit-mm-per-prompt '{"image":0,"audio":0}'
```

Disable thinking for every reader. Pin model revision, tokenizer, chat template, vLLM version and
quantization format in the manifest.

---

## 4. Dataset roles

| Dataset | Questions | Role |
|---|---:|---|
| SQuAD dev | **10,570** | Primary confirmatory sample |
| Nested SQuAD dev | **1,000** | Full seven-depth pilot/mechanism subset |
| Nested stability subset | 3,000–5,000 | Optional larger full-grid stability check |
| SQuAD train | **10,500** | P12 train secondary/pooled sensitivity |
| HotpotQA dev subset | 500–1,000 | P2 reader/retriever transport |
| NQ-open | 1,000 | P16 second corpus |
| NQ scoped Wikipedia | 1M passages | Persisted sparse index for P16 |

**Reuse disclosure:** because all 10,570 dev questions are used by the primary, P2/P8/P13/P14 reuse
pre-specified dev subsets. They are not “fresh.” P12 train and P16 NQ are separate populations.

**Power planning:** at the historical paired variance, the 10,570-question dev-only test has about
**0.64 power** at d = −4.30 pp. The dev + 10,500 train pre-specified pooled sensitivity is about
**0.86 power** under the same effect and population assumptions. Neither is a guarantee.

---

## 5. Phase plan

| Phase | Work | Questions | Depths | Rows | Hardware | Paid cost |
|---|---|---:|---:|---:|---|---:|
| P0 | Pilot + metrology | 200 | 7 | 1,400 | RTX 3060 | small |
| **P1** | Nested mechanism pilot | **1,000 dev** | **7** | **7,000** | RTX 3060 | small |
| P2 | Reader/retriever/context + HotpotQA | 500–1,000 per arm | 2–7 | ~4,000 | H200 | $0 |
| P3 | Policy | — | — | — | CPU | $0 |
| P4 | Theory/simulations | — | — | — | CPU | $0 |
| P5 | Paper figures/draft (merged writing workstream with P10/P15) | — | — | — | CPU | $0 |
| P6 | Inference repair | — | — | — | CPU | $0 |
| P7 | Metrology | integrated into P1/P11 | — | — | RTX 3060 | included |
| P8 | Causal/router + padding energy | ~2,000 accuracy; 600 energy | 2–6 | — | H200 + 3060 | small |
| P9 | Optional | skip | — | — | CPU | $0 |
| P10 | Paper draft/artifact | — | — | — | CPU | $0 |
| **P11** | **Primary confirmatory** | **10,570 dev** | **k=4/32** | **21,140** | RTX 3060 | main |
| **P12** | **Train secondary** | **10,500 train** | **k=4/32** | **21,000** | H200; contamination kill-gate | $0 |
| P12b | Seed robustness | 500 IDs × 2 seeds | k=4/32 | ~2,000 | H200 | $0 |
| P12c | P2 calibration re-fix | small blocks | k=0/1/2 | ~800 | RTX 3060 | small |
| P13 | Dense + long-context; embeddings on CPU, reader H200 | 1,000 dev subset | k=4/32 + 16k/k64 overflow | ~2,400 | H200 | $0 |
| P14 | Secondary energy | 500 dev subset | k=4/32 | 7 blocks × 200 per condition + repeats (~2,800 + 180) | **3080 Ti 12 GB, same-generation different-tier** | secondary |
| P15 | Final paper/artifact/release; DOI pending Zenodo token | — | — | — | CPU | $0 |
| **P16** | **NQ-open second corpus; 1M-passage index, normalized EM + token-F1** | **1,000 NQ** | **7** | **7,000** | H200 | $0 |

### Nested P1/P11 rule

The 1,000 P1 questions are **included** in the 10,570 P11 frame. Do not run a separate 1,000-row
confirmatory study and then rerun the same 1,000 at k=4/32. The design is:

- 1,000 nested questions: full seven-depth mechanism grid;
- remaining 9,570: k=4/32 only;
- total unique SQuAD primary rows: **7,000 + 19,140 = 26,140**.

If more stability evidence is required, expand the full-grid subset to 3,000 or 5,000. That adds
rows but does not duplicate the full k=4/32 sample.

P12 is accuracy-only. The dev+train pooled analysis is G11b: an estimate with CI, no pass/fail
threshold, and it cannot overturn G11-R. P2/P12c use the same primary Qwen3-8B reader; HotpotQA
transport uses that reader unless a new prereg names a different one.

### Gate summary

| Gate | Criterion | Notes |
|---|---|---|
| **G11-R** | context-clustered one-sided bound > −5 pp AND block saving ≥ 20% | primary Qwen3-8B / 3060 |
| G12 | train point estimate same sign as dev + seed DiD interval covers zero | P12 H200 accuracy |
| G13 | dense-vs-BM25 DiD with CI | descriptive, no shape claim |
| G14 | saving CI lower bound > 0 and accuracy contrast does not reverse | 3080 Ti condition |
| G15 | clean-room repro, secret scan, DOI recorded | CPU/release |
| G16 | knee reproduced in shape on SQuAD and NQ, or pre-frozen heterogeneity | accuracy-only |

A larger sample improves precision but does not guarantee G11-R, K3 or K5. Gate results are reported
as observed, never re-thresholded.

---

## 6. Hardware and paid-cloud choices

| Device | Current offer | $/h | VRAM | Reliability | Use |
|---|---:|---:|---:|---:|---|
| RTX 3060 12 GB | 59241170 | **$0.0681** | 12 GB | 0.9985 | Primary energy |
| RTX 3080 Ti 12 GB | 62686897 | **$0.1727** | 12 GB | 0.9960 | P14 secondary energy |
| H200 18 GB | university `uiu-h200` | **$0** | 18 GB | shared | Accuracy-only |

The RTX 3080 Ti is **Ampere same-generation, different-tier**, not a same-model RTX 3060 comparison.
P14 must be labelled that way and never pooled with the 3060. Do not use H100, RTX 4090 or RTX 5090
for the paid primary. They do not improve the budget.

H200 restrictions: one job, `tmux`/`screen`, stop idle jobs, project space only, no sudo or driver
changes, ≤200 GB, no energy claim.

---

## 7. Cost scenarios

### A. Minimum cost: full dev k=4/32 + 1,000 nested full grid

| Item | Estimate |
|---|---:|
| RTX 3060 primary | **20–29 h × $0.0681 = $1.37–$1.98** |
| P14 RTX 3080 Ti | **8–10 h × $0.1727 = $1.38–$1.73** |
| H200 accuracy-only | **$0** |
| Storage/setup/contingency | **$2–$3** |
| **Total** | **~$4.75–$6.70** |

Wall-clock with H200 parallel: **45–65 h**.
Acceptance outlook: **~87–90%**, conditional.

### B. Better stability: 10,570 k=4/32 + 5,000 full grid

| Item | Estimate |
|---|---:|
| RTX 3060 primary | **30–41 h × $0.0681 = $2.04–$2.79** |
| P14 RTX 3080 Ti | **$1.38–$1.73** |
| H200 accuracy-only | **$0** |
| Storage/setup/contingency | **$2–$3** |
| **Total** | **~$5.40–$7.50** |

Wall-clock: **55–75 h**. Acceptance outlook: **~88–91%**, conditional.

### C. Full seven-depth on all 10,570

| Item | Estimate |
|---|---:|
| RTX 3060 primary | **40–53 h × $0.0681 = $2.72–$3.61** |
| P14 RTX 3080 Ti | **$1.38–$1.73** |
| H200 accuracy-only | **$0** |
| Storage/setup/contingency | **$2–$3** |
| **Total** | **~$6.10–$8.30** |

Wall-clock: **70–95 h**. This is above the soft $5–$7 target.

### D. Hard $5–$6 cap

Use scenario A, keep one 3060 host, use the 200-question pilot, avoid retries, and use the 3080 Ti
for only 8 hours. Scenario A is the closest fit.

---

## 8. H200 schedule

H200 is free but shared. One job at a time.

| Work | Rows | Estimated wall-clock |
|---|---:|---:|
| P2 arms + HotpotQA | ~4,000 | 2–4 h |
| P12 train | 21,000 | 8–12 h |
| P12 seed robustness | ~2,000 | 1–2 h |
| P13 dense/overflow | ~2,400 | 2–4 h |
| P16 NQ-open, 7 depths | 7,000 | 10–18 h |
| Three secondary models on dev, k=4/32 | 63,420 | 20–30 h |
| **Total** | **~100,000 rows** | **35–60 h** |

If 35–60 h is too much, reduce the three secondary models to a fixed 5,000-question dev subset.
That reduces H200 time without affecting the primary Qwen3-8B confirmatory sample.

---

## 9. vLLM and measurement rules

### Primary energy
- One model, one quant, one engine.
- Batch size 1.
- `--max-num-seqs 1`.
- No prefix caching, no speculative decoding.
- vLLM or Ollama chosen once after a 200-question benchmark; do not mix engines in one energy
  dataset.
- 120 s cooldown, 4k context, temperature 0.

### Accuracy-only H200
- vLLM batching allowed.
- Same prompts and retrieval; model-specific chat templates recorded.
- Thinking disabled.
- No energy claim.
- Pin vLLM version, model revision and quant format.

### Batching warning
Batching changes per-query energy attribution. If a batched energy arm is added, it must use
batch-level NVML integration and be preregistered as a new estimand. It cannot be mixed with the
batch-1 primary.

---

## 10. Cloud cost reductions that are valid

1. **Full sample only at k=4/32.** This is the biggest saving.
2. **Nested full-grid subset.** Do not run seven depths on all 10,570.
3. **H200 for all accuracy-only work.** Zero paid cost.
4. **One 3060 host for the whole primary campaign.** Avoid repeated image/model setup.
5. **One 200-question pilot**, not a separate 50-question smoke.
6. **One 3080 Ti host for P14 only.** Do not rent it for CPU or accuracy work.
7. **CPU analysis locally.** P3–P6, P9, P10, P15 have zero GPU cost.
8. **No spot market for confirmatory energy.** Interruptions can waste a session and violate the
   immutable-abort rule.
9. **No H100/4090/5090.** They raise hourly cost more than they reduce this workload’s wall time.
10. **No A5000** if the 3080 Ti is acceptable for P14; the 3080 Ti is cheaper for the same
    approximately 8-hour arm.
11. **Benchmark the 4-core cheap 3060 vs the 16-core 3060.** The 16-core offer costs $0.0809/h
    versus $0.0681/h; it wins only if it reduces total runtime by more than about 19%. Run the
    200-question pilot on both before committing.
12. **Benchmark vLLM batch 1 vs Ollama** for the primary. Use vLLM only if it is faster and passes
    the same metrology gates; otherwise use Ollama for energy and vLLM only for H200 accuracy.
13. **RTX 3080 10 GB fallback for P14.** At $0.1081/h it saves about $0.50 versus the 3080 Ti, but
    it has lower reliability and tighter VRAM. Use only if the 8B AWQ run passes the pilot.
14. **Do not rent a second paid host for CPU work.** Data prep, index work, analysis and paper are
    local CPU tasks.

---

## 11. What is still missing before any paid run

These are prerequisites, not optional:

- [ ] Owner authorises the cloud hardware conditions, including RTX 3080 Ti P14. Existing D-B only
      names RTX 3060 12 GB for P14.
- [ ] Owner sets the cash cap for this zero-based programme. Target $5–$7; hard ceiling must be
      explicit.
- [ ] Owner accepts the new-study tags (D-E or successor) and freezes a new master preregistration
      and phase tags before data. Existing P1/P11/P11B preregistrations are historical.
- [ ] P12 prereg: train 10,500, seed robustness, contamination gate, pooled sensitivity.
- [ ] P16 prereg: NQ-open, 1M-passage corpus, index hash, licence, storage, scoring.
- [ ] P14 prereg/amendment: 3080 Ti 12 GB as a separate hardware condition, not pooled.
- [ ] Confirm H200 CPU RAM, disk and 200 GB quota for the NQ index.
- [ ] Record the H200 driver/CUDA/slice environment in `docs/DECISIONS.md` before accuracy-only
      confirmatory use.
- [ ] Confirm vLLM/model revisions and quant formats.
- [ ] Confirm 200-question pilot and 120 s cooldown.
- [ ] Registry/manifest rows will use new exact run IDs only; no old-row reuse and no prefix glob
      that can match an aborted run.
- [ ] No paid instance launched until the pilot and prereg gates pass.

---

## 12. Gap check against existing plans

| Existing plan item | Covered here? |
|---|---|
| SQuAD dev primary | Yes, 10,570 |
| SQuAD train 10,500 | Yes, P12 H200 |
| P12 seed robustness 500 × 2 seeds | Yes, P12b H200 |
| P2 calibration re-fix | Yes, P12c 3060 |
| HotpotQA transport | Yes, P2 H200 |
| P13 dense + 16k overflow | Yes, H200 |
| P14 500 paired energy | Yes, 3080 Ti |
| P16 NQ-open 1,000 | Yes, H200 |
| P16 1M-passage scoped corpus | Yes, CPU/H200 |
| P16 seven depths | Yes |
| P8 causal/router | Yes, H200 + padding 3060 |
| P3/P4/P6/P9/P10/P15 CPU | Yes |
| 120 s cooldown | Yes |
| 200-q pilot | Yes |
| Four-model panel | Yes |
| H200 18 GB restriction | Yes |
| Cloud energy separate condition | Yes |
| Claim boundary | Yes |
| Old P11/P11B rows excluded | Yes |

Explicit non-reuse: the old 5,870 frame is not used as a sampling frame. It is only a historical
arithmetic consequence of consumed IDs. The new plan starts from the full 10,570 dev pool.

---

## 13. Recommended choice

Run **scenario A** first:

- Qwen3-8B AWQ primary on RTX 3060.
- 10,570 dev at k=4/32.
- 1,000 nested at seven depths.
- P12/P13/P16 and three secondary models on H200.
- P14 on RTX 3080 Ti.
- One 200-question pilot.
- 120 s cooldown.
- Target cost **$5–$7**, wall-clock **45–65 h**.

If the 1,000-question stability result is too unstable, expand the nested full-grid set to 3,000
or 5,000 before touching the confirmatory sample. Do not expand after seeing the primary outcome.
