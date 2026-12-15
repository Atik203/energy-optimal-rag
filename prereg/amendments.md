# Amendments

**Status:** 27 amendments (A-001 to A-027); A-001–A-010 historical, A-011–A-027 replacement-study amendments · opened 2026-11-09
**Rule:** after `prereg-freeze-v1`, no edit to `PREREGISTRATION.md` or `analysis_plan.md`
without an entry here. Each entry is immutable. A reversal is a new entry, not an edit.

## Format

| Field | Required content |
|---|---|
| `amendment_id` | `A-001`, `A-002`, … in order |
| `date_utc` | ISO 8601 date |
| `prereg_version` | Version or tag being amended |
| `section` | Section heading and quoted original text |
| `replacement` | Exact new text or parameter value |
| `reason` | Why the change is necessary |
| `outcome_data_seen` | `yes` / `no` / `partial` — and which outcome |
| `impact` | Which hypotheses, gates, or tables are affected |
| `approved_by` | PI or team decision |
| `decision_log` | Link to the matching entry in `docs/DECISIONS.md` |

An amendment that changes a primary estimand, a gate threshold, or the sample size after
outcome data are seen is not an amendment; it is a new study and must be reported as such.

## Log

_No amendments before A-001. The preregistration was frozen at `prereg-freeze-v1` on
2026-11-15 (SHA-256
`fb9e5bcfe8d93404f64bbf62e04cacc13fdcfbbcbfae02ec3212c6e12affc49f`)._

---

### A-001 - H7 direction decision rule operationalized

- **amendment_id:** A-001
- **date_utc:** 2026-11-15
- **prereg_version:** `prereg-freeze-v1`
- **section:** Section 2, Hypotheses, H7: "The direction of H2 replicates on
  Qwen2.5-1.5B-Instruct (`n = 500`) or HotpotQA distractor (`n = 500`)."
- **replacement:** H7 is supported on an arm when the paired mean difference
  `A(4) - A(reference)` has the same sign as the P1 estimate, which was negative
  (`-4.30 pp`), **and** its one-sided 95% upper confidence bound is below zero. The
  test is one-sided at `alpha = 0.05` on paired question-level binary correctness. The
  reference depth is 32 on SQuAD and 10 on HotpotQA distractor, because that setting
  supplies exactly 10 paragraphs per question. H7 is a direction test only: it does not
  test a 5 pp or 2 pp margin, does not certify non-inferiority, and does not select a
  universal `k*`. The 5 pp non-inferiority estimate is reported as a secondary,
  unpowered quantity on each replication arm.
- **reason:** H7 names a direction but does not define a decision rule, a reference
  depth for HotpotQA, or an error rate. Leaving these implicit would allow the
  replication verdict to be chosen after seeing the result. This entry fixes the rule
  before any P2 outcome is analyzed.
- **outcome_data_seen:** no. No P2 raw row had been read or analyzed when this rule was
  fixed; the Qwen2.5-1.5B sweep was still collecting rows. No P1 threshold changes.
- **impact:** H7 only, on both replication arms (Qwen2.5-1.5B SQuAD and HotpotQA
  distractor). H2, the 5 pp margin, all gates, and both sample sizes are unchanged.
- **approved_by:** PI session decision, 2026-11-15.
- **decision_log:** `docs/DECISIONS.md` D-025.

---

### A-002 - HotpotQA sampling frame restricted to complete 10-paragraph questions

- **amendment_id:** A-002
- **date_utc:** 2026-11-15
- **prereg_version:** `prereg-freeze-v1`
- **section:** Section 2, Hypotheses, H7: "The direction of H2 replicates on
  Qwen2.5-1.5B-Instruct (`n = 500`) or HotpotQA distractor (`n = 500`)."
- **replacement:** The HotpotQA distractor sample is drawn from the 7,345 dev questions that
  provide exactly 10 paragraphs. The 60 dev questions with 2-9 paragraphs are excluded before
  sampling, so `k = 10` means 10 candidate paragraphs for every question and the reference depth
  is identical across questions. Sampling remains stratified by question type
  (bridge/comparison) with seed `20261115`.
- **reason:** HotpotQA dev is not uniform: 60 of 7,405 questions have fewer than 10 paragraphs.
  Including them would silently change the reference depth for those questions and make the
  H7 contrast incomparable. The frame restriction is fixed before any HotpotQA outcome is
  analyzed.
- **outcome_data_seen:** no. The restriction uses only the upstream paragraph counts, not
  model answers, accuracy, or energy.
- **impact:** HotpotQA H7 arm only. `n = 500`, the depth grid, the candidate/reference contrast
  (`4` vs `10`), the margin, and all gates are unchanged. The Qwen2.5-1.5B arm is unaffected.
- **approved_by:** PI session decision, 2026-11-15.
- **decision_log:** `docs/DECISIONS.md` D-026.

### A-003

- **amendment_id:** A-003
- **date_utc:** 2026-11-25
- **prereg_version:** `prereg-measurement-v1`
- **section:** Section 3, Design: "Questions per block 20, identical across blocks" and
  "Measured generations 700".
- **original:** 5 blocks per depth, 20 identical questions per block, 700 measured generations.
  The accuracy denominator for `E(k)` is therefore 20 questions per depth.
- **replacement:** 5 blocks per depth of **200 disjoint questions** each (1,000 distinct
  questions per depth; 7,000 measured generations). Block order, cooldown (120 s), discard rule
  (2 queries), depths, estimator, bootstrap, and every gate are unchanged. The estimator is
  still `E(k) = sum_b J_block(k,b) / sum_b C(k,b)`; the denominator now covers the full P1
  sample.
- **reason:** The first run (`squad_qwen4b_p7_blocks`) showed that 20 questions give an accuracy
  standard error of about 11 pp and a non-monotone `A(k)` (`A(4)=A(8)=0.65`, `A(16)=0.53`),
  against 0.450/0.467/0.481 on the full sample. The energy side passed its gates (block CV
  1.8-3.6% at `k >= 4`; affine slope 2.523 [2.329, 2.717]). The savings ratio therefore failed
  G7 on the denominator, not on the measurement. Increasing the denominator to 1,000
  questions per depth is the smallest change that makes `E(k)` comparable to P1.
- **outcome_data_seen:** **yes.** The change follows inspection of the first run's accuracy
  subsample and its 75.70% saving. This is disclosed because it is a design change made after
  seeing an outcome. It does not change any gate, margin, or decision rule; H-M1's 3 pp
  tolerance, H-M2's 20% CV gate, and H-M3 are unchanged. The first run remains in the record
  and is reported as run 1, not discarded.
- **impact:** GPU cost rises from about 2 h to about 3.5 h (7,070 generations). The estimator,
  bootstrap, and convergence rule are identical. No P1-P4 gate is affected.
- **approved_by:** PI instruction, 2026-11-25 ("do what is the best").
- **decision_log:** `docs/DECISIONS.md` D-030.

### A-004

- **amendment_id:** A-004
- **date_utc:** 2026-11-25
- **prereg_version:** `prereg-measurement-v1`
- **section:** Section 3, Design row "Wall meter: `k in {1,4,32}`, 3 repeats x 100 queries, run
  last"; Section 7, Analysis item 7; Section 8, the two wall-ratio decision rules.
- **original:** A depth-resolved wall-meter cross-check would be run last, and the
  `system_J / (GPU_J + CPU_proxy)` ratio would be reported as a range, with a decision rule for
  depth-invariant versus depth-varying ratios.
- **replacement:** The wall meter is **not measured**. The reported energy quantity is the GPU
  integral from NVML. No system-level energy figure is reported.
- **reason:** No meter will be purchased. The owner decided on 2026-11-25 that the project will
  not use one; D-016 had already waived it for P0 and P1.
- **outcome_data_seen:** yes. The decision follows the Phase 7 runs. It removes a measurement,
  so it cannot bias any remaining estimate in a favourable direction: removing a cross-check only
  narrows what may be claimed.
- **impact:** No absolute energy claim gains support; one source of support is removed. Every
  joule in the paper must be labelled GPU energy. An energy-venue submission becomes out of
  scope (it would need a meter and a second hardware class); the IR/ML venue path is unchanged.
- **approved_by:** PI instruction, 2026-11-25 ("we will not use the wall meter").
- **decision_log:** `docs/DECISIONS.md` D-031.

### A-005

- **amendment_id:** A-005
- **date_utc:** 2026-11-26
- **prereg_version:** `prereg-qc-v1`
- **section:** Section 8, Analysis item 2: "Dose curve: McNemar per dose vs 0 + trend test".
- **original:** Paired McNemar tests of each dose against dose 0, plus the trend test.
- **replacement:** The trend test runs as specified (repeated-measures slope over
  question-aligned segments). The per-dose McNemar tests are replaced by segment-paired
  contrasts (paired t over the 4 question-aligned 125-question segments, reported with
  t intervals at df=3).
- **reason:** `scripts/30_qc_distractor.py` persisted segment aggregates, not per-question
  outcomes, so McNemar's discordant pairs are unrecoverable from the registered output.
  Segments are contiguous chunks of one fixed qid order and hence question-aligned across
  doses, so the segment is a valid paired unit; this is the GLM-family half of the
  preregistered "McNemar/GLM + trend" pair.
- **outcome_data_seen:** yes. The substitution was discovered after the dose curve was
  observed (monotone rising, +14.6 pp). The substitute analysis is strictly more
  conservative than McNemar would be (df=3 intervals are wide), so it cannot manufacture
  a precision finding.
- **impact:** No gate change. H-overload is adjudicated by the trend test, which is
  unchanged. Future runners should persist per-question outcomes (noted in D-036).
- **approved_by:** PI standing instruction 2026-11-26 (complete through Phase 10).
- **decision_log:** `docs/DECISIONS.md` D-036.

---

### A-006 - K=0 leaves the calibration gate for P11 and later

- **amendment_id:** A-006
- **date_utc:** 2026-11-29
- **prereg_version:** `prereg-p11-v1` (new study; changes nothing inside `prereg-freeze-v1`)
- **section:** `prereg/PREREGISTRATION.md` §4.1: "P1 still runs block calibration at
  all seven depths after the sweep. If every depth's `factor_csv` lies in [0.8, 1.4]
  ...".
- **replacement:** For P11 and later the calibration gate covers k in {1,2,4,8,16,32}.
  k=0 is still measured and its factor recorded, but it cannot fail the run, because
  A(0) ~ 0.001 and E(0) is not a reported quantity.
- **reason:** The k=0 factor measures a depth at which the reader is right about 0.1% of
  the time. Gating on it let an uninformative depth decide whether every other depth was
  usable. P0 failed exactly there (0.7944); P1 recorded 0.8089.
- **outcome_data_seen:** yes for the P0/P1 k=0 factors (0.7944, 0.8089); no for P11.
  P0 remains FAIL under the frozen seven-depth rule, which is not retroactively changed.
- **impact:** Calibration gate only. The estimand, the margin, the 20% floor, the
  clustered bound and the sample size are unchanged.
- **approved_by:** D-041 (owner, 2026-11-29).
- **decision_log:** `docs/DECISIONS.md` D-041.

---

### A-007 - P1 and P11 are combined, and the block estimand is primary

- **amendment_id:** A-007
- **date_utc:** 2026-11-29
- **prereg_version:** `prereg-p11-v1`
- **section:** `prereg/prereg-p11-v1.md` sections 4 and 5.
- **replacement:** (i) The paper reports two pre-specified tests, P1 and P11, plus their
  pre-specified inverse-variance combination (G11c, n=6,870, power 0.51 at d=-4.30 pp).
  P1 is not demoted and is not a "prior". (ii) The primary energy estimand for P11 is the
  cooldown-separated block ratio `E(k) = sum_b J_b / sum_b C_b`, not the per-query window
  sum. (iii) Each session is registered as its own run id with its own block and repeat
  files, so no session can overwrite another's evidence.
- **reason:** The window sum recovers 81.7% of the replayed timeline and its bias is
  depth-dependent, so it cannot be the estimator. The combination was frozen before any
  P11 outcome existed and is the only honest way to state an overall result from two
  underpowered studies.
- **outcome_data_seen:** yes for the P1 verdict and the Phase 7 sweep-block gap (7.08 pp);
  no for P11.
- **impact:** Estimand and reporting. No threshold moves; no gate is added or removed.
- **approved_by:** D-041 (owner, 2026-11-29).
- **decision_log:** `docs/DECISIONS.md` D-041.

---

### A-008 - Attempt 1 is void; the same 5,870 frame may be restarted

- **amendment_id:** A-008
- **date_utc:** 2026-11-29
- **prereg_version:** `prereg-p11-v1` (re-frozen after this entry, before any P11 outcome analysis)
- **section:** Section 7, final bullet: "Aborted sessions are immutable; at most one
  replacement night, reusing the same ID list only if no outcome row was written."
- **replacement:** A session that stops before its block phase is void from the start and
  its rows are archived unanalysed. One replacement night may reuse the same ID list even
  when partial sweep rows exist, because the defect was in the unrun block phase and the
  measurements themselves were not the reason for stopping. The archive is evidence and is
  not deleted, pooled, or inspected to choose the frame.
- **reason:** Attempt 1 wrote 3,754 sweep rows covering 537 questions, then was stopped
  because block order was not randomised and blocks recorded no correctness. Removing 537
  valid questions would reduce power and change the frozen frame; keeping them requires a
  documented exception rather than silent reuse.
- **outcome_data_seen:** yes, partial. An auditor computed accuracy on the 537 archived
  questions (A(4)=0.5653, A(32)=0.5877, d=-2.24 pp) while checking the scorer. No selection,
  threshold or frame change was made in response; the reader is deterministic, there was no
  adaptive training, and the rows remain unanalysed and unpooled.
- **impact:** No change to n=5,870, the frame digest 541adda9..., the 5 pp margin, the 20%
  floor, or power 0.44. The restart is the one and only replacement night.
- **approved_by:** Owner, 2026-11-29 (accepted the keep-5,870 option after the audit).
- **decision_log:** `docs/DECISIONS.md` D-041 addendum (attempt 1 void; restart authorised).

---

### A-009 - The saving CI bootstrap unit is the 10-query segment

- **amendment_id:** A-009
- **date_utc:** 2026-11-29
- **prereg_version:** `prereg-p11-v1`
- **section:** Section 4: "Savings: 1 - E(4)/E(32) with a block-cluster bootstrap interval."
- **replacement:** Each 200-query block is partitioned into twenty contiguous 10-query
  segments. `blocks-night-N.json` records every segment's qids, J, correct count and n.
  The block ratio E(k) is unchanged; the saving CI bootstraps these segments, sixty per
  depth across three sessions, not the three whole blocks.
- **reason:** One 200-query block per depth per night yields G=3 clusters. A nonparametric
  bootstrap on three units has only ten distinct resamples and is not a defensible
  interval. The segments tile each block's measured timeline exactly, so their sum equals
  the block energy and no generation, order, threshold or point estimate changes.
- **outcome_data_seen:** no. Discovered before the restarted session began.
- **impact:** CI unit only. G11, E(k), the 20% floor, all gate thresholds and the sample size
  are unchanged.
- **approved_by:** Owner, 2026-11-29.
- **decision_log:** `docs/DECISIONS.md` D-041 addendum.

---

### A-010 - P11B uses operator manual-lock attestation

- **amendment_id:** A-010
- **date_utc:** 2026-11-30
- **prereg_version:** `prereg-p11b-v1`
- **section:** Section 1, procedural correction 2: "The workstation is locked and
  allowed to settle before each idle window"; Section 4, Quiet desktop row:
  "lock workstation + 30 s settle before pre-idle and post-idle".
- **replacement:** The operator locks the workstation manually before each P11B idle
  window and attests this with `--manual-lock`. The session script does not issue an
  operating-system lock command. The 30 s settle, idle CV ≤ 0.05, drift < 0.10, and
  prohibition on browser/PDF/video use remain unchanged. `--lock-screen` remains
  available only as a mutually exclusive alternative; the approved P11B execution
  path is `--manual-lock --settle-s 30`.
- **reason:** The owner instructed that the screen must not be locked automatically.
  Manual locking preserves the frozen quiet-desktop control while avoiding an
  unrequested operating-system action.
- **outcome_data_seen:** no. No P11B outcome row exists. The change is procedural and
  was approved before the P11B smoke or any confirmatory session.
- **impact:** Execution method only. The frame, sample size, depths, estimand, 5 pp
  margin, 20% floor, power, repeat gate, calibration gate, and analysis plan are
  unchanged. Session ledgers record `lock_method="manual-attestation"` and
  `manual_lock_attested=true`.
- **approved_by:** Owner, 2026-11-30 ("dont start with lock screen again i will do
  that").
- **decision_log:** `docs/DECISIONS.md` D-043.

---

### A-011 - G11b is void when the P12 contamination kill-gate fires

- **amendment_id:** A-011
- **date_utc:** 2026-12-01
- **prereg_version:** `replacement-master-v1`
- **section:** Section 4, "Sensitivity only" paragraph.
- **original_text:** "G11b is an estimate with CI, no pass/fail threshold, no
  contamination gate failure, and cannot overturn G11-R."
- **replacement:** "G11b is void if the P12 contamination kill-gate fires; otherwise
  it is a dev+train stratified estimate with CI, no pass/fail threshold, and it
  cannot overturn G11-R. The kill-gate is `A_train(k=0) - A_dev(k=0) > +3 pp` or
  train `A(32)` above dev `A(32)` by more than `+10 pp`."
- **reason:** The original wording omitted the kill-gate that `prereg-p12-v1.md` and
  `UPDATE_PLAN.md` §4/§5 pre-specify, so an analyst could report a pooled estimate
  that the phase prereg voids. This amendment restores consistency without changing
  any threshold.
- **outcome_data_seen:** no. No replacement data exists; the amendment is an
  audit correction before any P12 row.
- **impact:** Analysis wording only. Sample sizes, depths, 5 pp margin, 20% saving
  floor, 120 s cooldown, gates and hardware are unchanged. The frozen master file
  is not edited; this amendment governs.
- **approved_by:** Owner-requested documentation alignment, 2026-12-01.
- **decision_log:** `docs/DECISIONS.md` D-053.

---

### A-012 - Engine fixed to vLLM before the pilot

- **amendment_id:** A-012
- **date_utc:** 2026-12-02
- **prereg_version:** `replacement-master-v1`
- **section:** Section 6, model and measurement, primary reader bullet.
- **original_text:** "engine chosen once by the 200-question pilot (vLLM batch 1 or Ollama)."
- **replacement:** "Engine fixed to **vLLM 0.34.0** for both the primary batch-1 energy arm and the
  H200 accuracy-only panel. The 200-question pilot still verifies metrology and fixes the H200 batch
  size; it does not reopen the engine choice. Ollama is not used in the replacement study."
- **reason:** Owner decision 2026-12-02: vLLM is faster and better suited to both arms. This fixes
  an engine choice before data rather than changing a gate after an outcome.
- **outcome_data_seen:** no. No replacement data exists; the pilot has not run.
- **impact:** Engine selection only. Frame, model revisions, 5 pp margin, 20% floor, 120 s cooldown,
  gates, depths and hardware conditions are unchanged. Batch-1 primary and no engine mixing remain.
- **approved_by:** Owner, 2026-12-02 ("we will vllm as it is faster than ollama").
- **decision_log:** `docs/DECISIONS.md` D-054.

---

### A-013 - H200 batch sizes fixed before data

- **amendment_id:** A-013
- **date_utc:** 2026-12-02
- **prereg_version:** `replacement-master-v1`, `prereg-p2-v1`
- **section:** Section 6 of the master and Section 2 of P2: "batch size is fixed by the
  200-question pilot before the first P2b row".
- **replacement:** H200 batch sizes are fixed **before any H200 row** from `UPDATE_PLAN.md` §3:
  P2a 16, P2b Llama8B 16, Qwen14B 8, Gemma12B 8, Qwen8B primary 16, P13 probes 1. A free
  H200 200-question smoke verifies throughput and memory but does not reopen the choice. The
  paid 200-question P0 pilot still verifies primary metrology; it no longer selects the engine
  or H200 batch size (A-012).
- **reason:** vLLM is now the single engine (D-054) and the paid primary host is still blocked by
  D-058/D-059, so waiting for P0 would prevent all free accuracy work. This fixes values before
  data, not after an outcome.
- **outcome_data_seen:** no. No replacement data exists; the H200 smoke has not run.
- **impact:** batch/vLLM scheduling only. Frames, revisions, 5 pp margin, 20% floor, 120 s
  cooldown, gates and hardware conditions are unchanged. No energy claim from H200.
- **approved_by:** owner instruction 2026-12-02 to continue H200 overnight work under the plan.
- **decision_log:** `docs/DECISIONS.md` D-060.

---

### A-014 - P13 index pins made recomputable; 200 longest-prompt IDs frozen

- **amendment_id:** A-014
- **date_utc:** 2026-12-03
- **prereg_version:** `prereg-p13-v1`, `replacement-master-v1`
- **section:** P13 §2: "BM25 and dense index SHA-256 values and passage counts are recorded; a mismatch stops P13"; P13 §3: "The 200 longest-prompt P1 IDs, selected by prompt-token count at `k=32` **before any outcome**".
- **replacement:** The index SHA-256 is defined as SHA-256 over canonical newline-joined fields `index:v1`, backend, `corpus:<sha256 of passage_id+tab+text sorted by passage_id>`, `n_passages`, then backend fields (BM25: tokenizer, implementation, top_k, passage_words; dense: encoder_repo, encoder_revision, dimensions, normalize, similarity, query_instruction, passage_instruction, top_k) with a trailing newline (`src/rag_energy/retrieval/digest.py`). The four P13 pins are re-computed from the frozen 45,651-passage corpus: BM25 `f34de1d02581c2b315f11ca8015e90ac9f5ef4cfa54e0730adc2abdc43b69cb8`, dense `1a6bb098ffa0ab15f12125b90ea4d6c61e5bda4d79852c1fe9c035c8236f68e6`, both probes `f3456a393b65ab500bd9c89c79b14ed11c2c880b0df1536018be918c12cc7dea`. The 200-ID probe frame `p13_longest_prompt_ids` is frozen in `data/splits/replacement_h200_subsets.json` with digest `e8fafac25507b73f8cafd89c3625ccf042ec0cf4cccdaac7b1e2a76069a12e76`, selected by prompt-token count at k=32 with fixed nonce `0000000000`, the frozen BM25 index, the Qwen3-8B chat template, and ties broken by frozen `p13_nested_ids` order (`scripts/freeze_p13_longest_prompts.py`). `verify_index_pins` runs before any row; the dense arm requires a locally staged BGE-base encoder (`--encoder-dir`), never a download.
- **reason:** The original P13 hashes recorded values but not the byte-level digest definition, so the preregistered "mismatch stops P13" gate could not be recomputed. Fixing the definition and the 200-ID rule now makes the gate executable; nothing is chosen after an outcome.
- **outcome_data_seen:** no. P13 has zero rows; the H200 chain is still on P12 train. No accuracy, energy or gate result was consulted.
- **impact:** P13 BM25, dense and both long-context probes only. No hypothesis, gate threshold, margin, sample size, frame of 1,000 P1 IDs, reader/revision, hardware condition or energy claim changes.
- **approved_by:** owner instruction 2026-12-03 to unblock P13 and perform the necessary pre-data work.
- **decision_log:** `docs/DECISIONS.md` D-066.

---

### A-015 - P12b 500-ID frame and second order seed frozen before data

- **amendment_id:** A-015
- **date_utc:** 2026-12-03
- **prereg_version:** `prereg-p12-v1`
- **section:** Section 1: "P12b: seed robustness, 500 IDs × 2 order-seeds at `k=4/32` ≈ **2,000** rows, accuracy only".
- **replacement:** P12b uses the already-frozen `p12b_train_ids` frame (500 train IDs, digest `461f08c7273c90640cf37d50611a5cd5ed448afd0b93472dfe175c2b059a4148`). The two order seeds are fixed before any P12b row as `20261201` and `20261202`, each in its own config (`h200_p12b_seeds_qwen8b.toml` and `h200_p12b_seeds2_qwen8b.toml`) producing 1,000 rows each; together they give the preregistered 2,000 rows. No other P12b field changes.
- **reason:** the frame existed in `data/splits/replacement_h200_subsets.json` but the run config still declared `TBD`, and the runner supports one seed per config. Freezing the second seed value and splitting the arm makes the preregistered 2,000 rows executable without changing the design.
- **outcome_data_seen:** no. P12b has zero rows; this was fixed when the chain reached P12b and its first launch failed on the unfrozen config. No P12b accuracy or gate result was consulted.
- **impact:** P12b only. P12, G11b, all gates, frames, margins and hardware conditions unchanged.
- **approved_by:** owner instruction 2026-12-03 to monitor the H200 chain and start the next phase.
- **decision_log:** `docs/DECISIONS.md` D-067.

---

### A-016 - Correct direct disable-thinking keyword for the H200 Qwen rerun

- **amendment_id:** A-016
- **date_utc:** 2026-12-03
- **prereg_version:** `replacement-master-v1` / phase preregs P2, P12, P13, P16
- **section:** P2 §2: "Engine vLLM 0.34.0 (D-054/A-012), thinking disabled, 4,096 context, greedy, fresh nonce"; P12 §1, P13 §1 and P16 §1: "thinking disabled" with the same chat template and nonce policy.
- **replacement:** `VLLMReader.generate` passes `enable_thinking=False` directly to `tokenizer.apply_chat_template`. The previous call used `chat_template_kwargs={"enable_thinking": False}`, which the pinned Qwen3 tokenizer silently ignores; read-only tokenizer checks on 2026-12-03 showed identical prompts with and without that keyword and the empty `<think>\n\n</think>\n\n` block only with the direct keyword. All other reader settings, frames, k grids, seeds, scoring rules, gates, margins, hardware conditions and row totals are unchanged. The 11 affected Qwen runs move to new `h200r_..._v1` IDs under the new `h200-rerun-v1` preregistration; the invalid `h200_...` rows are never reused or re-scored.
- **reason:** the completed H200 rows contain 58,540 unclosed `<think>` predictions and `correct_em=0` for the Qwen3-8B and Qwen3-14B arms; the protocol said thinking was disabled but the implementation did not disable it (D-072).
- **outcome_data_seen:** yes. The full H200 outcome CSVs were downloaded and inspected before this amendment. No gate threshold, margin, sample size, frame or hypothesis is changed; this is a reader-implementation correction plus new run IDs, not a re-threshold after an outcome.
- **impact:** all Qwen3-8B-AWQ H200 phases (P2a, P12, P12b, P12d, P13, P16) and Qwen3-14B P2b. Llama8B/Gemma12B rows are retained. G11-R, G11b, G12, G13, G15, G16 and all cloud conditions are unchanged.
- **approved_by:** owner instruction 2026-12-03 to prepare a corrected rerun; launch still requires a separate owner decision.
- **decision_log:** `docs/DECISIONS.md` D-073.

---

### A-017 - Single-instance override of the Vast price ceiling for offer 63551599

- **amendment_id:** A-017
- **date_utc:** 2026-12-03 17:29 BD
- **prereg_version:** `replacement-master-v1` / programme decisions D-045, D-061, D-062, D-065
- **section:** D-061/D-062: "adjusted and overall effective <= $0.080/h"; D-065: "if dph_total > $0.080/h for ANY reason, immediately destroy it"; D-045: "hard paid cap $8".
- **replacement:** For offer `63551599` only, the owner suspends those ceilings and the automatic-destroy rule for one instance created with the D-064 recipe (no `--disk`). The instance's actual `dph_total` is read back and reported; the instance is stopped after verification. The watcher filter and the standing ceilings remain unchanged for every future offer.
- **reason:** owner explicitly instructed "rent it" after the offer was shown to fail all three standing price criteria.
- **outcome_data_seen:** no accuracy or energy outcome; only the read-only price quote was seen before this override.
- **impact:** one Vast instance and programme cost ledger only. No hypothesis, gate, frame, margin, scoring rule or hardware condition changes.
- **approved_by:** owner instruction 2026-12-03 17:29 BD.
- **decision_log:** `docs/DECISIONS.md` D-074.

---

### A-018 - Setup and extra disk authorised for the overridden Vast instance

- **amendment_id:** A-018
- **date_utc:** 2026-12-03 17:34 BD
- **prereg_version:** `replacement-master-v1` / D-074 / D-064
- **section:** D-074/A-017: "No GPU job, install, download or restart is authorised"; D-064: "do not pass `--disk`".
- **replacement:** For offer `63551599` only, the owner authorises starting the host, checking out the project, installing the pinned vLLM `0.34.0` environment, staging Qwen3-8B-AWQ at the frozen revision, and preparing data. The no-disk instance `63871831` is destroyed and the offer recreated with `--disk 120`; the added storage charge is accepted under D-074. A new instance ID and actual `dph_total` must be read back and reported. No confirmatory run, pilot, block session or analysis is authorised.
- **reason:** the no-disk instance had only a 10 GB root volume and no mounted extra volume; the pinned image and weights cannot fit. Owner chose to add disk rather than abandon the host.
- **outcome_data_seen:** no accuracy or energy outcome; only instance/offer metadata was seen.
- **impact:** one Vast instance and cost ledger only. No hypothesis, gate, frame, margin, scoring rule or hardware condition changes.
- **approved_by:** owner instruction 2026-12-03 17:34 BD.
- **decision_log:** `docs/DECISIONS.md` D-075.

---

### A-019 - Owner override for offer `60800112`, 80 GB disk, Scenario A first

- **amendment_id:** A-019
- **date_utc:** 2026-12-03 (owner instruction, same day)
- **prereg_version:** `replacement-master-v1` / D-076 / D-077
- **section:** D-062/D-076: "adjusted and effective <= $0.100/h"; D-065: destroy if `dph_total` exceeds ceiling; D-045: $8 hard cap.
- **replacement:** For offer `60800112` only, the owner suspends the $0.100/h ceiling and the automatic-destroy rule for one instance created with `--disk 80` (actual rate read back and reported). The owner authorises setup, pinned vLLM `0.34.0`, Qwen3-8B-AWQ staging and data preparation, and the confirmatory Scenario A primary work (P0 pilot then 1,000-question nested full grid). P14 and the 5,000-question expansion are deferred and require a later owner decision. The watcher filter, ceilings and $8 cap remain unchanged for every future offer.
- **reason:** owner explicitly instructed "rent it, start quickly, do 80GB"; no qualifying ≤$0.100/h offer was live. Only read-only price quotes and hardware metadata were seen.
- **outcome_data_seen:** no accuracy or energy outcome.
- **impact:** one Vast instance and cost ledger. No hypothesis, gate, frame, margin, scoring rule or hardware condition changes.
- **approved_by:** owner instruction 2026-12-03.
- **decision_log:** `docs/DECISIONS.md` D-077.

---

### A-020 - P1 Scenario A frame derived from frozen dev_nested

- **amendment_id:** A-020
- **date_utc:** 2026-12-03 (before any P1 row)
- **prereg_version:** `replacement-master-v1` / D-077 / A-019
- **section:** §5 frames: 1,000-question nested subset not separately named at freeze.
- **replacement:** P1 under D-077 uses the first 1,000 IDs of the frozen, sorted `dev_nested` frame from `data/splits/replacement_dev.json`; digest `18a08ae64eacae80e6e3a5d65997ad1078eaee5b0bb03c4d3e5a975c99a89163`, count 1,000, run ID `p1_scenario_a_qwen8b_v1`. Verified disjoint from the 200-question train pilot. The 5,000-question nested frame remains unchanged for the later expansion.
- **reason:** D-077 authorises Scenario A (1,000 nested) and the paid host is already running; the derived frame is deterministic and frozen here before data, not re-thresholded after an outcome.
- **outcome_data_seen:** no P1 accuracy or energy outcome; P0 rows had completed but are a separate harness check.
- **impact:** one frame definition and one run config. No hypothesis, gate, margin or scoring change.
- **approved_by:** operator implementation under owner instruction 2026-12-03 to keep the paid host busy.
- **decision_log:** `docs/DECISIONS.md` D-077.

---

### A-021 - P11 tail sweep and P11m metrology frame under D-077

- **amendment_id:** A-021
- **date_utc:** 2026-12-03 (before any P11 or P11m row)
- **prereg_version:** `replacement-master-v1` / D-077 / A-019
- **section:** §5 frames; P11 tail and P11m metrology window were not separately named at freeze.
- **replacement:** P11 uses the frozen `dev_remainder` frame (5,570 IDs, digest `22060056eb2d7f95ddf0579de977467e8f3577c687d88e7771ed8292412a7b0b`) at `k=4/32`, run `p11_scenario_a_qwen8b_v1`. P11m uses the first 200 sorted IDs of that tail, digest `3650cf04541c32ba22dc2ce79c858e4055d7c494864a4a843ba6477e7bb5992e`, run `p11m_scenario_a_qwen8b_v1`, with the frozen 120 s cooldown, idle CV ≤ 0.05, repeat gate k=4/32 and calibration k=1..32. Both frames are disjoint from P1 and the train pilot; P11m reuses 200 P11 questions as additional metrology rows.
- **reason:** D-077 authorises the Scenario A primary; the paid host is active and the queue must be defined before those rows exist. No gate, margin or threshold changes.
- **outcome_data_seen:** no P11 or P11m accuracy or energy outcome.
- **impact:** two run configs, one derived metrology frame and one queue definition. No hypothesis or scoring change.
- **approved_by:** operator implementation under owner instruction 2026-12-03 to keep the paid host busy.
- **decision_log:** `docs/DECISIONS.md` D-077.

---

### A-022 - 4,000-question nested expansion after the queued runs

- **amendment_id:** A-022
- **date_utc:** 2026-12-03 (before any expansion row)
- **prereg_version:** `replacement-master-v1` / D-077 / A-020
- **section:** §5 frame size: Scenario A's 1,000 nested subset is expanded to the frozen 5,000 nested frame.
- **replacement:** After P11 and P11m complete on instance `63891410`, if credit remains, run `p1b_expansion_qwen8b_v1` on IDs 1,001–5,000 of the sorted frozen `dev_nested` frame (4,000 IDs, digest `431fcee6c0153212367841ca0db0711996b9fd120e070f2d433c54c09c8d53f1`, k=0/1/2/4/8/16/32, 28,000 rows). Disjoint from P1's first 1,000 and from the train pilot. P1's verdict is unchanged; the expansion is additive and frozen here before data.
- **reason:** owner instructed "if credits remains then run the 5000 questions expansion, 4000 more"; credit read $8.21 before arming. No threshold, gate or scoring change.
- **outcome_data_seen:** no expansion accuracy or energy outcome.
- **impact:** one run config, one derived frame and one follow-on queue. No hypothesis or scoring change.
- **approved_by:** owner instruction 2026-12-03.
- **decision_log:** `docs/DECISIONS.md` D-078.

---

### A-023 - P8 descriptive padding-energy arm on the 3060

- **amendment_id:** A-023
- **date_utc:** 2026-12-03 (before any P8 padding row)
- **prereg_version:** `replacement-master-v1` / D-078
- **section:** §4 P8 and §5 reuse disclosure; the padding frame was not named at freeze.
- **replacement:** After the 4,000-question expansion, run `p8_padding_qwen8b_v1` on the first 120 sorted IDs of frozen `dev_all` (digest `c0920cf69d04fec512cb64e6d6d4b19adef6609ac0893966d7bb15b817549af1`, k=2/3/4/5/6, 600 rows). 62 of the 120 overlap P1; reuse is disclosed under `UPDATE_PLAN.md:142`. Energy is descriptive (`claim=false`) because full calibration and repeat gates are not part of this arm; the frozen 120 s cooldown applies if any result enters an energy table.
- **reason:** owner instructed "then P14 and P8 padding if credit allows"; credit read $8.21 before arming. No threshold, gate or scoring change.
- **outcome_data_seen:** no P8 accuracy or energy outcome.
- **impact:** one run config and one reused frame. No hypothesis or scoring change.
- **approved_by:** owner instruction 2026-12-03.
- **decision_log:** `docs/DECISIONS.md` D-078.

---

### A-024 - Expansion reduced from 4,000 to 1,000 new IDs

- **amendment_id:** A-024
- **date_utc:** 2026-12-03 (before any expansion row; expansion queue still waiting on P11/P11m)
- **prereg_version:** `replacement-master-v1` / D-078 / A-022
- **section:** §5 expansion size under D-078.
- **replacement:** D-078/A-022's 4,000-row expansion is replaced, before data, by 1,000 new IDs: IDs 1,001–2,000 of the sorted frozen `dev_nested` frame (digest `b5d4cefeeabb9bff892bed1fa495fe064b077252f3deae5383bb71b146d680cb`), run `p1b_expansion1000_qwen8b_v1`, 7,000 rows. Combined with P1's first 1,000 this gives 2,000 nested questions. No threshold, gate, margin or scoring change; the old 4,000 config is superseded and never ran.
- **reason:** owner asked to expand by only 1,000 more and whether 2,000 is stronger than 1,000. Larger n narrows the paired bound and raises power; no outcome data had been seen.
- **outcome_data_seen:** no expansion accuracy or energy outcome.
- **impact:** one new run config and frame; supersedes A-022 before data. No hypothesis or scoring change.
- **approved_by:** owner instruction 2026-12-03.
- **decision_log:** `docs/DECISIONS.md` D-079.

---

### A-025 - Settled preflight for the P11m session after idle-CV abort

- **amendment_id:** A-025
- **date_utc:** 2026-12-04 (after the abort, before any P11m row; owner instruction "continue, don't abort")
- **prereg_version:** `replacement-master-v1` / D-078 / D-079 / A-021
- **section:** execution harness for the frozen `idle_max_cv = 0.05` pre-idle gate in `45_run_session.py`.
- **replacement:** the preflight smoke is re-run on a fresh temporary out-root/registry with the same
  frozen `p11m_scenario_a_qwen8b_v1.toml`, `--limit 4`, and `--settle-s 120` instead of `--settle-s 0`.
  The measured gate threshold stays **exactly 0.05** and the 120 s inter-block cooldown of the real
  session is unchanged. No P11m accuracy or energy outcome had been seen: the first smoke produced 0
  rows and aborted before the sweep.
- **reason:** the first smoke ran ~70 s after the 5-hour P11 sweep with zero settle and measured idle
  pre CV 0.182 > 0.05; the GPU was still settling. A 120 s quiet settle before the same frozen idle
  window removes the harness timing artefact without changing any statistical gate.
- **outcome_data_seen:** no. The abort reason is a preflight idle measurement, not a result.
- **impact:** one invocation parameter of a temporary smoke; no config, frame, prereg, gate, margin
  or scoring change. The aborted smoke remains immutable; the rerun uses a new temp out-root. If it
  fails again the chain stops and is reported, with no silent retry or re-thresholding.
- **approved_by:** owner instruction 2026-12-04 ("Continue don't abort you have permission to do as you consider best").
- **decision_log:** `docs/DECISIONS.md` D-080.

---

### A-026 - Report vLLM `load_s` only on the call that loads the engine

- **amendment_id:** A-026
- **date_utc:** 2026-12-04 (after the settled smoke reached block calibration; before any rerun)
- **prereg_version:** `replacement-master-v1`
- **section:** `VLLMReader.generate` / runner's `model_reload` invalidity rule.
- **replacement:** `generate` records whether it called `load()` on that call and returns `load_s`
  only then; all later calls return `load_s = None`. The runner's `load_s > 1.0` -> `valid = 0`
  rule and its 0.05 idle CV gate are **unchanged**.
- **reason:** the lazy-load fix (51da4f3) left `self.load_s` set for the life of the reader, so every
  measured row was marked `invalid_reason = model_reload`. Verified: all 1,400 P0, 7,000 P1 and
  11,140 P11 rows have `valid = 0`. The settled P11m smoke then failed block calibration with
  `k=1: no valid raw row`, the same root cause. This is a code defect, not a result and not a
  re-thresholding.
- **outcome_data_seen:** yes — invalidity of the existing rows was observed after the fact. No row
  is edited, re-tagged or re-scored; those runs remain immutable and unusable for any claim.
- **impact:** reader code plus one regression test. No hypothesis, gate, margin or scoring change.
- **approved_by:** owner instruction 2026-12-04 ("Continue ... permission to do as you consider best")
  for the fix; a rerun still needs a new study tag, new prereg and an explicit owner decision.
- **decision_log:** `docs/DECISIONS.md` D-081.

---

### A-027 - One reader per session, shared across sweep, blocks and repeats

- **amendment_id:** A-027
- **date_utc:** 2026-12-04 (after the A-026 smoke reached the repeat stage; before any rerun row)
- **prereg_version:** `replacement-master-v1`
- **section:** `scripts/45_run_session.py` stage orchestration.
- **replacement:** the non-dry session builds one reader with `_default_reader(config)` before the
  pre-idle window and passes that same instance to `run_depth_sweep`, `run_block_calibration` and
  `run_repeat_cv`. No stage creates its own reader. The lazy load still happens on the sweep's first
  generate, after the idle baseline.
- **reason:** with A-026 alone, the 28-row smoke had all rows `valid=1`, but the repeat stage built a
  fresh reader whose first generate reported `load_s > 1.0` and raised
  `model reloaded inside the repeat block`. The expected first load of a fresh stage reader was
  misread as a mid-block reload. Sharing one session reader removes the false positive while keeping
  the genuine reload check intact.
- **outcome_data_seen:** no new outcome; the smoke is a temporary-registry preflight with no claim.
- **impact:** one orchestration line and a source-invariant guard. No gate, threshold, margin or
  scoring change.
- **approved_by:** owner instruction 2026-12-04 ("Do that will best").
- **decision_log:** `docs/DECISIONS.md` D-082.

---

### A-028 - P11m expected row count is the 1,400-row sweep, not 3,200

- **amendment_id:** A-028
- **date_utc:** 2026-12-04 (before any `_v2` row existed)
- **prereg_version:** `replacement-rerun-v1`
- **section:** §3 expected rows and the P11m run config.
- **replacement:** the P11m row count is **1,400** sweep rows (200 questions × 7 depths) in `raw.csv`;
  block calibration and repeat measurements are written to `blocks.json` / `repeat.json` and are not
  raw rows. The earlier "3,200" figure was a nominal count across artefacts.
- **reason:** the queue gate compared `raw.csv` against 3,200 and would have aborted after a
  completed P11m session. Corrected before launch; no P11m row existed.
- **outcome_data_seen:** no.
- **impact:** one expected-row figure in the frozen rerun prereg and one config comment; no gate,
  threshold, margin, frame or scoring change. The prereg sidecar is re-frozen before data.
- **approved_by:** owner instruction 2026-12-04 ("Do that will best").
- **decision_log:** `docs/DECISIONS.md` D-083.

---

### A-029 - Queue validity gate and no-delete guard

- **amendment_id:** A-029
- **date_utc:** 2026-12-04 (before any `_v2` row)
- **prereg_version:** `replacement-rerun-v1`
- **section:** execution harness `scripts/rerun_chain.sh`.
- **replacement:** every stage's smoke and full gate now requires **all raw rows to be `valid=1`**, in
  addition to the expected row count and `status = completed`. The chain refuses to start a stage if
  its run directory or registry row already exists, and never runs `rm -rf` on a real run directory.
  The chain script is versioned at `scripts/rerun_chain.sh`.
- **reason:** D-081 showed that row count plus `completed` status can pass while every row is
  invalid. The P11m full gate also had a nominal 3,200 versus the actual 1,400 sweep rows (A-028).
  Deleting an existing run directory would destroy immutable evidence.
- **outcome_data_seen:** no.
- **impact:** execution guard only; no statistical gate, threshold, margin, frame or scoring change.
  A real gate failure still stops the chain with no retry.
- **approved_by:** owner instruction 2026-12-04 ("Do that will best").
- **decision_log:** `docs/DECISIONS.md` D-084.

---

### A-030 - P11m preflight smoke is plumbing-only; the full session is the gate

- **amendment_id:** A-030
- **date_utc:** 2026-12-04 (after the 2-question P11m smoke, before any P11m row)
- **prereg_version:** `replacement-rerun-v1`
- **section:** P11m preflight harness.
- **replacement:** the P11m preflight is not re-run as a 2-question statistical session. The 4-question
  smoke already validated the plumbing (28/28 sweep rows `valid=1`, same reader, energy sampling and
  validity path as P0/P1/P11). The **full 200-question P11m session** is run directly and its frozen
  gates (idle CV 0.05, calibration `[0.8,1.4]`, repeat CV 0.15, 120 s cooldown) are evaluated at the
  intended block size. The smoke's tiny-sample failures (`k=[1,8]`, repeat CV 0.181) are not protocol
  evidence and no threshold is changed.
- **reason:** with 2-question blocks and 2-query repeats, calibration and repeat CV are noise, not
  metrology. The audit (D-084) warned the smoke evaluates the full gate ledger; the real session is
  the correct place for those gates.
- **outcome_data_seen:** no P11m outcome; only the smoke ledger, which is discarded.
- **impact:** execution order only; no gate, threshold, margin, frame or scoring change. The full
  P11m still aborts on any real gate failure.
- **approved_by:** owner instruction 2026-12-04 ("Is it properly queued? auto runs them?").
- **decision_log:** `docs/DECISIONS.md` D-085.

---

### A-031 - Repeat CV discards two warmups after the 120 s cooldown

- **amendment_id:** A-031
- **date_utc:** 2026-12-04 (after the P11m v2 repeat abort, before any v3 row)
- **prereg_version:** `replacement-rerun-v1`
- **section:** `runner.run_repeat_cv` execution of the frozen repeat protocol.
- **replacement:** after each 120 s block cooldown, `run_repeat_cv` issues two discarded warmup
  queries before measuring the 20 queries, exactly as `run_block_calibration` already does. The
  measured query count, 120 s cooldown, `CV <= 0.15` gate and every other threshold are unchanged.
- **reason:** the P11m v2 full session passed idle (pre CV 0.0017, post 0.0104, drift 0.0241) and all
  block calibration depths, but failed `repeat CV at k=4 = 0.52487 > 0.15`. The repeat JSON shows the
  first query after each cooldown at k=4 has mean 3.45 J / CV 0.525 while the next query is 24.28 J /
  CV 0.018; at k=0 the first is 0.158 J / CV 0.645. That is a cold-start artefact, not a metrology
  result: the repeat stage lacked the two warmups that block calibration uses.
- **outcome_data_seen:** yes, the failed repeat ledger. It is a metrology abort, not an accuracy or
  energy outcome; no result is claimed from the aborted v2 session, which stays immutable.
- **impact:** two discarded queries per repeat block; no gate, threshold, margin, frame or scoring
  change. The corrected session is `p11m_scenario_a_qwen8b_v3_n1`; expansion and P8 remain `_v2`.
- **approved_by:** owner instruction 2026-12-04 ("if there is any issues fix and continue").
- **decision_log:** `docs/DECISIONS.md` D-086.

---

### A-032 - P11m repeat gate is terminal; expansion and P8 proceed independently

- **amendment_id:** A-032
- **date_utc:** 2026-12-04 (after the P11m v3 repeat result, before expansion/P8)
- **prereg_version:** `replacement-rerun-v1`
- **section:** P11m metrology gate and downstream ordering.
- **replacement:** P11m v3 is recorded as a **failed metrology gate**: idle passed (pre CV 0.0019, post
  0.0083, drift 0.030), all block calibration depths passed, sweep 1,400/1,400 valid, but repeat CV
  at k=4 is **0.175383 > 0.15**. The gate is not re-thresholded and no further warmup tuning is done.
  Expansion (7,000 rows) and P8 (600 rows) are independent arms and proceed without P11m.
- **reason:** A-031 reduced the k=4 repeat CV from 0.525 to 0.175 by warming the block, but the first
  post-cooldown query remains above the frozen 0.15. Continuing to add warmups until the gate passes
  would be tuning to a positive result. The honest record is a negative metrology result.
- **outcome_data_seen:** yes, the repeat ledger. No accuracy or energy result is claimed from P11m;
  both v2 and v3 sessions remain immutable.
- **impact:** P11m remains `aborted`; expansion and P8 run under `_v2` with all gates unchanged. No
  hypothesis, threshold, margin, frame or scoring change.
- **approved_by:** owner instruction 2026-12-04 ("if there is any issues fix and continue").
- **decision_log:** `docs/DECISIONS.md` D-087.

---

### A-033 - P14 host, G14 label, and exact 1,980-window accounting

- **amendment_id:** A-033
- **date_utc:** 2026-12-04 (before any P14 row; the 3060 expansion/P8 tail is still running)
- **prereg_version:** `p14-v1`
- **section:** §2 condition (offer, disk, rows), §3 gate label.
- **original:** device offer `62344929`, $0.1747/h, 8 h cap ($1.40), ~3,980 rows; G14 new label
  pending owner decision.
- **replacement:**
  1. The owner adopts the new descriptive G14 label: **saving 95 % CI lower bound > 0 and the
     accuracy contrast does not reverse**; reported as descriptive only and never pooled with the
     3060 or laptop joules.
  2. Offer `62344929` is no longer rentable (empty live search, 2026-12-04). P14 uses offer
     `59438739`: RTX 3080 Ti 12 GB, 6 effective cores, 16 GB RAM, `$0.16046/h` plus a **50 GB**
     disk, about `$0.1646/h` all-in; one host for P14 only; 8 h cap remains `$1.40`.
  3. Exact accounting: 500 IDs x depths `[4,32]` = **1,000 raw rows**; 400-question blocks at
     `k=4/32` = **800 windows**; repeats `20 x 3 blocks x 3 depths` = **180 windows**; **1,980**
     measured windows total. The ~3,980 planning estimate double-counted block calibration across
     seven depths; it never matched the frozen 2-depth sweep.
  4. `45_run_session.py` now takes the calibration gate from `[gates] calibration_depths`
     (P14: `[4,32]`), defaulting to the measured `k_grid` minus the `k=0` diagnostic. This is a
     pre-data bug fix: a 2-depth run cannot gate on six depths it never measures. P11/P11m keep
     `[1,2,4,8,16,32]` exactly as before.
- **reason:** the frozen offer disappeared; the owner selected the replacement host and the new
  label; the old row estimate was internally inconsistent with the frozen `k=4/32` sweep.
- **outcome_data_seen:** no P14 row exists. The P11m failure is a 3060 metrology result and does not
  inform P14. The correction is before data.
- **impact:** design, frame, 120 s cooldown, idle/repeat gates, 5 pp margin, 20 % savings floor and
  the separation rule are unchanged. P14 remains a separate hardware condition; G14 stays
  descriptive and cannot overturn G11-R.
- **approved_by:** owner instruction 2026-12-04 ("ok then first make launch ready ... then rent").
- **decision_log:** `docs/DECISIONS.md` D-088.

---

### A-034 - P14 repeat-depth declaration and launch-guard hardening

- **amendment_id:** A-034
- **date_utc:** 2026-12-04 (before any P14 row)
- **prereg_version:** `p14-v1`
- **section:** P14 repeat measurement path and launch guards.
- **replacement:**
  1. `[measurement] repeat_depths` is now a config field. P14 pins `[0,4,32]`: `k=0` is the
     ungated no-retrieval floor, `k=4/32` are the gated depths, and `run_repeat_cv` allows `k=0`
     outside a two-depth sweep grid. The full accounting stays **1,000 raw + 800 block + 180
     repeat = 1,980 windows**; P11m defaults are unchanged.
  2. The 2-question launch smoke is 2 questions x `[4,32]` = **4 raw rows**, 4 block windows and
     18 repeat windows. It is plumbing-only (`gates_evaluated=false`). The full guard asserts
     1,000/1,000 raw rows, 800 block windows, 180 repeat windows, both gate sets passed and
     session status `completed`.
  3. `45_run_session.py` refuses a direct P14 invocation unless night=1, limit=500, offset=0,
     cooldown=120, `--manual-lock`, settle >=30 s, n=500, `k_grid=[4,32]`, block_size=400,
     `repeat_depths=[0,4,32]` and both gate lists `[4,32]`.
  4. Setup asserts an RTX 3080 Ti, >=12,000 MiB VRAM, >=15,000,000 kB RAM and >=49 GB disk, and
     writes `/root/p14_setup.json` before printing `P14_SETUP_OK`.
- **reason:** the launch audits found that the session would reject `k=0` on a two-depth grid, the
  smoke guard counted 2 rows instead of 4, and a direct invocation or wrong host could silently
  change the hardware or depth contract.
- **outcome_data_seen:** no P14 row exists.
- **impact:** no threshold, margin, frame or separation change; the 1,980 accounting is unchanged;
  P11m is unchanged.
- **approved_by:** owner instruction 2026-12-04 ("ok then first make launch ready ... then rent").
- **decision_log:** `docs/DECISIONS.md` D-089.

---

### A-035 - P1b expansion is an incomplete exploratory arm (one over-context row)

- **amendment_id:** A-035
- **date_utc:** 2026-12-04 (after the P1b sweep completed; before any P1b analysis)
- **prereg_version:** `replacement-rerun-v1` (P1b arm)
- **section:** P1b expansion validity gate (D-084) and its permitted use.
- **original:** P1b expansion 7,000 rows with every row `valid=1`, feeding the 2,000-nested
  precision arm.
- **replacement:** the completed run has **7,000 rows, 6,999 valid**. The single invalid row is
  question `5725f7cd38643c19005acf27` at `k=32`, `invalid_reason=reader_error`: its prompt exceeds
  the frozen 4,096 context (the same question at `k=16` used 2,504 prompt tokens; `k=32` roughly
  doubles the passages). The row is **not** imputed, edited, retried into the completed run or
  replaced. The expansion is recorded as an **incomplete exploratory arm**: the all-valid gate is
  **not met** and no confirmatory, G11-R or G11b claim may use it. The primary P1/P11 arm is
  unaffected.
- **reason:** a one-cell rerun at the same 4,096 context fails deterministically; a larger context
  or truncation would be a new design and cannot be merged into a completed run without editing
  evidence. The honest record is a failed validity gate on an auxiliary arm.
- **outcome_data_seen:** yes, the completed sweep and the invalid row. No P1b energy or accuracy
  result is claimed.
- **impact:** P1b is excluded from confirmatory analysis; it may be described only as 6,999/7,000
  with the missing cell disclosed. P8 is independent and continues. No threshold, margin, frame or
  primary gate changed.
- **approved_by:** owner instruction 2026-12-04 ("use 6999").
- **decision_log:** `docs/DECISIONS.md` D-090.

---

### A-036 - Supplemental long-context cell for the one P1b overflow

- **amendment_id:** A-036
- **date_utc:** 2026-12-04 (after the supplemental run; no confirmatory P1b analysis exists)
- **prereg_version:** `replacement-rerun-v1` (P1b arm)
- **section:** the one over-context P1b cell and its permitted use.
- **replacement:** the missing cell `5725f7cd38643c19005acf27` at `k=32` was measured separately in
  `p1b_overflow_qwen8b_v2` at **4,608 context** (exact prompt 4,194 tokens): `valid=1`,
  prediction `4,404.5`, `correct_em=0`, `j_gpu_raw=443.37 J`. An earlier `_v1` attempt aborted at
  engine load because the ad-hoc command omitted `VLLM_USE_FLASHINFER_SAMPLER=0`; it wrote no row
  and stays immutable. The supplemental row is **not merged** into the frozen 7,000-row raw CSV.
  It may be used only in a disclosed cell-level sensitivity; it cannot satisfy the frozen expansion
  all-valid gate or feed G11-R/G11b.
- **reason:** the exact prompt was only 98 tokens over the frozen 4,096 limit, so a 4,608-context
  single-cell measurement recovers the missing cell at minimal cost.
- **outcome_data_seen:** yes, the supplemental row. It is exploratory and does not convert the
  frozen 6,999/7,000 run into an all-valid run.
- **impact:** no threshold, margin, frame or primary gate change. The expansion remains
  **6,999/7,000** for the gate; the supplemental cell is reported separately. P8 and P14 are
  unaffected.
- **approved_by:** owner instruction 2026-12-04 ("run one extra with long context").
- **decision_log:** `docs/DECISIONS.md` D-091.

---

### A-037 - Fresh 3060 energy session after two failed metrology gates

- **amendment_id:** A-037
- **date_utc:** 2026-12-04 (before the new host is rented; after P11m/P14 failures)
- **prereg_version:** `energy-v2` (new tag)
- **section:** new energy campaign, frame and protocol.
- **replacement:** a fresh, self-contained 3060 session on **6,570** questions (P1 first 1,000
  nested + P11 5,570 remainder) at `k=4/32`, new run ID `energy_3060_6570_qwen8b_v1`, new prereg
  `prereg-energy-v2.md`. The protocol fix is pre-specified: **180 s cooldown**, **six discarded
  warm-ups** after each cooldown in blocks and repeats, **four repeat blocks of 30 queries**, and
  **120 s idle windows with a 300 s settle**. The 5 pp margin, 20 % saving floor, repeat CV 0.15,
  idle CV 0.05, drift 0.10 and block `[0.8,1.4]` are unchanged. The failed P11m v2/v3 and P14 rows
  are not reused for a saving claim.
- **reason:** P11m v3 reduced repeat CV to 0.175 with two warmups and P14 reached 0.212; both
  failures are consistent with a cold first post-cooldown window. A longer cooldown and six
  warmups target that mechanism directly, while more/longer repeat blocks reduce the per-query
  mean noise. This is a new study tag and a new prereg, not a re-threshold of the old gate.
- **outcome_data_seen:** yes for the failed metrology sessions (0.525/0.175/0.212 and idle drift);
  no row from the new session exists. The new session is pre-data.
- **impact:** new host offer `49418523` at `$0.08/h`, 50 GB disk, ~7 h and ~$0.60; G11-R is
  re-evaluated on the new 6,570-question session. Old sessions remain immutable and are never
  pooled with the new one.
- **approved_by:** owner instruction 2026-12-04 ("2 do carefully so saving can possible").
- **decision_log:** `docs/DECISIONS.md` D-094.

---

### A-038 - energy-v2 host replacement before data

- **amendment_id:** A-038
- **date_utc:** 2026-12-04 (after the first host proved slow; before any energy-v2 row)
- **prereg_version:** `energy-v2b`
- **section:** condition (host).
- **original:** one RTX 3060 12 GB host, offer `49418523`, `$0.0916/h` with 50 GB disk.
- **replacement:** host offer `63860547` (RTX 3060 12 GB, 16 effective cores, 32 GB RAM, 312
  Mbps down, 50 GB disk, `$0.1559/h` all-in, reliability 0.997), instance `64090852`. The first host
  was stopped/destroyed after its setup/model download proved slow and its 16 GB RAM left little
  headroom. The design, frame, protocol, thresholds and analysis are unchanged by this host
  replacement; the protocol correction is recorded separately in A-039. No energy-v2 row exists.
- **reason:** setup speed and memory headroom; the first host's 93 Mbps network and ~5.8 GB free
  RAM made the 5.7 GB model download and session setup unnecessarily slow.
- **outcome_data_seen:** no energy-v2 row; only the aborted setup. The replacement is pre-data.
- **impact:** cost rises from ~$0.65-0.75 to ~$1.05-1.15 for the session, still inside the $8 cap
  and the remaining credit. Hardware condition remains RTX 3060 12 GB; no pooling change.
- **approved_by:** owner instruction 2026-12-04 ("too much slow host").
- **decision_log:** `docs/DECISIONS.md` D-096.

---

### A-039 - energy-v2 protocol correction and v2b re-freeze

- **amendment_id:** A-039
- **date_utc:** 2026-12-04 (after the design re-audit; host rented, no energy-v2 row)
- **prereg_version:** `energy-v2b`
- **section:** energy-v2 protocol, clustering, frame order and analysis binding.
- **original:** `prereg-energy-v2.md`, hash `dcb1e03f66b98be2d434362cbd9898157308e796cebc6be3679bcb2cdad5f4e1`:
  180 s cooldown, question-clustered accuracy, sorted 6,570 order.
- **replacement:** `prereg-energy-v2b.md`, hash `433264923e27d883fff6ca38b50a98da6464a1098c8dc3326e4ad47cd75151d7`:
  the frozen **120 s cooldown is unchanged**; context-clustered one-sided accuracy; seeded random
  6,570 order (`20261201`); six warmups, 4x30 repeats, 120 s idle/300 s settle, 400-question block.
  Thresholds (5 pp, 20 %, CV 0.15, idle 0.05, drift 0.10, block [0.8,1.4]) are unchanged. The
  analysis binds the run's checkpoint/config/prereg/raw/order hashes and fails closed.
- **reason:** the re-audit found that 180 s was not the fixed master cooldown, that G11-R requires
  context clustering, and that the sorted head was not an authenticated random block sample. This
  is a pre-data correction; v2 remains immutable historical text.
- **outcome_data_seen:** no energy-v2 row; the host was rented but no session started.
- **impact:** config/analysis now point to v2b; the aborted P11m/P14 rows are still excluded; G11-R
  is evaluated only on the fresh session.
- **approved_by:** owner instruction 2026-12-04 ("2 do carefully so saving can possible").
- **decision_log:** `docs/DECISIONS.md` D-097.
- **correction:** the interim v2b hash `433264…` is void; A-040 records the final text and hash.

---

### A-040 - v2b prereg text corrected to the executed protocol

- **amendment_id:** A-040
- **date_utc:** 2026-12-04 (after the execution re-audit; host rented, no session row)
- **prereg_version:** `energy-v2b`
- **section:** v2b prereg body and frozen hash.
- **original:** `prereg-energy-v2b.md` hash
  `433264923e27d883fff6ca38b50a98da6464a1098c8dc3326e4ad47cd75151d7`: a copy of the v2 text
  that still said 180 s, question-clustered accuracy, sorted order, tag `energy-v2` and offer
  `49418523`. Its protocol did not match A-039, the config, the runner or the analysis.
- **replacement:** `prereg-energy-v2b.md` hash
  `727e434f151c61bbd03b73fb65829184bbf074fbc36f74a0b452c99f74b67354`: tag `energy-v2b`;
  120 s master cooldown, six warm-ups, 4x30 repeats, 120 s idle / 300 s settle, 400-question block;
  context-clustered one-sided accuracy; seeded random 6,570 order (hash `9658d75a...`); host
  `63860547`; checkpoint/order/raw binding. Thresholds are unchanged.
- **reason:** the first v2b freeze reproduced the superseded v2 body, so the hash would have bound
  a claim to a prereg that contradicted the executed protocol. Corrected before any session row.
- **outcome_data_seen:** no energy-v2/v2b row; setup and model download only.
- **impact:** the interim hash is void; A-039's protocol description is the governing text. No
  config, code or threshold change follows from this correction.
- **approved_by:** owner instruction 2026-12-04 ("2 do carefully so saving can possible").
- **decision_log:** `docs/DECISIONS.md` D-098.

---

### A-041 - energy-v2 host exposes two GPUs; measurement pinned to GPU 0

- **amendment_id:** A-041
- **date_utc:** 2026-12-04 (before any session row; during host setup)
- **prereg_version:** `energy-v2b`
- **section:** condition (GPU count and device selection).
- **original:** A-038 assumed the rented offer exposed one RTX 3060 12 GB.
- **replacement:** instance `64090852` exposes **two** physical RTX 3060 12 GB GPUs and
  `NVIDIA_VISIBLE_DEVICES=all`. Every setup and session command now exports
  `CUDA_VISIBLE_DEVICES=0`, and the runner/NVML sampler read device 0 only. GPU 1 is not used or
  measured. The measured condition remains one RTX 3060 12 GB, batch 1, one model and one engine;
  the second GPU's idle power is outside the NVML device-0 measurement and is never subtracted or
  reported as part of the result. No pooling, tensor parallelism or multi-GPU sharding is allowed.
- **reason:** the rental exposed a second GPU. Without pinning, vLLM or the sampler could select or
  aggregate the wrong device, which would break the preregistered single-GPU condition.
- **outcome_data_seen:** no session row; model download and setup only.
- **impact:** GPU-0 NVML energy only; the host is still one paid instance at `$0.1559/h`; no
  threshold or analysis change. The paper must state that the host exposed two GPUs and only GPU 0
  was measured.
- **approved_by:** owner instruction 2026-12-04 ("rent the gpu and ready it"; "don't stop"), applied
  as a single-GPU safeguard consistent with A-037/A-038. Flagged to the owner in the status card.
- **decision_log:** `docs/DECISIONS.md` D-099.

---

### A-042 - Supplemental long-context cell for the one H200 P2b overflow

- **amendment_id:** A-042
- **date_utc:** 2026-12-06 (before the supplemental run; the frozen arm is already finished)
- **prereg_version:** `h200-rerun-v1` (P2b arm, Qwen3-14B)
- **section:** the one over-context H200 P2b cell and its permitted use.
- **original:** the frozen P2b arm `h200r_p2b_qwen14b_v1` ran at 4,096 context and finished
  21,140 rows with **21,139 valid**; question index 4778 (`5725f7cd38643c19005acf27`) at `k=32`
  returned `invalid_reason=reader_error`.
- **replacement:** the missing cell will be measured separately in `h200s_p2b_fill_qwen14b_v1` at
  **4,608 context** (`--offset 4778 --limit 1`, `k=32`, Qwen3-14B AWQ, same BM25 retrieval and
  frame `dev_all`). The supplemental row is **not merged** into the frozen 21,140-row raw CSV. It may
  be used only in a disclosed cell-level sensitivity; it cannot satisfy the frozen all-valid gate or
  feed any confirmatory accuracy contrast.
- **reason:** this is the same over-4096 prompt cell that the P1b expansion hit; A-036/D-091 set the
  precedent for a minimal 4,608-context single-cell measurement rather than a re-threshold or a
  rerun of the whole arm.
- **outcome_data_seen:** yes, the single invalid row of the frozen arm. No row from the supplemental
  run exists yet; the amendment is recorded before it starts.
- **impact:** no threshold, margin, frame or primary gate change. The P2b arm remains
  **21,139/21,140** for the gate; the supplemental cell is reported separately.
- **approved_by:** owner instruction 2026-12-06 ("after completing all do one extra for that").
- **decision_log:** `docs/DECISIONS.md` D-101.

---

### A-043 - Supplemental long-context cell for the one H200 P12 train overflow

- **amendment_id:** A-043
- **date_utc:** 2026-12-06 (before the supplemental run; the frozen arm is still running)
- **prereg_version:** `h200-rerun-v1` (P12 train arm, Qwen3-8B)
- **section:** the one over-context H200 P12 train cell and its permitted use.
- **original:** the frozen train arm `h200r_p12_train_qwen8b_v1` runs at 4,096 context; its first
  flagged row is question index 9934 (`56d505f99d1b871400ae05f8`) at `k=32` with
  `invalid_reason=reader_error`.
- **replacement:** the missing cell will be measured separately in `h200s_p12_fill_qwen8b_v1` at
  **4,608 context** (`--offset 9934 --limit 1`, `k=32`, Qwen3-8B AWQ, same BM25 retrieval and frame
  `train_10500`). The supplemental row is **not merged** into the frozen 21,000-row raw CSV. It may
  be used only in a disclosed cell-level sensitivity; it cannot satisfy the frozen all-valid gate.
- **reason:** a different question from the P2b overflow, with the same over-4096 signature. The
  A-036/D-091 and A-042/D-101 precedent applies: a minimal 4,608-context single-cell measurement,
  not a re-threshold or a rerun of the arm.
- **outcome_data_seen:** yes, that one invalid row while the arm was still running. The frozen arm's
  final invalid count is recorded when it finishes; no supplemental row exists yet.
- **impact:** no threshold, margin, frame or primary gate change. If the arm ends at
  20,999/21,000 it stays exploratory, exactly like P1b; the supplemental cell is reported separately.
- **approved_by:** owner instruction 2026-12-06 ("after completing all do one extra for that").
- **decision_log:** `docs/DECISIONS.md` D-102.

---

### A-044 - Supplemental long-context measurement of the P16 `k=32` depth

- **amendment_id:** A-044
- **date_utc:** 2026-12-06 (after the frozen arm finished, before the supplemental run)
- **prereg_version:** `h200-rerun-v1` (P16 NQ-open arm, Qwen3-8B)
- **section:** the P16 `k=32` depth and its permitted use.
- **original:** the frozen arm `h200r_p16_nq_qwen8b_v1` ran 7,000 rows at 4,096 context and ended
  **6,002 valid**. All **998** invalid rows are `k=32` `reader_error`, covering 998 of the 1,000 NQ
  questions, so the depth is unusable as frozen rather than a handful of outlier cells.
- **replacement:** the `k=32` depth is re-measured in `h200s_p16_k32_qwen8b_v1` at **12,288 context**
  with the same frame (`nq_open`, 1,000 IDs), the same 1M-passage BM25 corpus/index pin, the same
  Qwen3-8B AWQ revision, seeds and batch size. Output is 1,000 rows for that one depth. It is
  **not merged** into the frozen 7,000-row arm; the arm remains 6,002/7,000 and descriptive.
- **reason:** an observed 4,600-token prompt at `k=32` shows the failure is a context-length
  boundary, not a model or reader defect. A single-depth re-measure is the minimal way to keep the
  H5/G16 depth-shape description without re-thresholding or rerunning every depth.
- **outcome_data_seen:** yes, the 998 invalid rows of the frozen arm. No supplemental row existed
  when this amendment was written.
- **impact:** no threshold, margin, frame or primary gate change. P16 stays secondary/descriptive;
  the long-context depth is reported separately and never pooled silently.
- **approved_by:** owner instruction 2026-12-06 ("is P16 running fix them and run").
- **decision_log:** `docs/DECISIONS.md` D-103.

---

### A-045 - Operational definitions for the CPU tail: P4 R×Q, G4, G8 and K3/K5

- **amendment_id:** A-045
- **date_utc:** 2026-12-16 (definitions fixed before computing these analyses; raw rows already existed)
- **prereg_version:** `replacement-rerun-v1` / `h200-rerun-v1` tail analyses
- **section:** gates listed in `UPDATE_PLAN.md` §6 that had no executable definition: P4 R×Q, G4, G8, K3, K5.
- **original:** the frozen gate table names G4 ("conditional no-gain bound within the fitted feature
  class"), G8 ("router capture CI vs 2 pp and ≥10% headroom"), K3 (`P(k*) ≥ 0.80`) and K5 (`k*` span
  ≤ 1 depth) without defining the feature class, the router, `k*` or the resampling rule, and states
  that the old K3/K5 thresholds are not carried into this study. The P4 R×Q decomposition is
  required in `UPDATE_PLAN.md` §5 but has no estimate yet.
- **replacement (operational definitions, all CPU-only, all exploratory/descriptive):**
  - **P4 R×Q:** for each depth `k`, `R(k)` is the mean `gold_contained` over scored rows and `Q(k)`
    is the exact-match accuracy among rows with `gold_contained = 1`. Then `ΔR = R(4) − R(32)`,
    `ΔQ = Q(4) − Q(32)`, recall term `Q(4)·ΔR`, precision term `R(32)·ΔQ`, net `ΔA = A(4) − A(32)`.
    Reported on the paired frames that store `gold_contained`: SQuAD dev 1,000 questions (P13 BM25,
    Qwen3-8B), SQuAD train 10,500 questions (P12, Qwen3-8B), and NQ-open 1,000 questions (P16 frozen
    depths `k=2..16` plus the A-044 supplemental `k=32`). The primary P1/P11 SQuAD rows do not store
    `gold_contained`, so P4 is reported on those frames only and never imputed.
  - **G4 feature class and bound:** the feature class is question-side and pre-answer: `log1p` prompt
    tokens at `k=4` and `k=32`, question word count, and a one-hot WH-word type (7 levels). A
    logistic model of exact match on features, depth indicator and their interactions is fitted on
    P12 train (Qwen3-8B, 10,500 questions, 20,999 valid cells) and applied to the SQuAD dev frame
    (P1 nested + P11 remainder, 6,570 paired questions). The policy picks `k=32` when predicted
    probability exceeds the `k=4` prediction, else `k=4`. The "conditional no-gain bound" is the 95%
    upper bound of the policy gain over always-`k=4` (`A_policy − A(4)`), question-clustered
    bootstrap (10,000 draws, seed 20261201). If that upper bound lies below the 5 pp margin, the
    fitted feature class shows no gain exceeding the margin; this is never an impossibility claim.
  - **G8 router capture:** the same fitted policy is the router. `A_best` is the better static depth
    (`max(A(4), A(32))`), `headroom = A_oracle − A_best` with `A_oracle = mean(max(cell_4, cell_32))`
    per question, and `capture = A_router − A_best` with a bootstrap 95% CI. "≥10% headroom" is read
    as relative headroom `headroom / A_best ≥ 0.10`. A router gain is claimed only when the capture
    CI lower bound exceeds 2 pp and the relative headroom is at least 10%; otherwise the null is
    documented.
  - **K3/K5 stability diagnostics:** on the nested full grid (P1, 1,000 questions, depths
    `{0,1,2,4,8,16,32}`), the selected depth `k*` is the smallest depth whose bootstrapped mean
    exact match is within 5 pp of the bootstrapped mean at `k=32`. In each of 10,000
    question-clustered bootstrap resamples (seed 20261201), `k*_b` is computed; K3 is the proportion
    of resamples whose `k*_b` equals the observed selection, and K5 is the span (maximum minus
    minimum depth index of `k*_b`) across resamples in ordered depth steps. These are diagnostics,
    not confirmatory tests.
- **reason:** these four items appear in the gate register but cannot be reported without fixed
  definitions; the definitions need only CPU and existing rows, so no GPU rental or H200 job is
  involved.
- **outcome_data_seen:** yes — the underlying raw rows were collected earlier and some descriptive
  views (G13 R×Q, H200 tables) were seen. All estimates from this amendment are exploratory and
  cannot overturn G11-R.
- **impact:** no threshold, frame, gate verdict or primary claim changes; no confirmatory status is
  conferred. Results go to `paper/analysis/exploratory_tail.json`.
- **approved_by:** owner instruction 2026-12-16 ("then do it").
- **decision_log:** `docs/DECISIONS.md` D-107.

