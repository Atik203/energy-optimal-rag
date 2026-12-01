# Decision Log

**Format:** one entry per decision that changes the repository, the experiment, or the claim.
Newest last. Each entry is immutable; a reversal is a new entry, not an edit.

> **Current programme (2026-12-01):** D-045 (zero-based replacement study, $8 cap, Scenario B),
> D-046 (P13 paired dense-vs-BM25 2×2), D-047 (documentation reset, `legacy/` quarantine, no merge)
> and D-048 (H200 environment record). Everything from D-001 to D-044 belongs to the historical
> Study 1 and remains immutable evidence; those runs, gates and numbers are excluded from the new
> analysis. `UPDATE_PLAN.md` is the authoritative replacement plan.

---

## D-001 — Repository name is `energy-optimal-rag`

- **Date:** 2026-11-09
- **Status:** accepted
- **Context:** The project needs a public, descriptive repository name distinct from the
  exploratory `green-computing-ideas` export and from the internal short name G2.
- **Decision:** Use `Atik203/energy-optimal-rag`, package `rag_energy`, local root
  `E:\PROJECT\energy-optimal-rag`.
- **Consequences:** The repo name states the object (retrieval depth) and the objective
  (energy), not the method (certification). The package name is short and importable. The
  internal short name G2 remains only in prose.

---

## D-002 — All project storage stays on `E:`

- **Date:** 2026-11-09
- **Status:** accepted
- **Context:** The research workspace lives on `E:`, the machine has limited free space on
  `C:`, and raw data must not be mixed with the source-ideas workspace.
- **Decision:** Code, data, runs, and artifacts live under `E:\PROJECT\energy-optimal-rag`.
  The USB backup is the only off-volume copy. Nothing is written to `G:\PROJECT\tool-observation`
  or `E:\PROJECT\Research-Ideas`.
- **Consequences:** All paths in configs are relative to the repo root. A second machine needs
  the repo plus the git-ignored `data/` and `runs/` directories restored from the USB backup.

---

## D-003 — The static 2 pp claim is dead

- **Date:** 2026-11-09
- **Status:** accepted
- **Context:** The pilot selected `k* = 32` at the pre-registered 2 pp EM margin, the grid
  boundary, with bootstrap `P(k* optimal) = 0.61 < 0.8`. The paired accuracy CI for `k = 16`
  includes the 2 pp floor. This is a power/margin failure, not evidence for a boundary
  optimum.
- **Decision:** Do not claim a static 2 pp-optimal retrieval depth. Report the pilot failure
  in the paper's results. Retain the 2 pp margin only as an estimation target.
- **Consequences:** The paper's static claim must be margin-indexed. A reviewer asking for
  "the optimal k" gets a conditional answer, not a universal one.

---

## D-004 — 5 pp non-inferiority is the primary decision

- **Date:** 2026-11-09
- **Status:** accepted
- **Context:** Under a 5 pp EM margin the pilot selected `k = 4` with 69.3% energy savings and
  `N* = 876`. The effect is large enough to matter and the margin is defensible as a
  deployment tolerance. The 1,000-question rerun is powered for 5 pp, not 2 pp.
- **Decision:** The primary analysis is a one-sided 5 pp EM non-inferiority test at `k = 4`
  versus `k = 32`, requiring at least 20% savings. The 2 pp margin is secondary and
  estimation-only.
- **Consequences:** No "5 pp certified" language before the rerun completes and the freeze is
  respected. The 2 pp result may be reported with a CI but may not be used to certify a depth.

---

## D-005 — Compute is local-only

- **Date:** 2026-11-09
- **Status:** accepted
- **Context:** The project has a local RTX 3060 6 GB, a 15–20 GPU-hour budget, and a cash cap
  of $47. The pilot ran at 0.68 s/query on the 4B reader, so the rerun fits locally.
- **Decision:** No GPU rental, no paid API, no cloud inference. The only cash costs are a wall
  meter, a USB backup drive, contingency, and roughly $2 of electricity.
- **Consequences:** The paper's external validity is bounded by one laptop GPU. The budget is
  a feature: it forces a small, auditable measurement rather than a benchmark sweep.

---

## D-006 — No raw data, model weights, or secrets in the repository

- **Date:** 2026-11-09
- **Status:** accepted
- **Context:** SQuAD and HotpotQA are CC BY-SA 4.0; their text cannot be redistributed without
  compliance. Model weights are large and licensed separately. A public repo is scanned by
  both humans and bots.
- **Decision:** Track only `data/manifest.json`, `data/README.md`, `runs/registry.csv`,
  `artifacts/ledger.csv`, and `artifacts/claims_evidence.csv`. Git-ignore raw/processed text,
  model weights, run directories, `.env`, and credentials.
- **Consequences:** Reproducibility depends on the manifest and checksums, not on bundled
  data. A clean-room reproduction must re-download the upstream data.

---

## D-007 — The 78.8% oracle gain is an upper bound, not a result

- **Date:** 2026-11-09
- **Status:** accepted
- **Context:** The pilot computed the oracle by choosing the cheapest correct depth per query
  with hindsight. No policy was trained. Reporting 78.8% as a learned-policy gain would be a
  fabricated result.
- **Decision:** Label 78.8% as an oracle upper bound in every document. The policy result
  requires the P3 held-out evaluation and the G4 gate.
- **Consequences:** The abstract may mention the oracle gap as motivation, but the results
  section must separate the oracle from the learned policy.

---

## D-008 — `prereg-freeze-v1` precedes the P1 confirmatory analysis

- **Date:** 2026-11-09
- **Status:** accepted (pending freeze)
- **Context:** The pilot showed how easily a margin choice can flip the verdict. The rerun
  needs a freeze that predates the new accuracy data.
- **Decision:** Tag the prereg commit `prereg-freeze-v1`. Analysis code records the prereg hash
  and refuses to run on a mismatch. Any change goes through `prereg/amendments.md` and a new
  entry here.
- **Consequences:** Exploratory analyses are allowed but must be labeled. A gate may not be
  re-thresholded after the primary outcome is seen.

---

## D-009 — One analysis population and failure rule

- **Date:** 2026-11-11
- **Status:** accepted
- **Context:** The documents defined the analysis population three different ways. Some treated
  a failed or empty generation as an invalid row, others treated it as a wrong answer, and some
  required a row at every depth before a question entered the analysis. The three definitions
  give different denominators and different paired `n`, so the rerun could not have one
  pre-specified estimand.
- **Decision:** Adopt one rule everywhere. The unit is a question. A **valid row** requires a
  non-empty nonce, a completed request, and a power window with no sampler error. A failed or
  empty generation after a completed request is a **wrong answer** (`correct = 0`) and is
  retained, not invalidated; a row is **invalid** only for a protocol violation: missing nonce,
  request/backend failure, or sampler error. Descriptive `A(k)`, `J(k)`, and `E(k)` use every
  sampled question with a valid row at depth `k`, and `n_valid(k)` and `n_invalid(k)` are
  reported at each depth. A question is not dropped from depth `k` because it has no row at
  another depth. The primary paired test uses questions with valid rows at both `k = 4` and
  `k = 32`; the paired `n`, the discordant counts, and the invalid counts are reported. There
  are no outcome-based exclusions: no winsorizing, trimming, or imputation, and wrong, slow, and
  throttled answers stay in.
- **Consequences:** Every table reports its denominator. Descriptive tables report
  `n_valid(k)` and `n_invalid(k)`; the primary table reports the paired `n`, discordant counts,
  and invalid counts. No result may be recomputed on a "complete cases only" population after
  seeing outcomes. This is a pre-freeze revision of the preregistration, not an amendment.

---

## D-010 — 5 pp pilot is a signal, not a certification

- **Date:** 2026-11-11
- **Status:** accepted
- **Context:** `README.md` described the 5 pp pilot result as "Pilot PASS — needs powered
  rerun", `ROADMAP.md` said `k = 4` was non-inferior in the pilot, and `docs/archive/proposal.md`
  reported `P = .537` and called it a signal, not certified. If `P = .537` is the selection
  probability, it is below the G2 threshold of 0.8; no pilot non-inferiority test is reported
  either way. "PASS" overstated the evidence.
- **Decision:** Use **"pilot signal — not certified"** for the 5 pp pilot result. State that the
  proposal reports `P = .537` for the 5 pp selection. The rerun must report the non-inferiority
  test and the selection probability separately. Do not assert that G2 passed.
- **Consequences:** No "5 pp certified" or "G2 passed" language before the powered rerun
  completes and the preregistration is frozen and respected. The 69.3% savings and `N* = 876`
  remain pilot/descriptive quantities, not certifications.

---

## D-011 — Pilot evidence is transcribed, not reproducible in-repo

- **Date:** 2026-11-11
- **Status:** accepted
- **Context:** The pilot raw CSVs are not in this repository. The pilot numbers appear in
  `README.md`, `ROADMAP.md`, `docs/archive/proposal.md`, the implementation plan, and the prereg, but
  none of them trace to a tracked raw file. A reader cannot recompute them here, and a paper
  claim without traceable evidence violates the project's evidence policy.
- **Decision:** Record every pilot claim in `docs/archive/results/PILOT_EVIDENCE.md` with its value, source
  document, and status, and index the claims in `artifacts/claims_evidence.csv` with
  `run_id=pilot` and `artifact_path=docs/archive/results/PILOT_EVIDENCE.md`. Add a ledger row for the evidence
  file with a computed SHA-256 and byte count.
- **Consequences:** The pilot rows are explicitly transcribed prior evidence, not a substitute
  for registered runs. The confirmatory run must produce `runs/<run_id>/raw.csv` before any
  confirmatory claim is made. A re-run is new evidence, not a reproduction of the pilot
  numbers.

---

## D-012 - Third reader is exploratory; H7/G5 stay fixed

- **Date:** 2026-11-14
- **Status:** accepted
- **Context:** The proposal has one confirmatory replication reader (Qwen2.5-1.5B) plus
  HotpotQA. Adding Llama 3.2 3B to H7 or G5 would create winner-selection freedom across three
  replication arms and would not increase per-reader power at `n = 500`.
- **Decision:** Add Llama 3.2 3B Instruct as an **exploratory reader panel**, using the same
  500 SQuAD IDs as the 1.5B replication, 4k context, Q4 via Ollama. H7 remains Qwen2.5-1.5B
  or HotpotQA. G5 remains unchanged. The panel is direction-only, has no gate, and is reported
  reader-conditionally.
- **Consequences:** The reader panel can test family robustness without changing the
  confirmatory family. It cannot certify 5 pp on its own and must not be promoted after seeing
  its direction. All readers are reported in one table; no reader selection.

---

## D-013 - Boundary context fix and diagnostic context probe

- **Date:** 2026-11-14
- **Status:** accepted
- **Context:** The existing boundary grid allowed `k=64` while inheriting a 4096 context;
  at 70 words/passage, the `k=64` prompt can exceed 4096 tokens and truncate. A separate
  16k allocation on Qwen3.5-4B is feasible on the 6 GB card at 100% GPU, while 32k already
  offloads to CPU. Quantized Llama 3.2 lightweight models have an 8k validated context, so
  Llama is not the 16k vehicle.
- **Decision:** Set the boundary grid to `num_ctx=8192`. Add a separate 16k context-budget
  probe: Qwen3.5-4B Q4, `n=200`, `k=32/48/64`, plus a `k=32 @ 4096` control. Label it
  diagnostic, not a 16k-token prompt or a new `k*`. Require 100% GPU residency; report CPU
  offload as a hardware limit. The optional H200 64k check is accuracy-only with no energy
  claim.
- **Consequences:** The `k=64` boundary endpoint is no longer silently truncated. The context
  probe can separate context-budget effects from depth effects, but it cannot support a
  "16k-context saturation" or energy claim. H200 results never enter the energy ledger.

---

## D-014 - P0 gates on J anchors and the affine fit

- **Date:** 2026-11-15
- **Status:** accepted
- **Context:** The repository documents pilot `E(k)` only at `k = 1, 4, 32`; `E(0)` is
  undefined, and a fresh 200-question draw can shift `A(k)` enough to move `E(k)` by roughly
  10% even when the harness is correct. The original "E(k) within 10% at every depth" is not
  adjudicable from tracked evidence.
- **Decision:** The P0 energy gate is `J(1)`, `J(4)`, and `J(32)` within 10% of 17.98, 25.10,
  and 89.55 J; affine `a` and `b` within 10% of 15.74 J and 2.283 J/passage; and `R2 >= 0.95`.
  `E(k)` and `A(k)` are reported with intervals but are not gated. If the pilot IDs are
  recovered, the E anchors become a secondary check.
- **Consequences:** ROADMAP, proposal, and implementation-plan wording was updated before the
  golden run. This is a harness check, not a confirmatory gate; it produces no
  `claims_evidence.csv` supported row. Do not re-threshold after seeing the golden data.

---

## D-015 - Sampling frame and tracked SQuAD ID splits

- **Date:** 2026-11-15
- **Status:** accepted
- **Context:** The pilot question IDs are not in the repository. The pilot corpus has 20,958
  unique contexts, which requires the SQuAD train and dev files together; dev alone has about
  2,067 paragraphs. The early configs did not define whether the replication and boundary
  samples were nested.
- **Decision:** Build the retrieval corpus from unique train+dev contexts. Sample 200 P0
  questions disjoint from 1,000 P1 questions; nest 500 replication questions inside P1; draw
  200 boundary questions inside P1 and disjoint from replication; reuse those 200 IDs for the
  4k/16k context probe; draw 150 tax questions inside P1 and disjoint from the other nested
  arms. Track IDs and per-split SHA-256 in `data/splits/squad_splits.json`, never raw text.
- **Consequences:** Run manifests identify the split by name, and reruns are reproducible
  without redistributing data. If the pilot IDs remain unavailable, disclose the expected
  overlap of roughly 19 of 1,000 questions (1.9%) and run a sensitivity analysis excluding any
  IDs that are later recovered; do not claim the pilot was excluded.

---

## D-016 - Wall-meter cross-check waived for P0/P1

- **Date:** 2026-11-15
- **Status:** accepted
- **Context:** No AC wall meter is available. A basic 0.01 kWh plug meter cannot resolve a
  30-query subset, and a cheap meter would add more uncertainty than it removes. The wall
  meter is a secondary whole-system check; NVML `power.draw` is the primary sensor.
- **Decision:** Waive the wall-meter cross-check for P0/P1. Use NVML with 20-query block
  calibration and the 3x20 repeat CV. Report "wall meter: not measured (waiver)" in the
  measurement table. If a meter is borrowed later, use it over a full run and report the
  system/GPU factor descriptively, never as a per-query correction.
- **Consequences:** No whole-system factor is reported, but the GPU-energy claim is unchanged
  and remains conditional on NVML calibration. The waiver is recorded in the run manifest and
  the P0 report.

---

## D-017 - Local harness uses the existing Python 3.12 Anaconda base

- **Date:** 2026-11-15
- **Status:** accepted
- **Context:** The named conda environment `energy-optimal-rag` is not present on the local
  machine. Creating it writes outside the repository and needs explicit approval. The existing
  Anaconda base is Python 3.12, has the package editable-installed, and passes the suite.
- **Decision:** Use the existing `C:\ProgramData\anaconda3\python.exe` for local P0/P1
  harness work. Record the executable and Python version in every run manifest. Keep the named
  environment as the documented clean-room target; create it only with approval.
- **Consequences:** Local runs are reproducible from the manifest even though the named
  environment is absent. A clean-room rerun must still use the documented environment file.

---

## D-018 - P0 golden harness check failed; P1 is blocked

- **Date:** 2026-11-15
- **Status:** accepted
- **Context:** The first golden run collected 1,400/1,400 valid rows with 1,400 unique nonces
  and the exact pilot corpus counts, but the J anchors were 15–21% low, the affine intercept
  was 29.5% low, and the slope was 11.4% low. Block calibration stopped at `k=0` factor 0.732
  when cold, and at `k=1` factor 1.676 after a block warm-up. The sweep idle CV was 46.4%,
  measured after warm-up, and the GPU reached 90 °C / 900 MHz. The block factor is bimodal
  with thermal state, not a stable correction.
- **Decision:** Mark the run `invalid`, do not start P1, and do not widen the [0.8, 1.4]
  block-factor range after seeing the outcome. Diagnose and pre-specify a measurement-protocol
  amendment, then rerun P0 under a new `_r2` run ID. P0 remains a harness check with no
  confirmatory claim.
- **Consequences:** The first P0 run is failure evidence, not a result. The raw CSV stays
  git-ignored; the analysis and this report are tracked. P1 GPU hours are held. The next run
  must demonstrate stable idle before warm-up, a block factor inside the pre-set range, and
  the J anchors before any P1 work.

---

## D-019 - P0 measurement protocol revision for the clean `_r3` rerun

- **Date:** 2026-11-15
- **Status:** accepted
- **Context:** The post-P0 audits found that the paired-window factor was a gap/tail
  allocation, so it could hide the sweep/block mismatch. The protocol factor must remain
  `J_block / sum(j_gpu_raw)` over the sweep rows. The 20-question dry runs showed that a
  post-query tail was needed to capture the power ramp/tail: 0.1 s still missed at `k=4`
  (1.476), 0.2 s missed at `k=16` (1.428), and 0.3 s passed all seven depths (0.834–1.380).
  The first clean-run attempt (`_r2`) was stopped after 409 rows because it started from a
  tree with uncommitted fixes.
- **Decision:** The clean `_r3` protocol is: measure idle before warm-up and abort if its CV
  exceeds 0.20; add `post_query_tail_s = 0.3` to both the sweep and block per-query windows;
  gate on `factor_csv = J_block / raw_sum_csv` in [0.8, 1.4]; record `factor_block` and
  `consistency = factor_block / factor_csv`; warm each block before measurement; apply the
  repeat cooldown at the start of every block. `_r2` is `aborted`; `_r3` is the clean run.
- **Consequences:** No claim or confirmatory threshold changed; this is a harness measurement
  amendment before the confirmatory freeze. P0 remains a harness check. P1 stays blocked
  until `_r3` passes the block-factor and J-anchor checks.

---

## D-020 - External P0 backup deferred; raw data is local-only

- **Date:** 2026-11-15
- **Status:** accepted
- **Context:** The P0 raw CSV, blocks, repeat, and run manifest are git-ignored by policy and
  exist only under `E:\PROJECT\energy-optimal-rag\runs\`. The user chose to skip an external
  backup for now.
- **Decision:** Keep the run directories intact and mark them local-only. Do not delete or
  overwrite `runs/golden_squad_qwen4b_p0*` until an external backup exists. Revisit the backup
  before P1 or before any machine/storage change.
- **Consequences:** A disk failure would lose the raw P0 evidence. The tracked analysis,
  registry, and ledger remain, but they cannot reconstruct the raw rows or gold answers.
  The paper's reproducibility package is incomplete until an external copy is made.

---

## D-021 - P0 `_r3` failed block calibration; P1 is deferred

- **Date:** 2026-11-15
- **Status:** accepted
- **Context:** The clean `_r3` sweep completed 1,400/1,400 rows with 0 invalid and idle CV
  1.12%. Block calibration then failed at `k=0` with `factor_csv = 0.7944`, below the fixed
  0.8 floor. A hot-load recovery (30 k=32 queries, sweep idle 15.573 W) still gave 0.7944; a
  prior hot attempt gave 0.7914. The q1-q20 selection fix did not change the denominator.
  No `blocks.json`, repeat CV, or calibrated J analysis exists.
- **Decision:** P0 is FAIL. Mark `_r3` `invalid`; stop calibration tuning. Do not widen
  [0.8, 1.4] or start P1. P1 is deferred by the PI, not merely gate-blocked.
- **Consequences:** P0 ends as a documented harness failure. The public record must say
  "first golden run failed; clean `_r3` sweep complete; block calibration failed at `k=0`
  0.7944; P1 deferred." No confirmatory result exists, and no claims-evidence row is added.

---

## D-022 - P1 starts on PI authority after the P0 calibration failure

- **Date:** 2026-11-15
- **Status:** accepted
- **Supersedes:** the "do not start P1" clauses of D-018, D-019, and D-021. Their P0 findings
  and the FAIL verdict stand unchanged.
- **Context:** The PI directed P1 to start. P0 failed the `k=0` block gate at 0.7944, and the
  same 0.3 s protocol measured 0.834 in the dry run; the registry decomposition puts the
  shortfall in the block-window bookkeeping (`factor_block = 0.9989`, `consistency = 1.2573`),
  not in a 20% per-query bias. The P1 primary estimand is a ratio of sums,
  `savings = 1 - E(4)/E(32)`, which is invariant to a depth-invariant factor, and the accuracy
  test is calibration-free.
- **Decision:** Start P1 as a documented PI reversal, not a gate pass. Freeze the
  preregistration first. Run block calibration at all seven depths; apply factors only if every
  depth passes; if any depth fails, apply none and report uncalibrated absolute energy. Do not
  claim absolute `J`, `E`, `N*`, or `S(k)` unless all seven pass. The [0.8, 1.4] range is
  unchanged and P0 stays FAIL.
- **Consequences:** P1 can produce the 5 pp non-inferiority result and the savings ratio even
  if the calibration gate fires again. The residual risk is a depth-dependent factor; the
  report must show every measured factor and its pass/fail. The wall meter remains waived
  (D-016) and the raw data remain local-only (D-020) until an external backup is made.

---

## D-023 - D-022 supersede scope clarified

- **Date:** 2026-11-15
- **Status:** accepted
- **Supersedes:** D-018's "the next run must demonstrate … before any P1 work"; D-019's "P1
  stays blocked until `_r3` passes …"; D-021's "P1 is deferred by the PI" and its mandated
  public wording "P1 deferred"; D-020's "revisit the backup before P1" timing condition for
  this run only.
- **Context:** D-022 superseded only the literal "do not start P1" clauses. Four further
  blocking or record clauses remained live and are contradicted by the started P1 run.
- **Decision:** P1 proceeds without the D-018/D-019 pre-P1 demonstrations, as a documented PI
  reversal. The public record changes from "P1 deferred" to "P1 started 2026-11-15; prereg
  frozen at `prereg-freeze-v1`; results pending." The external backup revisit is deferred until
  P1 completes; the raw data remain local-only.
- **Consequences:** The D-018/D-019 P0 findings and the D-021 FAIL remain unchanged. No gate
  threshold changes.

---

## D-024 - P1 complete; the 5 pp static policy claim is not supported

- **Date:** 2026-11-15
- **Status:** accepted
- **Context:** P1 collected 7,000/7,000 rows with 0 invalid. All seven block factors passed the
  fixed [0.8, 1.4] gate (0.8089, 1.2506, 1.2403, 1.3111, 1.2902, 1.2143, 1.0587); the `k=0`
  factor is only 1.1% above the floor. Idle 15.794 W (CV 1.23%); repeat CV median 2.81%, max
  18.44%. The pre-registered primary contrast is `A(4) - A(32) = -4.30 pp`, one-sided 95%
  lower bound **-6.17 pp**, p = 0.2691; savings **58.17%** [56.02, 60.14].
- **Decision:** Mark P1 complete. Report the 5 pp claim as **not supported**: the point
  estimate is inside the margin, but the lower bound is outside it, so non-inferiority is not
  established. The 2 pp claim remains dead. Do not re-threshold the margin or the gates. H1
  and H4 are supported; H3 fails; K3 (P=0.724) and K5 (95% span 4, k=4/8) fail; G1 and G2
  fail; G3 passes.
- **Consequences:** There is no static policy result at either margin. Absolute `J`, `E`, `N*`,
  and `S(k)` are reportable because calibration passed, with the marginal `k=0` factor
  disclosed. P3 adaptive policy is the remaining route to a policy result and must be
  separately preregistered; no adaptive claim exists yet.

---

## D-025 - H7 operationalized as a direction-only contrast before P2 analysis

- **Date:** 2026-11-15
- **Status:** accepted
- **Context:** H7 says the direction of H2 replicates on Qwen2.5-1.5B-Instruct or
  HotpotQA distractor, but the frozen text does not define a decision rule, an error rate,
  or a HotpotQA reference depth. P1 observed `A(4) - A(32) = -4.30 pp`, so "replicates"
  means the same negative sign.
- **Decision:** Record amendment A-001 in `prereg/amendments.md`. H7 is supported when the
  paired mean `A(4) - A(reference)` is negative and its one-sided 95% upper bound is below
  zero; reference is 32 on SQuAD and 10 on HotpotQA distractor. The 5 pp estimate is
  secondary and unpowered on these arms. No margin, gate, or sample size changes.
- **Consequences:** The P2 verdict is fixed before any P2 outcome is read. A positive or
  interval-crossing contrast is a failed replication, not a null result to be re-thresholded.
  H2 and the P1 negative decision are unchanged.

---

## D-026 - HotpotQA frame restricted to questions with 10 paragraphs

- **Date:** 2026-11-15
- **Status:** accepted
- **Context:** HotpotQA distractor dev has 7,405 questions, but 60 provide only 2-9 paragraphs.
  Sampling them would make `k = 10` and the H7 reference depth mean different things per
  question.
- **Decision:** Record amendment A-002. Sample the 500 HotpotQA questions only from the 7,345
  questions with exactly 10 paragraphs, stratified by bridge/comparison. The prepared corpus has
  500 questions and 5,000 whole paragraphs; checksums and split IDs are tracked.
- **Consequences:** The HotpotQA arm uses a uniform 10-paragraph reference. No change to
  `n = 500`, the depth grid, the 4-vs-10 contrast, or any gate. The excluded questions are an
  upstream-data property, not an outcome-based exclusion.

---

## D-027 - External backup created

- **Date:** 2026-11-18
- **Status:** accepted
- **Context:** D-020 deferred the external backup of raw P0/P1/P2 data. The
  release candidate needs a second copy outside the repository.
- **Decision:** Create `G:\energy-optimal-rag-backup\2026-11-18\` with a tracked
  code archive and a raw/processed/analysis archive. Checksums are recorded in
  `docs/OPERATIONS.md`.
- **Consequences:** D-020's single-copy risk is reduced for this release. A
  second-site copy is still pending before the final `v0.2.0` archive.

---

## D-028 - Per-query NVML windows are sequence-dependent; block values bound the saving

- **Date:** 2026-11-19
- **Status:** accepted
- **Context:** A power probe and replay test showed that the 0.3 s per-query
  window measures the previous query's power level at short depths. The
  continuous replay total is within 2% of the constant-depth block sum, so the
  sweep/block gap is an estimator bias, not extra work. See
  `docs/MEASUREMENT.md`.
- **Decision:** Keep every calibration gate unchanged. Report P2 energy as an
  uncalibrated range from the sweep and block estimators. Treat P1's absolute
  `J` as provisional because its `k=0` factor is 1.1% above the floor and the
  same bias is present; the accuracy contrast and qualitative savings stand.
- **Consequences:** No absolute P2 energy claim. HotpotQA savings are reported
  as 23.0-31.4%, not a point. A future estimator must replay the sweep sequence
  or bracket each query with a locally measured floor.

## D-029 - Phase 6 inference repair: cluster interval, token cost, capture denominator

- **Date:** 2026-11-25
- **Status:** accepted
- **Context:** The Q1 audit found four analysis defects that could be fixed on registered
  data: questions were treated as independent although SQuAD shares articles; the power
  calculation's discordance assumption was never reconciled with the observed rate; the
  selected depth was reported without an out-of-sample check; and the P3 capture divided the
  policy saving by the abstention-inclusive gap while labelling it non-abstention.
  Generator: `scripts/21_phase6_inference.py`. Results: `docs/archive/results/PHASE6_RESULTS.md`.
- **Decision:**
  1. Report the accuracy contrast with a **context-clustered** standard error. The design
     effect is 0.98 on 806 clusters, so the conclusion is unchanged, but the clustered
     interval is the reported one.
  2. Report that energy is affine in **prompt tokens** (R2 0.902, BIC 29,290) better than in
     depth (R2 0.888, BIC 30,212), and that the depth coefficient conditional on tokens is
     -0.11 J/passage (SE 0.11). Depth remains the control knob; the physical cost is context
     length.
  3. Fit the affine model on `k >= 1` (`a = 26.90 [25.85, 27.95]`, `b = 2.149
     [2.055, 2.243]`) and report `k=0` as a floor, not a fit point.
  4. Report the **cross-fitted** selection result (all folds select `k=4`; held-out saving
     58.13%, SD 1.96; winner's curse 0.03 pp) alongside K3, which **remains failed** at
     0.7244. The 0.8 threshold is not changed.
  5. Correct the P3 capture to **-9.8% [-22.8, -1.8]** against the matching no-abstention gap
     of 7.21%. The registered -2.46% is retained in the record with a note that it divided by
     the 28.64% abstention-inclusive gap.
  6. Relabel H7 on the Qwen2.5-1.5B arm as **inconclusive** (95% CI [-1.46, +5.46]), not a
     sign reversal, and report the three-reader contrast on the 500 shared question IDs.
- **Consequences:** No gate changes and no new data. Phase 7 still replaces the per-query
  window estimator; Phase 8 still retargets routing to the 22.5% gap against `k=4`. The
  paper's H1 sentence now names tokens, and the abstract must carry that framing at
  submission.

## D-030 - Phase 7 representative block design (1,000 questions per depth)

- **Date:** 2026-11-25
- **Status:** accepted
- **Context:** The first Phase 7 block run (`squad_qwen4b_p7_blocks`) measured 5 blocks x 20
  questions per depth. The energy side passed: block CV 1.8-3.6% at `k >= 4`, affine slope
  2.523 [2.329, 2.717], monotone energy with depth. The savings ratio failed G7 (75.70% vs
  58.17%, 17.5 pp) because the accuracy denominator was 20 questions (SE about 11 pp) with a
  non-monotone `A(k)` (`A(4)=A(8)=0.65`, `A(16)=0.53`) against 0.450/0.467/0.481 on the full
  sample. See `docs/archive/results/PHASE7_RESULTS.md`.
- **Decision:** Run a second block design with 5 blocks x 200 **disjoint** questions per depth
  (1,000 distinct questions per depth; 7,000 measured generations). Block order, cooldown,
  discard rule, estimator, bootstrap, and all gates are unchanged. Logged as
  `prereg/amendments.md` A-003 with `outcome_data_seen: yes`, because the change follows
  inspection of run 1.
- **Consequences:** About 3.5 GPU-h instead of 2. No gate, margin, or threshold changes. Run 1
  stays in the record as the energy-precision result; run 2 becomes the ratio result. Absolute
  `J` remains a range until G7 passes.

## D-031 - Wall meter waived for Phase 7 and after

- **Date:** 2026-11-25
- **Status:** accepted
- **Context:** The Phase 7 prereg (§3) listed a depth-resolved wall-meter cross-check on
  `k in {1,4,32}` with 3 repeats x 100 queries. The meter costs about $25 and has never been
  purchased (D-016 also waived it for P0/P1). The owner has decided not to buy it.
- **Decision:** Waive the wall-meter measurement permanently for this project. The reported
  energy quantity is the **GPU integral from NVML**, not system energy. No `system_J` figure is
  reported, and the budget line for the meter is removed. Logged as `prereg/amendments.md` A-004
  because the frozen prereg listed the measurement.
- **Consequences:** No system-level or wall-validated energy claim, and no total-energy
  comparison against other systems. The paper must say "GPU energy" wherever joules appear and
  must not imply system energy. An energy-venue submission would need a second hardware class
  and a meter, so it is out of scope; the IR/ML venue path is unaffected.

## D-032 - Phase 7 final: the saving is 65%, G7 still fails, and the knee is at k=2

- **Date:** 2026-11-25
- **Status:** accepted
- **Context:** The representative block run (`squad_qwen4b_p7_blocks_full`, 35 blocks x 200
  disjoint questions, 1,000 per depth) completed. It was the design added by A-003 after run 1
  failed G7 on a 20-question accuracy denominator. Results are in `docs/archive/results/PHASE7_RESULTS.md`.
- **Findings:**
  - The saving at `k=4` vs `k=32` is **65.25% [61.27, 69.11]**, down from run 1's inflated
    75.70% and above the P1 sweep's conservative 58.17%.
  - `A(k)` is strictly monotone and reproduces the full P1 sample within 0.9 pp at every depth,
    confirming run 1's anomaly was sampling, not method.
  - Block CV is 1.2-7.0% at all seven depths (H-M2 pass); the affine slope is 2.131
    [2.043, 2.219] J/passage (H-M3 pass).
  - **H-M1 fails**: 7.08 pp from the sweep. Only 1 of 3 registered references agrees at 3 pp.
    Those three references span 10.3 pp on their own, so the tolerance could not be met by any
    pair.
  - `E(k)` is minimised at `k=1` (52.84 J/correct) with `k=2` indistinguishable (53.92), not at
    `k=4` (61.72). Accuracy still rises 3.9 pp from `k=2` to `k=4`, then only 0.6 pp to `k=8`.
- **Decision:**
  1. Report the saving as a **range with the estimator named**: 65.25% [61.27, 69.11] on the block
     estimator, 58.17% on the window; the conservative single claim is "more than 60%".
  2. **G7 remains failed.** Absolute `J` stays a range; no point `E(k)` is a deployment guarantee.
  3. Report the depth result as a **knee at `k=2`**, not an optimum, and not a universal `k*`.
  4. Fix the analysis script to write `analysis/measurement_hardening/<run_id>/` so two runs in
     the record cannot overwrite each other. Run 1 was regenerated and reproduces its committed
     values exactly.
- **Consequences:** The paper's savings sentence changes from a P1 point value to the range form.
  6b energy-language pass inherits the constraint that every joule is GPU energy (D-031). The
  remaining Phase 7 work is the replay set (10 permutation replays) and the session-variance ICC;
  neither can rescue G7 to a pass, but both are reported because the prereg lists them.

## D-033 - Session variance is negligible; the absolute level has a 3-6% occasion offset

- **Date:** 2026-11-26
- **Status:** accepted
- **Context:** The Phase 7 plan requires a three-session variance decomposition on
  `k in {1,4,32}`, `n = 200`, reporting ICC. Two attempts were discarded for harness defects: the
  first measured idle immediately after the previous session's `k=32` block and read 22.61 W
  instead of ~15 W, which alone accounted for the apparent 14% session effect; the second resumed
  the first run's invalid rows. The third run is in the record.
- **Findings:**
  - Between-session CV is 2.4-3.5%, and ICC(1,1) is 0.000 at `k=1`, 0.000 at `k=4`, and 0.076 at
    `k=32`. Harmonising every block to a common idle (14.72 W) leaves the ICC at or near zero.
  - Session variance is therefore negligible with cooldown separation, which localises the 15%
    artifact seen in the continuous replays to **sequence continuity**, not to elapsed time.
  - Idle CV is a usable quality flag: contaminated windows showed 0.208-0.227 against 0.001-0.002
    in clean sessions.
  - Comparing the session run against run 2's replicate 0 (identical 200 questions, identical
    accuracy), the absolute level is **3.3-5.9% lower** in the session run. That offset is not
    explained by idle, question mix, or accuracy.
  - The saving is nevertheless stable: 66.97%, 66.28%, 66.41% across sessions (0.70 pp spread)
    against 65.64% for the same questions in run 2, a 0.92 pp cross-occasion difference.
- **Decision:**
  1. Report session variance as negligible and cite the ICC table.
  2. Report the absolute joule level as a range that additionally carries a measured 3-6%
     between-occasion component. This is a second, independent reason for the existing claim
     boundary, not a new claim.
  3. Report the saving as the reproducible quantity. Ratio invariance to a depth-common offset is
     confirmed empirically at 0.92 pp.
  4. Add a `PROTOCOL` tag to the resume ledger so a corrected measurement method cannot inherit
     rows measured with a broken one. This is the guard for the error that cost two discarded runs.
- **Consequences:** No gate changes; G7 remains failed on replay agreement. The paper gains a
  measured statement about which quantity is reproducible: the ratio is, the level is not.

## D-034 - Phase 8 prereg frozen (prereg-qc-v1); four draft questions resolved

- **Date:** 2026-11-26
- **Status:** accepted
- **Context:** Three subagents prepared Phase 8 in parallel (prereg draft, configs + frames,
  scripts + tests). The draft raised four open questions that had to be resolved before any
  GPU run.
- **Resolutions:**
  1. MiniLM revision recorded as `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`
     (verified in the local HF cache; snapshots dir holds exactly that revision).
  2. DiD bootstrap is independent across retriever arms — the dense frame is disjoint from
     the run-2 BM25 frame by construction, so full pairing is not intended.
  3. TOST equivalence bounds are +-2 pp for accuracy contrasts (dose-curve flatness and
     zero-DiD), matching the 2 pp estimation margin.
  4. Step 1 is paired within question over the same 1,000 qids (shards disjoint across
     replicates, as in run 2); `disjoint` in the config refers to across-replicate sharding.
- **Corrections to the plan:** the "2,250 used / 8,320 fresh" figure double-counts nested
  splits (replication, boundary, context, tax are all subsets of p1_primary; boundary ==
  context as sets). Unique exclusion is 1,200 (p0 200 + p1 1000, disjoint); fresh pool is
  9,370. Frames drawn deterministically (seed 20261115): qc_fresh 1000
  (`79cc63a6…`), qc_distractor 500 (`fd72ca73…`), qc_dense 1000 (`e10eb333…`), mutually
  disjoint. Tracked source `data/splits/qc_frames.json`; regeneration via
  `scripts/32_qc_frames.py`; merged into the local loader splits (untracked).
- **Freeze:** `prereg/qc_prereg.md`, SHA-256 `a501d7e3…` (`prereg/qc_prereg.sha256`), tag
  `prereg-qc-v1` pushed 2026-11-26. Step 1 smoke passed (idle 13.85 W, CV 0.003); smoke
  artifacts and registry row removed.
- **Consequences:** GPU gate for Step 1 is open. Any later change goes in
  `prereg/amendments.md`, never by editing the frozen file. Scripts subagent caught and
  pinned a DiD sign convention (dense degrading less gives negative `Δ`); the prereg formula
  governs.

## D-035 - Step 1 fresh gap: 3.00 pp, position conditions HALTED

- **Date:** 2026-11-26
- **Status:** accepted
- **Context:** First GPU run under `prereg-qc-v1` (`squad_qwen4b_qc_fresh`, 10 blocks,
  5 x 200 disjoint per depth over the same 1,000 fresh qids, `k in {1,4}`, 2,020
  generations, ~36 min). Smoke passed first (idle 13.85 W, CV 0.003).
- **Findings:**
  - `A(1) = 0.389`, `A(4) = 0.455`, oracle `0.485`. **Gap = 3.00 pp [2.00, 4.10]**
    (paired bootstrap, 10,000 resamples). Below the 10% stop threshold, so the
    **distractor position conditions are HALTED**; the 6-dose main curve runs.
  - Saving `k=1` vs `k=4` is **16.90% [-2.24, 32.28]** (cluster bootstrap over 10
    blocks): the interval includes zero. On fresh questions with 10 blocks the energy
    saving is not significant — reported as measured, not as a failure.
  - Reproduction: fresh `A(4) = 0.455` vs run-2 `0.459`; fresh `A(1) = 0.389` vs `0.386`.
    Within 0.4 pp on disjoint question sets: the accuracy level reproduces.
  - Analysis bug caught before reporting: the first version of
    `scripts/33_qc_fresh_analysis.py` resampled the oracle and `k=4` terms
    independently in the gap bootstrap, widening the CI to [-1.30, 7.40] pp. Fixed to a
    single shared resample; CI is now [2.00, 4.10] pp. The script was not yet committed,
    so nothing published the wrong interval.
- **Decision:**
  1. Position conditions (gold at rank 1/8/32) do not run. Step 2 is the 6-dose main
     curve only (~55 min instead of ~1.5 h).
  2. The 16.90% saving with a CI covering zero is reported as-is; it does not gate Step 2.
- **Consequences:** ~40 min of GPU budget returns to reserve. The mechanism test (dose
  trend) is unaffected: it needs an accuracy slope across doses, not oracle headroom.

## D-036 - Step 2 dose curve rises: H-overload REJECTED, mechanism is positional

- **Date:** 2026-11-26
- **Status:** accepted
- **Context:** Distractor dose-response (`squad_qwen4b_qc_distractor`, 6 doses x 500
  questions, gold held first, 120 s cooldowns, ~70 min wall including an Ollama-500
  interruption and resume). Analysis in `analysis/qc_distractor/dose_curve.json`.
- **Findings:**
  - Accuracy by dose: 0.382 / 0.408 / 0.462 / 0.490 / 0.512 / 0.528 — monotone rising,
    +14.6 pp from dose 0 to dose 31.
  - Repeated-measures trend slope is **+3.06 pp per doubling, 95% CI [1.43, 4.69]**
    (per-segment OLS slopes averaged, t at df=3). The CI excludes zero and is positive.
  - **H-overload is rejected**: at fixed gold rank 1, adding distractors does not lower
    accuracy — it raises it. Reader overload by distractors alone is not observed.
  - Energy rises with dose throughout (19.64 to 84.72 J/query), so E(dose) rises: the
    extra accuracy is bought with energy, exactly the knee logic.
- **Interpretation (bounded):** with the gold fixed first, the recall gain dominates and
  the P1 precision collapse does not replicate. P1's negative Q term therefore comes from
  gold displacement to lower ranks, not from the reader choking on distractors per se.
  This is an inference across designs, not a direct test: the position conditions that
  would separate rank from length were halted by the Step 1 stop rule (D-035). Stated as
  a hypothesis for the dense arm, not a claim.
- **Incident:** Ollama returned 500 on the dose-0 block after the 15-minute dose-31 block
  (model had unloaded; server alive). Manual reload verified clean; the `PROTOCOL`-tagged
  resume ledger held 4/6 blocks and the rerun completed the remaining two. Zero measured
  data lost, ~5 min diagnosis.
- **Harness gap:** the runner persisted segment aggregates, not per-question outcomes, so
  the preregistered McNemar is impossible. Substituted segment-paired contrasts (A-005,
  conservative at df=3). Future runners persist per-question outcomes.
- **Decision:** report H-overload as rejected; carry the positional hypothesis into the
  dense DiD interpretation.

## D-037 - Steps 3b/4 complete: knee is reader-side, energy follows tokens

- **Date:** 2026-11-26
- **Status:** accepted
- **Context:** Dense reader run (`squad_qwen4b_qc_dense`, 10 blocks x 200 qids,
  `k in {4,32}`, ~1 h) and padding run (`squad_qwen4b_qc_padding`, 200 fresh qids x
  3 conditions, ~20 min) both complete. Analyses in `analysis/qc_dense/did.json`.
- **Findings (dense DiD):**
  - BM25: R 0.775/0.892, Q 0.592/0.549, A 0.459/0.490. Dense: R 0.711/0.884,
    Q 0.620/0.559, A 0.441/0.494.
  - **DiD = -2.20 pp [-5.40, +1.00]**: includes zero and extends outside the +-2 pp
    TOST band, so neither different nor equivalent — an inconclusive null, reported
    as a finding per the prereg.
  - MiniLM recall is *worse* than BM25 at both depths (0.711 vs 0.775 at k=4), yet
    both arms rise with depth. The knee does not travel with the retriever.
- **Findings (padding):**
  - k4: 0.445, 26.22 J/q. k4-padded (same 4 passages + neutral tokens to k=32
    length): 0.485, **75.93 J/q**. k32: 0.525, 87.22 J/q.
  - Padding recovers 87% of the k=32 energy cost: **energy follows prompt tokens,
    not passage count**. The affine H1 fit is a token cost, hardware-grounded.
  - Accuracy on pad tokens alone rises 4 pp (0.445 to 0.485, n=200, SE ~3.5 pp) —
    borderline, reported without a claim.
- **Interpretation (bounded):** Steps 2, 3b, and 4 converge. Gold-first distractors
  help (+14.6 pp); the knee survives a retriever swap; length alone costs nearly as
  much as real passages. The mechanism is reader-side: the reader handles extra
  context when the gold is present early and pays per token regardless. None of this
  moves the claim boundary — no universal k*, no adaptive claim, GPU energy only.
- **Harness note:** two `.answer`-vs-`gold` column bugs (scripts 36, 37), both caught
  by smoke runs before any full measurement; swept scripts 30-37 clean afterwards.
- **Decision:** Phase 8 measurements complete. G8 is adjudicated in
  `docs/archive/results/PHASE8_RESULTS.md`.

## D-038 - Phase 9 token attribution: J is affine in tokens, not just depth

- **Date:** 2026-11-26
- **Status:** accepted
- **Context:** Phase 9 (roadmap: pick at most one; D3 token attribution chosen, 0 GPU).
  Analysis of the 7,000 P1 requests with the reader's own token counts
  (`scripts/38_qc_token_attribution.py`, CPU only).
- **Findings:**
  - Token model `J = 13.88 + 0.02549*Tpre + 1.135*Tdec`, R2 = **0.9575**, against
    depth model `J = 21.25 + 2.2348k`, R2 = 0.8965.
  - Marginal prefill cost is about **25 mJ/token**; decode about 1.1 J/token.
    Prefill wall time grows 15x across the grid (0.098 to 1.474 s) while decode is
    flat (0.021 to 0.114 s): the grid's energy is prefill-dominated.
  - J-per-prefill-token falls 5.1x across depths, which is expected under an affine
    token model (fixed 13.9 J amortized), not evidence against it.
- **Consequence:** H1 is upgraded from a depth curve to a hardware-grounded token
  cost. The Step 4 padding result (75.93 J/q for length-matched pads) is the
  experimental confirmation of the same model from the other direction: two
  independent paths, one observational and one interventional, agree that energy
  follows prompt tokens. Reported in the paper's measurement section.

## D-039 - Phase 10: release ready, DOI publish blocked on token scopes

- **Date:** 2026-11-26
- **Status:** accepted
- **Context:** All research work P0-P9 is complete and merged. Phase 10 verified
  reproducibility (clean-room: 483 tests pass from `git archive`, `validate` clean,
  token and fresh-gap analyses reproduce exactly), updated the paper (reader-side
  mechanism paragraph with the Phase 6/8 interaction scoped; 30 pages), the web
  frontend data (P7-P9 entries, version 0.3.0-rc1), and built the v0.3.0 archive
  (501 tracked files + 30-page PDF, 10,388,890 bytes, sha256 `b65411ce…68d306`, no
  raw text).
- **Blocked:** publishing the Zenodo deposition. The `.env` `zendo_token` returns
  HTTP 403 "Permission denied" on both deposit-list and deposit-create (probed with
  an immediately-discarded empty draft). This is a scope/account issue: the token
  needs `deposit:write` (and `deposit:actions` for new-version publish), or it
  belongs to an account other than the DOI owner. Only the owner can fix this in
  the Zenodo account.
- **Decision:**
  1. Version metadata bumped to 0.3.0 with date 2026-11-26 (`.zenodo.json`,
     `CITATION.cff`); DOI fields untouched — no DOI is invented.
  2. No `v0.3.0` tag until the DOI is recorded, per `docs/OPERATIONS.md`.
  3. When the token works, one command publishes
     (`scripts` temp `zenodo_publish.py` pattern: newversion on DOI 10.5281/zenodo.24352803
     -> metadata -> upload -> publish), then record the DOI, commit, and tag.
- **Consequences:** the repository is submission-ready except the public archive link.
  CITATION/README still point at the published v0.2.1 record, which is correct until
  v0.3.0 mints.

## D-040 - Router re-opened and resolved as a null (prereg-qc-router-v1)

- **Date:** 2026-11-27
- **Status:** accepted
- **Context:** The Phase 8 router was dropped 2026-11-26 because routing was not the Q1
  argument. The owner then asked to re-open it as a **confirmatory** study using maximum
  reuse without harming validity: train on P1, freeze the threshold on `qc_fresh`, and
  evaluate once on a fresh frame. This reverses the drop; it does not re-threshold any
  earlier gate.
- **Design as frozen:** `prereg/qc_router_prereg.md`, SHA-256 `ba14c2f2…`, tag
  `prereg-qc-router-v1`, pushed before any eval outcome existed. Roles: P1 = train only,
  `qc_fresh` = threshold selection only, `qc_router_eval` = once-only evaluation
  (1,000 fresh qids, sha256 `4c16b6a6…`, disjoint from P0/P1 and all `qc_*` frames).
- **Findings:**
  - Threshold frozen at **0.80** on `qc_fresh` (policy 0.4550 vs static 0.4550).
  - Eval: `A(1) = 0.385`, `A(4) = 0.454`, oracle `{1,4}` gap **3.80 pp [2.70, 5.00]** -
    below the preregistered 10% headroom stop rule, which fired.
  - **Capture 0.54% [-1.99, +3.29]**, accuracy difference **+0.00 pp [-0.30, +0.30]**.
  - Depth histogram: **995 routed to k=4, 5 to k=1**. AUC 0.739 (k=1), 0.664 (k=4).
- **Interpretation:** at the frozen threshold the model almost never believed a question
  was answerable from one passage, so the policy collapsed onto the static baseline and
  reproduced static accuracy and static energy. This is consistent with the Phase 6
  result that BM25 features predict recall `R` and not reader precision `Q`, which is what
  sets the sign of the depth effect.
- **Analysis correction (not a design change):** the first version of
  `scripts/41_qc_router_eval.py` called sklearn `predict_proba` inside each of 10,000
  bootstrap resamples (~20M calls) and consumed 89 minutes of CPU without finishing. It
  was stopped and rewritten to precompute each decision once and resample precomputed
  vectors. Threshold, frames, estimand, and decision rule are unchanged.
- **Decision:** G8-router **fires**. The result is a documented null, reported with its
  MDE and the structural reason, not tuned or dropped.
- **Consequences:** no adaptive-policy claim is made, and the claim boundary is unchanged.
  The router negative now rests on two independent designs (P3 at `n=186`, seven depths;
  this at `n=1000`, `{1,4}`, fixed costs) and two separate fresh samples.

## D-041 - Phase 11-16 authorised; 5pp re-certification is in scope (D-C signed)

- **Date:** 2026-11-29
- **Status:** accepted
- **Context:** `ROADMAP.md` section 8 lists "5 pp re-certification at ~7-16k pairs as the sole
  Q1 bet" as out of scope, on budget and null-risk grounds. The owner has since asked for
  exactly that programme as the Phase 11-16 deliverable. The fresh SQuAD dev pool is also
  smaller than earlier drafts assumed: 4,700 of 10,570 IDs are consumed (1,200 by P0/P1,
  3,500 by the Phase-8 frames), leaving **5,870** never-used IDs.
- **Decision:** Authorise Phase 11-16 as specified in
  [`legacy/docs/archive/plans/2026-11-29-phase11-15.md`](../legacy/docs/archive/plans/2026-11-29-phase11-15.md).
  This supersedes the ROADMAP section 8 line for this programme only. P11 uses the full
  5,870-ID fresh tail; P12 uses 10,500 train IDs; the pooled sensitivity is 16,370 pairs.
  The margin (5 pp), the savings floor (20%), and the alpha (one-sided 0.05) are unchanged.
  P11 and P12 are NEW studies with their own prereg tags, not amendments to
  `prereg-freeze-v1`.
- **Consequences:** The 5 pp claim becomes a three-part report: P1 (n=1,000, failed), P11
  (n=5,870 fresh, 0.44 power at d=-4.30 pp), and the pre-specified inverse-variance
  combination (n=6,870, power 0.51). The pooled sensitivity with train reaches ~0.79 but is
  contamination-gated and cannot overturn G11. Because power is 0.44, the most likely outcome
  remains a third honest negative; the paper's value then rests on the 65.25% block saving,
  the decision framework, and the R x Q mechanism. No absolute J, no N* headline, no wall
  meter, no universal k*.
- **Budget:** cloud spend capped at $48 total (D-D, pending); H200 slice at $0
  (institutional). Laptop GPU-hours are the owner's own hardware.


### D-041 addendum - P11 attempt 1 void; prereg re-frozen before restart

- **Date:** 2026-11-29.
- **Attempt 1:** stopped at 5:20 pm BD with 3,754 sweep rows over 537 questions, before
  the block phase. The sweep was structurally sound, but the block arm was not: depth order
  was fixed ascending instead of randomised as prereg-p11-v1 requires, and the block record
  had no correctness, so the primary E(k)=sum_b J_b/sum_b C_b could not be formed.
- **Evidence:** rows archived at 
uns/squad_qwen4b_p11/aborted/night-1-attempt-1/ with a
  STOPPED.json reason; registry row marked aborted; no session ledger exists because the
  block phase never began.
- **Exposure:** one auditor read accuracy on those 537 questions while checking the scorer
  (A(4)=0.5653, A(32)=0.5877, d=-2.24 pp). No threshold, frame or selection changed in
  response. The reader is deterministic and there was no adaptive training. A-008 records
  the exposure and voids attempt 1.
- **Restart:** owner accepted keeping all 5,870 questions rather than shrinking to 5,333.
  A-008 permits the same ID list despite partial rows. Power stays 0.44 at d=-4.30 pp;
  frame digest stays 541adda9d3310018d8c66e47e3d2aac97a179e56e7758e70828978a658ec5ef5.
- **Prereg:** citation and restart-rule fixes were made before any P11 analysis. SHA-256
  changed from 44a76f7015057ccb8a6d8ca4b91a62f4c16d805dd4db2a799b5fb02e1c1b7b78
  to 11781acd49cbd12b0e39bd995b01d6fe4c6c243c8517f800badc36ea22875200;
  prereg/prereg-p11-v1.sha256 records the new hash. No gate, margin or sample size moved.
- **CI unit:** A-009 declares the 10-query segment as the bootstrap unit inside each
  200-query block. The block ratio is unchanged; only the number of clusters used to form
  the savings interval changes (from 3 whole blocks to 60 segments per depth).


## D-042 - P11B authorised as a new confirmatory study after two aborts

- **Status:** accepted, 2026-11-29.
- **Context:** P11 attempt 1 was stopped before its block phase (3,754 rows,
  537 questions) because the block arm could not form the frozen estimand.
  The restarted P11 night 1 completed 13,699 sweep rows, all seven blocks and
  all repeats, but aborted on post-idle CV 0.416, idle drift 0.114 and k=0
  repeat CV 0.336. All six gated calibration factors passed.
- **Exposure:** the two attempts cover 1,957 unique frame IDs (attempt 1 is a
  subset of night 1); 3,913 remain untouched. One auditor saw accuracy on the
  537-question subset. No threshold, frame or selection changed in response.
- **Decision:** authorise **P11B**, a new confirmatory study under
  prereg/prereg-p11b-v1.md, SHA-256
  `ecddab85764337ad26894059229dbc2e3082e8c6dab39add07c063b64800b93a`.
  Same 5,870-ID frame, same k=4 vs k=32 contrast, same 5 pp margin, same 20%
  floor, same power 0.44, no resize. The study is a replication on a previously
  measured frame, not a never-used claim.
- **Procedural corrections, fixed before new data:** k=0 remains measured but is
  diagnostic-only for the repeat gate; the repeat gate covers k=4 and k=32.
  The workstation is locked and allowed a 30 s settle before pre-idle and
  post-idle. Block calibration, accuracy bound, sample size and savings floor
  are unchanged.
- **Gate:** G11-R (not G11b, which remains the P12 pooled sensitivity). A further
  abort requires another new study tag and owner decision; aborted ledgers are
  never edited and thresholds are never relaxed after outcomes.
- **Reporting:** P1 keeps its verdict; P11 is reported as a metrology abort;
  P11B is the confirmatory replication; P12 remains the train secondary.
- **Budget:** unchanged. Laptop GPU only for P11B energy; cloud/H200 conditions
  remain separate and blocked where unsigned.

---

## D-043 - P11B quiet desktop uses manual-lock attestation

- **Status:** accepted, 2026-11-30, before any P11B outcome data.
- **Decision:** the operator locks the workstation manually before each P11B idle
  window. The runner must not issue an automatic screen-lock command. P11B uses
  `--manual-lock --settle-s 30`; `--lock-screen` is retained only as a mutually
  exclusive alternative and is not the approved path for this programme.
- **Reason:** owner instruction, 2026-11-30: "dont start with lock screen again i
  will do that". Display composition remains controlled because the workstation is
  still locked and settled; only the mechanism changes.
- **Amendment:** `prereg/amendments.md` A-010. The base `prereg-p11b-v1.md` hash
  remains `ecddab85764337ad26894059229dbc2e3082e8c6dab39add07c063b64800b93a`;
  A-010 is the immutable procedural supplement. The amendments file SHA-256 at
  approval is `b69b85c01e60413b341ee9658af9f40bc8258dba4dba5b1fc5711460d7453c38`.
- **Impact:** none on frame, n, depths, estimand, margin, savings floor, power,
  gates, or analysis. Session ledgers record the manual attestation. No P11B data
  existed when this was approved.

---

## D-044 - P11B session 1 terminal abort; study closed

- **Status:** recorded, 2026-11-30. No continuation authorised.
- **Evidence:** `squad_qwen4b_p11b_n1` completed 13,699 valid rows over 1,957
  questions with zero invalid rows, seven 200-question blocks and repeats at
  k=0/4/32. All six gated calibration factors passed.
- **Terminal gates:** idle drift 0.3055 failed `< 0.10`; k=4 repeat CV 1.261399
  failed `≤ 0.15`. Pre-idle CV 0.0083, post-idle CV 0.0073 and k=32 repeat CV
  0.036015 passed.
- **Decision:** P11B is closed as `aborted`. Session 2, session 3 and the G11-R
  analysis were not started. The handoff guard refused to advance and no
  session-2 PID exists.
- **Reporting:** no confirmatory accuracy or energy verdict is claimed. No P11B
  row is pooled with P1 or P11. The terminal evidence is immutable and recorded
  in `docs/P11B_SESSION1_ABORT.md`.
- **Continuation:** requires a new study tag, a new frozen preregistration and an
  owner decision. No gate, threshold, frame or sample-size relaxation is
  permitted.

---

## D-045 - Zero-based replacement study confirmed; hard $8 cloud cap

- **Status:** accepted, 2026-12-01.
- **Decision:** replace the historical laptop study with a zero-based Phase 1–16
  study. The old paper claim is removed from the new paper; old registry rows are
  superseded and remain immutable historical evidence, not reusable inputs.
- **Primary condition:** Vast.ai RTX 3060 12 GB. This is a new hardware and claim
  condition, not the old laptop 6 GB condition.
- **Secondary condition:** RTX 3080 Ti 12 GB for P14. It is same-generation,
  different-tier, not the original 3060 6→12 GB same-family test; it cannot be
  pooled with the 3060 and cannot satisfy the old G14 wording unchanged.
- **Budget:** hard paid Vast.ai cap **$8.00**; H200 is free-but-shared and
  accuracy-only. Execution selected is **Scenario B** (5,000 nested full-grid);
  Scenario A is the fallback only if B cannot be completed inside the cap.
  Scenario B improves stability, not the dev-only ~0.64 statistical power.
- **Models:** Qwen3-8B AWQ primary; Llama 3.1 8B, Qwen3-14B and Gemma 4 12B
  accuracy-only on H200. Qwen3.5-9B community AWQ is not the primary.
- **Host:** live 2026-12-01 default is RTX 3060 12 GB offer 60500163 at
  $0.0516/h, 12 effective CPU cores, 758 GB disk, reliability 0.9903. Budget
  fallback is 59241170 at $0.0681/h, 4 cores, 27 GB disk. No host benchmark is
  needed. Do not launch if the live quote projects above the $8 cap.
- **Hypotheses/gates:** old K3/K5/G1/G2 thresholds are not carried forward. New
  H1–H7 and G11-R/G12/G13/G14/G16 are defined in `UPDATE_PLAN.md`. Only G11-R is
  confirmatory; G13/G14/G16 are descriptive.
- **Resume policy:** recoverable infrastructure failures may resume only with matching
  config/model/prereg/host, an append-only checkpoint and no duplicate `(question_id,k)` row.
  Idle, calibration, repeat, stability, provenance or terminal-row failures abort and are never
  resumed. A session-resume mode and restore tests are prerequisites; the current session script
  refuses an existing raw CSV.
- **Prerequisites:** new master preregistration, P12/P13/P16 preregs, D-F NQ-open,
  H200 environment record, NQ corpus/index hashes and licence, session checkpoint/resume tests,
  and exact new run IDs are still required before data.

## D-046 - P13 is a paired dense-vs-BM25 accuracy 2×2

- **Status:** accepted, 2026-12-01.
- **Decision:** P13 is a paired, accuracy-only 2×2 on the H200: BM25 against
  `BAAI/bge-base-en-v1.5`, k=4/32, on the 1,000 P1 IDs, plus a 200-ID 16k
  context-budget probe. 4,400 rows. No dense energy claim.
- **Reason:** D-045 named "dense" but did not define the encoder, index,
  comparator, row count or prereg, so G13 could not be evaluated. The old
  2,400-row estimate also did not reconcile with 1,000 IDs × three conditions.
- **Constraints:** both retrievers use the same passage pool, 70-word chunks and
  passage IDs; BM25 and dense index SHA-256 values are recorded; the DiD uses a
  paired bootstrap over questions; G13 stays descriptive; P13 has its own
  prereg; old dense rows are not reused.
- **Owner:** Option A approved 2026-12-01.

---

## D-047 - Documentation reset and single legacy quarantine; no merge authorised

- **Status:** accepted, 2026-12-01.
- **Context:** after D-045 the branch still presented historical Study 1 results as current, and
  old outputs, scripts, configs, splits and documents were spread across the root tree. `update`
  is a descendant of `dev`, so a normal merge would propagate any deletion to `dev`/`main`.
- **Decision:** keep all historical material in one tracked `legacy/` tree (analysis, release
  tables, configs, splits, docs, paper draft, one-off scripts, superseded decks) with a path map in
  `legacy/README.md`. Nothing was deleted; only paths changed. Provenance files (`runs/registry.csv`,
  `artifacts/ledger.csv`, `artifacts/claims_evidence.csv`, `data/manifest.json`, `prereg/`,
  `ROADMAP.md` history) are preserved, with path pointers relinked so hashes and values stay valid.
- **Decision:** rewrite `AGENTS.md`, `ROADMAP.md`, `README.md` and the live `docs/` for the
  replacement study. Historical copies of the rewritten docs are kept in `legacy/docs/`. Live
  results are `TBD`; no old number may be presented as a replacement result.
- **Decision:** work stays on `update`. No merge into `dev`/`main` and no release PR is authorised
  without a new explicit owner decision. No force-push without asking.
- **Consequences:** old content is still available after any future merge, but under `legacy/`.
  The live root describes only the zero-based study.

---

## D-048 - H200 environment observed and recorded

- **Status:** recorded, 2026-12-01.
- **Context:** `UPDATE_PLAN.md` §12 requires the H200 driver/CUDA/slice environment to be recorded
  before accuracy-only confirmatory use.
- **Observation:** key-based SSH via the allowed alias `uiu-h200` succeeded. The visible GPU is an
  H200 MIG `1g.18gb` slice; the reported driver is `580.178.04`; CUDA is `13.5`. `/home` reported
  384 GB free of 839 GB. These are environment facts, not experimental results.
- **Decision:** treat this as the recorded H200 condition for accuracy-only work. The 200 GB
  project quota still applies and must be checked with `df -h` / `du -sh` before any download.
  Shared-server joules are never pooled with the RTX 3060 or 3080 Ti results.
- **Limits:** no password login is available for this account; only the key path works. Do not
  change driver, CUDA, clocks, power limits, MIG settings or SSH configuration.

---

## D-049 - D-A resolved: keep the current working title

- **Status:** owner decision, 2026-12-01.
- **Decision:** the replacement paper keeps **Energy-Optimal Retrieval Depth in Retrieval-Augmented
  Generation** as its preregistration title. Final wording may be revisited at P15/G15; this does
  not add a certification or universal-depth claim.
- **Consequence:** the new master preregistration can be frozen with this title. D-A's separate
  P15 verifier-usable release plan remains an open prerequisite in `ROADMAP.md` §4.1.

---

## D-050 - D-F resolved: P16 uses NQ-open

- **Status:** owner decision, 2026-12-01.
- **Decision:** P16's second corpus is **NQ-open**, 1,000 questions, over the fixed 1M-passage
  Wikipedia snapshot. Metric is normalized EM plus token-F1; no magnitude pooling across corpora.
  The index is built once and reused.
- **Consequence:** the P16 preregistration can be frozen. HotpotQA stays the P2a transport check,
  not the second corpus. No plan amendment is needed.

---

## D-051 - Guarded checkpoint/resume implemented and tested

- **Status:** recorded, 2026-12-01.
- **Implementation:** `src/rag_energy/resume.py` writes an atomic, fsynced `checkpoint.json`
  sidecar (last `(question_id,k)`, row count, raw SHA-256, config/model/prereg hash, host ID, git
  commit, nonce digests, resumed marker and disclosed downtime) and refuses a resume on any
  mismatch. `run_depth_sweep` fsyncs the raw append at a fixed interval, refuses duplicate nonces
  and completed rows, and `scripts/45_run_session.py --resume` allows pre-existing session files
  only with a matching checkpoint.
- **Evidence:** 29 new tests (`test_session_checkpoint.py`, `test_resume_integration.py`,
  `test_session_resume.py`), including a restore drill from copied raw+checkpoint into a temporary
  root and registry. Full suite 568 passed; ruff and `cli validate` green.
- **Consequence:** the earlier note in `UPDATE_PLAN.md` §11.2 and D-045 that the session script
  refuses an existing raw CSV is superseded for guarded resumes. Metrology, protocol, model and
  provenance failures still abort with zero retries; the local/NAS copy per checkpoint interval is
  an operator runbook step, not a code feature.

---

## D-052 - Model and engine revisions pinned from read-only metadata

- **Status:** recorded, 2026-12-01.
- **Source:** Hugging Face model API and PyPI metadata read-only; **no weights downloaded**.
- **Pins:** Qwen/Qwen3-8B-AWQ `4da05a8edb55c6046cce958586c33b61da07bb79` (AWQ 4-bit, primary);
  hugging-quants/Meta-Llama-3.1-8B-Instruct-AWQ-INT4
  `db1f81ad4b8c7e39777509fac66c652eb0a52f91`; Qwen/Qwen3-14B-AWQ
  `31c69efc29464b6bb0aee1398b5a7b50a99340c3`; google/gemma-4-12B-it-qat-w4a16-ct
  `1d2c2d7f2466070e69d6fb3fd5ce9a7d75f2f6ee` (QAT W4A16 / compressed-tensors, text-only flags).
  vLLM pinned to `0.34.0`.
- **Still open:** Ollama exact version is recorded at host setup before the pilot. BGE-base was
  subsequently pinned to `a5beb1e3e68b9ab74eb54cfd186867f64f240e1a` from read-only HF metadata and
  recorded in the manifest. No guide or code change was made from these lookups.
- **Storage:** `data/manifest.json` → `replacement_study`. Dev/HotpotQA frame digests are recorded;
  train, pilot, NQ corpus/index hashes remain TBD until those sources are prepared.

---

## D-053 - Audit fixes: kill-gate wording, resume interruption status and G14 label

- **Status:** recorded, 2026-12-01. **Authority:** two independent read-only audits of the resume
  session path and prereg/plan consistency, both completed before any paid session.
- **A-011:** the master prereg's G11b sentence omitted the P12 contamination kill-gate. Amendment
  A-011 in `prereg/amendments.md` governs; the frozen file is not edited. Outcome data seen: **no**.
- **Resume:** an infrastructure interruption after a durable checkpoint keeps the registry status
  `running` and writes ledger status `interrupted`, so a guarded resume is possible. Gate,
  metrology and provenance failures before any checkpoint remain terminal `aborted`. The checkpoint
  `row_count` now counts physical CSV rows, so invalid-row retries do not break a second resume.
- **G14:** the 3080 Ti arm uses a **new descriptive G14 label**, pending owner decision. It is not
  the original 3060-condition G14 and cannot be reported as that gate. P14 stays blocked.
- **Hosts/credit (observation):** the planned offers `60500163` and `59241170` are no longer live;
  live Vast credit is 1.86 USD with credit-only billing. Search for a cheaper suitable offer is
  authorised; no instance has been launched. A host change needs an owner decision and a D-045
  amendment before any spend. A total-cost comparison (GPU, idle storage, bandwidth, network speed)
  is recorded in `docs/CLOUD_OFFERS.md`; the best full-GPU rentable candidate is `61769471` at
  $0.051/h (adjusted $0.055/h), 24 cores, 31.3 GB RAM, 793 GB disk, ~$2.05 for the primary arm.
  Credit now reads 8.86 USD. No host has been selected.
- **Frames:** all question frames are locked under seed 20261201 — dev 10,570, nested 5,000,
  remainder 5,570, HotpotQA 500, SQuAD train 10,500 and pilot 200 (disjoint) from the local full
  train file, and NQ-open 1,000 from the downloaded HF validation parquet. Only qids are committed;
  raw text stays git-ignored. The NQ 1M-passage corpus is fixed from two `facebook/wiki_dpr`
  shards (corpus SHA-256 `de9b28e5…`); its sparse-index digest is defined from corpus hash +
  tokenizer + `rank_bm25 0.2.2` + top-k (`7f4d5d09…`). All frames and corpus/index are pinned.
- **Resume guard extended:** `question_offset`, `limit_questions`, `split_digest` and the idle
  baseline are now in the checkpoint identity; a resume reuses the stored idle baseline. The final
  raw CSV is fsynced before the terminal checkpoint, and the session guard uses the registered run
  ID rather than the config filename.
- **Residual, accepted for this stage:** the block/repeat nonterminal guard still reads the default
  registry path instead of a redirected `--registry`; `run_depth_sweep` checks the redirected
  registry first, so this is defence-in-depth only. The coverage gate (every window cell has exactly
  one valid row) is not yet a separate gate; analysis still filters `valid=1`, so no double count
  occurs. Both are listed in `docs/RISKS.md` and must be resolved before confirmatory analysis.
- **No cloud session has started.** The two post-fix read-only audits completed on 2026-12-02:
  code/data-integrity verdict **SAFE** (576 tests passed, ruff clean, `cli validate` OK, 29 resume
  tests targeted) and documentation/prereg verdict **PASS** (hashes match, ticks honest, no
  fabricated values). Pilot remains blocked only on owner host decision, credit top-up, source
  downloads, BGE pin (now done) and the P14 label.

---

## D-054 - vLLM selected as the single engine; Ollama dropped

- **Status:** owner decision, 2026-12-02.
- **Decision:** the replacement study uses **vLLM 0.34.0** for both the primary batch-1 energy arm
  and the H200 accuracy-only panel. Ollama is not used. The 200-question pilot still verifies
  metrology and fixes the H200 batch size, but no longer selects the engine (A-012).
- **Reason:** owner judged vLLM faster and better suited to both arms. No gate threshold or
  estimand changed; no outcome data had been seen.
- **Setup:** vLLM 0.34.0 is being installed into the project-local venv on the free H200; no paid
  instance has been launched. The primary 3060 image must use the same pinned version.
- **Consequence:** the Ollama-version pin is no longer an open prerequisite. BGE-base revision
  `a5beb1e3…` is pinned in the manifest.

---

## D-055 - Keep waiting for a qualifying on-demand host; no fallback selected

- **Status:** owner decision, 2026-12-02.
- **Context:** Scenario B requires an adjusted primary rate ≤ $0.080/h to stay under the hard $8 cap
  with P14 and the full contingency (`docs/CLOUD_OFFERS.md`). The live full-GPU, display-inactive
  market is $0.12–$0.13/h, so renting now would project $7.63–$10.11.
- **Decision:** **keep waiting only**. Do not rent a host above the threshold, do not switch to
  Scenario A, do not cancel P14, and do not use spot. A 10-minute background offer watcher remains
  active. No paid instance has been created and no cloud spend has occurred.
- **Consequence:** paid work stays blocked until a full-GPU, display-inactive, rentable on-demand
  offer with adjusted rate ≤ $0.080/h is observed and the owner signs a D-045 host amendment.
  Free H200 setup and CPU-only preparation continue in parallel.

---

## D-056 - H200 readiness fixes and P2 prereg coverage

- **Status:** recorded, 2026-12-02.
- **Evidence:** a read-only H200 audit confirmed the MIG `1g.18gb` slice, driver `580.178.04`, CUDA
  toolkit 13.5 (driver-visible runtime 13.0), vLLM 0.34.0, all five pinned model revisions, synced
  data and 394 GB free / 83.5 GB of 200 GB user quota used. Hardware and storage are ready.
- **Fixes:** `VLLMReader` now requires a pinned 40-hex revision, asserts vLLM 0.34.0 at load, disables
  thinking in the chat template, and `runner._default_reader` dispatches `backend="vllm"`. Base
  config and the stale plan wording were updated to D-054. Added `prereg-p2-v1.md` (frozen, hashed)
  for P2a/P2b and 12 H200 accuracy-only run configs totalling 101,820 rows.
- **Open before H200 rows:** P0 must fix H200 batch values; P12b/P12d/P13 subset IDs and P13 BM25/dense
  index hashes remain TBD; CPU RAM still unverified. No GPU job has run.
- **Verification:** 603 tests passed, `ruff check`/`format` clean, `cli validate` OK on 14 configs,
  all six replacement prereg hashes match, all live links resolve.

---

## D-057 - D-045 host amendment: offer 61470168 accepted

- **Status:** accepted by owner, 2026-12-02.
- **Context:** planned offers `60500163` and `59241170` are dead. D-055 required an adjusted primary
  rate ≤ $0.080/h. The active watcher found offer `61470168`, the first qualifying full-GPU,
  display-inactive RTX 3060 12 GB condition.
- **Decision:** replace the dead default host with **offer `61470168`** for the primary energy arm.
  Recorded parameters: `gpu_frac=1`, 12,288 MB VRAM, display inactive, `dph_total=$0.0679/h`,
  `dph_total_adj=$0.0693/h`, Celeron G5905 @3.5 GHz with **2 effective cores**, 23,864 MB CPU RAM,
  673 GB disk @423 MB/s, 851/491 Mbps network at $1.20/TB, idle storage $0.00119/h, reliability
  0.9897, CUDA 13.3, driver 610.57.04. Projected whole-study cost **$5.78–$7.61**, inside the hard
  $8 cap.
- **Accepted risk:** the 2-core CPU may throttle BM25 retrieval, vLLM tokenization and NVML sampling;
  the owner accepted it knowingly. A CPU/metrology smoke with a temporary registry must pass before
  any full paid session; if it fails, stop and report rather than widening a gate.
- **Limits:** no other D-045 term changes — 5 pp margin, 20 % floor, 120 s cooldown, batch-1 vLLM
  0.34.0, exact new run IDs and Scenario B remain fixed. No H200 energy claim and no spot market.
- **Prerequisites still open:** provision the host, pinned model download with the supplied HF_TOKEN,
  smoke, and the usual two-audit/preflight gates before the 200-question P0 pilot.

---

## D-058 - D-057 superseded: wait for a 6-core qualifying host

- **Status:** owner decision, 2026-12-02. **Supersedes D-057.**
- **Context:** after D-057 the owner judged 2 effective cores too few for BM25 retrieval, vLLM
  tokenization and NVML sampling inside the measured system. No full-GPU RTX 3060 12 GB offer with
  ≥6 effective cores exists at adjusted ≤ $0.080/h with display inactive; the cheapest 6-core
  alternative (`63081652`, $0.090/h) projects $6.46–$8.51, breaching the hard cap at the upper end.
- **Decision:** do **not** provision `61470168` or any other host below 6 effective cores. Keep the
  background watcher active with filters: full GPU (`gpu_frac=1`), rentable, display inactive,
  adjusted rate ≤ $0.080/h, **≥6 effective cores**. Paid work stays blocked until such an offer is
  found and a new D-045 amendment is signed.
- **Consequences:** D-057 is void for execution; no Vast instance has been created and no spend has
  occurred. Scenario B, the $8 cap, 5 pp margin, 20 % floor, 120 s cooldown and batch-1 vLLM 0.34.0
  are unchanged. Free H200 preparation continues in parallel.

---

## D-059 - Tighten the watcher ceiling to $0.07/h overall

- **Status:** owner instruction, 2026-12-02.
- **Decision:** the active watcher now requires adjusted rate **≤ $0.070/h** *and* overall effective
  rate (adjusted rate plus storage/bandwidth spread over 35.75 active hours) **≤ $0.070/h**, in
  addition to D-058's full-GPU, display-inactive, rentable and ≥6-effective-core filters. $0.080/h
  remains the absolute hard ceiling; $0.070/h is the new search target.
- **Observation:** the first run with the tightened filter found **zero qualifying offers**. Closest
  was `63559320` (RTX 3060, but display-active, 4 cores, adjusted $0.1185/h, effective $0.1657/h).
- **Consequence:** paid work remains blocked. No instance created, no spend. Scenario B, $8 cap,
  5 pp, 20 %, 120 s cooldown and vLLM 0.34.0 are unchanged.

---

## D-060 - H200 batch sizes fixed before data; P2 prereg tag corrected

- **Status:** recorded, 2026-12-02. **Authority:** owner instruction to continue free H200 work.
- **Decision:** H200 batch sizes are fixed from `UPDATE_PLAN.md` §3 before any H200 row (A-013):
  P2a 16, P2b Llama8B 16 / Qwen14B 8 / Gemma12B 8, Qwen8B primary 16, P13 probes 1. A free
  H200 200-question smoke verifies throughput and memory but cannot reopen the choice. The paid
  P0 pilot still verifies primary metrology.
- **Decision:** P2a/P2b run configs now declare `prereg-p2-v1` rather than the master prereg, so the
  witness check matches the phase prereg that actually governs them.
- **Consequence:** free H200 overnight accuracy work may proceed after the smoke and the usual
  provenance checks. No energy claim from H200; no change to the primary host search under D-059.
