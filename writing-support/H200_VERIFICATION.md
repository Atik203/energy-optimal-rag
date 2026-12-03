# H200 result verification

Read-only check of the 13 downloaded H200 accuracy runs. All 40 downloaded
files (raw CSV, manifest, checkpoint per run, plus the registry) were
byte-identical to the H200 host by SHA-256 before this report was written.
No accuracy value below is recomputed: `correct_em`, `correct_lenient` and
`f1` are copied from the frozen raw CSVs. Measurement defects are reported,
not silently repaired.

| Run | Rows | Manifest | Registry | Raw SHA-256 | Config hash | Prereg hash | Dup (qid,k) | Invalid |
|---|---:|---:|---|---|---|---|---:|---:|
| h200_p12_train_qwen8b_v1 | 21000 | 21000 | OK | OK | OK | OK | 0 | 1 |
| h200_p12b_seeds2_qwen8b_v1 | 1000 | 1000 | OK | OK | OK | OK | 0 | 0 |
| h200_p12b_seeds_qwen8b_v1 | 1000 | 1000 | OK | OK | OK | OK | 0 | 0 |
| h200_p12d_train_k0_qwen8b_v1 | 1000 | 1000 | OK | OK | OK | OK | 0 | 0 |
| h200_p13_bm25_qwen8b_v1 | 2000 | 2000 | OK | OK | OK | OK | 0 | 0 |
| h200_p13_dense_qwen8b_v1 | 2000 | 2000 | OK | OK | OK | OK | 0 | 0 |
| h200_p13_probe_16k_qwen8b_v1 | 200 | 200 | OK | OK | OK | OK | 0 | 0 |
| h200_p13_probe_4k_qwen8b_v1 | 200 | 200 | OK | OK | OK | OK | 0 | 0 |
| h200_p16_nq_qwen8b_v1 | 7000 | 7000 | OK | OK | OK | OK | 0 | 998 |
| h200_p2a_hotpot_qwen8b_v1 | 3000 | 3000 | OK | OK | OK | OK | 0 | 0 |
| h200_p2b_gemma12b_v1 | 21140 | 21140 | OK | OK | OK | OK | 0 | 1 |
| h200_p2b_llama8b_v1 | 21140 | 21140 | OK | OK | OK | OK | 0 | 0 |
| h200_p2b_qwen14b_v1 | 21140 | 21140 | OK | OK | OK | OK | 0 | 1 |

**Totals:** 101820 rows, 1001 invalid, 58540 predictions with `<think>`, 0 with a closing `</think>`, 19132 rows with `correct_em=1` across all runs.

## Findings

| Severity | Run | Finding |
|---|---|---|
| HIGH | h200_p12_train_qwen8b_v1 | 1 invalid rows: {'reader_error': 1} |
| CRITICAL | h200_p12_train_qwen8b_v1 | 20999 predictions contain an unclosed `<think>` block and 0 `correct_em`; the model did not produce an answer within max_tokens |
| CRITICAL | h200_p12b_seeds2_qwen8b_v1 | 1000 predictions contain an unclosed `<think>` block and 0 `correct_em`; the model did not produce an answer within max_tokens |
| CRITICAL | h200_p12b_seeds_qwen8b_v1 | 1000 predictions contain an unclosed `<think>` block and 0 `correct_em`; the model did not produce an answer within max_tokens |
| CRITICAL | h200_p12d_train_k0_qwen8b_v1 | 1000 predictions contain an unclosed `<think>` block and 0 `correct_em`; the model did not produce an answer within max_tokens |
| CRITICAL | h200_p13_bm25_qwen8b_v1 | 2000 predictions contain an unclosed `<think>` block and 0 `correct_em`; the model did not produce an answer within max_tokens |
| CRITICAL | h200_p13_dense_qwen8b_v1 | 2000 predictions contain an unclosed `<think>` block and 0 `correct_em`; the model did not produce an answer within max_tokens |
| CRITICAL | h200_p13_probe_16k_qwen8b_v1 | 200 predictions contain an unclosed `<think>` block and 0 `correct_em`; the model did not produce an answer within max_tokens |
| CRITICAL | h200_p13_probe_4k_qwen8b_v1 | 200 predictions contain an unclosed `<think>` block and 0 `correct_em`; the model did not produce an answer within max_tokens |
| LOW | h200_p16_nq_qwen8b_v1 | config matches producing commit a170a1d; current config has later documentation-only edits |
| HIGH | h200_p16_nq_qwen8b_v1 | 998 invalid rows: {'reader_error': 998} |
| CRITICAL | h200_p16_nq_qwen8b_v1 | 6002 predictions contain an unclosed `<think>` block and 0 `correct_em`; the model did not produce an answer within max_tokens |
| CRITICAL | h200_p2a_hotpot_qwen8b_v1 | 3000 predictions contain an unclosed `<think>` block and 0 `correct_em`; the model did not produce an answer within max_tokens |
| HIGH | h200_p2b_gemma12b_v1 | 1 invalid rows: {'reader_error': 1} |
| HIGH | h200_p2b_qwen14b_v1 | 1 invalid rows: {'reader_error': 1} |
| CRITICAL | h200_p2b_qwen14b_v1 | 21139 predictions contain an unclosed `<think>` block and 0 `correct_em`; the model did not produce an answer within max_tokens |

## Consequence

The frozen preregistration scores `correct_em` on the raw prediction. No post-hoc
tag stripping or re-scoring is permitted after outcome data were seen. The Qwen3-8B-AWQ
predictions therefore cannot support an accuracy claim until the cause is resolved under
an amendment and a new run. No G11-R, G11b, G12, G13 or G16 result is reported here.
