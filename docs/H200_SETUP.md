# H200 setup — accuracy-only condition

**Date:** 2026-12-02 · **Access:** SSH alias `uiu-h200` only · **No energy claim from this host.**
This records the free shared-server setup done in parallel with the paid-host offer search. No
Vast.ai instance has been created and no cloud spend has occurred.

## Environment observed

| Item | Value |
|---|---|
| GPU | NVIDIA H200, MIG `1g.18gb`, driver `580.178.04`, CUDA `13.5` |
| OS | Linux, Python 3.12.3, `git`, `tmux` available |
| Disk | `/home` 839 GB total; 416 GB free at setup (200 GB project cap still applies) |
| Project | `/home/mnh/energy-optimal-rag`, branch `update`, commit `7cbfd13` |
| venv | `/home/mnh/energy-optimal-rag/.venv`, installed with `.[dev]`, `huggingface_hub 2.5.0` and `vllm 0.34.0` (verified by import) |

## Data synced (git-ignored on both sides)

- `data/raw/` 568 MB, `data/processed/` 424 MB — includes the full SQuAD train/dev, HotpotQA
  validation, NQ-open validation and the fixed 1M-passage DPR corpus. No raw text is committed.
- `data/splits/` and `data/manifest.json` came from the tracked repo; all frames and corpus/index
  hashes are pinned there.

## Models downloaded (git-ignored)

HF_TOKEN was supplied through SSH stdin for each download and **not written to disk**, committed, or
 echoed. All downloads used the pinned revisions in `data/manifest.json`:

| Path | Repo / revision |
|---|---|
| `models/Qwen3-8B-AWQ` | `Qwen/Qwen3-8B-AWQ` @ `4da05a8e…` |
| `models/Llama3.1-8B-AWQ-INT4` | `hugging-quants/Meta-Llama-3.1-8B-Instruct-AWQ-INT4` @ `db1f81ad…` |
| `models/Qwen3-14B-AWQ` | `Qwen/Qwen3-14B-AWQ` @ `31c69efc…` |
| `models/gemma-4-12B-qat-w4a16` | `google/gemma-4-12B-it-qat-w4a16-ct` @ `1d2c2d7f…` |
| `models/bge-base-en-v1.5` | `BAAI/bge-base-en-v1.5` @ `a5beb1e3…` |

## Verification on H200

- `python -m rag_energy.cli validate` → all configs valid.
- `python -m pytest -q` → **575 passed, 1 failed**.
- The one failure is `tests/test_prereg_map.py::test_repository_phase_11_prereg_matches_its_witness`.
  The historical P11 sidecar was computed over CRLF bytes on Windows, while `.gitattributes`
  checks out `.md` as LF on Linux; the historical file is frozen and must not be rewritten. All
  five **replacement** prereg hashes match on H200 exactly. On this Linux host, deselect that one
  historical test:
  `python -m pytest -q --deselect tests/test_prereg_map.py::test_repository_phase_11_prereg_matches_its_witness`.
- No GPU job is running; `tmux` will be used when accuracy work starts, one job at a time.

## Still required before H200 accuracy work

- New run configs for P2a/P2b/P12/P12b/P12d/P13/P16 with pinned model revisions and batch sizes.
- vLLM 0.34.0 is the selected engine (D-054); Ollama is not used. P14 G14 label remains an owner
  decision, not an H200 blocker.
- H200 CPU RAM/disk/quota confirmation is recorded above; recheck `df -h` before large downloads.
