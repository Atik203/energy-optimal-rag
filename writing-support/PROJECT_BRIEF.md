# PROJECT_BRIEF.md — energy-optimal RAG depth study

- **Last scanned:** 2026-12-03
- **Files read:** `README.md`, `UPDATE_PLAN.md`, `ROADMAP.md`, `docs/RESULTS.md`, `docs/DECISIONS.md`, `prereg/amendments.md`, `prereg/prereg-h200-rerun-v1.md`, `paper/README.md`, `paper/refs.bib`, `writing-support/H200_VERIFICATION.md`, `src/rag_energy/readers/vllm_reader.py`, `src/rag_energy/scoring.py`, 13 run manifests/checkpoints and all 13 raw CSV headers. **Skimmed:** `paper/cas-sc.cls` (class only), `paper/refs.bib` (keys). **Not read:** `legacy/` (quarantined, excluded), historical raw data, secrets.

## 1. Problem, gap, objective

- **Problem:** each additional retrieved passage costs GPU energy while answer accuracy rises and then plateaus; the decision question is whether an interior depth can replace `k=32` at an accuracy cost the study accepts `[README.md:8-11]`.
- **Gap:** the historical laptop study is superseded and quarantined; the replacement study starts from zero data with a paid RTX 3060 energy condition and a free H200 accuracy-only condition `[README.md:13-19]`, `[docs/DECISIONS.md D-045]`.
- **Objective:** estimate accuracy and energy as functions of depth, test the preregistered non-inferiority-and-saving gate G11-R, and report descriptive secondary gates G11b/G12/G13/G16 `[UPDATE_PLAN.md:§6]`, `[prereg/prereg-replacement-master-v1.md]`.
- **Article type:** empirical methods/measurement study. **Venue/template:** `paper/cas-sc.cls` is retained as the journal class; no word limit or submission target supplied `[paper/README.md:8-15]`.

## 2. Data

- SQuAD v1.1 dev 10,570 questions, train 10,500 sample, HotpotQA 500, NQ-open 1,000 `[UPDATE_PLAN.md:§1,§8]`.
- All replacement frames frozen under `data/splits/replacement_*.json`; digests recorded in run manifests `[runs/h200_p13_dense_qwen8b_v1/manifest.json:7-10]`.
- Licensing and data provenance: `[DATA_LICENSE.md]`, `[data/manifest.json]`. Ethics statement: `[AUTHOR TO CONFIRM]`.

## 3. Method(s)

- Reader: Qwen3-8B-AWQ primary; Llama-3.1-8B-AWQ-INT4, Qwen3-14B-AWQ, Gemma-4-12B QAT panel; vLLM 0.34.0 only `[docs/DECISIONS.md D-054/A-012]`.
- Retrieval: BM25 and BGE-base dense, fixed 45,651-passage SQuAD pool; NQ uses a fixed 1M-passage index `[configs/runs/h200_p13_*.toml]`, `[configs/runs/h200_p16_nq_qwen8b.toml]`.
- Primary scoring: normalized exact match; lenient span and token F1 secondary `[src/rag_energy/scoring.py:20-72]`.
- Key estimands: `ΔA = A(4) − A(32)`, block saving `S(4)`, paired dense-vs-BM25 DiD `[UPDATE_PLAN.md:§6]`.

## 4. Workflow

1. Freeze preregs and frames → `[prereg/FREEZE_REPLACEMENT.md]`, `[data/splits/]`.
2. Run H200 accuracy-only sweeps → `[scripts/01b_run_h200_accuracy.py]`, 13 run IDs, 101,820 rows `[runs/registry.csv]`.
3. Download and verify locally → `[writing-support/H200_VERIFICATION.md]`.
4. Correct the reader defect and rerun → `[prereg/prereg-h200-rerun-v1.md]`, `[docs/DECISIONS.md D-073]`; **not launched**.
5. Analyze only valid rows, then register artifacts/claims and write paper → `[artifacts/README.md]`, `[paper/README.md]`; **not done**.

## 5. Experiments

- H200 `1g.18gb`, free but shared; accuracy only, no energy claim `[README.md:15-19]`.
- Paid RTX 3060 primary energy condition: instance `63891410` active on 2026-12-04 at $0.13926/h, $3.12 spent; P14 3080 Ti selected `[docs/RESULTS.md]`, `[AGENTS.md §0]`, `[docs/CLOUD_OFFERS.md]`.
- Seed 20261201; greedy, `temperature=0`, `top_k=1`, `max_tokens=24`, `num_ctx=4096`, `gpu_memory_utilization=0.85` `[configs/runs/h200r_*.toml]`.
- Statistical tests: one-sided clustered bound for G11-R, paired bootstrap for G13 `[UPDATE_PLAN.md:§6]`, `[prereg/prereg-p13-v1.md]`.

## 6. Results index

| Result | Value | Source | Notes |
|---|---|---|---|
| H200 rows collected | 101,820 | `writing-support/H200_VERIFICATION.md` | Byte-identical to host; hashes OK |
| Qwen predictions with unclosed `<think>` | 58,540 | same | `correct_em=0` under frozen scoring |
| `reader_error` rows | 1,001 | same | 998 in P16 |
| G11-R / G11b / G12 / G13 / G16 | `TBD` | `docs/RESULTS.md` | No valid rows; no gate evaluated |

## 7. Claim-evidence map

| Claim | Evidence | Support |
|---|---|---|
| H200 accuracy rows were collected and downloaded | `runs/registry.csv`, verification report | direct |
| Qwen reader disabled thinking as preregistered | `src/rag_energy/readers/vllm_reader.py` (now fixed); invalid raw predictions | **contradicted for completed runs** |
| Any accuracy or energy result | none | none |

## 8. Terminology lock

| Concept | Canonical name | Symbol | Do not use |
|---|---|---|---|
| Primary reader | Qwen3-8B AWQ | Qwen3-8B | primary model, main LLM |
| Depth | depth `k` | `k` | number of passages, top-k count |
| Accuracy contrast | `ΔA = A(4) − A(32)` | `ΔA` | improvement, gain |
| Primary gate | G11-R | G11-R | certification, green verdict |
| Free GPU condition | H200 `1g.18gb` | H200 | university cluster, secondary GPU |
| Correctness rule | normalized exact match | EM | accuracy score, exact score |

## 9. Conflicts between sources

| What | Where | Trusted | Decision needed |
|---|---|---|---|
| Prereg says thinking disabled; completed Qwen rows emit `<think>` | `prereg/prereg-p*-v1.md` vs verification report | verification report | owner approved corrected rerun (A-016/D-073); launch pending |

## 10. Venue and supervisor constraints

- Template `paper/cas-sc.cls`; word limit `[AUTHOR TO CONFIRM]`; citation style `[AUTHOR TO CONFIRM]`; institutional AI-use/disclosure policy `[AUTHOR TO CONFIRM]`. Authorship rung C/D would require disclosure where applicable.

## 11. Section status

| Section | Status | Main gaps |
|---|---|---|
| Introduction | not drafted | gap wording, citations |
| Method | not drafted | final corrected-run details |
| Experiments | not drafted | no valid primary rows |
| Results | not drafted | all metrics TBD |
| Discussion/Conclusion | not drafted | no claims available |

## 12. Open questions

1. Will the owner launch the corrected rerun as specified, narrowed, or cancelled? Blocks all results.
2. When will a qualifying Vast.ai 3060 offer appear? Blocks P0/P1/P11/P11m and G11-R.
3. Target venue, word limit and citation style? Blocks layout and length.
4. Institutional AI-use/disclosure rule? Blocks authorship statement.
5. Will the new reader produce answers within `max_tokens=24` for long gold spans? Affects EM interpretation.
