# Decision Log — quick index

**Rule:** decisions are immutable. New decisions append here; reversals are new entries.
Full original text for every entry is preserved in
[`legacy/docs/DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md).

## Current programme — replacement study (D-045 to D-075)

These govern the zero-based study. `UPDATE_PLAN.md` is the authoritative plan.

### D-045 — Zero-based replacement study confirmed; hard $8 cloud cap

- **Date:** 2026-12-01 · **Status:** accepted, 2026-12-01.
- **Decision:** replace the historical laptop study with a zero-based Phase 1–16 study. The old paper claim is removed from the new paper; old registry rows are superseded and remain immutable historical evidence, not reusable inputs.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-045)

### D-046 — P13 is a paired dense-vs-BM25 accuracy 2×2

- **Date:** 2026-12-01 · **Status:** accepted, 2026-12-01.
- **Decision:** P13 is a paired, accuracy-only 2×2 on the H200: BM25 against `BAAI/bge-base-en-v1.5`, k=4/32, on the 1,000 P1 IDs, plus a 200-ID 16k context-budget probe. 4,400 rows. No dense energy claim.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-046)

### D-047 — Documentation reset and single legacy quarantine; no merge authorised

- **Date:** 2026-12-01 · **Status:** accepted, 2026-12-01.
- **Decision:** keep all historical material in one tracked `legacy/` tree (analysis, release tables, configs, splits, docs, paper draft, one-off scripts, superseded decks) with a path map in `legacy/README.md`. Nothing was deleted; only paths changed. Provenance files (`runs/registry.csv`, `artifacts/ledger.csv`, …
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-047)

### D-048 — H200 environment observed and recorded

- **Date:** 2026-12-01 · **Status:** recorded, 2026-12-01.
- **Decision:** treat this as the recorded H200 condition for accuracy-only work. The 200 GB project quota still applies and must be checked with `df -h` / `du -sh` before any download. Shared-server joules are never pooled with the RTX 3060 or 3080 Ti results.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-048)

### D-049 — D-A resolved: keep the current working title

- **Date:** 2026-12-01 · **Status:** owner decision, 2026-12-01.
- **Decision:** the replacement paper keeps **Energy-Optimal Retrieval Depth in Retrieval-Augmented Generation** as its preregistration title. Final wording may be revisited at P15/G15; this does not add a certification or universal-depth claim.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-049)

### D-050 — D-F resolved: P16 uses NQ-open

- **Date:** 2026-12-01 · **Status:** owner decision, 2026-12-01.
- **Decision:** P16's second corpus is **NQ-open**, 1,000 questions, over the fixed 1M-passage Wikipedia snapshot. Metric is normalized EM plus token-F1; no magnitude pooling across corpora. The index is built once and reused.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-050)

### D-051 — Guarded checkpoint/resume implemented and tested

- **Date:** 2026-12-01 · **Status:** recorded, 2026-12-01.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-051)

### D-052 — Model and engine revisions pinned from read-only metadata

- **Date:** 2026-12-01 · **Status:** recorded, 2026-12-01.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-052)

### D-053 — Audit fixes: kill-gate wording, resume interruption status and G14 label

- **Date:** 2026-12-01 · **Status:** recorded, 2026-12-01. **Authority:** two independent read-only audits of the resume
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-053)

### D-054 — vLLM selected as the single engine; Ollama dropped

- **Date:** 2026-12-02 · **Status:** owner decision, 2026-12-02.
- **Decision:** the replacement study uses **vLLM 0.34.0** for both the primary batch-1 energy arm and the H200 accuracy-only panel. Ollama is not used. The 200-question pilot still verifies metrology and fixes the H200 batch size, but no longer selects the engine (A-012).
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-054)

### D-055 — Keep waiting for a qualifying on-demand host; no fallback selected

- **Date:** 2026-12-02 · **Status:** owner decision, 2026-12-02.
- **Decision:** **keep waiting only**. Do not rent a host above the threshold, do not switch to Scenario A, do not cancel P14, and do not use spot. A 10-minute background offer watcher remains active. No paid instance has been created and no cloud spend has occurred.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-055)

### D-060 - H200 batch sizes fixed before data; P2 prereg tag corrected
- **Date:** 2026-12-02 · **Status:** recorded.
- **Decision:** batch sizes fixed from plan §3 before any H200 row (A-013); free 200-question smoke verifies only. P2 configs now declare `prereg-p2-v1`. No H200 energy claim.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-060)

### D-061 - Watcher threshold raised to $0.080/h adjusted and overall
- **Date:** 2026-12-02 · **Status:** owner instruction; supersedes D-059's $0.070/h watcher target.
- **Decision:** because no offer has qualified under the $0.070/h filter, the watcher now accepts adjusted <= $0.080/h AND overall effective <= $0.080/h, while retaining full GPU, display-inactive and >=6 effective cores. $0.080/h is the absolute ceiling from D-058, not a new hard cap. The $8.00 hard cap (D-045), all gates, Scenario B, no-spot and no-P14-cancellation decisions are unchanged. No host is selected and no instance is launched by this decision; an owner-signed D-045 amendment is still required before any paid session.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-061)

### D-062 - Prepared D-045 host amendment criteria (NOT signed; no launch authorised)
- **Date:** 2026-12-02 · **Status:** prepared at owner request, **unsigned**. Owner chose "prepare amendment + preflight, ask before launch"; this entry does **not** authorise any spend.
- **Decision (proposed):** the replacement RTX 3060 primary host must satisfy, both at quote time and at launch: full GPU (`gpu_frac=1`), RTX 3060 12 GB, display-inactive, >=6 effective cores, adjusted <= $0.080/h **and** overall effective <= $0.080/h, SSD-backed disk (`disk_bw >= 400 MB/s`, no HDD), download bandwidth >= 300 Mbps and upload >= 100 Mbps, bandwidth cost <= $5/TB, and a whole-study projection inside the D-045 $8.00 hard cap. No specific offer is named and no instance may be created until the owner signs an amendment naming that offer and the cost. Stopping a rented instance does not make it free (storage continues to accrue) and must not be used as a cost-saving device.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-062)

### D-063 - Owner standing authority to rent the first qualifying host
- **Date:** 2026-12-02 · **Status:** owner instruction, supersedes D-062's "no launch until signature" clause.
- **Decision:** when an offer satisfies every D-062 acceptance check (full RTX 3060 12 GB, display-inactive, >=6 effective cores, adjusted and overall effective <= $0.080/h, SSD disk_bw >= 400 MB/s, net >= 300/100 Mbps, bandwidth <= $5/TB, whole study <= $8.00), create **one on-demand instance immediately** so the offer is not lost, then stop it ("make inactive") as the owner requested. Launch recipe: `vastai create instance <offer_id> --template_hash b9d6062ea27883a92a4c395ac368c4f4 --disk 120 --ssh --label energy-optimal-rag-primary --cancel-unavail` (NVIDIA CUDA/CuDNN dev base, no bid/spot). Immediately run `vastai stop instance <instance_id>` and report the instance ID, specs and projected total. The owner will direct all subsequent work. Stopping does **not** make the host free: creation is billed and stopped storage accrues; a stopped host may also be reallocated. No other D-045 term, gate, cap or prereg changes. No instance has been created yet because no offer currently qualifies.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-063)

### D-064 - First rented host destroyed; D-063 launch recipe corrected
- **Date:** 2026-12-02 · **Status:** owner decision, recorded; supersedes the `--disk 120` part of D-063.
- **Decision:** instance `63728659` (offer `51072719`) was created under D-063 and stopped immediately, but its actual `dph_total` was **$0.1089/h**, not the qualified $0.0717/h: `--disk 120` created a separate 120 GB volume at $0.0422/h instead of using the offer's bundled 619 GB disk at $0.0018/h. The whole-study projection rose to **$6.92–$9.16**, above the $8.00 hard cap. The owner chose to destroy it; `vastai destroy instance 63728659 -y` completed and `vastai show instances --raw` now returns 0. The host was aborted before any GPU job, install, weight download or raw row; no run ID and no registry row were created. Any small creation/storage charge is disclosed as a negative result, not a claim. **Corrected launch recipe:** do not pass `--disk`; use the offer's bundled disk so the quoted rate applies. Every future launch must re-qualify at quote time with the corrected command.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-064)

### D-065 - Actual hourly rate ceiling confirmed at $0.080/h
- **Date:** 2026-12-02 · **Status:** owner decision, recorded.
- **Decision:** the ceiling applies to the **actual `dph_total` of the created instance**, not only the offer's quoted adjusted rate. Launch rule: actual `dph_total <= $0.080/h`, which keeps Scenario B within the D-045 $8.00 hard cap (30.5–41 h → $6.04–$7.98). The owner's $0.090/h "absolute maximum" is **not** adopted, because at 41 h it projects $6.35–$8.39 and breaks the $8 cap. After every `create instance`, read back `dph_total`; if it exceeds $0.080/h for any reason (disk override, storage, fees), destroy the instance immediately with `vastai destroy instance <id> -y --raw` and report it as a failed launch. Never keep an over-ceiling instance. No other D-045 term, gate, cap or prereg changes.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-065)

### D-066 - P13 prerequisites frozen before data (A-014)
- **Date:** 2026-12-03 · **Status:** recorded, pre-data.
- **Decision:** P13's index-pins gate is made verifiable and its probe frame is frozen before any P13 row. `src/rag_energy/retrieval/digest.py` defines the canonical SHA-256 over deterministic index inputs; `verify_index_pins` runs in the accuracy runner before any run directory or registry write. The BM25/dense/probe config pins and `data/manifest.json` are re-computed from the frozen 45,651-passage corpus. The 200 longest-prompt P1 IDs are frozen in `data/splits/replacement_h200_subsets.json` as `p13_longest_prompt_ids` (digest `e8fafac2…`), selected by k=32 prompt-token count with a fixed nonce, the frozen BM25 index and the Qwen3-8B chat template; the two probe configs are frozen and re-added to the H200 queue, as is the dense arm with a locally staged BGE-base encoder (`--encoder-dir`, CLS pooling, no download). A-014 records the amendment with `outcome_data_seen=no`. No P13 row, hypothesis, gate threshold, margin, sample size or energy claim changed.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-066)

### D-067 - P12b unblocked: frozen frame and two order seeds
- **Date:** 2026-12-03 · **Status:** recorded, pre-data.
- **Decision:** P12b now uses the frozen `p12b_train_ids` frame (500 IDs, digest `461f08…`) and two pre-fixed order seeds, `20261201` and `20261202`, each in its own config with 1,000 rows (`h200_p12b_seeds_qwen8b_v1`, `h200_p12b_seeds2_qwen8b_v1`), preserving the preregistered 2,000 rows. A-015 records the amendment with `outcome_data_seen=no`. The first P12b launch failed before any row because the H200 copy of `retrieval/index.py` was stale and the config still declared `TBD` frame/seed; both were corrected and the phase restarted from zero rows with no registry row and no raw CSV from the failed attempt. No gate, margin, frame or hardware condition changed.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-067)

### D-068 - Frozen frames made loadable: plain JSON sources and P12d pin
- **Date:** 2026-12-03 · **Status:** recorded, pre-data.
- **Decision:** `frame.source` in six H200 configs (`p12b` ×2, `p13` bm25/dense, `p13` probes ×2) carried a `(split)` suffix; `runner_accuracy._load_frame` requires a plain `data/splits/replacement_*.json` path, so those phases aborted before any row. All six now use the plain path. P12d's already-frozen `p12d_train_k0_ids` frame (1,000 IDs, digest `a8727917…`) is pinned in its config, replacing TBD. A regression test now asserts every H200 config source is a plain replacement JSON path. Three failed P12b launch attempts left no rows and no registry row; none was resumed. No frame, gate, margin, hypothesis or hardware condition changed.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-068)

### D-069 - Train-frame dispatch fixed for P12b/P12d
- **Date:** 2026-12-03 · **Status:** recorded, pre-data.
- **Decision:** `SQUAD_TRAIN_SPLITS` now includes `p12b_train_ids` and `p12d_train_k0_ids`, so those frozen train frames load `squad_train_questions.parquet` rather than the dev parquet. Three earlier P12b launches aborted before any row (stale H200 `index.py`, unsplit order-seed config, then non-plain frame source, then dev/train dispatch); none produced a row or registry row, and none was resumed. A regression test asserts every `population="train"` config uses a dispatch-listed `id_split`. P12b is now running from zero rows with registry status `running` and no traceback. No frame, gate, margin, hypothesis or hardware condition changed.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-069)

### D-070 - Full H200 chain preflight added; P13 pin gate scoped correctly
- **Date:** 2026-12-03 · **Status:** recorded, pre-data.
- **Decision:** `tests/test_h200_chain_preflight.py` now starts every queued phase (P12b both seeds, P12d, P13 BM25/dense/probes) with a two-question fake-reader sweep into temporary registry/out roots, and statically checks P16's frame, corpus and passage count. This catches frame-source, train/dev dispatch, pin, prereg and manifest failures before the chain reaches a phase. The index-pin gate is scoped to `phase="P13"` only: P16's index digest uses the documented NQ definition and must not be verified with the P13 canonical form. All 648 tests pass, ruff is clean, and `cli validate` is OK. No frame, gate, margin, hypothesis or hardware condition changed.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-070)

### D-071 - P13 dense: bounded BGE encoder batches
- **Date:** 2026-12-03 · **Status:** recorded, pre-data.
- **Decision:** four P13 dense launches died before any row and without a Python traceback. Root cause: `DenseIndex.from_corpus` called the BGE encoder with all 45,651 passages in one batch; the CPU attention allocation was OOM-killed. `retrieval/encoder.py` now encodes in deterministic 32-text chunks (`ENCODE_BATCH_SIZE`, `chunked()`). `retrieval/dense.py` was also synced to the H200 (it had never been copied). A first attempt also moved the CPU index build ahead of vLLM; that was reverted because importing torch/transformers before vLLM initialises CUDA in the parent and the vLLM engine core then fails with `cudaErrorInitializationError`. The original load order is restored. Regression tests cover chunking order and size; 651 tests pass, ruff is clean. No frame, gate, margin, hypothesis, pin or hardware condition changed. No failed launch produced a row or registry row; none was resumed.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-071)

### D-072 - Downloaded H200 results fail correctness verification; no paper result
- **Date:** 2026-12-03 · **Status:** recorded, post-data; negative finding.
- **Decision:** all 13 H200 run directories and the authoritative registry were downloaded locally. All 40 downloaded files are byte-identical to the host, and row counts, registry rows, raw/checkpoint hashes, config hashes at the producing commit, prereg hashes and duplicate keys verify. The results are nevertheless **not analyzable**: 58,540 Qwen3-8B-AWQ/Qwen3-14B-AWQ predictions contain an unclosed `<think>` block with no `</think>` and score `correct_em=0` under the frozen scoring rule; `max_tokens=24` truncated before an answer. P16 additionally has 998 `reader_error` rows (empty prediction); three other runs have one each. No post-hoc tag stripping or re-scoring is permitted after outcomes were seen. A fix requires a new amendment/prereg, new run IDs and an owner decision. The premature roadmap ticks for P2b/P12/P13/P16 are withdrawn and no analysis or paper result is claimed from these rows. Evidence: `writing-support/H200_VERIFICATION.md`.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-072)

### D-073 - Corrected H200 Qwen rerun prepared, not launched
- **Date:** 2026-12-03 · **Status:** recorded, post-data; owner launch decision pending.
- **Decision:** a read-only tokenizer check on the H200 host showed that `chat_template_kwargs={"enable_thinking": False}` is ignored by the pinned Qwen3 tokenizer, while passing `enable_thinking=False` directly produces the template's empty `<think>` block before the answer. `VLLMReader.generate` now uses the direct keyword; a regression test failed before and passes after. Under A-016 and the new `h200-rerun-v1` preregistration (SHA-256 `85c54767…`), 11 new configs/run IDs are prepared for the affected Qwen3-8B and Qwen3-14B phases (59,540 rows); the two unaffected Llama/Gemma P2b runs (42,280 rows) are retained. Frames, digests, k grids, seeds, scoring, gates, margins and hardware are unchanged. The invalid `h200_...` rows are not reused or re-scored. Full suite is green and `cli validate` passes. No GPU job has been started, no H200 data have been collected under the new tag, and no cloud instance exists. Owner must approve or narrow this rerun before launch.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-073)

### D-074 - Owner override rents offer 63551599 above the frozen ceiling
- **Date:** 2026-12-03 17:29 BD · **Status:** owner instruction, single-instance scope.
- **Decision:** the owner explicitly overrode the adjusted/effective $0.080/h ceiling (D-061/D-062/D-065) and the $8 whole-study cap (D-045) for **offer 63551599 only**. The quoted record is `dph_total=$0.09472/h`, `dph_total_adj=$0.09635/h`, effective `$0.0986/h`, upload `$5.33/TB`, and whole-study projection `$6.62–$8.73`; it therefore fails the standing filter. The override authorises one `create instance` using the D-064 corrected recipe (no `--disk`) and a read-back of actual `dph_total`. D-065's automatic-destroy rule is suspended for this instance only because the owner accepted the above-ceiling quote. No GPU job, install, download or restart is authorised; the instance is to be stopped after verification unless the owner directs otherwise. This is not a change to the watcher filter or to the standing cap for any future offer.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-074)

### D-075 - Setup authorised; instance recreated with extra disk
- **Date:** 2026-12-03 17:34 BD · **Status:** owner instruction, single-instance scope.
- **Decision:** the owner authorised (1) starting and setting up instance `63871831` — SSH, project checkout, vLLM `0.34.0`, pinned Qwen3-8B-AWQ weights and data preparation — superseding the "no restart/install/download" clause of D-074/A-017 for this host, and (2) destroying `63871831` and recreating offer `63551599` with `--disk 120` because the D-064 no-disk recipe provided only a 10 GB root volume with no mounted extra volume. The extra storage charge is accepted under the D-074 single-offer override; a fresh instance ID and a fresh `dph_total` read-back are required. No confirmatory sweep, pilot, block session or analysis may run: AGENTS.md §13 preflight is not satisfied (no valid primary H200 rows, no qualifying priced offer, no P0/P1 data). The watcher filter and standing $0.080/h/$8 caps remain unchanged for future offers.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-075)

### D-059 - Tighten watcher ceiling to $0.07/h overall
- **Date:** 2026-12-02 · **Status:** owner instruction.
- **Decision:** watcher requires adjusted <= $0.070/h AND overall effective <= $0.070/h, plus full GPU, display-inactive and >=6 cores. $0.080/h remains absolute ceiling. First run found zero qualifying offers; no instance or spend.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-059)

### D-058 - D-057 superseded: wait for a 6-core qualifying host
- **Date:** 2026-12-02 · **Status:** owner decision, supersedes D-057.
- **Decision:** do not provision 61470168 (2 cores). Watcher now requires full GPU, display-inactive, adjusted <= $0.080/h and >=6 effective cores. No 6-core offer currently qualifies. No instance created and no spend.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-058)

### D-057 - D-045 host amendment: offer 61470168 accepted (superseded by D-058)
- **Date:** 2026-12-02 · **Status:** accepted by owner, 2026-12-02.
- **Decision:** full RTX 3060 12 GB, display-inactive, adjusted **$0.0693/h**, 2-core Celeron, 23.3 GB RAM, 673 GB disk, 851/491 Mbps. Whole study **$5.78–$7.61**. 2-core CPU risk accepted; smoke with a temporary registry required first. All other D-045 terms unchanged.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-057)

### D-056 - H200 readiness fixes and P2 prereg coverage

- **Date:** 2026-12-02 · **Status:** recorded, 2026-12-02.
- Full text: [`DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md) (D-056)

## Historical Study 1 — immutable, excluded from the replacement analysis

| ID | Date | Decision |
|---|---|---|
| D-001 | 2026-11-09 | Repository name is `energy-optimal-rag` |
| D-002 | 2026-11-09 | All project storage stays on `E:` |
| D-003 | 2026-11-09 | The static 2 pp claim is dead |
| D-004 | 2026-11-09 | 5 pp non-inferiority is the primary decision |
| D-005 | 2026-11-09 | Compute is local-only |
| D-006 | 2026-11-09 | No raw data, model weights, or secrets in the repository |
| D-007 | 2026-11-09 | The 78.8% oracle gain is an upper bound, not a result |
| D-008 | 2026-11-09 | `prereg-freeze-v1` precedes the P1 confirmatory analysis |
| D-009 | 2026-11-11 | One analysis population and failure rule |
| D-010 | 2026-11-11 | 5 pp pilot is a signal, not a certification |
| D-011 | 2026-11-11 | Pilot evidence is transcribed, not reproducible in-repo |
| D-012 | 2026-11-14 | Third reader is exploratory; H7/G5 stay fixed |
| D-013 | 2026-11-14 | Boundary context fix and diagnostic context probe |
| D-014 | 2026-11-15 | P0 gates on J anchors and the affine fit |
| D-015 | 2026-11-15 | Sampling frame and tracked SQuAD ID splits |
| D-016 | 2026-11-15 | Wall-meter cross-check waived for P0/P1 |
| D-017 | 2026-11-15 | Local harness uses the existing Python 3.12 Anaconda base |
| D-018 | 2026-11-15 | P0 golden harness check failed; P1 is blocked |
| D-019 | 2026-11-15 | P0 measurement protocol revision for the clean `_r3` rerun |
| D-020 | 2026-11-15 | External P0 backup deferred; raw data is local-only |
| D-021 | 2026-11-15 | P0 `_r3` failed block calibration; P1 is deferred |
| D-022 | 2026-11-15 | P1 starts on PI authority after the P0 calibration failure |
| D-023 | 2026-11-15 | D-022 supersede scope clarified |
| D-024 | 2026-11-15 | P1 complete; the 5 pp static policy claim is not supported |
| D-025 | 2026-11-15 | H7 operationalized as a direction-only contrast before P2 analysis |
| D-026 | 2026-11-15 | HotpotQA frame restricted to questions with 10 paragraphs |
| D-027 | 2026-11-18 | External backup created |
| D-028 | 2026-11-19 | Per-query NVML windows are sequence-dependent; block values bound the saving |
| D-029 | 2026-11-25 | Phase 6 inference repair: cluster interval, token cost, capture denominator |
| D-030 | 2026-11-25 | Phase 7 representative block design (1,000 questions per depth) |
| D-031 | 2026-11-25 | Wall meter waived for Phase 7 and after |
| D-032 | 2026-11-25 | Phase 7 final: the saving is 65%, G7 still fails, and the knee is at k=2 |
| D-033 | 2026-11-26 | Session variance is negligible; the absolute level has a 3-6% occasion offset |
| D-034 | 2026-11-26 | Phase 8 prereg frozen (prereg-qc-v1); four draft questions resolved |
| D-035 | 2026-11-26 | Step 1 fresh gap: 3.00 pp, position conditions HALTED |
| D-036 | 2026-11-26 | Step 2 dose curve rises: H-overload REJECTED, mechanism is positional |
| D-037 | 2026-11-26 | Steps 3b/4 complete: knee is reader-side, energy follows tokens |
| D-038 | 2026-11-26 | Phase 9 token attribution: J is affine in tokens, not just depth |
| D-039 | 2026-11-26 | Phase 10: release ready, DOI publish blocked on token scopes |
| D-040 | 2026-11-27 | Router re-opened and resolved as a null (prereg-qc-router-v1) |
| D-041 | 2026-11-29 | Phase 11-16 authorised; 5pp re-certification is in scope (D-C signed) |
| D-042 | 2026-11-29 | P11B authorised as a new confirmatory study after two aborts |
| D-043 | 2026-11-30 | P11B quiet desktop uses manual-lock attestation |
| D-044 | 2026-11-30 | P11B session 1 terminal abort; study closed |

Historical decisions D-001–D-044 describe the closed laptop study and its gates. Do not
reuse their rows, thresholds or results. For full text, see the legacy history link above.
