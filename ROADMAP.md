# Roadmap — zero-based Phase 1–16 replacement study

**Status:** P0/P1/P11 `_v2` complete with **19,540 valid rows** (18,140 primary). **G11-R PASSED** on the fresh `energy-v2` 3060 session `energy_3060_6570_qwen8b_v1_n1`: 13,140/13,140 valid, accuracy **-2.65 pp** [-3.61, -1.71] (one-sided lower **-3.45** > -5), block saving **72.56 %** [69.97, 74.83] >= 20 %, repeat CV **0.1456 / 0.0665** <= 0.15, idle drift **1.49 %**. Instance `64090852` was verified locally and **destroyed**. P11m remains a negative metrology result (A-032/D-087); expansion 6,999/7,000 exploratory; P8 600/600; P14 aborted (D-093). H200 Qwen arms still await VRAM.
**Last updated:** 2026-12-16 · **Plan of record:** [`UPDATE_PLAN.md`](UPDATE_PLAN.md) (authoritative).
**Horizon:** 6–10 weeks after prerequisites clear · paid RTX 3060 12 GB + RTX 3080 Ti 12 GB,
free-but-shared H200 `1g.18gb` for accuracy only. Hard paid cap **$8.00** (D-045).
**Branch:** work on `update` only. No merge is authorised (D-047). `dev`/`main` untouched.
**Historical programme:** superseded and quarantined in
[`legacy/docs/ROADMAP_historical.md`](legacy/docs/ROADMAP_historical.md) and `legacy/`; its rows are
immutable and excluded from every new analysis.

**Legend:** ✅ done · ❌ gate fired (finding, reported, not tuned away) · 📋 planned · ⏳ in progress ·
⏸️ blocked (needs owner decision) · TBD not yet measured.

**This file is the live tracker.** §4 is the only progress record: tick an item only when the work
is committed and verified. §1–2 bind every agent to the claim boundary.

---

## 1. Starting point and claim boundary

**Starting point:** code and repository infrastructure only. No new run IDs, raw rows, splits,
outcomes or registry rows exist. Old P0–P16 runs remain historical and are excluded (D-045).

**Primary energy claim (confirmatory):** Qwen3-8B AWQ on a cloud RTX 3060 12 GB; interior depth
versus `k=32` at a 5 pp accuracy margin and ≥20 % block saving. **No universal `k*`.**

**Secondary, not confirmatory:** H200 accuracy-only panel (Llama 3.1 8B, Qwen3-14B, Gemma 4 12B);
SQuAD train secondary and 21,070-pair pooled G11b sensitivity; NQ-open second corpus; P14 on RTX
3080 Ti 12 GB reported separately. G13/G14/G16 are descriptive acceptance checks, not alpha tests.

**Hard rules:**

- No pooling of cloud, laptop or 3080 Ti joules. H200 makes no energy claim.
- Energy is GPU NVML integral only; wall meter stays waived.
- 5 pp margin, 20 % savings floor and 120 s cooldown are fixed, never re-thresholded.
- A failed metrology gate is `aborted`, never relabelled `completed`.
- New data requires new preregistrations; old runs and rows are never patched or reused.
- No number may be claimed until it traces to a new registered run. Write `TBD` otherwise.

## 2. What will be measured

| Item | Value | Role |
|---|---:|---|
| SQuAD v1.1 dev | 10,570 questions | primary confirmatory frame |
| — nested full-grid subset | 5,000 questions | seven depths, mechanism grid (Scenario B) |
| — remaining | 5,570 questions | `k=4/32` only |
| SQuAD train | 10,500 of 87,599 | P12 secondary; G11b pooled sensitivity |
| HotpotQA dev subset | 500 | P2a transport |
| NQ-open | 1,000 | P16 second corpus |
| Unique primary sweep rows | 46,140 | P1 35,000 + P11 new 11,140 |
| H200 accuracy rows | ~101,820 | 44–71 h, free |
| P14 rows (3080 Ti) | 1,980 windows (1,000 raw) | separate hardware condition (A-033) |
| Planned paid cost, Scenario B | $5.2–$6.8 | hard cap $8.00 |

Dev-only power is about **0.64** at d = −4.30 pp; the stratified pooled estimate is about 0.86 and
is sensitivity only. Scenario B buys stability, not power.

## 3. Phase map (labels are not execution order)

| Phase | Work | Rows | Hardware |
|---|---|---:|---|
| P0 | 200-question pilot, SQuAD train IDs | 1,400–1,800 | RTX 3060 |
| P1 | 5,000 dev × 7 depths, R×Q retained | 35,000 | RTX 3060 |
| P2a / P2b | HotpotQA 500; H200 reader panel 10,570 × 3 models | 3,000 / 63,420 | H200 |
| P3 / P4 / P6 | Policy, theory/simulation, inference repair (CPU) | — | CPU |
| P5 / P10 | Paper figures and draft | — | CPU |
| P7 | Metrology integrated into P1/P11 | — | RTX 3060 |
| P8 | Causal/router + padding energy | ~2,000 acc + 600 energy | H200 + 3060 |
| P9 | Optional — skip | — | CPU |
| P11 | Primary confirmatory sweep, remaining 5,570 × `k=4/32` | 11,140 new | RTX 3060 |
| P11m | Warmed blocks, repeats, calibration, idle | ~3,120 | RTX 3060 |
| P12 / P12b / P12d | Train 10,500; seeds 500 × 2; train `k=0` 1,000 | 21,000 / 2,000 / 1,000 | H200 |
| P12e | Optional order-seed energy arm (~$0.14) | ~2,000 | RTX 3060 |
| P13 | Dense-vs-BM25 2×2 + 200-ID 16k probe | 4,400 | H200 |
| P14 | Secondary energy, paired 500 IDs | 1,980 windows | RTX 3080 Ti |
| P15 | Final paper, artifact, release | — | CPU |
| P16 | NQ-open, 7 depths, 1M-passage index | 7,000 | H200 |

**Execution order:** prerequisites → P0 → P1 → P11/P11m → analysis; H200 accuracy work
(P2/P12/P13/P16) runs one job at a time in the gaps; P14 is a separate paid condition; P15 last.
Do not run a downstream analysis before its source rows exist.

---

## 4. Plan of record — Phase 1–16 tracker

### 4.0 Progress ledger

| Stage | Status | Evidence required to advance |
|---|---|---|
| A · freeze rules | ✅ | owner host signatures D-077/A-019 and A-033/D-088; two post-fix audits done; five preregs frozen; resume implemented; all frames and BGE pinned; vLLM fixed by D-054; P14 G14 label adopted (D-088). |
| B · pilot | ✅ | P0 `p0_pilot_qwen8b_v2` complete, 1,400/1,400 valid; `_v1` remains invalid (`model_reload`, D-081) |
| C - primary energy | DONE | `energy-v2` 13,140/13,140 valid; **G11-R PASSED**: accuracy -2.65 pp (lower -3.45 > -5), block saving **72.56 %** >= 20 %, repeat CV 0.1456/0.0665; host destroyed |
| D · accuracy + secondary | ⏳ analysis | H200 Qwen arms blocked on VRAM; P14 3080 Ti **aborted** (idle drift 0.1164, repeat CV 0.2120; 1,000/1,000 sweep, blocks pass); accuracy descriptive only |
| E · analysis + release | 📋 | frozen outputs, claim map, paper |

Stage A is ✅; Stage B is invalid and Stage C awaits the authorised `_v2` rerun. No gate has been
evaluated in the replacement study.

### 4.1 Stage A — freeze the rules (no GPU)

- [x] Sign **new master preregistration** and phase tags; record prereg hashes. Config hash is
      recorded by the run sidecar and analysis script at run time, not at freeze.
      `prereg-replacement-master-v1.md`, tag `replacement-master-v1`, `replacement-freeze-v1`.
- [x] **P12 prereg**: 10,500 train, 1,000 train `k=0`, seed robustness, contamination kill-gate,
      21,070-pair pooled sensitivity — `prereg-p12-v1.md`.
- [x] **P13 prereg**: BGE-base revision, BM25/dense index SHA-256, passage counts, 2×2 design,
      paired bootstrap, 16k probe, no energy claim — `prereg-p13-v1.md`.
- [x] **P16 prereg**: NQ-open, fixed 1M-passage Wikipedia snapshot, corpus and index SHA-256,
      CC BY-SA licence, storage size, normalized EM + token-F1, no magnitude pooling —
      `prereg-p16-v1.md` (D-050).
- [x] **P14 prereg/amendment**: 3080 Ti as a separate hardware condition, not pooled.
      `prereg-p14-v1.md` frozen; A-033/D-088 adopts the descriptive G14 label, replaces the dead
      offer with `59438739` + 50 GB disk, and fixes the exact 1,980-window accounting.
- [x] **D-F**: fix P16 to NQ-open before indexing (D-050).
- [ ] **D-A**: retitle decision and P15 verifier-usable release plan (per-question outputs,
      lock/manifest, one-command repro, cell→artifact→hash map, secret scan, key rotation).
      Gap: title signed (D-049); the P15 release plan is still open.
- [ ] Confirm H200 CPU RAM, disk and 200 GB quota; confirm driver/CUDA/slice in `docs/DECISIONS.md`
      (D-048 records observed values).
- [ ] Confirm exact vLLM/model revisions and quant formats. Gap: vLLM `0.34.0` and the four panel
      model revisions and BGE-base `a5beb1e3…` are pinned in `data/manifest.json` / D-052;
      vLLM 0.34.0 fixed as the single engine by D-054/A-012.
- [x] Lock splits: 10,570 dev, 5,000 nested, 10,500 train, 500 HotpotQA, 1,000 NQ, 200 pilot IDs;
      record frame digests. `data/splits/replacement_dev.json`, `replacement_train.json` (pilot
      disjoint from train), `replacement_nq.json` and `replacement_nq_corpus.json`.
- [x] Implement and test **session checkpoint/resume**: fsynced raw append, sidecar with last
      `(question_id,k)`, row count, raw SHA-256, config/model/prereg hash, host ID, git commit;
      no duplicate nonce; restore drill on a temporary registry. `src/rag_energy/resume.py`,
      `runner.run_depth_sweep(resume=...)`, `scripts/45_run_session.py --resume`, 29 new tests.
- [x] Sign a D-045 amendment for the replacement RTX 3060 host. Owner override D-077/A-019 rents
      offer `60800112` (full 3060 12 GB, 12 cores, display off) with `--disk 80`; instance
      `63891410` created and started, actual `dph_total = $0.13926/h`. Scenario A (1,000 nested)
      first, P14 and the 5,000 expansion deferred. Whole-study projection $4.99–$7.34, inside $8.
      Watcher ceiling remains $0.100/h (D-076); this host is a non-precedential one-off. Section 13
      preflight re-run green 2026-12-03 (663 tests, cli validate). Code pushed to `origin/update`.
- [ ] Confirm 200-question pilot and 120 s cooldown; confirm new exact run IDs with no old glob.
- [ ] Commit the code; `pytest -q`, `ruff check`, `ruff format --check`, `cli validate` all green;
      run two read-only audits; smoke with a temporary registry.

### 4.2 Stage B — pilot (paid, small)

- [ ] **P0** 200 SQuAD train IDs × 7 depths on the live 3060 offer; engine fixed to vLLM batch 1
      (D-054/A-012), pilot rows excluded from analysis. `p0_pilot_qwen8b_v2` is complete with
      **1,400 / 1,400 valid** rows and registry `completed`; `_v1` remains `model_reload` invalid
      (D-081). Tick after local download and commit of the registry row.
- [ ] Confirm vLLM batch size for H200 models; drop any model that OOMs or fails the pilot.

### 4.3 Stage C — primary energy (the only confirmatory arm)

- [ ] **P1** Scenario A: 1,000 nested dev IDs × 7 depths = 7,000 rows under A-020/D-077
      (`p1_scenario_a_qwen8b_v2`). Complete with **7,000 / 7,000 valid** rows and registry
      `completed`; `_v1` remains invalid (D-081). Tick after local download and commit.
- [ ] **P11** remaining 5,570 × `k=4/32` = 11,140 new rows (`p11_scenario_a_qwen8b_v2`, frame
      A-021). Complete with **11,140 / 11,140 valid** rows and registry `completed`; `_v1` remains
      invalid (D-081). Tick after local download and commit.
- [ ] **P11m** warmed blocks, repeats at `k=0/4/32`, calibration, pre/post idle, stability.
      **Terminal negative metrology result (A-032/D-087)**: idle and all block depths passed and the
      sweep is 1,400/1,400 valid, but repeat CV at k=4 was **0.525** (v2) then **0.175** (v3) against
      the frozen **0.15**; not re-thresholded and not tuned further. Both sessions stay `aborted` and
      immutable. The A-031 two-warmup fix is retained; it did not clear the gate.
- [ ] **P1b expansion** 1,000 new nested IDs (IDs 1,001–2,000) × 7 depths = 7,000 rows
      (`p1b_expansion1000_qwen8b_v2`, A-024/D-079). Completed **7,000 rows, 6,999 valid**; one
      `k=32` row (`5725f7cd…`) is `reader_error` because its prompt exceeds the frozen 4,096
      context. The all-valid gate is **NOT met**; per A-035/D-090 the arm is **incomplete
      exploratory only** and cannot feed a confirmatory or G11 claim. A supplemental 4,608-context
      single-cell run (`p1b_overflow_qwen8b_v2`) recovered the missing cell with `valid=1`
      (J=443.37, `correct_em=0`), but it is kept separate and is not merged (A-036/D-091).
      Primary P1/P11 unaffected.
- [ ] **P8 padding energy** 120 reused dev IDs × k=2..6 = 600 rows (`p8_padding_qwen8b_v2`, A-023),
      descriptive only (`claim=false`). Completed **600/600 valid**; the 3060 host was verified,
      **destroyed** on 2026-12-04, and is not needed again. No energy claim.
- [x] Verify the live Vast quote still projects the campaign at or below **$8.00** before launch.
      D-088 / `docs/CLOUD_OFFERS.md`: credit $5.71, spent $3.12, cap-case remaining $1.60, total
      $4.72, headroom $3.28. P14 projected cost is $0.33–$0.49.

### 4.4 Stage D — accuracy and secondary work

- [x] **P2a** HotpotQA 3,000 rows — complete, 3,000 unique valid rows (`h200_p2a_hotpot_qwen8b_v1`).
- [ ] **P2b** H200 panel 63,420 rows (accuracy only) — rerun `h200r_p2b_qwen14b_v1` finished
      **21,140 / 21,140 rows, 21,139 valid**; the single `k=32` over-4096 cell (index 4778) is
      measured separately at 4,608 context (`h200s_p2b_fill_qwen14b_v1`, A-042/D-101, not merged).
      The all-valid gate is **not** met; Llama/Gemma rows are retained (D-072).
- [ ] **P12** train 21,000 + **P12b** seeds 2,000 + **P12d** train `k=0` 1,000 — rerun
      `h200r_p12_train_qwen8b_v1` finished **20,999 / 21,000 valid** (one over-4096 `k=32` cell,
      index 9934, re-measured separately at 4,608 context in `h200s_p12_fill_qwen8b_v1`, A-043/D-102,
      not merged); P12b and P12d each completed 1,000/1,000 valid. The train arm's all-valid gate is
      **not** met, so the P-item stays unticked. G12 passed descriptively and the contamination
      kill-gate was not triggered (`paper/analysis/gate_tail.json`): pooled G11b is an estimate only,
      never confirmatory.
- [x] **P13** dense-vs-BM25 2×2 (4,000) + 200-ID 16k probe (400) — corrected rerun completed:
      `h200r_p13_bm25_qwen8b_v1` 2,000/2,000, `h200r_p13_dense_qwen8b_v1` 2,000/2,000, probes
      `h200r_p13_probe_4k_qwen8b_v1` 200/200 and `h200r_p13_probe_16k_qwen8b_v1` 200/200 (all valid,
      hash-verified). G13 evaluated descriptively: paired dense-vs-BM25 EM DiD **−2.10 pp**
      [−5.10, +0.90] includes zero (null, not a failure); source `paper/analysis/gate_tail.json`.
- [ ] **P16** NQ-open 7,000 rows — rerun `h200r_p16_nq_qwen8b_v1` finished **6,002 / 7,000 valid**;
      all 998 invalids are `k=32` `reader_error` (998 of 1,000 questions, ~4,600-token prompts).
      The `k=32` depth was re-measured separately at 12,288 context (`h200s_p16_k32_qwen8b_v1`,
      **1,000/1,000 valid**, EM 0.079 / lenient 0.140 vs EM 0.066 at `k=16`; A-044/D-103), not
      merged. Descriptive only; the frozen all-valid gate is **not** met, so the P-item stays
      unticked. G16 passed descriptively on SQuAD k=4 and NQ k=1 using the disclosed
      supplemental `k=32` (`paper/analysis/gate_tail.json`).
- [ ] **P14** RTX 3080 Ti 12 GB, 500 paired IDs, **1,980 windows** (1,000 raw rows); separate
      condition, never pooled. Config `p14_3080ti_qwen8b_v1`, frame `p14_nested_500`; **aborted**
      on instance `64067433`: 1,000/1,000 valid sweep, blocks pass (1.019/1.250), but idle drift
      **0.1164** and repeat CV k=4 **0.2120**; accuracy 0.502/0.536 (Δ −3.40 [−7.00,0.20]).
      No energy/saving claim (D-093); host destroyed (D-095).
- [ ] Optional **P12e** order-seed energy arm only if the live quote leaves headroom (~$0.14).

### 4.5 Stage E — analysis and release

- [x] **G11-R** primary: context-clustered one-sided bound > -5 pp **and** block saving >= 20 % -> **PASS** (result in 4.6).
- [x] **G12**, **G13** paired DiD with CI and **G16** smallest depth ≤ 4 evaluated **descriptively**
      from `paper/analysis/gate_tail.json` (`scripts/60_gate_tail.py`): G12 PASSED, G13 NULL, G16
      PASSED with the A-044 supplemental `k=32` disclosed.
- [x] Exploratory CPU tail under A-045/D-107 from `paper/analysis/exploratory_tail.json`
      (`scripts/61_exploratory_tail.py`, existing registered rows only, no GPU/H200/Vast spend):
      **P4 R×Q** reported on P13 dev, P12 train and P16 NQ; **G4** descriptive bound upper
      **3.26 pp < 5 pp** margin; **G8** router **NULL** documented (capture **−0.75 pp**
      [−1.17, −0.32], headroom **+5.54 pp** / **12.8 %**); **K3/K5** observed below thresholds
      (**0.4272 < 0.80**, span **5 > 1 step**, unstable diagnostics). Descriptive only, no
      confirmatory weight, cannot overturn G11-R.
- [ ] **G14** 3080 Ti; **G15** clean-room repro, secret scan, DOI — **TBD**: G14 remains aborted
      (D-093), G15 open.
- [ ] Paper, artifact, claim map, DOI; every number traced to a new run or registered output.

### 4.6 Gate register — G11-R, G12, G13, G16; exploratory G4/G8/K3/K5

- [x] **G11-R** - bound > -5 pp and saving >= 20 % - primary Qwen3-8B / 3060 - **PASS** -
      `energy_3060_6570_qwen8b_v1_n1`, 6,570 questions: accuracy **-2.65 pp** [-3.61, -1.71],
      one-sided lower **-3.45 pp**; block saving **72.56 %** [69.97, 74.83]; repeat CV
      **0.1456 / 0.0665**; idle drift **1.49 %**
- [x] **K3** · `P(k*) ≥ 0.80` · stability diagnostic · **OBSERVED BELOW THRESHOLD — unstable diagnostic** — P1 nested full grid, 1,000 q: observed `k*=4`, `P(k*_b = 4)` = **0.4272 < 0.80** (10,000 question-clustered bootstrap resamples, seed 20261201); exploratory/descriptive under A-045/D-107, not confirmatory, not re-thresholded (`paper/analysis/exploratory_tail.json`)
- [x] **K5** · `k*` span ≤ 1 depth · stability diagnostic · **OBSERVED BELOW THRESHOLD — unstable diagnostic** — bootstrap span **5 depth steps > 1** (selections 1, 2, 4, 8, 16, 32); exploratory/descriptive under A-045/D-107, not confirmatory, not re-thresholded (`paper/analysis/exploratory_tail.json`)
- [x] **G4** · conditional no-gain within fitted feature class · **DESCRIPTIVE BOUND** — logistic EM router fitted on P12 train (10,500 q / 20,999 valid cells), dev P1+P11 6,570 paired q: policy gain over always-k=4 **+2.44 pp** [1.63, 3.26], upper bound **3.26 pp < 5 pp** margin → within this fitted feature class no gain exceeding the 5 pp margin (never an impossibility claim); exploratory/descriptive under A-045/D-107 (`paper/analysis/exploratory_tail.json`)
- [x] **G8** · router capture CI vs 2 pp and ≥10 % headroom · null documented · **EVALUATED — NULL** — A(4) 0.4009, A(32) 0.4327, A_router 0.4253, A_oracle 0.4881, router picks k=32 for 79.51 % of dev questions; headroom **+5.54 pp** [4.99, 6.10], relative **12.8 %** (≥10 % met); capture **−0.75 pp** [−1.17, −0.32], CI lower −1.17 pp < 2 pp → router gain NOT claimed; exploratory/descriptive under A-045/D-107 (`paper/analysis/exploratory_tail.json`)
- [x] **G12** · train same sign as dev and seed DiD covers zero · **PASSED descriptively** — train
      10,499 paired EM A(4)−A(32) **−2.71 pp** [−3.41, −2.00] (same sign as dev −3.18 pp); seed
      DiD **−1.00 pp** [−2.20, 0.00] covers zero; kill-gate not triggered (+0.6 pp / −0.59 pp);
      pooled G11b estimate only, never confirmatory (`paper/analysis/gate_tail.json`)
- [x] **G13** · paired dense-vs-BM25 DiD with 95 % CI · descriptive · **NULL** — paired EM DiD
      **−2.10 pp** [−5.10, +0.90] includes zero, 1,000 questions; dense Δ −4.0 pp [−6.3, −1.6],
      BM25 Δ −1.9 pp [−4.1, 0.3]; lenient DiD −0.70 pp [−3.90, +2.40] (`paper/analysis/gate_tail.json`)
- [ ] **G14** · saving CI lower bound > 0 and no accuracy reversal · descriptive label adopted
      D-088, 3080 Ti, never pooled · **TBD**
- [ ] **G15** · clean-room repro, secret scan, DOI recorded · **TBD**
- [x] **G16** · smallest depth within 5 pp ≤ 4 on SQuAD and NQ, or pre-frozen heterogeneity ·
      **PASSED descriptively** — SQuAD nested **k=4** (A(32)=0.451, threshold 0.401); NQ-open
      **k=1** (A(32)=0.079, threshold 0.029) using the disclosed 12,288-context supplemental
      `k=32` (A-044/D-103; frozen arm has 2 scored `k=32` cells of 1,000); heterogeneity same sign
      (SQuAD −3.18 pp, NQ −2.50 pp); descriptive only, not a universal `k*`

A G11-R non-rejection at ~0.64 power must be reported as:

> “G11-R did not clear 5 pp at 64 % power; this is not evidence that the true loss exceeds 5 pp.”

## 5. How ticks stay honest

- A tick is a claim held to `AGENTS.md` §5: tick only committed and verified work — a test, a
  registry row, a ledger entry.
- Tick in the **same commit** as the work; update the "last updated" line and §4.0 status.
- Do not tick a gate that was not evaluated. ❌ is a finding, reported and left alone.
- ⏸️ does not become 📋 because time passed. Only the owner's signature unblocks it.
- Do not edit §4 to match what you did; do what §4 says, or file an amendment.
- If the work is finished but its evidence is not, leave it unticked and record the gap.

## 6. Historical record

The Study 1 programme, its gates and its numbers are preserved in
[`legacy/docs/ROADMAP_historical.md`](legacy/docs/ROADMAP_historical.md), `legacy/docs/archive/` and
`legacy/analysis/`. They are immutable and excluded from this study. Do not re-threshold, rerun or
reuse them.
