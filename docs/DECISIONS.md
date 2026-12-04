# Decision Log — compact index

**Rule:** decisions are immutable; reversals are new entries. This index groups adjacent IDs; the
full original text for every ID is in
[`legacy/docs/DECISIONS_full_history.md`](../legacy/docs/DECISIONS_full_history.md).
`UPDATE_PLAN.md` is the authoritative plan.

## Current programme — replacement study (D-045 to D-085)

| Group | IDs | Decision |
|---|---|---|
| 1 | D-045–D-050 | Zero-based Phase 1–16 study replaces the laptop study; hard $8 cloud cap; Study 1 rows and paper quarantined in `legacy/`; no merge to `dev`/`main`. H200 `1g.18gb` is accuracy-only with a 200 GB quota. Paper title kept; P16 fixed to NQ-open over the 1M-passage index; P13 is a paired BM25-vs-dense H200 2×2 plus 200-ID 16k probe (4,400 rows). |
| 2 | D-051–D-054 | Guarded checkpoint/resume implemented and tested; model/quant/engine revisions pinned from read-only metadata; audit fixes corrected G11b kill-gate wording and interrupted-vs-aborted status; G14 label left pending. vLLM 0.34.0 is the only engine; Ollama dropped (A-012). |
| 3 | D-055–D-059 | Wait only: no over-threshold host, Scenario A, spot or P14 cancellation. H200 readiness fixes completed; 2-core offer `61470168` accepted then superseded by a ≥6-core requirement; watcher target tightened to $0.070/h adjusted and effective. |
| 4 | D-060–D-062 | H200 batch sizes fixed before data (A-013); P2 configs use `prereg-p2-v1`. Ceiling raised to $0.080/h adjusted and effective. Prepared host criteria: full RTX 3060 12 GB, display-off, ≥6 cores, SSD disk_bw ≥400 MB/s, net ≥300/100, bandwidth ≤$5/TB, whole study ≤$8. |
| 5 | D-063–D-065 | Standing authority to rent the first fully qualifying offer immediately, then stop it. First host `63728659` was destroyed: `--disk 120` added $0.0422/h; later launches omit `--disk`. Ceiling applies to actual instance `dph_total ≤ $0.080/h`; destroy over-ceiling launches. |
| 6 | D-066–D-067 | P13 index pins made deterministic/recomputable; 200 longest-prompt IDs frozen; dense encoder wired with local BGE-base (A-014). P12b frame and two order seeds frozen as two 1,000-row configs (A-015). |
| 7 | D-068–D-070 | Six H200 configs switched to plain JSON frame sources; P12d frame pinned; P12b/P12d train frames dispatch to `squad_train_questions.parquet`. Full H200 chain preflight added; P13 pin gate scoped to `phase="P13"` only. |
| 8 | D-071–D-072 | P13 dense OOM fixed with 32-text BGE batches; `dense.py` synced; load order restored after a CUDA-init failure. Downloaded H200 rows failed verification: 58,540 unclosed `<think>` predictions and 1,001 `reader_error` rows; no result claimed and premature ticks withdrawn. |
| 9 | D-073 | Corrected H200 Qwen rerun prepared, not launched: direct `enable_thinking=False`, A-016, frozen `h200-rerun-v1` prereg, 11 new `h200r_*` configs totalling 59,540 rows; Llama/Gemma P2b rows retained. |
| 10 | D-074–D-075 | Single-instance owner override rented offer `63551599` above the standing price cap; setup then authorised; host recreated with `--disk 120` at actual `$0.12667/h`. No confirmatory sweep, pilot or analysis authorised. Not precedential. |
| 11 | D-076 | Watcher adjusted/effective ceiling raised from $0.080/h to $0.100/h; all other D-062 filters and the $8 hard cap unchanged. |
| 12 | D-077 | One-off owner override: rent offer `60800112` (full RTX 3060 12 GB, 12 cores, display off) with `--disk 80` despite adj $0.1261/h > ceiling. Scenario A (1,000 nested) with P14 deferred; projected $4.72–$6.96. Not precedential. |
| 13 | D-078 | Queue the descriptive P8 padding arm (`p8_padding_qwen8b_v1`, 600 rows, A-023) after the expansion. Completes all planned 3060 work. After download and verification, stop (do not destroy) instance `63891410`; destroy only on later explicit owner permission. P14 needs a 3080 Ti host and a new G14 label. Credit read $8.21 before arming. |
| 14 | D-079 | Expansion reduced before data from 4,000 to **1,000** new nested IDs (`p1b_expansion1000_qwen8b_v1`, 7,000 rows, A-024), giving 2,000 nested questions with P1. 5 pp margin, 20 % savings floor and all gates unchanged; the 4,000 config never ran. Lower cost, more precision than 1,000 alone, but below the 5,000-frame power. |
| 15 | D-080 | P11 completed (11,140 rows, registry `completed`). P11m preflight aborted at idle pre CV 0.182 > 0.05 because the smoke used zero settle immediately after the 5-hour sweep; expansion and P8 then aborted by dependency with 0 rows each. Owner authorised continuation: re-run the smoke with a 120 s quiet settle on a fresh temp registry (A-025), keeping `idle_max_cv = 0.05` and the real session's 120 s cooldown unchanged. If it passes, run the frozen P11m session, then re-arm expansion and P8. No re-thresholding, no silent retry; host stays up until local verification. |
| 16 | D-081 | Settled smoke passed the idle gate but failed block calibration (`k=1: no valid raw row`). Root cause found: the lazy-load fix left `load_s` set on every generate, so **all 1,400 P0 + 7,000 P1 + 11,140 P11 rows are `valid=0`, `invalid_reason=model_reload`** and unusable. Fixed in `VLLMReader.generate` (A-026) to report `load_s` only on the loading call; regression test added, 667 tests pass, ruff clean. No existing row is edited or re-scored. Any rerun requires a **new study tag, new prereg and an explicit owner decision**; none has been launched. |
| 17 | D-082 | A-026 smoke: 28/28 sweep rows `valid=1`, but the repeat stage raised `model reloaded inside the repeat block` because each stage built a fresh reader. Fixed in A-027 by creating one reader per session and sharing it across sweep/blocks/repeats (668 tests, ruff clean). Owner authorised the rerun under a **new study tag `replacement-rerun-v1`** with new `_v2` run IDs and a frozen prereg, before any rerun row. All gates, margins, frames and digests unchanged; old rows remain immutable and invalid. Chain runs P0, P1, P11, P11m, 1,000 expansion, P8 on instance `63891410`, then stop (not destroy) after verification. |
| 18 | D-083 | Pre-data correction: P11m `raw.csv` is **1,400** sweep rows (200 × 7), not the nominal 3,200 that also counted block/repeat artefacts. The queue gate was corrected before launch so a completed P11m would not abort. No P11m row existed; no gate or design change. The frozen rerun prereg is re-hashed before data and recorded in A-028. |
| 19 | D-084 | Queue hardening before launch (A-029): every smoke and full stage must have **all** raw rows `valid=1` as well as the expected count and `completed` status; the chain refuses to start over an existing run dir or registry row and never deletes a real run directory; the script is versioned at `scripts/rerun_chain.sh`. No statistical gate changed. |
| 20 | D-085 | P11/P1/P0 `_v2` complete (19,540 valid rows). The 2-question P11m smoke aborted on tiny-sample calibration (`k=[1,8]`) and repeat CV (0.181 > 0.15); its 28 sweep rows were all valid. Per A-030 the preflight is plumbing-only and the **full 200-question P11m** is run directly as the real gate; no threshold changed. Expansion and P8 are auto-chained after P11m `completed` with 1,400/1,400 valid. |

## Historical Study 1 - immutable, excluded

| Group | IDs | Decision |
|---|---|---|
| 21 | D-001-D-044 | Closed laptop study: repository name, E: storage, 5 pp non-inferiority, 2 pp claim dead, prereg freezes, P0–P11B outcomes, bounds, mechanism, release and router-null work. Superseded by D-045 and quarantined under `legacy/`. Do not reuse its rows, thresholds or results. |

Current standing limits: 5 pp margin, 20 % savings floor, 120 s cooldown, $8 hard cap, no spot, no
merge into `dev`/`main`. No confirmatory result is claimed from the invalid H200 rows.
