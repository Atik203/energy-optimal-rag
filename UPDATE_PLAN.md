# UPDATE_PLAN — zero-based Phase 1–16 replan

**Status:** owner-confirmed replacement plan, 2026-12-01; implementation note 2026-12-03. Hard
Vast.ai cap **$8**. Not a preregistration, not a result, and not a claim.

**Implementation note (2026-12-03):** all 13 queued H200 accuracy runs completed and were
downloaded locally (101,820 rows across 13 run IDs). The downloaded files are byte-identical to the
host and pass row-count, registry, raw-hash and provenance checks
(`writing-support/H200_VERIFICATION.md`). The runs are **not analyzable**: Qwen3-8B-AWQ and
Qwen3-14B-AWQ emitted an unclosed `<think>` block within the 24-token cap, giving `correct_em=0`
under the frozen scoring rule; P16 also contains 998 `reader_error` rows. No gate is evaluated and
no accuracy or energy result is claimed. A fix requires a new prereg/amendment, new run IDs and an
owner decision (`AGENTS.md` §4 and §13); post-hoc tag stripping or re-scoring is not permitted.
That fix is now **prepared but not launched** (A-016/D-073): direct `enable_thinking=False`, 11 new
`h200r_..._v1` configs and the frozen `h200-rerun-v1` preregistration cover 59,540 new rows, with
42,280 Llama/Gemma P2b rows retained. No GPU job has been started under the new tag.
**Purpose:** define a complete Phase 1–16 experiment from a zero-data starting point, keep paid
Vast.ai cost at or below **$8**, and use the free-but-shared H200 18 GB slice for accuracy-only work.

This is a **replacement study**, confirmed under D-045. The old laptop study is removed from the
new paper/analysis, but its registry rows remain immutable historical records. The primary hardware
condition changes from laptop RTX 3060 6 GB to Vast RTX 3060 12 GB. A new frozen preregistration is
still required before data.

---

## 1. Starting assumptions

- Only code and repository infrastructure exist.
- No prior run IDs, raw rows, splits, outcomes or registry rows are reused.
- Old P0–P16 runs remain historical and are excluded from this analysis.
- New run IDs, new splits, new preregistration, new registry rows.
- SQuAD dev has **10,570** questions.
- SQuAD v1.1 train has **87,599** questions; P12 draws a fixed **10,500** sample.
- H200 is a shared `1g.18gb` slice, free but not dedicated. One job at a time.
- Paid cloud is the only cash cost. Local CPU handles data preparation, analysis, figures and paper.
- All Vast.ai prices are estimates checked 2026-11-30/12-01; they are not reservations.

## 1.1 Owner-confirmed decisions (D-045)

- Replacement study confirmed; old paper claim removed from the new paper.
- Old registry rows are **superseded, not deleted**; they remain immutable and are excluded from the
  new analysis.
- Hard paid Vast.ai cap: **$8.00**. H200 is free-but-shared.
- Cloud primary condition: **RTX 3060 12 GB**.
- P14 condition: **RTX 3080 Ti 12 GB**, same-generation/different-tier, not the old same-family G14.
- Four-model accuracy-only panel on H200: Llama 3.1 8B, Qwen3-14B, Gemma 4 12B.
- Execution selected: **Scenario B** — 10,570 dev at k=4/32 plus a 5,000-question nested full-grid.
  Scenario A is the fallback only if B cannot be completed inside the $8 cap.

### 1.2 Final execution decisions

- Default primary host: **RTX 3060 12 GB offer 60500163**, **$0.0516/h**, 12 effective CPU cores,
  31.3 GB CPU RAM, 758 GB disk, display inactive, reliability 0.9903, internet $9/TB.
- Budget fallback: **59241170**, $0.0681/h, 4 cores, only 27 GB disk; do not use if the
  image/model cache does not fit.
- Host benchmark removed: use 60500163 directly. Its 12 cores satisfy the ≥8-core requirement and
  it is materially cheaper than the 16-core alternatives.
- Primary model: Qwen3-8B AWQ.
- H1 remains dev-only (~0.64 power); the 21,070-pair dev+train stratified estimate is G11b
  sensitivity (~0.86), not a confirmatory primary.
- P14: RTX 3080 Ti 12 GB, same-generation/different-tier, 120 s cooldown.
- H200: four-model accuracy panel; no energy claim.
- No spot market, H100, RTX 4090/5090, or A5000 for the paid primary.
- Guarded checkpoint/resume must be implemented and tested before the paid session.

---

## 2. Claim boundary and relationship to the old paper

The study asks whether an interior depth can replace `k=32` at a stated accuracy margin with a real
energy saving. It does not claim a universal `k*`.

**New primary energy claim:** Qwen3-8B on a cloud RTX 3060 12 GB condition.
**Accuracy-only secondary panel:** Llama 3.1 8B, Qwen3-14B and Gemma 4 12B on H200.
**P14 condition:** Qwen3-8B on an RTX 3080 Ti 12 GB condition, reported separately.

This is **not** the old laptop claim. The old P1/P7/P8 results are not used to support the new
primary result. Either the paper is a replacement paper, or the old laptop study remains a separate
historical study. That choice is an owner decision.

Rules:

- Cloud and laptop/other-hardware joules are never pooled.
- Energy is GPU NVML integral only; wall meter stays waived.
- 5 pp margin, 20% savings floor and 120 s cooldown are not re-thresholded after outcomes.
- A failed metrology gate is `aborted`, never relabelled `completed`.
- H200 cannot supply an energy claim (no usable per-instance power telemetry).
- G13/G14/G16 are descriptive acceptance checks, not confirmatory alpha tests.

---

## 3. Model panel

| Role | Model | Quantization / revision | Hardware | Energy? |
|---|---|---|---|---:|
| **Primary** | Qwen3-8B | official AWQ 4-bit, pinned revision | RTX 3060 12 GB | **Yes** |
| Secondary family | Llama 3.1 8B Instruct | AWQ-INT4, pinned revision | H200 18 GB | No |
| Secondary size | Qwen3-14B | Q4/AWQ, pinned revision | H200 18 GB | No |
| Secondary generality | Gemma 4 12B | official QAT W4A16 (`google/gemma-4-12B-it-qat-w4a16-ct`) | H200 18 GB | No |

Do not use Qwen3.5-9B community “AWQ” as the primary energy model. It is not a true 4-bit model and
its effective bits-per-weight vary across community repos. Qwen3.5 has no 8B member.

P13 runs the primary Qwen3-8B AWQ on the H200 for an accuracy-only retriever check. This does not
create an H200 energy claim; the primary energy condition remains the RTX 3060.

### H200 settings

| Model | Suggested context | Memory rule |
|---|---:|---|
| Llama 3.1 8B AWQ | 4,096 | batch 16–32 |
| Qwen3-14B Q4/AWQ | 4,096 | batch 8–16 |
| Gemma 4 12B QAT W4A16 | 4,096 | batch 8–16; text-only flags |

Gemma 4 text-only:

```text
--max-model-len 4096
--gpu-memory-utilization 0.90
--limit-mm-per-prompt '{"image":0,"audio":0}'
```

Disable thinking for every reader. Pin model revision, tokenizer, chat template, vLLM version and
quantization format in the manifest. Any model that OOMs or fails the 200-question pilot is dropped
from the H200 panel before the primary analysis.

---

## 4. Dataset roles

| Dataset | Questions | Role |
|---|---:|---|
| SQuAD dev | **10,570** | Primary confirmatory sample |
| Nested SQuAD dev | **5,000** | Selected Scenario B full seven-depth pilot/mechanism subset |
| Scenario A fallback | 1,000 | Smaller full-grid fallback only if B cannot fit the cap |
| SQuAD train | **10,500 sample** from 87,599 | P12 train secondary |
| HotpotQA dev subset | 500 | P2 transport |
| NQ-open | 1,000 | P16 second corpus |
| NQ scoped Wikipedia | 1M passages | Persisted sparse index for P16 |

**Reuse disclosure:** because all 10,570 dev questions are used by the primary, P2/P8/P13/P14 reuse
pre-specified dev subsets. They are not “fresh.” P12 train and P16 NQ are separate populations.

**Power planning:** at the historical paired variance, the 10,570-question dev-only test has about
**0.64 power** at d = −4.30 pp. The 10,500-question train arm has approximately the same standalone
power. The new dev + 10,500 train **stratified pooled sensitivity** has **21,070 pairs**, not the old
16,370, and about **0.86 power** under the same effect/population assumptions. Neither is a
guarantee.

### Stratified power design

The 0.8-power design is a **pooled sensitivity**, not the dev-only confirmatory test:

- stratum 1: SQuAD dev, 10,570;
- stratum 2: SQuAD train, 10,500;
- total: **21,070 pairs**;
- pre-specified population flag;
- inverse-variance fixed effect;
- contamination kill-gate before pooling;
- heterogeneity test; if p < 0.10, report side-by-side and no pooled number;
- cannot overturn the dev-only H1/G11-R;
- no energy claim from train/H200.

Making this pooled estimate the **primary** would require a new preregistration and would change the
claim from dev-only to dev+train. The current plan keeps H1 dev-only at ~0.64 power, with the
stratified 21,070 estimate as G11b sensitivity. Scenario B improves stability, not power.

---

## 5. Phase plan

| Phase | Work | Questions | Depths | Rows | Hardware | Paid cost |
|---|---|---:|---:|---:|---|---:|
| P0 | Pilot + metrology; SQuAD **train** IDs, disjoint from dev | 200 | 7 | 1,400–1,800 | RTX 3060 | small |
| **P1** | Nested mechanism pilot; records R×Q | **5,000 dev** | **7** | **35,000** | RTX 3060 | included in 3060 |
| P2a | HotpotQA transport | 500 | 6 | 3,000 | H200 | $0 |
| P2b | H200 reader panel: Llama8B, Qwen14B, Gemma12B | 10,570 dev | k=4/32 | 63,420 | H200 | $0 |
| P3 | Policy | — | — | — | CPU | $0 |
| P4 | Theory/simulations; R×Q analysis | — | — | — | CPU | $0 |
| P5 | Paper figures/draft (merged with P10/P15) | — | — | — | CPU | $0 |
| P6 | Inference repair | — | — | — | CPU | $0 |
| P7 | Metrology integrated into P1/P11 | — | — | — | RTX 3060 | included |
| P8 | Causal/router + padding energy | ~2,000 accuracy; 600 energy | 2–6 | — | H200 + 3060 | small |
| P9 | Optional | skip | — | — | CPU | $0 |
| P10 | Paper draft/artifact | — | — | — | CPU | $0 |
| **P11** | **Primary confirmatory sweep** | **10,570 dev** | **k=4/32** | **21,140 total; 11,140 new after P1** | RTX 3060 | main |
| P11m | P11 metrology blocks/repeats/calibration | — | k=0/4/32 + calibration | ~3,120 | RTX 3060 | small |
| **P12** | **Train secondary** | **10,500 train** | **k=4/32** | **21,000** | H200 | $0 |
| P12b | Seed robustness, accuracy-only | 500 IDs × 2 order-seeds | k=4/32 | ~2,000 | H200 | $0 |
| P12e | Optional order-seed energy robustness | 500 IDs × 2 order-seeds | k=4/32 | ~2,000 | RTX 3060 | ~$0.14 |
| P12d | Train contamination k=0 arm | 1,000 train | k=0 | 1,000 | H200 | $0 |
| P13 | Dense-vs-BM25 2×2 + 16k probe | 1,000 P1 IDs + 200 boundary IDs | k=4/32; 16k/k64 | 4,400 | H200 | $0 |
| P14 | Secondary energy; not original same-family G14 | 500 paired IDs from nested P1 set | k=4/32 + blocks | 1,980 windows | **3080 Ti 12 GB** | secondary |
| P15 | Final paper/artifact/release; DOI pending Zenodo token | — | — | — | CPU | $0 |
| **P16** | **NQ-open; 1M-passage index, normalized EM + token-F1** | **1,000 NQ** | **7** | **7,000** | H200 | $0 |

**Execution order:** numeric labels are not execution order. P1/P11/P12/P13/P16 produce data first;
P3/P4/P6/P8 analyses follow the relevant data; P5/P10/P15 are writing/release work. Do not run a
downstream analysis before its source rows exist.

### Nested P1/P11 rule

The **5,000** P1 questions are **included** in the 10,570 P11 frame. Do not run a separate
5,000-row confirmatory study and then rerun the same 5,000 at k=4/32.

- 5,000 nested questions: full seven-depth mechanism grid;
- remaining 5,570: k=4/32 only;
- P11 total k=4/32 rows: 21,140, of which 10,000 are already in P1;
- new P11-only k=4/32 rows: 11,140;
- total unique SQuAD primary sweep rows: **35,000 + 11,140 = 46,140**.

P11 metrology rows are additional: warmed blocks, repeats and calibration. They do not count as
independent sweep questions.

Scenario A is the fallback: 1,000 nested questions, 7,000 rows, and 26,140 unique primary rows.
Do not switch between A and B after seeing the primary outcome.

P12 is accuracy-only. The dev+train pooled analysis is G11b: an estimate with CI, no pass/fail
threshold, and it cannot overturn G11-R. P2a HotpotQA and P12 use the primary Qwen3-8B reader; P2b is
the separate Llama8B/Qwen14B/Gemma12B accuracy-only panel.

P12 contamination kill-gate: if `A_train(k=0) − A_dev(k=0) > +3 pp` or train `A(32)` exceeds dev
`A(32)` by more than `+10 pp`, G11b is void and no pooled claim is reported. P12d provides the train
k=0 arm.

P8 padding energy is descriptive unless it is given a full calibration and repeat gate. It uses the
same 120 s cooldown and 10-query segment records if it enters an energy table.

### P11 metrology

P11 must include the energy-validity evidence, not only the sweep:

- pre-idle and post-idle with CV ≤ 0.05 and drift < 0.10;
- 7 warmed 200-query blocks per gated depth (k=4 and k=32);
- repeats at k=0/4/32, 3 blocks × 20 queries each;
- calibration at k=1,2,4,8,16,32 with `factor_csv` in [0.8,1.4], all-or-nothing; k=0 diagnostic;
- repeat gate max CV ≤ 0.15 at k=4/32 only;
- session-stability CV ≤ 0.10 across sessions;
- neighbor-invariance check;
- saving CI bootstrap over 10-query segments inside blocks.

**energy-v2 scope note (A-037/D-094):** the fresh 6,570-question P1+P11 session uses 400-question
blocks, four repeat blocks of 30, six warmups, the fixed 120 s cooldown, and 120 s idle/300 s
settle. Thresholds are unchanged; the earlier P11/P14 protocol above is historical and is not
silently rewritten.

### R×Q decomposition

P1 and P11 must retain retrieved passage IDs and gold-answer containment so that recall `R(k)` and
precision/answer-utilization `Q(k)` can be computed. The 7-depth subset is necessary but not
sufficient; the analysis must explicitly estimate:

- `ΔR = R(4) − R(32)`;
- `ΔQ = Q(4) − Q(32)`;
- recall term `Q(4)·ΔR`;
- precision term `R(32)·ΔQ`;
- net accuracy difference.

This is the paper’s mechanism claim and must be in P4, not only described as “mechanism pilot.”

### P13 — dense-vs-BM25 accuracy 2×2

P13 is a **paired, accuracy-only** retriever check on the H200. It measures no joules and makes no
dense-energy claim.

**Conditions.**
- Frame: the same 1,000 P1 question IDs used by the nested full grid. Reuse is disclosed; this is not
  a fresh sample.
- BM25: the P1/P11 implementation, tokenizer and passage pool, top-32.
- Dense: `BAAI/bge-base-en-v1.5` (768-d, L2-normalised, cosine top-32), query instruction
  `Represent this sentence for searching relevant passages: `, passages encoded without an
  instruction; revision pinned at freeze.
- Both retrievers use the **same passage pool, the same 70-word chunks and the same passage IDs** as
  the P1/P11 BM25 index. The Study 1 pool is 45,651 passages; the new index must match its manifest.
  BM25 and dense index SHA-256 values and passage counts are recorded; a mismatch stops P13.
- Reader: Qwen3-8B AWQ, vLLM, 4,096 context, greedy, thinking disabled, same chat template and
  nonce policy as P11. Same engine version and batch size in both arms.
- Depths: k=4 and k=32. Rows: 1,000 questions × 2 retrievers × 2 depths = **4,000**.
- Run order randomised within question; both arms run in the same H200 session.

**Long-context probe (diagnostic only).** 200 longest-prompt P1 IDs (selected by prompt-token count
at k=32, before any outcome), BM25 only, same reader and engine, two conditions: k=32 at 4,096
context and k=64 at 16,384 context = **400 rows**. Record actual prompt tokens. This is a
context-budget manipulation check, not a 16k-saturation claim.

**Estimand.** For retriever `r`, question `q` and depth `k`, let `A_r(q,k)` be exact match. The
retriever DiD is

`Δ = [A_dense(4) − A_dense(32)] − [A_bm25(4) − A_bm25(32)]`.

Resample questions with replacement, both arms together, 10,000 draws, fixed seed; report the 95%
paired bootstrap CI. Also report `A_r(4)`, `A_r(32)`, each arm's depth contrast, `R(k)`, `Q(k)` and
the R×Q terms. McNemar is used only within arm; Holm applies only if more than one secondary
contrast is added.

**Reading.** G13 is descriptive. A CI that includes zero is a null finding, not a failure. A CI that
excludes zero is reported with its sign and magnitude, without a universal retriever claim. If dense
recall at k=32 is more than 10 pp below BM25, the arm is labelled a weak-retriever check and a
negative DiD is not generalised to dense retrieval.

**Prereg.** `prereg/prereg-p13-v1.md` records the encoder revision, BM25/dense index SHA-256 and
passage counts, chunking, prompt template, engine version, batch size, randomisation, DiD and
bootstrap seed before any row.

### Hypotheses for the replacement paper

| ID | Hypothesis | Role |
|---|---|---|
| **H1** | Qwen3-8B at k=4 is non-inferior to k=32 at 5 pp with ≥20% block saving | **Confirmatory** |
| H2 | The R×Q decomposition explains the sign and heterogeneity of the depth effect | Mechanism, confirmatory-adjacent descriptive |
| H3 | The accuracy contrast and saving are reader-conditional across Qwen8, Llama8, Qwen14 and Gemma12 | Secondary, descriptive |
| H4 | SQuAD train direction agrees with dev; pooled G11b is a sensitivity, not a confirmatory test | Secondary |
| H5 | NQ-open reproduces the knee shape or yields pre-frozen heterogeneity | Secondary, descriptive |
| H6 | RTX 3080 Ti saving has the same sign and does not reverse accuracy | Secondary hardware sensitivity |
| **H7** | The k=4 vs k=32 accuracy contrast does not reverse under a dense retriever, and the dense-vs-BM25 DiD is reported with a CI | Secondary, descriptive |

Only H1/G11-R is confirmatory. H2–H7 cannot overturn it. The old K3/K5/G1/G2 thresholds are not
carried into this study; K3/K5 may be reported only as stability diagnostics on the nested full-grid
sample.

---

## 6. Gate summary

| Gate | Criterion | Notes |
|---|---|---|
| **G11-R** | context-clustered one-sided bound > −5 pp AND block saving ≥ 20% | primary Qwen3-8B / 3060 |
| K3 | `P(k*) ≥ 0.80` | selection stability; stays failed if observed below |
| K5 | `k*` span ≤ 1 depth | selection stability |
| G4 | conditional no-gain bound within the fitted feature class | P3/P6 CPU; never “impossibility” |
| G8 | router capture CI vs 2 pp and ≥10% headroom | P8 CPU/H200; null stays documented |
| G12 | train point estimate same sign as dev + seed DiD interval covers zero | P12 accuracy |
| G13 | paired dense-vs-BM25 DiD with 95% CI, accuracy-only | descriptive, no shape or energy claim |
| G14 | saving CI lower bound > 0 and accuracy contrast does not reverse | new descriptive label adopted D-088/A-033, 3080 Ti, never pooled |
| G15 | clean-room repro, secret scan, DOI recorded | CPU/release |
| G16 | smallest depth within 5 pp of A(32) is ≤4 on both SQuAD and NQ, or pre-frozen heterogeneity | accuracy-only |

A G11-R non-rejection at the planned ~0.64 power is reported as:

> “G11-R did not clear 5 pp at 64% power; this is not evidence that the true loss exceeds 5 pp.”

A larger sample improves precision but does not guarantee G11-R, K3 or K5. Gate results are reported
as observed, never re-thresholded.

---

## 7. Hardware and paid-cloud choices

| Device | Current offer | $/h | VRAM | Reliability | Use |
|---|---:|---:|---:|---:|---|
| RTX 3060 12 GB | 60500163 | **$0.0516** | 12 GB | 0.9903 | Primary energy |
| RTX 3080 Ti 12 GB | 59438739 | **$0.16046** (+50 GB disk ≈ $0.1646 all-in) | 12 GB | 0.9930 | P14 secondary energy |
| H200 18 GB | university `uiu-h200` | **$0** | 18 GB | shared | Accuracy-only |

The RTX 3080 Ti is **Ampere same-generation, different-tier**, not a same-model RTX 3060 comparison
and not the original P14 3060 6→12 GB condition. It cannot satisfy G14 as written; A-033/D-088 adopts
the new descriptive label (saving 95 % CI lower bound > 0, no accuracy reversal). If same-family is
mandatory, use a second RTX 3060 12 GB or cancel P14.

H200 restrictions: one job, `tmux`/`screen`, stop idle jobs, project space only, no sudo or driver
changes, ≤200 GB, no energy claim.

### 7.1 Download/upload cost

The paid transfer cost is small compared with GPU hours, but it is now included:

| Transfer | Size | Rate | Cost |
|---|---:|---:|---:|
| vLLM/Ollama image | ~12–20 GB | $9/TB | $0.11–$0.18 |
| Qwen3-8B AWQ weights | ~5.7 GB | $9/TB | ~$0.05 |
| SQuAD/HotpotQA processed data | <1–2 GB | $9/TB | <$0.02 |
| Upload raw/checkpoints | <1 GB | $9/TB | <$0.01 |
| **3060 total** | **~20–30 GB** |  | **~$0.18–$0.27** |
| P14 3080 Ti transfer | ~20 GB | $1.33/TB | **~$0.03** |
| H200 transfer | ~10–20 GB | institutional | **$0** |

Use a persistent host disk for the whole 3060 campaign so the image and model are downloaded once.
Do not re-download per phase. The cost table below includes this transfer allowance in the
storage/setup/contingency line.

---

## 8. Cost scenarios

### A. Minimum cost: full dev k=4/32 + 1,000 nested full grid

| Item | Estimate |
|---|---:|
| RTX 3060 primary + P0/P1/P11m/P8 | **20–29 h × $0.0516 = $1.03–$1.50** |
| P14 RTX 3080 Ti | **8 h projected × $0.1646 ≈ $1.32; cap $1.40** (estimated 1–2 h ≈ $0.17–$0.33) |
| H200 accuracy-only | **$0** |
| Transfer/storage/setup/contingency | **$2.2–$3.3** |
| **Total** | **~$4.6–$6.6** |

Wall-clock with H200 parallel: **44–71 h**.
Acceptance outlook: **~87–90%**, conditional.

### B. Better stability: 10,570 k=4/32 + 5,000 full grid

| Item | Estimate |
|---|---:|
| RTX 3060 primary | **30.5–41 h × $0.0516 = $1.57–$2.12** |
| P14 RTX 3080 Ti (8 h cap) | **$1.32 projected; $1.40 cap** |
| H200 accuracy-only | **$0** |
| Transfer/storage/setup/contingency | **$2.2–$3.3** |
| **Total** | **~$5.2–$6.8** |

Wall-clock: **44–71 h** with the H200 running in parallel; paid 3060 + 3080 Ti time is
**38.5–49 h**. Acceptance outlook: **~88–91%**, conditional.

### B.1 Phase-level paid cost, Scenario B

| Work | Rows | Time | Cost |
|---|---:|---:|---:|
| P0 train pilot | 1,400–1,800 | 1–2 h | $0.05–$0.10 |
| P1 5,000 full-grid | 35,000 | 20–26 h | $1.03–$1.34 |
| P11 new k=4/32 rows | 11,140 | 7–9 h | $0.36–$0.46 |
| P11 metrology | 3,120 | 2–3 h | $0.10–$0.15 |
| P8 padding energy | 600 | 0.5–1 h | $0.03–$0.05 |
| **P14 3080 Ti** | **1,980** | **1–2 h (8 h cap)** | **~$0.17–$0.33 (cap $1.40)** |
| H200 accuracy panel | ~101,820 | 44–71 h | **$0** |
| Transfer/storage/setup/contingency | — | — | **$2.2–$3.3** |
| **Total** |  |  | **~$5.2–$6.8** |

The optional P12e order-seed energy arm is excluded from this base table. There is no host benchmark;
60500163 is selected directly. P12e runs only if the live quote leaves enough headroom.

### C. Full seven-depth on all 10,570

| Item | Estimate |
|---|---:|
| RTX 3060 primary | **40–53 h × $0.0516 = $2.06–$2.73** |
| P14 RTX 3080 Ti | **$1.40** |
| H200 accuracy-only | **$0** |
| Transfer/storage/setup/contingency | **$2.2–$3.3** |
| **Total** | **~$5.7–$7.4** |

Wall-clock: **48–71 h**. This is above the soft $5–$7 target.

### D. Confirmed hard $8 cap

Use **Scenario B**. Its current planning range is **$5.2–$6.8**, leaving roughly $1.20–$2.80 of
headroom. Scenario A is the fallback only if B cannot be completed inside the cap. If the live quote
projects above $8, use the 4-core 3060 fallback or drop the optional P12e arm; do not remove the
pilot or metrology gates to force a lower number.

---

## 9. H200 schedule

H200 is free but shared. One job at a time.

| Work | Rows | Estimated wall-clock |
|---|---:|---:|
| P2a HotpotQA | 3,000 | 1–2 h |
| P2b reader panel | 63,420 | 20–30 h |
| P12 train | 21,000 | 8–12 h |
| P12b seed robustness | 2,000 | 1–2 h |
| P12d train k=0 | 1,000 | 1–2 h |
| P13 dense-vs-BM25 2×2 + 16k probe | 4,400 | 3–5 h |
| P16 NQ-open, 7 depths | 7,000 | 10–18 h |
| **Total** | **~101,820 rows** | **44–71 h** |

If 44–71 h is too much, reduce P2b to a fixed 5,000-question dev subset. That reduces H200 time
without affecting the primary Qwen3-8B confirmatory sample.

P12e is optional and runs on the 3060, not H200: roughly 2,000 rows and about **$0.14**; it is not
included in the base cost.

---

## 10. vLLM and measurement rules

### Primary energy
- One model, one quant, one engine.
- Batch size 1.
- `--max-num-seqs 1`.
- No prefix caching, no speculative decoding.
- Engine fixed to vLLM 0.34.0 by owner decision D-054/A-012; Ollama is not used. The
  200-question pilot verifies metrology and batch size, not the engine. Never mix engines.
- 120 s cooldown, 4k context, temperature 0.
- 200-question pilot uses SQuAD train IDs and is excluded from analysis.

### Accuracy-only H200
- vLLM batching allowed.
- Same prompts and retrieval; model-specific chat templates recorded.
- Thinking disabled.
- No energy claim.
- Pin vLLM version, model revision and quant format.
- Batch size determined by the 200-question pilot; if OOM, reduce batch or drop model.

### Batching warning
Batching changes per-query energy attribution. If a batched energy arm is added, it must use
batch-level NVML integration and be preregistered as a new estimand. It cannot be mixed with the
batch-1 primary.

---

## 11. Cloud cost reductions that are valid

1. **Full sample only at k=4/32.** This is the biggest saving.
2. **Nested full-grid subset.** Do not run seven depths on all 10,570.
3. **H200 for all accuracy-only work.** Zero paid cost.
4. **One 3060 host for the whole primary campaign.** Avoid repeated image/model setup.
5. **One 200-question pilot**, not a separate 50-question smoke; it still runs on the chosen host.
6. **One 3080 Ti host for P14 only.** Do not rent it for CPU or accuracy work.
7. **CPU analysis locally.** P3–P6, P9, P10, P15 have zero GPU cost.
8. **No spot market for confirmatory energy.** Interruptions can waste a session and violate the
   immutable-abort rule.
9. **No H100/4090/5090.** They raise hourly cost more than they reduce this workload’s wall time.
10. **No A5000** if the 3080 Ti is acceptable; the 3080 Ti is cheaper for the approximately 8-hour arm.
11. **No host benchmark is needed.** Use 60500163 directly: 12 cores, 758 GB disk, display inactive,
    $0.0516/h. The 4-core 59241170 is only a fallback for disk/price reasons.
12. **vLLM 0.34.0 is the single engine for both arms** (D-054/A-012); the Ollama-vs-vLLM benchmark is
    withdrawn. The 200-question pilot still verifies metrology and fixes H200 batch size. Host
    `60500163` is dead; no replacement is selected under D-055.
13. **Do not rent a second paid host for CPU work.** Data prep, index work, analysis and paper are
    local CPU tasks.

### 11.1 Reuse without rerun

Reuse is allowed only **inside the new study**:

- P1 nested rows are reused by P11 at k=4/32; do not rerun them. Without reuse the design would
  need 56,140 primary rows; with reuse it needs 46,140. The 10,000 avoided rows save approximately
  **6.3–8.1 h** and **$0.32–$0.42** at the current $0.0516/h 3060 rate.
- P2b model outputs are reused for H3; do not rerun the same model/question/depth.
- NQ corpus/index is built once and reused by every P16 model.
- Dense embeddings are computed once over the shared passage pool and reused for both depths; P13's BM25 and dense rows run in the same H200 session, not carried over from the 3060.
- Model weights/tokenizer caches stay on one host or H200 cache; do not re-download per phase.
- H200 model servers may stay loaded across sequential accuracy-only phases.
- Checkpointed raw rows are reused after a recoverable infrastructure failure only if the resume
  guards pass.

Reuse is **not** allowed for:

- old P0–P16 registry rows or raw data;
- a failed/aborted metrology session;
- a different model revision, quantization, config hash or hardware condition;
- a 3060 energy timing run with retrieval skipped/cached (that changes the measured system);
- the P0 pilot rows in the confirmatory analysis.

For accuracy-only H200 work, cached BM25 retrieval IDs may be reused. For the 3060 energy study,
retrieval must run as measured; caching retrieval changes the CPU proxy/timing and is not allowed
for the primary.

---

## 11.2 Failure handling and safe resume

No plan can handle every possible failure without risking a false result. The rule is:

> Recoverable infrastructure failure may resume. Metrology, protocol, model or provenance failure
> must abort.

### Failure matrix

| Failure | Action | Resume? |
|---|---|---|
| Host image/model download fails before any row | Recreate/retry host, same study tag | **Yes** |
| SSH/network drops before first measurement | Reconnect or new host; no rows exist | **Yes** |
| Process crash / power loss during sweep, same host and persistent disk | Restore checkpoint, verify hashes, resume missing rows | **Yes, guarded** |
| Disk full / write error | Free space, verify raw CSV and sidecars, resume from last complete row | **Yes, guarded** |
| Transient Ollama/vLLM 5xx or timeout | Retry that query with a new nonce; record invalid attempts; do not silently duplicate | **Yes, bounded** |
| Host lost/offline and raw data cannot be recovered | Session is not resumable; report `aborted`; new host is a new condition | **No** |
| Idle CV/drift, calibration, repeat, session-stability or neighbour-invariance failure | Terminal `aborted`; no threshold or ledger edit | **No** |
| Model/config/prereg hash mismatch or wrong run ID | Stop immediately; provenance failure | **No** |
| Duplicate/terminal registry row | Stop; new study tag/owner decision required | **No** |
| H200 accuracy-only node failure | Restore checkpoint from local copy, resume same model/eval | **Yes** |
| NQ index missing/incomplete | Rebuild CPU/index from fixed snapshot; verify SHA-256 | **Yes** |
| Analysis script crash | Rerun from immutable raw data; no GPU needed | **Yes** |

### Retry budget and stop rules

- Transient inference/network error: at most **3 attempts** per query with a new nonce. In the
  energy study, a still-invalid row aborts the session; in accuracy-only H200 work, it is recorded
  and reported.
- Host/setup failure: at most **3 host attempts** before selecting another offer; no infinite retry.
- Energy host lost: **do not** resume on a different host; abort the session.
- Accuracy-only H200 job: resume from checkpoint on the same model/eval; no energy claim.
- Metrology, calibration, repeat, stability, provenance or terminal-row failure: **zero retries**.
- Every retry/attempt is logged in the session ledger; no silent duplication.

### Checkpoint contract

The runner must be extended before the paid run:

- append-only raw CSV with atomic writes and `fsync` at a fixed interval (for example every 25–50
  rows);
- sidecar checkpoint containing last complete `(question_id, k)`, row count, raw CSV SHA-256,
  config hash, model digest, host ID and git commit;
- manifest/ledger write before the next block;
- local/NAS copy of raw + checkpoint + ledger every checkpoint interval, so a lost Vast host does
  not lose completed data;
- resume guard rejects if the config, model, prereg, host/device condition or raw hash differs;
- resume never rewrites a completed `(question_id, k)` row and never duplicates a nonce;
- a resumed session gets a `resumed` marker and disclosed downtime; post-idle drift still applies.

### Resume limits

The current `run_depth_sweep` has a `resume=True` path, but `scripts/45_run_session.py` currently
refuses an existing `raw.csv` and creates an immutable terminal ledger. A session-resume mode and
tests must be added before relying on this. Until then, only pre-measurement host retries are safe.

Confirmatory energy sessions are self-contained. If the GPU host is lost, the same session cannot
be continued on a different host and called the same hardware condition. Use the salvageable rows
only as diagnostic evidence, not as a completed session.

---

## 12. What is still missing before any paid run

These are prerequisites, not optional:

- [x] Owner authorises the cloud primary condition (RTX 3060 12 GB), not only P14 — D-045.
- [x] Owner authorises the RTX 3080 Ti P14 condition — D-045, separate hardware condition.
- [x] Owner accepts the replacement-study decision and removes the old paper claim — D-045.
- [x] Owner sets the hard paid Vast.ai cap at **$8.00** — D-045.
- [x] New master preregistration and phase tags before data — `replacement-master-v1`, frozen
      2026-12-01, hashes in `prereg/FREEZE_REPLACEMENT.md`. Old preregs remain historical.
- [x] P12 prereg: 10,500 train, 1,000 train k=0, seed robustness, contamination kill-gate,
      21,070-pair pooled sensitivity — `prereg-p12-v1.md`.
- [x] P13 prereg: BGE-base revision (TBD in manifest), BM25/dense index SHA-256 and passage counts,
      2×2 design, paired bootstrap, 16k probe, no energy claim — `prereg-p13-v1.md`.
- [x] P16 prereg: NQ-open, fixed 1M-passage Wikipedia snapshot, corpus SHA-256, index SHA-256,
      CC BY-SA licence, storage size, normalized EM + token-F1, no magnitude pooling —
      `prereg-p16-v1.md`; fixed 1M-passage corpus and index digest in
      `data/splits/replacement_nq_corpus.json`.
- [x] P14 prereg/amendment: 3080 Ti 12 GB as a separate hardware condition, not pooled. Design
      frozen in `prereg-p14-v1.md`; A-033/D-088 adopts the descriptive G14 label, the replacement
      offer `59438739` + 50 GB disk and the exact 1,980-window accounting.
- [x] D-F: fix P16 to NQ-open before indexing — D-050.
- [ ] Confirm H200 CPU RAM, disk and 200 GB quota for the NQ index. Observed 381 GB free of 839 GB
      on `/home`; quota confirmation remains open.
- [x] Record the H200 driver/CUDA/slice environment in `docs/DECISIONS.md` — D-048 (driver
      `580.178.04`, CUDA `13.5`, MIG `1g.18gb`).
- [ ] D-A retitle decision and P15 verifier-usable release plan, including per-question outputs,
      lock/manifest, one-command repro, cell→artifact→hash map, secret scan and key rotation.
      Title signed (D-049); the P15 release plan is still open.
- [x] Confirm exact vLLM/model revisions and quant formats — D-052 (vLLM `0.34.0`, four model
      revisions and BGE-base `a5beb1e3…`). vLLM 0.34.0 is the single engine (D-054); no Ollama pin.
- [x] Implement and test session checkpoint/resume: fsynced raw append, checkpoint sidecar, SHA-256,
      last `(question_id,k)`, host ID, config/model/prereg/window/idle match, no duplicate nonce —
      D-051, 29 tests.
- [x] Restore drill on a temporary registry in `tests/test_resume_integration.py`; the interval
      local/NAS copy remains an operator runbook step.
- [ ] Confirm 200-question pilot and 120 s cooldown.
- [ ] Registry/manifest rows will use new exact run IDs only; no old-row reuse and no prefix glob
      that can match an aborted run.
- [ ] No full paid session until the pilot and prereg gates pass. The pilot itself is a small paid
      run and must be budgeted.

---

## 13. Gap check against existing plans

| Existing plan item | Covered here? |
|---|---|
| SQuAD dev primary | Yes, 10,570 |
| SQuAD train 10,500 sample from 87,599 | Yes, P12 H200 |
| P12 seed robustness 500 × 2 order-seeds | Yes, P12b H200 accuracy-only; optional 3060 energy order-seed is extra |
| P2 calibration re-fix | Removed as historical: P2 is accuracy-only here. Add a separate 3060 P2 energy arm only if required. |
| HotpotQA transport | Yes, P2a H200 |
| P13 dense + 16k overflow | Yes — paired 2×2 and 200-ID probe defined in section 5; accuracy-only |
| P14 500 paired energy | Yes, but 3080 Ti is a new condition, not original same-family G14 |
| P16 NQ-open 1,000 | Yes, H200 |
| P16 1M-passage scoped corpus | Yes, CPU/H200, index requirements listed |
| P16 seven depths | Yes |
| P8 causal/router | Yes, H200 + padding 3060 |
| P3/P4/P6/P9/P10/P15 CPU | Yes |
| R×Q decomposition | Yes, P1/P11 retrieval IDs and P4 analysis |
| 120 s cooldown | Yes |
| 200-q pilot | Yes |
| Four-model panel | Yes |
| H200 18 GB restriction | Yes |
| Cloud energy separate condition | Yes |
| Claim boundary | Yes, explicitly changed to a new cloud-primary claim; requires owner decision |
| Old P11/P11B rows excluded | Yes |
| K3/K5, G11-R power caveat | Yes |
| G12/G13/G14/G16 | Yes, with G14 caveat |
| D-A/D-D/D-E/D-F | Listed in prerequisites |

Explicit non-reuse: the old 5,870 frame is not used as a sampling frame. It is only a historical
arithmetic consequence of consumed IDs. The new plan starts from the full 10,570 dev pool.

---

## 14. Q1 assessment

**Q1-viable, not guaranteed.** The replacement is materially stronger than the old 1,000-question
paper because it has:

- a full 10,570-question dev primary;
- a 10,500-question train secondary and 21,070-pair pooled sensitivity;
- a four-model reader panel;
- a second corpus (NQ-open);
- dense-vs-BM25 and long-context checks (accuracy-only);
- an R×Q mechanism analysis;
- a separate hardware-tier sensitivity;
- explicit metrology gates and immutable abort rules.

The main Q1 risks are:

1. **Dev-only power is about 0.64**, not 0.80. The paper must report this plainly.
2. **Scenario B still uses a 5,000-question full-grid subset**, not all 10,570; K3/K5 remain subset
   diagnostics.
3. **The 3080 Ti is not the original same-family 3060 condition.** It must be framed as a
   same-generation/different-tier sensitivity, not a replication.
4. **Four models are an unbalanced panel**, not a clean factorial. Do not claim universal
   reader-independence.
5. **H200 models are accuracy-only.** No energy comparison across models.

**Q1 selection:** **Scenario B** — 5,000-question nested full-grid — is now the selected execution.
At current offers it plans at **$5.2–$6.8**, inside the hard $8 cap. Scenario A is the budget-safe
fallback; Scenario C is also close to the cap but uses much more wall-clock.

A realistic editorial outlook is **80–88% with B** and **75–83% with A**, conditional on clean
execution. This is not a statistical guarantee.

## 15. Recommended choice

**Selected execution:** Scenario B.

- Qwen3-8B AWQ primary on RTX 3060.
- 10,570 dev at k=4/32.
- **5,000 nested at seven depths**, not 1,000.
- P2/P12/P13/P16 and three secondary models on H200.
- P14 on RTX 3080 Ti, clearly labelled a new condition.
- One 200-question pilot on SQuAD train IDs.
- 120 s cooldown.
- Hard paid cap **$8**; current Scenario B estimate **$5.2–$6.8**.

Scenario A remains the budget-safe fallback only if B cannot be completed inside the cap. Do not
choose between A and B after seeing the primary outcome.
