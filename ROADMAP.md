# Roadmap — Depth Has a Knee → Q1 Hardening

**Status:** P0–P10 ✅ done except the v0.3.0 DOI publish (Zenodo token HTTP 403, owner action) ·
**P11 ❌ aborted twice; P11B ❌ session 1 aborted — closed, new study/owner decision required (D-042/D-043)** · last updated 2026-11-30 05:44
**Horizon:** 6–10 weeks · local RTX 3060 6 GB + optional H200 `1g.18gb` accuracy-only slice · ≤ $47 cash
**Repository:** https://github.com/Atik203/energy-optimal-rag · **branch model:** `dev` integration → `main` release (PRs only)
**Paper:** `paper/main.tex` (30 pp, 7 figs, 650 DPI) · DOI `10.5281/zenodo.24352803` · tag `v0.2.1` behind `main`

**Legend:** ✅ done · ❌ gate fired (= finding, reported not tuned away) · 📋 todo · ⏳ in progress ·
🔬 optional · ⏸️ blocked (needs approval/hardware)

**This file is the plan of record.** §3 compresses Phases 0–10. §4 carries Phases 11–16 in full, with a
tick per item. §10 says how to keep the ticks honest.

> **Replacement notice (2026-12-01, D-045):** the historical laptop programme below is superseded
> for the new paper by the zero-based plan in [`UPDATE_PLAN.md`](UPDATE_PLAN.md). Old P0–P16 registry
> rows remain immutable historical evidence and are excluded from the replacement analysis.

---

## 1. Completed work (compressed — do not redo)

| Phase | Status | Result (one line; details in `docs/archive/results/`) |
|---|---|---|
| Pilot (200 q × 7 k) | ✅ | Signal only: 2 pp dead (`P(k*)=0.61`); 5 pp uncertified (`k=4`, 69.3%) |
| P0 golden | ❌ | Calibration FAIL (`k=0` 0.7944 < 0.80); sweep uncalibrated |
| P1 (1,000 q × 7 k) | ❌ | 5 pp NOT established: `-4.30 pp`, lower `-6.17`, `p=0.2691`; savings `58.17%`; K3/K5/G1/G2 fail |
| P2 arms + probes | ✅ | H7 split (Qwen1.5B `+2.00` / HotpotQA `-10.80`); boundary/16k null; all energy uncalibrated |
| P3 policy | ❌ | G4 fail: capture `-2.46%`, AUC `0.733`; matched oracle `28.64%` (`n=186` test) |
| P4 + sims | ✅ | Coverage rejected 3/4; `R×Q` decomposition; 5 pp needs ~7.1k pairs |
| Metrology (D-028) | ✅ | Per-query NVML seq-dependent; P1 `J` provisional, P2 range-only |
| Paper + release | ⏳ | 30 pp + 8 figs; repro + backup done; release pending — owned by P15 |

Rule: no new run re-thresholds P0–P4 gates. New data needs a **new prereg**; old runs are never patched.

---

## 2. Claim boundary (binding on all agents)

**Core thesis (audit round 2):** depth has a **knee**, not an optimum. Beyond `k≈4`, extra passages
buy recall the reader cannot use, so accuracy flattens while energy per correct rises 2.4× from
`k=4` to `k=32`. The knee sits where recall gains and precision losses cancel, and its location is
reader- and task-conditional.

**The decomposition is the paper** (k = 4 → max depth; from `analysis/recall_precision.json`):

| Arm | ΔR | ΔQ | Recall term `Q(4)·ΔR` | Precision term `R(max)·ΔQ` | Net ΔA |
|---|---:|---:|---:|---:|---:|
| P1 Qwen4B, 4→32 | +11.7 pp | −2.8 pp | **+6.8** | **−2.5** | +4.3 |
| Qwen1.5B, 4→32 | +11.4 pp | −8.0 pp | +5.2 | −7.2 | −2.0 |
| Llama3B, 4→32 | +11.4 pp | −13.3 pp | +6.9 | −12.0 | −5.0 |
| HotpotQA, 4→10 | +5.6 pp | +8.4 pp | +2.4 | +8.4 | +10.8 |

The recall term is stable (+2.4 to +6.9 pp); the precision term swings 20 pp. **Q, not R, sets the
sign of the depth effect.** This explains the near-zero 5 pp estimate, the k=4↔8 instability, the
P3 failure (BM25 predicts R, not Q), HotpotQA's strong transport, and why no universal `k*` exists.

**What may be claimed:** the paired contrast excludes zero (McNemar `p=0.0002`); the qualitative
saving (>20% under both estimators); the `R×Q` decomposition; the metrology negative; P3 as a
negative on a small test set; HotpotQA as **transport**, not replication.

**What may NOT be claimed:**
- No "5 pp falsified" and no "superiority confirmed". The 5 pp result is a **precision failure**
  (`p=0.2691` does not reject `d ≤ −5 pp`), and switching to a superiority estimand post hoc is
  itself a reviewer target. Say "not established" and "the paired contrast excludes zero".
- No absolute `J`, `E(0)`, `N*`, `S(k)`, or intercept `a` as results; report ranges/diagnostics.
- No universal `k*`; no adaptive-policy gain; no coverage-theory prediction; no `P(k*) ≥ 0.6` as a
  confirmatory criterion.
- No energy claim from H200/MIG, 16k probe, or any uncalibrated arm.
- No pooling SQuAD `A(4)−A(32)` with HotpotQA `A(4)−A(10)`.
- **No "7.21% non-abstention routing gap."** Under fixed per-depth block costs that gap is
  **0.000%** — it was per-query energy noise. The routing headroom is **22.5% vs static `k=4`**.
  P3's −2.46% must be described as a baseline-choice/measurement artifact, not as proof that
  BM25 features cannot route.
- **No per-query window energy as an estimator.** The window sum is 81.7% of the replay total;
  windows are diagnostic only.
- **No re-thresholding after an outcome**, including `0.8 → 0.6` and the 5 pp margin.

---

## 3. Phases 0–10, compressed (detail: `docs/archive/results/`, `docs/DECISIONS.md`)

The three audit rounds that changed the plan, in one line each: **B2** the test was underpowered
(realized 0.152 at `n=1,000`); **R1** one replay/block ratio is one equation for seven per-depth
biases and cannot correct them; **R5** the 7.21% router gap was per-query energy noise, so the real
headroom is 22.5% vs `k=4`; **R6** per-query windows capture only 81.7% of the replayed timeline.

| Phase | ✅/❌ | What it established | Effort |
|---|---|---|---|
| **P6** Inference repair and reframe | ✅ | Cluster-robust design effect 0.98 (806 clusters); energy is affine in prompt tokens (R² 0.902) better than in depth (0.888), depth coefficient given tokens −0.11 (SE 0.11); `k≥1` fit `a=26.90`, `b=2.149`; cross-fit picks `k=4` in 5/5 folds at 58.13% held-out saving; K3 stays failed at 0.7244; P3 capture corrected to −9.8% [−22.8,−1.8]; 1.5B relabelled inconclusive; gold-first overload +3.73 pp | ~1 day CPU |
| **P7** Metrology: blocks vs windows | ✅ (G7 ❌) | 65.25% [61.27,69.11] saving at 4 vs 32; CV 1.2–7.0% at all depths; slope 2.131 J/passage; carryover γ=0.091 J/depth; session ICC≈0 with 3–6% level offset while the ratio holds to 0.92 pp. **Replay agreement fails at 7.08 pp**, so absolute `J` stays a range and windows are diagnostic | 5–8 GPU-h |
| **P8** Causal tests + router | ✅ (router ❌) | Recall rises with depth, precision swings −13 to +8 pp and sets the sign; held gold at rank 1, +31 distractors *raise* accuracy 3.06 pp/doubling; retriever swap −2.20 pp [−5.40,+1.00] inconclusive; padding to k=32 length costs 87% of k=32 energy. Router: capture 0.54% [−1.99,+3.29] at +0.00 pp; oracle gap 3.80 pp < 10% stop rule; 995/1000 routed to `k=4` → **G8-router fires** | 6–9 GPU-h |
| **P9** Optional pick-one | 🔬 | Not taken; D3 token attribution was folded into P6/P11 metrics instead | 0–2 GPU-h |
| **P10** Rewrite, artifact, release | ✅ (DOI ⏸) | 30 pp + 8 figs at 650 DPI; claim map 8–10 rows; clean-room repro passes (483 tests); secret scan clean; `v0.3.0` archive built (10,388,890 B, `b65411ce…`). **Blocked:** Zenodo token HTTP 403 on list and create → no DOI, no tag | CPU only |

Token model that P11B/P12 will be judged against: `J` explains 95.75% of variance from prefill tokens
vs 89.65% from depth; each prefill token ≈ 25 mJ.

---

## 4. Phases 11–16 — publishing push (plan of record)

Authorising decision: **D-041** (signed 2026-11-29) supersedes §8 of this roadmap for this
programme. Frozen integrity covers, statistics covers, ML/generality covers, reproducibility covers
and metrology covers below all date from the 2026-11-29 four-audit red team, **before any Phase 11
outcome existed**.

**Energy rule (D-031):** laptop RTX 3060 6 GB joules and any cloud joules are SEPARATE hardware
conditions — reported side-by-side, never pooled. Wall meter permanently waived (D-016/D-031).

### 4.0 Progress ledger

**P11 audit and abort record, 2026-11-29.** Six independent read-only audits found that the
block arm could not form the frozen estimand: depth order was fixed ascending and the block
record had no correctness. Attempt 1 was stopped at 3,754 rows (537 questions) before blocks.
The fixed restart (`squad_qwen4b_p11_n1`) completed 13,699 valid sweep rows, seven calibrated
blocks and all repeats, then aborted on post-idle CV 0.416, idle drift 0.114 and k=0 repeat CV
0.336. All six gated calibration factors passed. The two attempts cover 1,957 unique frame IDs;
3,913 remain untouched. D-042 authorises P11B as a new study with k=0 diagnostic-only for repeats
and an operator-locked, settled desktop before each idle window. No accuracy threshold, margin, sample size
or savings floor changes.

**P11B terminal abort, 2026-11-30.** Session 1 (`squad_qwen4b_p11b_n1`) completed 13,699 valid
rows over 1,957 questions with zero invalid rows, seven 200-question blocks and repeats at
k=0/4/32. All six gated calibration factors passed. It aborted on idle drift 0.3055 (limit < 0.10)
and k=4 repeat CV 1.261399 (limit ≤ 0.15); pre/post idle CVs and k=32 repeat CV passed. P11B is
closed. Session 2/3 and G11-R analysis were not started. The immutable record is
`docs/P11B_SESSION1_ABORT.md`; any continuation requires a new study tag, preregistration and
owner decision.

| Phase | Status | Gate | Note |
|---|---|---|---|
| P11 attempt 1 | ❌ aborted | — | stopped pre-block; 3,754 rows / 537 IDs archived |
| P11 night 1 (`_n1`) | ❌ aborted | G11 | 13,699 valid rows; blocks pass; post-idle and k=0 repeat fail |
| **P11B — confirmatory replication** | ❌ session 1 aborted; closed | **G11-R** | 13,699 valid rows; blocks pass; idle drift 0.3055 and k=4 repeat CV 1.261399 fail; new study + owner decision required |
| P1 + P11B combination | ⏸️ | G11-Rc | unavailable: P11B closed abort; no pooled estimate |
| P12 — train 10,500 + seed ×2 + P2 refix | 📋 | G12 | not started |
| P13 — dense + long-context | ⏸️ | G13 | needs cloud (accuracy-only) |
| P14 — same-family energy | ⏸️ | G14 | **needs D-B + D-D ($48)** |
| P15 — paper, artifact, release | ⏸️ | G15 | **needs Zenodo token fix** |
| P16 — NQ-open corpus | ⏸️ | G16 | **needs D-F** |

### 4.1 Hardware split

| Work | Where | Why |
|---|---|---|
| All NVML energy feeding the 5pp claim (P11, P12-energy) | Laptop RTX 3060 6 GB | Primary claim must stay on one device, batch 1, no concurrent jobs |
| Accuracy-only overflow, dense embeddings, 16k / k=64 prompts that OOM on 6 GB | Cloud RTX 3060 12 GB (same Ampere family, big VRAM) | Frees the laptop; 12 GB holds contexts the laptop cannot |
| Same-family energy sensitivity (P14) | Cloud RTX 3060 12 GB | Cheapest same-family device; directional overlap only, never pooled |
| Router training, analysis, paper, artifact | CPU anywhere | 0 GPU-h |

Cloud costing (checked 2026-11-29, on-demand, all-in for a 30 h job; storage is charged hourly from
creation, including stopped time, so the disk term is hours+1):

| GPU | VRAM | $/h | disk $/h | down/up Mbps | 30 h all-in (incl. weights pull) | reliability |
|---|---|---:|---:|---|---:|---:|
| RTX 3060 | 12 GB | 0.048 | 0.0014 | 922/927 | **$1.49** | 1.00 |
| RTX 4060 | 8 GB | 0.068 | 0.0014 | 908/559 | $2.09 | 1.00 |
| RTX 5070 | 12 GB | 0.121 | 0.0014 | 749/450 | $3.69 | 0.96 |
| RTX 4070 | 12 GB | 0.168 | 0.0014 | 677/656 | $5.09 | 1.00 |
| RTX 4090 | 24 GB | 0.366 | 0.0060 | 935/490 | $11.17 | 0.79 |

Rules: at ~900 Mbps down the 6 GB weight pull costs ~1 min, so transfer time is noise; the dominant
risks are host reliability and stopped-disk hours, not bandwidth. Skip any host with reliability
<0.95 or 4090-class prices without need. 3060 12 GB is the default (cheapest, same Ampere family,
12 GB); 4060/5070/4070 are approved fallbacks **only** if no 3060 12 GB is available, and must be
labelled as their own hardware condition. Balance is $0 — top up first. Prefer verified hosts,
reliability >0.95, `direct_port_count>=1`.

### 4.2 Approved cloud fallbacks

- Primary pick: RTX 3060 12 GB (Ampere, same family as laptop).
- Fallbacks if unavailable, in order: RTX 4060 8 GB ($2.09/30 h, smallest VRAM — only for dense
  embeddings / router, not 16k), RTX 5070 12 GB ($3.69), RTX 4070 12 GB ($5.09).
- 4090 only for a one-off long-context run that cannot fit 12 GB; never as a second energy condition.
- Every fallback is a distinct hardware condition: separate row, separate caption, never pooled with
  laptop or 3060 joules. Accuracy-only arms may move freely between fallbacks as long as the device
  is recorded per run.

### 4.3 Offload & thermal plan (laptop runs hot — energy stays, everything else moves)

Meter stays WAIVED (D-016/D-031 permanent). No meter purchase, no system-joule claim, ever. Laptop
RTX 3060 6 GB throttles at ~88–90 °C, so it runs ONLY:

- [ ] P11B/P12 NVML energy sweeps + warmed blocks + repeats (the 5pp claim lives here)
- [ ] P2 recalibration blocks (same reason) — P12

Everything else leaves the laptop, in this order of preference:

| Work | Goes to | Why |
|---|---|---|
| Dense E5/BGE embeddings + 16k/k=64 overflow accuracy+timing (P13) | Cloud 3060 12 GB first | 12 GB holds what OOMs 6 GB; energy never enters claim |
| Second reader family accuracy (7B Q4), router train/eval, HotpotQA overflow | H200 `1g.18gb` slice second | 18 GB VRAM, accuracy-only (per-instance power telemetry unavailable — energy impossible there by design) |
| Analysis, figures, tables, paper build | Any CPU (laptop or cloud) | 0 GPU-h |

H200 rules (AGENTS.md §2, binding): access via `uiu-h200` alias only; use ONLY the `1g.18gb` slice;
never touch driver 580.178.04 / CUDA 13.5 / clocks / MIG / SSH config / other users' files;
project-local venv only, no sudo; tmux/screen with idle jobs stopped; ≤200 GB in project space;
never commit hostnames, usernames, or keys. H200 energy is a separate hardware condition — accuracy
only, never pooled with laptop joules. Record the H200 env (driver/CUDA/slice) in `docs/DECISIONS.md`
before confirmatory use.

### 4.4 Frozen venue covers (red-team 2026-11-29, pre-data — OWNER DECISION PENDING on retitle)

- **Estimator disclosure:** the preregistered savings estimand was the ratio of per-query sums
  (window). P11B/P12 use the cooldown-separated block ratio `E(k)=sum_b J_b / sum_b C_b` as primary
  (A-007; outcome_data_seen: yes for the Phase 7 7.08pp sweep-block gap; no for P11B/P12). Both
  numbers are reported: 58.17% [56.02,60.14] window (preregistered, superseded) and 65.25%
  [61.27,69.11] block. The conservative cross-estimator claim is "more than 55%". Do NOT quote "more
  than 60%" and do NOT drop the word "preregistered".
- **Retitle (BLOCKED-OWNER, D-A).** Candidate: `A Knee, Not an Optimum: Reader-Conditional
  Accuracy–Energy Trade-offs in RAG` — the bare "Depth Has a Knee" asserts the universality the paper
  forbids (only 1 of 4 arms plateaus). Title words optimal/universal/certified = 0. Needs a D-0xx
  decision naming every file: README, LICENSE-DOCS, DATA_LICENSE, configs/base, web/lib/project-data.ts,
  web about page, Slides, IMPLEMENTATION_PLAN, DATA_CARD, CITATION.cff, .zenodo.json, paper main.tex
  (\title, \shorttitle, pdftitle). The v0.2.1 DOI metadata is immutable; the change is a v0.3.0
  changelog item, and PREREGISTRATION.md keeps its original name and hash.
- Replacement-first framing: abstract/intro/conclusion foreground (i) the margin-indexed frontier
  k*(δ) + price-of-a-stated-margin table (point estimates from one sample, never "guarantees"),
  (iii) R×Q decomposition as the reusable instability explanation. N* stays in
  limitations/diagnostics only (ROADMAP §2). Story: the framework is validated as a procedure — it
  returns an unambiguous negative at 5pp — not as a policy that improves accuracy or energy.
- Scope-honesty table (Limitations): tested = SQuAD dev + BM25 + Qwen3.5-4B Q4 + laptop 3060;
  transport = HotpotQA direction, Qwen1.5B inconclusive, train direction-holds; out-of-scope =
  dense-trained, long-context/API readers, datacenter GPUs, carbon/SLO. P14 relabelled SAME-FAMILY
  sensitivity (Ampere 3060 6→12 GB), side-by-side, never pooled — not a "second class". G14 success =
  directional overlap only, never level replication.
- Related-work table (§2.1): method × what varies × metric × paired isolation × joules measured, for
  Adaptive-RAG/Self-RAG/FLARE/IRCoT/per-passage-compute + this work. Explicit: no joint cost model;
  P3/P8 null is BM25+pre-generation features only, not those families.

### 4.5 Frozen integrity covers (audit 2026-11-29 — resolves 5 blockers)

- **P1 is not demoted.** P1 (n=1,000, `prereg-freeze-v1`, H2) was the first pre-specified
  confirmatory test and returned "not supported". P11 was intended as the second but aborted twice
  and supplies no verdict. P11B was authorised under D-042 but session 1 also aborted on metrology
  gates, so no second confirmatory verdict exists. The paper reports P1 and the P11/P11B metrology
  aborts; the P1+P11B combination is unavailable and must not be reported. The phrase "sole
  confirmatory claim" is banned.
- **G11b cannot be a backdoor.** It is a "pre-specified pooled sensitivity", never "the 80%-power
  analysis" (power is a design property, not a verdict). Placement rule: if G11-R does not reject, the
  abstract and conclusion carry that verdict in the accuracy sentence; G11b appears only in the
  sensitivity table and in one sentence beginning "A pre-specified pooled sensitivity, which is not
  a confirmatory test and cannot overturn G11-R, gives ...".
- **Cloud energy is unauthorized until the owner amends AGENTS §2 / this roadmap.** P14 does not
  proceed on the strength of a costing table. Required entry: "Cloud RTX 3060 12 GB is authorized as
  a separate hardware condition for one directional sensitivity only; no primary claim, no pooled
  joule, no energy-venue evidence." Until signed, P14 is BLOCKED-OWNER and the paper keeps "one
  laptop GPU" intact.
- **N\* leaves the headline.** N* is a descriptive break-even in limitations/diagnostics only — never
  in abstract, intro, or conclusion. Same for S(k) and intercept a.
- **k=0 gate change is an amendment, not a silent edit.** A-006: for P11 and later the calibration
  gate covers k in {1,2,4,8,16,32}; k=0 is reported but excluded (outcome_data_seen: yes; P0 0.7944,
  P1 0.8089). P0 remains FAIL under the frozen seven-depth rule, which is not retroactively changed,
  and the other six `_r3` factors are not implied to have passed.

### 4.6 Frozen statistics covers (audit 2026-11-29 — supersedes the red-team draft)

**Universe arithmetic (this decides the design).** SQuAD dev has 10,570 questions. Consumed: 1,200 by
P0/P1/P2 plus 3,500 by the Phase-8 frames (`data/splits/qc_frames.json`; union of used IDs = 4,700),
leaving **5,870 IDs** before P11. P11B uses the same frame with prior exposure disclosed
(1,957 IDs measured in aborted attempts; 3,913 untouched). At v=0.1293 (P1 `sd_diff²`), 80% power at d=-4.30pp needs **16,312
pairs**, so dev alone can never reach 80%. Achievable dev power: 5,870 (the entire fixed frame) →
**0.44**. A 9,370 figure would require reusing 1,630 Phase-8 IDs and is NOT fresh. No cap, resize, or
inflation changes this.

- **What is confirmatory.** P1 (n=1,000) was the first pre-specified test and returned "not
  supported". P11 aborted twice and is reported only as a metrology finding. P11B was separately
  pre-specified under `prereg-p11b-v1`, but session 1 aborted on idle drift and k=4 repeat CV, so
  P11B supplies no verdict and the pre-specified P1+P11B combination cannot be computed. P1 remains
  the only confirmatory result; the paper reports the P11/P11B aborts as metrology findings. "Sole
  confirmatory claim" is banned.
- **No resize, no inflation, no cap.** Sample-size re-estimation is DELETED (target 16,312 > 5,870
  fixed frame; the 25,000 cap is above the whole split). The 15% pre-inflation is deleted. One
  variance only: context-clustered v̂ from the P11B sample.
- **Single look.** No interim efficacy analysis, no O'Brien-Fleming. The test is one look at t=1 with
  critical value 1.645.
- **Silent variance checkpoint at end of session 2 (3,914 pairs).** A dedicated script reads C, writes
  only (b+c), v̂=p_disc=(b+c)/n, DE_hat and N; it never writes d, p_b, p_c, or any per-question
  outcome, and its output is committed before the C-lock opens. v̂=p_disc is conservative by
  d²≈0.0019 (1.4% on N); no quantity involving the sign of b−c is computed. Because no resize is
  permitted, the checkpoint is diagnostic only and cannot change n.
- **C-lock condition** is "all three P11B session ledgers are `completed`". An abort
  does not deadlock the programme; it closes P11B and requires a new study tag and owner decision.
- **Bound definition.** G11-R's bound is the context-clustered one-sided 95% bound
  `d̂ + t(0.95, G−1)·SE_CR`, context = cluster; the question bootstrap is descriptive only and is not
  compared to -5pp.
- **Clusters.** The 5,870 frame IDs sit in 2,012 contexts (dev has 2,067), mean ~2.9 questions per
  context, not 806 — 806 is P1's cluster count at m̄=1.24 and cannot estimate ICC. DE = 1 + 2.9ρ;
  pre-specified ρ=0.041 (DE≈1.12) labelled an ASSUMPTION (P1 implies ρ̂≈-0.08). Some frame IDs share
  a context with P1; no pooled P1+P11B estimate is computed, because P11B is closed aborted.
- **G11b is an estimate, not a gate.** Report pooled d with CI, d_dev, d_train and the interaction p;
  no pass/fail string, no threshold. Pooled point = inverse-variance fixed effect; stratified
  variance 1/sum(1/SE_s²) with cluster-robust SE_s; the plain 16,370-question proportion is
  descriptive only. DerSimonian-Laird is not estimable with two strata and is reported as such. It
  never appears in abstract, claim map, or conclusion, and never overturns G11-R.
- **Heterogeneity is one rule.** Report z_het and two-sided p; if p<0.10, no pooled number is
  reported (side-by-side only). Threshold at these n is |diff|≈0.92pp; state that.
- **Cross-fit stability (new descriptive metric, does not re-adjudicate K3/G2).** Folds by CONTEXT
  (sort 2,065 contexts by SHA-256, deal 5 folds; no context spans folds), not by question ID — the
  implemented qid-hash fold leaks siblings and at m̄=3.66 inflates held-out saving. Frozen rule:
  ascending k in {1,2,4,8,16,32}, first k with A(k)-A(32) > -5pp and saving ≥20%, default 32. Pass =
  k* ≤ 4 on all five folds (k=2 counts, k=8 does not) AND mean held-out saving ≥20% with clustered CI
  excluding 0; per-fold values reported.
- **K3/G2 stay FAILED.** Pr(k*=4)=0.7244 < 0.80 is reported as failed. The cross-fit rule is a new
  pre-specified descriptive metric and may not be cited as evidence that K3 passed.
- **20% floor** is evaluated on the block-mean saving `1-Ē_block(4)/Ē_block(32)`.
  The CI bootstraps the 10-query segments recorded inside each block (A-009), not the three
  whole blocks; the sweep ratio is descriptive.
- **Sampling rule:** ALL 5,870 dev IDs in the fixed frame are taken (no sampling choice left);
  P11B discloses that 1,957 have prior model outputs and 3,913 are untouched. The
  context-multiplicity distribution goes in the manifest. The frame and n do not shrink: if any
  ID is unavailable, stop and seek a new owner decision rather than recomputing power after
  outcomes. Power is reported as a curve over d in {-0.060,-0.055,-0.050,-0.045,-0.040,-0.035};
  "80%" is a conditional projection, never a property of the test.

### 4.7 Frozen ML/generality covers (red-team 2026-11-29, pre-data)

- Train contamination kill-gate: the frozen rule was that if A_train(k=0)−A_dev(k=0) > +3pp or
  train A(32) exceeds dev A(32) by >10pp, G11b would be voided and dev-only P11B would stand.
  P11B is now closed aborted, so no dev-only P11B result or pooled claim exists. Verbatim-recall
  split (k=0-correct-on-train excluded) remains a possible P12 sensitivity only.
- Claim language frozen as Qwen3.5-4B + BM25 + SQuAD everywhere; universal-k* sentences banned from
  abstract/conclusion/claim map. Reader heterogeneity via same-ID interaction test only; G5 rests on
  HotpotQA alone. P13 dense arm: full grid k in {1,2,4,8,32} on 1,000 fresh IDs disjoint from P1
  (falsification arm). ONLY if budget forces it: k in {4,32} on the 1,000 P1 IDs, G13 is a DiD with
  CI only and NO shape claim.
- Gate naming: G13/G14/G16 are "acceptance checks (descriptive)", carrying no alpha and no
  confirmatory verdict. Only G11-R is confirmatory (with P1 as the first pre-specified test, reported
  alongside).
- The frozen claim sentence applies to the PRIMARY claim only: "On SQuAD v1.1 with BM25 and
  Qwen3.5-4B Q4 on one laptop GPU, ...". P13/P14/P16 are secondary generality checks with their own
  device/corpus labels.
- Failure sentences, one per check: if G13 fails, drop the retriever-generality sentence; if G14
  reverses, report it as a same-family disagreement and drop the directional claim; if G16 disagrees,
  report the pre-frozen heterogeneity — the primary claim is unchanged in all three cases.
- H7 direction-only, no cross-dataset magnitude contrasts; router null stays policy-class-specific
  ("BM25-logistic") with ≥10% headroom gate; 16k probe relabelled allocation check with token audit
  (p50/p95/max vs 4096 budget).

### 4.8 Frozen reproducibility covers (red-team 2026-11-29, pre-data)

- [ ] P15 unblocks DOI first: publish exact v0.3.0 zip, write DOI into CITATION.cff, .zenodo.json,
      README, OPERATIONS, then tag v0.3.0. **BLOCKED: Zenodo token HTTP 403.**
- Phase-scoped freeze enforcement: phase→(prereg,.sha256,tag) map + `_check_prereg_hash` in
  `05_analyze.py`; record config/prereg sha + commit in every registry row + manifest.
  - [x] phase→prereg map (`src/rag_energy/prereg.py`) with legacy P0/P1/P2 preserved byte for byte
  - [x] `prereg/prereg-p11-v1.sha256` witness beside the frozen protocol
  - [x] `05_analyze.py` refuses a phase run whose prereg text no longer matches its witness
- [ ] Verifier-usable release: per-question correct_em, j_*, token counts for all P11B/P12 pairs +
      P13/P14 arms in `artifacts/release/` (no raw text); second-site copy + second-machine rerun;
      clean-room expanded to full pipeline.
- [x] Registry: `hardware_condition` + `population` columns; 20 historical rows migrated
- [ ] Pre-register all P11–P14 run_ids/configs/seeds/hashes; aborted/invalid rows immutable
- [ ] Secrets: blocking secret-scan in `validate` + CI; rotate Zenodo/vastai keys;
      tag-before-first-GPU-run check

### 4.9 Frozen metrology covers (red-team 2026-11-29, pre-data)

- Primary energy estimand for P11B/P12 is the cooldown-separated block mean (120 s cooldowns).
  The savings CI bootstraps the 10-query segments recorded inside each block (A-009), not the three
  whole blocks; sweep per-query J is for accuracy pairing + diagnostics only.
  Neighbour-invariance check, frozen: `|mean J(k=0|prev=32) − mean J(k=0|prev=1)| / mean J(k=0) <
  0.10`, else no sweep absolute enters any claim.
- Session rule: P11B 5,870 Q = 3 × ~1,957 Q sessions (~4.7 h each), each with own pre-warm-up idle,
  own 7×200 warmed blocks (20-Q blocks failed G7 at ~11 pp SE), own repeat triplet; never integrate
  power across nights. Session-stability gate: block-mean energy at k=4 and k=32 across nights CV ≤
  0.10, else absolute J is a session range and savings use the block estimator only.
- Calibration gate applies to k in {1,2,4,8,16,32} in [0.8,1.4]; k=0 is diagnostic-only (A(0)≈0.001,
  E(0) uninterpretable anyway). Interior fail → no sweep absolute claimed; published absolute =
  per-depth [min(sweep,block), max(sweep,block)] + block point.
- [x] Idle gate: pre-warm-up CV ≤ 0.05, post CV ≤ 0.05 AND |post−pre|/pre < 0.10, else the
  session is `aborted`; the operator locks P11B manually and the runner settles the desktop before each idle window
- [x] P11 measured repeats at k=0/4/32 and aborted on k=0 CV 0.336
- [x] P11B measures k=0/4/32 but gates only k=4/32 at max CV ≤ 0.15
- G14 is directional-existence only: pass = both hardware conditions clear the 20% floor with
  same-sign saving. Forbid cross-hardware J-level or CI-overlap comparisons; every energy caption
  states GPU NVML integral, wall meter not measured (waiver D-016/D-031), absolute J provisional.
  NVML cross-check: `nvidia-smi` short-window agreement within 5% of pynvml on the same block.

### 4.10 P11 — aborted confirmatory study (history, never pooled)

- [x] Frame: 5,870 IDs, digest `541adda9…`; reader `qwen3.5:4b`, BM25, normalized EM.
- [x] Prereg `prereg/prereg-p11-v1.md` frozen before measurement; re-frozen at
      `11781acd…` after A-006…A-009, before any analysis.
- [x] Attempt 1: 3,754 rows / 537 IDs; stopped before blocks because the block arm
      could not form `E(k)=Σ_b J_b/Σ_b C_b`. Archived at
      `runs/squad_qwen4b_p11/aborted/night-1-attempt-1/`.
- [x] Restart `squad_qwen4b_p11_n1`: 13,699 valid sweep rows, zero invalid; block
      order randomised and recorded; all six gated calibration factors passed;
      20 ten-query segments per depth; per-query block correctness recorded.
- [x] Terminal verdict **aborted**: post-idle CV 0.416, drift 0.114, k=0 repeat CV
      0.336. k=4 repeat CV 0.121 and k=32 0.101 passed. Registry and ledger agree.
- [ ] Confirmatory analysis — **not permitted**; G11 did not produce a valid session.

P11 is reported as a metrology finding. Its rows are not pooled into P11B and its
gate is not re-thresholded. Power was 0.44 at d=-4.30pp; no resize was permitted.

### 4.10b P11B — confirmatory replication (laptop, ~14h, D-042)

- [x] New study authorised: D-042; `prereg/prereg-p11b-v1.md` frozen at
      `ecddab85764337ad26894059229dbc2e3082e8c6dab39add07c063b64800b93a`.
- [x] Same 5,870-ID frame and digest; prior exposure disclosed: 1,957 unique IDs
      measured in aborted attempts, 3,913 untouched. No adaptive training; reader
      deterministic; no outcome-based frame or threshold change.
- [x] Same depths, k=4 vs k=32, 5 pp one-sided margin, 20% floor, power 0.44, no resize.
- [x] k=0 measured but diagnostic-only for calibration **and repeats**; repeat gate
      covers k=4 and k=32 at max CV ≤ 0.15.
- [x] Quiet-desktop procedure: operator locks workstation manually and attests with
      `--manual-lock`; 30 s settle before pre-idle and post-idle. No automatic lock command.
      Idle CV ≤ 0.05 and drift < 0.10 remain unchanged (A-010, D-043).
- [x] Configs: `configs/runs/p11b_squad_qwen4b.toml`, `configs/grid/p11b_k7.toml`.
- [ ] Subagent verification of prereg, code and docs (required before GPU).
- [x] End-to-end GPU smoke with the P11B config and temporary registry: plumbing pass;
      tiny-n metrology aborted as expected (`docs/P11B_SMOKE.md`, `c60d366`).
- [ ] Session 1: questions 1–1,957 (13,699 rows) — ❌ aborted on idle drift 0.3055
  and k=4 repeat CV 1.261399; 13,699 valid rows, zero invalid, all gated block factors passed.
  Terminal evidence: `docs/P11B_SESSION1_ABORT.md`.
- [ ] Session 2: questions 1,958–3,914 (13,699 rows) — not started; P11B closed.
- [ ] Session 3: questions 3,915–5,870 (1,956 questions; 13,692 rows) — not started; P11B closed.
- [ ] Single analysis pass: block ratio, context-clustered bound, segment bootstrap
  using the exact allowlist `squad_qwen4b_p11b_n1`, `_n2`, `_n3` (never a prefix glob) —
  not run; an aborted session cannot supply G11-R.
- Gate **G11-R**: clustered one-sided bound > −5 pp AND block saving ≥ 20%.
  A non-rejection is reported as "did not clear 5 pp at 44% power; this is not
  evidence that the true loss exceeds 5 pp".
- **P11B is now closed as `aborted`.** Session 2/3 and the single analysis pass were not
  started. Another attempt requires a **new study tag, new frozen preregistration and owner
  decision**. No ledger editing, gate relaxation, frame change or silent rerun.

### 4.11 P12 — Train secondary + robustness (laptop, ~28h)

- [ ] 10,500 SQuAD train IDs (sized so the pooled sensitivity reaches ~16,370), same grid/protocol.
      Reported separately as "direction holds on train", never pooled with P11B except via the frozen
      stratified analysis
- [ ] PRE-SPECIFIED STRATIFIED POOLED SENSITIVITY (G11b, frozen before any new data): dev 5,870
      (P11B) + train 10,500 (P12) = 16,370 pairs with a population flag. Dev-only stays the
      confirmatory claim; pooled is a sensitivity at ~0.79 power conditionally on d=-4.30pp, and it
      is contamination-gated and cannot overturn G11-R. No pass/fail threshold
- [ ] Seed robustness: 500 P11B IDs × 2 order-seeds. Kills "single seed"
- [ ] Re-run failed P2 calibration blocks (Qwen k=0,1,2 + Hotpot k=0) warmed
- Gate G12: train point estimate same sign as P11B + seed DiD interval covers zero. G11b: no gate;
  estimate + CI only; if the interaction p<0.10 no pooled number is reported

### 4.12 P13 — Dense + long-context on cloud/H200 12–18 GB (accuracy-led, ~15h off-laptop)

- [ ] E5/BGE dense retrieval on the 1,000 P1 IDs (reused; no fresh dev remains), same reader,
      k=4 vs 32 only. Embeddings on CPU, reader on cloud 3060 12 GB; second reader family and
      HotpotQA overflow prefer the H200 18 GB slice (accuracy-only). Laptop does ZERO of this work
- [ ] 16k-budget / k=64 prompts that OOM on 6 GB go here (accuracy + timing only)
- [ ] No cloud joule enters the primary claim; timing reported as timing
- Check G13 (descriptive): dense-vs-BM25 DiD with CI reported; no shape claim

### 4.13 P14 — Same-family energy sensitivity on cloud 3060 12 GB (~8h cloud)

⏸️ BLOCKED-OWNER: needs D-B (authorise the condition) and D-D (budget ≤ $48).

- [ ] k=4 vs k=32 × 500 paired P1 IDs, 7 blocks of 200 Q, same block protocol. Only on the 3060
      12 GB; if unavailable the arm is cancelled (do not substitute 4060/5070/4070 — not Ampere)
- [ ] Reported as its own condition: saving + CI + CVs, side-by-side with laptop, NEVER pooled,
      NEVER called a second hardware class
- Gate G14 passes only if, on the same 500 questions, the cloud saving is same-sign and ≥20% AND the
  paired accuracy contrast A(4)−A(32) is reported with its CI and does not reverse sign relative to
  the laptop. G14 requires the saving CI lower bound > 0 on that device
- Wall meter stays WAIVED (D-016/D-031 permanent). Every table keeps "wall meter: not measured
  (waiver)"

### 4.14 P15 — Paper + artifact + release (CPU-only, 0 GPU-h)

- [ ] **G4 bound is conditional, not universal.** Within the BM25 + question-shape feature class and
      under the fitted affine model J(k)=a+bk, any policy spending more than X J/query on features
      cannot beat static k=4 at matched accuracy. Call it a "no-gain bound", never an "impossibility
      result"
- [ ] Rewrite around decision → paired design + audit → 65.25% block saving → accuracy cost +
      frontier → R/Q mechanism → heterogeneity → per-deployment rule
- [ ] Claim map ≤10 rows, numbers match abstract/figures/captions; 600+ DPI figures
- [ ] Release: predictions, lock + manifest, one-command repro, cell→artifact→hash map
- [ ] Publish v0.3.0 (⏸️ BLOCKED: Zenodo token HTTP 403 — owner action) then tag
- Gate G15: clean-room repro passes, secret scan clean, DOI recorded in files

### 4.15 P16 — Second corpus, open-domain (CPU prep + ~30h cloud/H200)

⏸️ BLOCKED-OWNER: needs D-F (fix the dataset to NQ-open).

- [ ] Dataset FIXED: NQ-open (not MS MARCO; no fallback). 1,000 questions, k in {0,1,2,4,8,16,32},
      same reader
- [ ] Corpus is SCOPED, not full NQ: a fixed 1M-passage Wikipedia snapshot with a persisted sparse
      index (bm25s/Pyserini). Full NQ/MS MARCO cannot be indexed by rank_bm25 in RAM (30–50 GB).
      Record corpus SHA-256, index SHA-256, licence (NQ is CC BY-SA), and storage size before any run
- [ ] Scoring: normalized EM (primary, same rule as SQuAD) + token-F1 (secondary); the two corpora
      are never pooled and magnitudes are not compared
- [ ] Report side-by-side with SQuAD. NEVER pool magnitudes; a sign flip is a finding, not a failure
- [ ] Accuracy-first on H200 18 GB slice; energy only if a cloud 3060 12 GB is used, as a separate
      hardware condition, never mixed with laptop joules
- Gate G16: knee reproduced in shape (both corpora select k ≤ 4 at 5pp), or a documented,
  pre-frozen heterogeneity report if they disagree

### 4.16 Expected acceptance outlook (approx, not guaranteed)

| Stage | IEEE Access |
|---|---:|
| Current committed state | 30–40% |
| + filed statistics/metrology/ML/repro/venue covers | ~82–88% |
| + second corpus + dense full grid + 7B reader (all framed honestly) | ~88–93% |

Caps that no plan removes: reviewer variance on whether a rigorous limited-scope negative plus
framework clears Access novelty, and the 5pp verdict itself may stay negative at n=5,870. Mitigation
is framing (negative + decision framework + mechanism), not more data.

### 4.17 Schedule (1 month)

Week 1: P11B frozen; freeze P12 prereg, dry-run on laptop, create cloud template + SSH key, smoke-test 20 Q
on cloud 3060 12 GB; write `prereg-p16-v1` and build the NQ manifest on CPU.
Weeks 2–3: laptop P11B sessions, laptop P12 days (~28h); cloud P13/P14 and H200 P16 in parallel
(separate hardware, allowed). Week 4: single analysis pass per frozen plan, paper rewrite (incl. G4
bound), artifact, release.

Stop rules: idle CV >0.05 or |post−pre|/pre ≥0.10 stops the session; any interior block-factor fail →
whole run uncalibrated per all-or-nothing rule (k=0 excluded from gate); aborted runs stay `aborted`,
never edited.

### 4.18 Owner decisions required

| ID | Decision | Why it is needed | Status |
|---|---|---|---|
| D-A | Retitle at v0.3.0 to `A Knee, Not an Optimum: Reader-Conditional Accuracy–Energy Trade-offs in RAG` | Current title promises an optimisation result the paper refutes | ⏸️ unsigned |
| D-B | Authorise cloud RTX 3060 12 GB as a separate hardware CONDITION for P14 only | AGENTS §2 and this roadmap name only the laptop and the H200 accuracy slice | ⏸️ unsigned |
| D-C | Amend §8: allow the 5pp re-certification (~16,370 pairs) as the deliverable | Was the blocker for the whole programme | ✅ **D-041, 2026-11-29** |
| D-D | Budget cap: cloud ≤ $48 total, H200 $0 (institutional) | Balance is $0; AGENTS §10 requires approval before paid use | ⏸️ unsigned |
| D-E | Accept P11/P12 as NEW studies (new prereg tags), not amendments to `prereg-freeze-v1` | k=0 gate, 200-Q blocks, repeats at 0/4/32 all differ from the frozen protocol | 📋 prereg-p11-v1 written; acceptance not signed |
| D-F | Fix P16 to NQ-open with a 1M-passage scoped corpus | Full corpus is not indexable in RAM with the current stack | ⏸️ unsigned |

### 4.19 Preregistration files to create before any GPU run

- [x] `prereg/prereg-p11-v1.md` (aborted study) + `.sha256` witness
- [x] `prereg/prereg-p11b-v1.md` (confirmatory replication, D-042) + `.sha256` witness
- [ ] `prereg/prereg-p12-v1.md` (train 10,500, contamination gate, pooled sensitivity)
- [ ] `prereg/prereg-p13-v1.md` (dense, 2 depths, descriptive)
- [ ] `prereg/prereg-p14-v1.md` (same-family directional)
- [ ] `prereg/prereg-p16-v1.md` (NQ, scoped corpus, scoring)

Each gets a tag and a SHA-256 recorded in `docs/DECISIONS.md`; the analysis script refuses on a hash
mismatch. P1 stays frozen under `prereg-freeze-v1` and is reported as the first test, not amended.

### 4.20 Implementation prerequisites

1. [ ] `prep_squad` needs a `questions_path` input + `p12_train` split name
2. [x] Split builder for the 5,870 tail with an `exclude_ids` argument and a capacity assertion;
       `data/splits/used_ids.json` (union 4,700) + SHA-256 — `scripts/42_build_p11_split.py`
3. [x] `_sample_splits` refuses to sample beyond the remaining pool — `src/rag_energy/data/frames.py`
4. [x] `run_block_calibration.all_passed` excludes k=0 from the gate (still measures it) and
       implements the interior-failure range fallback
5. [x] `run_repeat_cv` supports k=0/4/32
6. [x] Per-night session runner: idle → sweep → 7×200 blocks → repeats at k=0/4/32 (blocks follow the
       sweep so they share its thermal state), session ledger, one analysis chunk —
       `scripts/45_run_session.py`. The session-1→2 handoff re-verifies terminal evidence,
       hashes, clean Git state and CPU preflight gates before launching session 2 —
       `scripts/49_advance_p11b.py`
7. [x] Registry migration: `hardware_condition`, `population`, `started_utc`, `finished_utc`;
       20 historical rows rewritten — `scripts/44_migrate_registry.py`
8. [x] Blinded checkpoint script (writes only b+c, v̂, DE, N) — `scripts/47_blinded_checkpoint.py`
9. [x] Phase → (prereg, sha, tag) map enforced in `05_analyze.py` — `src/rag_energy/prereg.py`
10. [ ] Secret scan in `validate` + CI triggers on `dev`; Vast.ai key stored outside the repo;
        rotate Zenodo/Vast.ai keys
11. [ ] NQ prep + loader + manifest + config + persisted index (P16 only)
12. [ ] Linux/cloud runbook: Vast template, SSH/tmux, HF cache staging, 20-query NVML smoke test
        (`nvidia-smi --query-gpu=power.draw`) before P14

### 4.21 Gate table (frozen)

| Check | Phase | Criterion | If it fails |
|---|---|---|---|
| G11 | P11 | clustered one-sided bound > -5pp AND block saving >= 20% | aborted before a valid session; no claim |
| **G11-R** | **P11B** | clustered one-sided bound > -5pp AND block saving >= 20% | report negative at 44% power; no claim |
| G11-Rc | P1+P11B | unavailable: P11B closed abort | no combination; report P1 plus metrology aborts |
| G11b | P12 | estimate only (no pass/fail); interaction p reported | if p<0.10, no pooled number; side-by-side only |
| G12 | P12 | train point same sign as dev + seed DiD CI covers 0 | drop train-direction sentence |
| G13 | P13 | descriptive DiD with CI | drop retriever-generality sentence |
| G14 | P14 | saving CI lower bound > 0 and accuracy contrast does not reverse | cancel directional claim |
| G16 | P16 | accuracy-only: smallest depth within 5pp of A(32) is <= 4 on both corpora | report pre-frozen heterogeneity; primary unchanged |
| G15 | P15 | DOI recorded, clean-room CPU repro passes, secret scan clean | no release tag |

---

## 5. Gates 6–10 (history; old K/G gates frozen as history)

| Gate | Phase | Criterion | Outcome |
|---|---|---|---|
| **G6** | 6 | Cluster-robust SE + token-vs-k + cross-fit reported; 5 pp = "not established"; 0.8 still failed | ✅ |
| **G7** | 7 | Block estimator with CI; windows falsified (0.817) and unused; carryover `γ`; CV for all depths; replay agreement within 3 pp; manifest complete | ❌ — replay agreement 7.08 pp; block estimator stays primary, absolute `J` is a range |
| **G8** | 8 | Prereg frozen; fresh `k=4` gap reported; router capture CI vs 2 pp margin; causal contrast direction; dense DiD with CI | ✅ causal, ❌ router (capture 0.54%, documented null) |
| **G10** | 10 | 30 pp; traceability; clean-room repro; v0.3.0 archive built | ✅ except DOI, blocked on token scopes |

A gate may not be added, removed, or re-thresholded after seeing the primary outcome. New studies get
new preregs; amendments go in `prereg/amendments.md` + `docs/DECISIONS.md`.

---

## 6. Budget and schedule

| Item | Cost | Notes |
|---|---|---|
| GPU compute (P11B/P12, laptop) | **$0** | Local RTX 3060 6 GB, batch 1, single job; P11B ~14 h, P12 ~28 h |
| Cloud (P13/P14) | ≤ **$48** cap | ⏸️ needs D-D; 3060 12 GB ≈ $1.49 per 30 h |
| Electricity | ~$2 | Indicative, not metered billing |
| Backup USB | $10 | Verify checksums before new runs |
| H200 slice | $0 | Accuracy-only; SSH via `uiu-h200`; **no energy claim** |
| Storage | 0 | Project space only; 200 GB quota shared server |

Do not run a new sweep on the old estimator. Do not train on P3 test IDs. Do not download weights,
use paid APIs, or write outside `E:\PROJECT\energy-optimal-rag` without asking.

---

## 7. Deliverables (additive)

1. `prereg/prereg-p11-v1.md` ✅ and `prereg-p12/p13/p14/p16-v1.md` (+ freeze tags) before any outcome.
2. `runs/<new_id>/raw.csv` + registry rows + `analysis/<phase>/` for Phases 11–16.
3. Updated `paper/main.tex`, figures (≥600 DPI), `paper/out/main.pdf` via Overleaf `main.tex` root.
4. Extended `artifacts/claims_evidence.csv` + `artifacts/ledger.csv`.
5. `docs/DECISIONS.md` entries for every estimator/hardware/environment change.
6. New Zenodo version **v0.3.0** + tag from clean `main` after clean-room repro.

---

## 8. Out of scope

- Universal `k*`; frontier/API readers; dense-retriever *training*; multi-GPU/datacenter energy;
  carbon-optimal beyond a banded, explicitly illustrative conversion; production/SLO study.
- 5 pp re-certification outside Phases 11–16. **Superseded 2026-11-29 by D-041** for this programme:
  the owner authorised the 5 pp re-certification with the fresh pool capped at 5,870 IDs.
- **Probe-based** routing as a claim (a `k=0` probe costs ~34.8 J/correct vs ~7.3 J/correct of
  headroom). Pre-generation routing on free features is in scope and is Phase 8's primary test.
- H200 energy via MIG (`power.draw = N/A`); 32k CPU-offload; raw-text redistribution.

---

## 9. Change control (binding)

1. `prereg/PREREGISTRATION.md` + `analysis_plan.md` stay frozen at `prereg-freeze-v1`; deviations →
   `prereg/amendments.md` (date, original, replacement, reason, outcome-seen?) + `docs/DECISIONS.md`.
2. New-data phases require a **new** frozen prereg + tag before outcomes are read.
3. Gate re-thresholding after seeing an outcome is forbidden — including the `0.8 → 0.6` change.
4. Secret scan + `git status` before any data/config commit; `pytest -q`, `validate`,
   `ruff format` + `ruff check` green before any paper-affecting commit.

---

## 10. Keeping the ticks honest

§4 is the plan of record, and its checkboxes are the only progress tracker.

- **Ticking is a claim.** A box goes `[x]` only when the work is committed and verified (test, run,
  or ledger row). Prefer "done in commit X" in the note over a bare tick.
- **Never tick a gate you have not evaluated.** A fired gate is `❌` and stays reported, not ticked.
- **Blocked stays blocked.** ⏸️ items name the decision they need; they do not become todo because a
  week passed.
- **Update in the same commit as the work.** A finished P12 run and its ticks land together; a tick
  without the underlying row is a fabricated claim under AGENTS.md §5.
- **Every agent session starts here.** Before acting, read §4.0 and the phase you are about to touch;
  after finishing, update the tick and the "last updated" line at the top of this file.
