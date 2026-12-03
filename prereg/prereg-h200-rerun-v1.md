# Preregistration — corrected H200 Qwen rerun

**Tag:** `h200-rerun-v1` · **Frozen:** 2026-12-03, before any rerun data · **Status:** prepared, awaiting owner decision to launch.

This preregistration governs a corrected rerun of the H200 Qwen3-8B-AWQ and Qwen3-14B-AWQ accuracy rows. It does not alter the replacement master preregistration, any hypothesis, gate threshold, margin, frame, k grid, seed, scoring rule or hardware condition. It is written after the defect was observed and says so explicitly; no gate is re-thresholded.

## 1. Defect being corrected

The 13 completed H200 runs were downloaded and verified (`writing-support/H200_VERIFICATION.md`, D-072). All 40 downloaded files were byte-identical to the host and passed row-count, registry, raw-hash, producing-commit config-hash and prereg-hash checks. The rows are nevertheless unusable: the pinned Qwen3 tokenizer ignores `chat_template_kwargs`, so `enable_thinking=False` was never applied. The model emitted an unclosed `<think>` block and no answer within `max_tokens=24`; 58,540 predictions have `correct_em=0` for that reason. P16 also contains 998 `reader_error` rows with empty predictions, plus one such row in each of three other runs.

## 2. Single protocol change

The reader passes `enable_thinking=False` directly to `tokenizer.apply_chat_template`, which the pinned Jinja template reads and which produces the empty `<think>\n\n</think>\n\n` block before the answer. Verified read-only against the local tokenizer on the H200 host on 2026-12-03. No other reader setting changes: vLLM `0.34.0`, greedy (`temperature=0`), `top_k=1`, `max_tokens=24`, `num_ctx=4096`, `gpu_memory_utilization=0.85`, pinned model revisions, and the same nonce policy. The frozen scoring rule remains normalized EM on the raw prediction, with lenient span and token F1 secondary. No tag stripping, re-scoring or reuse of the invalid rows is permitted.

## 3. New run IDs (never reuse the completed IDs)

| Phase | New run ID | Questions × depths | Rows |
|---|---|---:|---:|
| P2a HotpotQA | `h200r_p2a_hotpot_qwen8b_v1` | 500 × 6 | 3,000 |
| P2b Qwen3-14B | `h200r_p2b_qwen14b_v1` | 10,570 × 2 | 21,140 |
| P12 train | `h200r_p12_train_qwen8b_v1` | 10,500 × 2 | 21,000 |
| P12b seed 1 | `h200r_p12b_seeds_qwen8b_v1` | 500 × 2 | 1,000 |
| P12b seed 2 | `h200r_p12b_seeds2_qwen8b_v1` | 500 × 2 | 1,000 |
| P12d train `k=0` | `h200r_p12d_train_k0_qwen8b_v1` | 1,000 × 1 | 1,000 |
| P13 BM25 | `h200r_p13_bm25_qwen8b_v1` | 1,000 × 2 | 2,000 |
| P13 dense | `h200r_p13_dense_qwen8b_v1` | 1,000 × 2 | 2,000 |
| P13 probe 4k | `h200r_p13_probe_4k_qwen8b_v1` | 200 × 1 | 200 |
| P13 probe 16k | `h200r_p13_probe_16k_qwen8b_v1` | 200 × 1 | 200 |
| P16 NQ-open | `h200r_p16_nq_qwen8b_v1` | 1,000 × 7 | 7,000 |

Total planned new rows: **59,540**. The Llama-3.1-8B and Gemma-4-12B P2b rows (`h200_p2b_llama8b_v1`, `h200_p2b_gemma12b_v1`; 42,280 rows) do not contain `<think>` blocks and are retained unchanged. Together the retained and rerun rows still total the frozen 101,820-row H200 accuracy plan. All new configs use `study = "h200-rerun-v1"` and `provenance.prereg = "prereg-h200-rerun-v1"`.

## 4. Frames, pins and gates

Every frame, digest, passage count, index pin, k grid, seed and paired-arm definition is byte-for-byte identical to the frozen replacement configs; only `run_id`, `study`, the provenance tags, paired run IDs and the explanatory note change. The P12 contamination kill-gate, G11b kill-gate, 5 pp margin, 20 % saving floor and 120 s cooldown are unchanged. G13 is evaluated on the new paired BM25/dense run IDs; G16 on the new NQ-open run ID. P16 `reader_error` rows are excluded from accuracy statistics and reported as missingness; no threshold changes to accommodate them.

## 5. Analysis and stop rules

No analysis or paper number is written before the new raw CSVs, manifests and registry rows exist and pass the same verification as D-072. A 20-question smoke with a temporary registry and out-root must show no `<think>` prefix and at least one `correct_em=1` at `k=32` before any full run. If any full run again emits an unclosed `<think>` block, stop and report; do not re-score. One H200 job at a time, CPATH, `--gpu-memory-utilization 0.85`, `--no-mark-completed`, and `--resume` only when `raw.csv` exists. No energy claim from H200. No Vast instance, no cloud spend, no merge into `dev`/`main`.

**Owner decision required before any GPU rerun.** The owner may approve, narrow, or cancel this rerun; this document is prepared, not executed.
