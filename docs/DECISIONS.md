# Decision Log — quick index

**Rule:** decisions are immutable; reversals are new entries. This file is a compact index only.
Full original text for every entry is in
[`legacy/docs/DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md).
`UPDATE_PLAN.md` remains the authoritative plan.

## Current programme — replacement study (D-045 to D-075)

| ID | Date | Decision |
|---|---|---|
| D-045 | 2026-12-01 | Zero-based Phase 1–16 replacement study; hard $8 cloud cap; old rows historical only. |
| D-046 | 2026-12-01 | P13 is H200 paired BM25-vs-dense 2×2 plus 200-ID 16k probe, 4,400 rows, no energy claim. |
| D-047 | 2026-12-01 | Documentation reset; all Study 1 material quarantined in `legacy/`; no merge to `dev`/`main`. |
| D-048 | 2026-12-01 | H200 `1g.18gb` environment recorded; 200 GB quota; joules never pooled with 3060/3080 Ti. |
| D-049 | 2026-12-01 | Keep working title *Energy-Optimal Retrieval Depth in Retrieval-Augmented Generation*. |
| D-050 | 2026-12-01 | P16 uses NQ-open, 1,000 questions, fixed 1M-passage index; no magnitude pooling. |
| D-051 | 2026-12-01 | Guarded checkpoint/resume implemented and tested; atomic sidecar and restore drill. |
| D-052 | 2026-12-01 | Model, quant and engine revisions pinned from read-only metadata only. |
| D-053 | 2026-12-01 | Audit fixes: G11b kill-gate wording, interrupted-vs-aborted status, G14 label left pending. |
| D-054 | 2026-12-02 | vLLM 0.34.0 is the single engine; Ollama dropped; pilot no longer selects engine (A-012). |
| D-055 | 2026-12-02 | Keep waiting only; no over-threshold host, Scenario A, spot or P14 cancellation. |
| D-056 | 2026-12-02 | H200 readiness fixes and P2 prereg coverage completed. |
| D-057 | 2026-12-02 | Accepted 2-core offer 61470168 at $0.0693/h; superseded by D-058. |
| D-058 | 2026-12-02 | Do not provision 61470168; watcher requires full GPU, display-off, >=6 cores. |
| D-059 | 2026-12-02 | Watcher target tightened to $0.070/h adjusted and effective; superseded by D-061. |
| D-060 | 2026-12-02 | H200 batch sizes fixed before data (A-013); P2 configs declare `prereg-p2-v1`. |
| D-061 | 2026-12-02 | Watcher ceiling raised to $0.080/h adjusted and effective; no launch authorised by this entry. |
| D-062 | 2026-12-02 | Prepared, unsigned host criteria: full GPU, display-off, >=6 cores, adj/eff <=$0.080/h, SSD disk_bw >=400, net >=300/100, bw <=$5/TB, whole study <=$8. |
| D-063 | 2026-12-02 | Standing authority to rent first fully qualifying offer immediately, then stop it. |
| D-064 | 2026-12-02 | First host `63728659` destroyed; `--disk 120` added $0.0422/h; corrected recipe omits `--disk`. |
| D-065 | 2026-12-02 | Ceiling applies to actual instance `dph_total <=$0.080/h`; destroy any over-ceiling launch. |
| D-066 | 2026-12-03 | P13 index pins recomputable; 200 longest-prompt IDs frozen; dense encoder wired (A-014). |
| D-067 | 2026-12-03 | P12b 500-ID frame and two order seeds frozen as two 1,000-row configs (A-015). |
| D-068 | 2026-12-03 | Six configs switched to plain JSON frame sources; P12d frame pinned. |
| D-069 | 2026-12-03 | P12b/P12d train frames dispatch to `squad_train_questions.parquet`. |
| D-070 | 2026-12-03 | Full H200 chain preflight test added; P13 pin gate scoped to `phase="P13"` only. |
| D-071 | 2026-12-03 | P13 dense OOM fixed by 32-text BGE batches; `dense.py` synced; load order restored. |
| D-072 | 2026-12-03 | Downloaded H200 rows fail verification: 58,540 `<think>` predictions, 1,001 reader errors; no result claimed. |
| D-073 | 2026-12-03 | Corrected H200 Qwen rerun prepared (A-016, `h200-rerun-v1`), not launched. |
| D-074 | 2026-12-03 | Single-instance owner override rents offer 63551599 above standing price cap; no precedent. |
| D-075 | 2026-12-03 | Setup authorised; host recreated with `--disk 120`; no confirmatory sweep or analysis authorised. |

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
| D-008 | 2026-11-15 | `prereg-freeze-v1` precedes the P1 confirmatory analysis |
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
| D-032 | 2026-11-25 | Phase 7 final: saving 65%, G7 fails, knee at k=2 |
| D-033 | 2026-11-26 | Session variance negligible; absolute level has 3–6% occasion offset |
| D-034 | 2026-11-26 | Phase 8 prereg frozen (`prereg-qc-v1`); four draft questions resolved |
| D-035 | 2026-11-26 | Step 1 fresh gap 3.00 pp; position conditions HALTED |
| D-036 | 2026-11-26 | Step 2 dose curve rises; H-overload REJECTED; mechanism positional |
| D-037 | 2026-11-26 | Steps 3b/4 complete: knee is reader-side, energy follows tokens |
| D-038 | 2026-11-26 | Phase 9 token attribution: J is affine in tokens, not just depth |
| D-039 | 2026-11-26 | Phase 10: release ready, DOI publish blocked on token scopes |
| D-040 | 2026-11-27 | Router re-opened and resolved as a null (`prereg-qc-router-v1`) |
| D-041 | 2026-11-29 | Phases 11–16 authorised; 5pp re-certification in scope (D-C signed) |
| D-042 | 2026-11-29 | P11B authorised as a new confirmatory study after two aborts |
| D-043 | 2026-11-30 | P11B quiet desktop uses manual-lock attestation |
| D-044 | 2026-11-30 | P11B session 1 terminal abort; study closed |

Historical decisions D-001–D-044 describe the closed laptop study. Do not reuse their rows,
thresholds or results; full text is in the legacy history link above.
