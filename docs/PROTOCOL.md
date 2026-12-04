# Experimental protocol — replacement study

**Status:** execution companion to the zero-based plan. **Authoritative plan:** [`UPDATE_PLAN.md`](../UPDATE_PLAN.md).
The frozen Study 1 protocol is at
[`legacy/docs/HISTORICAL_PROTOCOL.md`](../legacy/docs/HISTORICAL_PROTOCOL.md). Where the plan and
this document disagree, the new preregistration wins for analysis and this document wins for
execution. No session may run before the preregs are frozen and the preflight in `AGENTS.md` §13
passes.

## 1. Conditions

| Condition | Dataset | Questions | Depths | Reader | Hardware |
|---|---|---:|---|---|---|
| Primary | SQuAD dev | 10,570 | `k=4/32` (5,000 nested also 7 depths) | Qwen3-8B AWQ | RTX 3060 12 GB |
| P0 pilot | SQuAD train | 200 | 7 | Qwen3-8B AWQ | RTX 3060 12 GB |
| P2a | HotpotQA dev | 500 | 6 | Qwen3-8B AWQ | H200, accuracy only |
| P2b | SQuAD dev | 10,570 × 3 models | `k=4/32` | Llama8B / Qwen14B / Gemma12B | H200, accuracy only |
| P12 | SQuAD train | 10,500 | `k=4/32` | Qwen3-8B AWQ | H200, accuracy only |
| P13 | nested P1 IDs | 1,000 + 200 probe | `k=4/32`, 16k probe | Qwen3-8B AWQ | H200, accuracy only |
| P14 | nested P1 IDs | 500 | `k=4/32` + blocks | Qwen3-8B AWQ | RTX 3080 Ti 12 GB |
| energy-v2 | P1 1,000 + P11 5,570 | 6,570 | `k=4/32` + blocks/repeats | Qwen3-8B AWQ | RTX 3060 12 GB |
| P16 | NQ-open | 1,000 | 7 | Qwen3-8B AWQ | H200, accuracy only |

Execution order is not numeric order: prerequisites → P0 → P1 → P11/P11m → analysis, with H200 work
one job at a time and P14 reported separately.

## 2. Pre-run checklist

- New master and phase preregs frozen; hashes recorded; run IDs and question frames exact.
- Code committed; `pytest -q`, `ruff check`, `ruff format --check`, `cli validate` green.
- Two read-only audits of the session path and prereg/plan consistency, findings fixed.
- End-to-end smoke with a **temporary registry**; no row in `runs/registry.csv`.
- Checkpoint/resume tested: atomic append, sidecar, SHA-256, duplicate guard, restore drill.
- Live Vast quote projects the whole campaign at or below $8.00.
- H200 environment, CPU RAM, disk and 200 GB quota recorded (D-048).

## 3. Per-question record

Each row of `runs/<run_id>/raw.csv` contains at minimum:

| Field | Meaning |
|---|---|
| `run_id` | Registered new run identifier |
| `question_id` | Dataset question ID |
| `k` | Retrieval depth |
| `order_in_question` | Position after shuffling |
| `nonce` | Per-request nonce (missing ⇒ invalid) |
| `correct_em`, `correct_lenient`, `f1` | Score flags |
| `prediction`, `gold` | Text in git-ignored files only |
| `j_gpu_raw`, `j_gpu_calibrated` | Raw and block-calibrated GPU joules |
| `j_retrieval_proxy`, `j_total` | CPU proxy and total joules |
| `latency_s`, `power_mean_w` | Wall time and mean power |
| `prompt_tokens`, `output_tokens` | Token counts |
| `gpu_temp_c`, `sm_clock_mhz`, `throttle_fraction` | Thermal state |
| `valid`, `invalid_reason` | Protocol violation code |
| `retrieved_passage_ids`, `gold_contained` | Required for the R×Q decomposition |

## 4. Run order

1. Retrieve once at `k=32` and keep the ranked list; depth selects how many passages enter the prompt.
2. Shuffle the depth order per question; record `order_in_question`.
3. Build instruction + `k` passages + question + fresh nonce.
4. Generate with the pinned engine, temperature 0, fixed max tokens; record tokens.
5. Score normalized EM, lenient span and token F1; keep passage IDs and containment.
6. Sample NVML power at 100 ms with a 0.3 s tail; integrate, subtract idle, clip.
7. Cooldown 120 s before the next block; log temperature, clocks and throttling.
8. Append the row atomically and update the checkpoint sidecar at the configured interval.

## 5. Gates and aborts

| Gate | Rule |
|---|---|
| Idle | pre/post CV ≤ 0.05; drift < 0.10 |
| Calibration | `factor_csv` ∈ [0.8, 1.4] at each gated depth; all-or-nothing |
| Repeat | max CV ≤ 0.15 at `k=4/32`; `k=0` diagnostic |
| Session stability | CV ≤ 0.10 across sessions; neighbour invariance |
| Provenance | config/model/prereg/host/commit match; no duplicate row or nonce |

Any failure is terminal `aborted`: no threshold edit, no relabelling, no reuse of the rows in a
confirmatory analysis. A recoverable infrastructure failure may resume only through the guarded
path; metrology, protocol, model or provenance failures get zero retries.

## 6. Reporting

Every claim maps to a run ID, a cell and an artifact hash in `artifacts/claims_evidence.csv`.
Accuracy-only H200 rows never enter an energy table. Uncalibrated energy is labelled uncalibrated
and only the ratio is reported. Historical Study 1 rows are excluded.
