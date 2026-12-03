# Energy-Optimal Retrieval Depth in Retrieval-Augmented Generation

[![CI](https://github.com/Atik203/energy-optimal-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/Atik203/energy-optimal-rag/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Docs: CC BY 4.0](https://img.shields.io/badge/Docs-CC%20BY%204.0-lightgrey.svg)](LICENSE-DOCS)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)

How many retrieved passages should a RAG system put in the prompt? Every extra passage costs GPU
energy while accuracy rises and then plateaus. This repository measures the trade-off as
**joules per correct answer** and asks the decision question: can an interior depth replace `k=32`
at an accuracy cost we are willing to accept?

**Current status (2026-12-04): zero-based replacement study; H200 accuracy rows collected but
found unusable for the Qwen3-8B reader; the 3060 P0/P1/P11 `_v1` rows are also invalid
(`model_reload`, D-081); no confirmatory result. The `_v2` rerun under `replacement-rerun-v1`
is authorised (D-082) and staged, not yet launched.** The 13 run directories and their
registry rows are downloaded locally and verified against the H200 host
([`writing-support/H200_VERIFICATION.md`](writing-support/H200_VERIFICATION.md)). The primary
Qwen3-8B-AWQ predictions contain an unclosed `<think>` block and score `correct_em=0`; P16 also has
998 `reader_error` rows. No analysis or paper result is claimed from them. The historical laptop
study is superseded for the new paper by D-045 and quarantined under [`legacy/`](legacy/README.md).
The replacement runs Qwen3-8B AWQ on a paid RTX 3060 12 GB as the only confirmatory energy
condition, with an H200 accuracy-only panel and a separate RTX 3080 Ti P14 condition. Selected
execution is Scenario A under D-077/A-019: 1,000 nested seven-depth questions, then the 1,000-ID
expansion (2,000 nested total), with P14 deferred. Hard paid cap **$8.00**. See [`UPDATE_PLAN.md`](UPDATE_PLAN.md),
[`ROADMAP.md`](ROADMAP.md) and [`docs/DECISIONS.md`](docs/DECISIONS.md) D-045–D-048.

A corrected rerun is prepared but **not launched**: the reader now passes `enable_thinking=False`
directly, 11 new `h200r_..._v1` configs and the `h200-rerun-v1` preregistration are frozen under
A-016/D-073, and an owner decision is required before any GPU work. No confirmatory number exists
yet; every result field stays `TBD` until a valid new run produces it. Historical Study 1 numbers
are cited only as historical evidence from `legacy/`.

## What the repository contains

| Area | Contents |
|---|---|
| `src/rag_energy/` | Installable package: data prep, BM25/dense retrieval, readers, NVML energy, ratio estimands, power, identity, policy |
| `scripts/` | Live pipeline: prepare, smoke, sweep, blocks, session runner, analyse, deck figures |
| `tests/` | 547 tests; smoke and `validate` run without numpy, pandas or a GPU |
| `configs/` | Live schema only: `base.toml`, `analysis/prereg.toml`; new run configs go here |
| `prereg/` | Frozen historical preregs (read-only) plus `README.md`; new preregs required before data |
| `paper/` | Fresh manuscript area; reusable LaTeX class and bibliography; old draft in `legacy/paper/` |
| `Slides/` | 13-slide methodology deck, speaker script and GPU-server guide |
| `docs/` | Results (`TBD`), measurement, protocol, implementation plan, decisions, operations, risks, data card |
| `runs/registry.csv`, `artifacts/` | Run registry, energy ledger, claim-evidence map (tracked by design) |
| `legacy/` | **All** Study 1 outputs, docs, scripts and results, quarantined and excluded — see [`legacy/README.md`](legacy/README.md) |
| `web/` | Public research site (Next.js); content currently describes the historical study |

Raw dataset text and model weights are never committed; see [Data policy](#data-policy).

## Quick start

Python 3.12 is required. Paid GPU work additionally needs a Vast.ai instance and a pinned model.

```bash
conda env create -f environment.yml
conda activate energy-optimal-rag
pip install -e .
pytest -q
python -m rag_energy.cli validate
```

Windows PowerShell equivalents:

```powershell
.\tasks.ps1 setup
.\tasks.ps1 test
.\tasks.ps1 validate
```

`validate` parses every TOML config with the standard library and checks required keys. It and the
smoke test must pass without numpy, pandas or a GPU, which is what CI enforces.

## Documentation

Read in this order:

| Document | What it answers |
|---|---|
| [`UPDATE_PLAN.md`](UPDATE_PLAN.md) | The zero-based Phase 1–16 replacement study — authoritative |
| [`ROADMAP.md`](ROADMAP.md) | §4 is the live progress tracker; §1–2 the claim boundary |
| [`AGENTS.md`](AGENTS.md) | Operating rules for every agent |
| [`docs/RESULTS.md`](docs/RESULTS.md) | Current results — all `TBD` |
| [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md) | System design and repository layout |
| [`docs/MEASUREMENT.md`](docs/MEASUREMENT.md) | NVML energy, idle, block calibration, saving ratio |
| [`docs/PROTOCOL.md`](docs/PROTOCOL.md) | Run order, per-query record, nonce, gates, resume |
| [`docs/OPERATIONS.md`](docs/OPERATIONS.md) | Runbook, preflight, reproduction, release |
| [`docs/DECISIONS.md`](docs/DECISIONS.md) | Quick decision index; full history in `legacy/` |
| [`docs/DATA_CARD.md`](docs/DATA_CARD.md) | Datasets, sample sizes, licences, reuse disclosure |
| [`docs/RISKS.md`](docs/RISKS.md) | Risk register and escalation |
| [`docs/CLOUD_OFFERS.md`](docs/CLOUD_OFFERS.md) | Total-cost comparison of live GPU offers (not a selection) |
| [`docs/H200_SETUP.md`](docs/H200_SETUP.md) | Free H200 environment, synced data, pinned model downloads |
| [`prereg/README.md`](prereg/README.md) | Preregistration status |
| [`CHANGELOG.md`](CHANGELOG.md) | Release notes |

Historical write-ups and the old results are in [`legacy/docs/`](legacy/docs/); they are kept for
provenance, not for reading first.

## Reproducing a result

There is no replacement result to reproduce yet. Once new runs exist, each number will trace to a
run registry row, a config and a registered analysis output:

```bash
python -m rag_energy.cli validate          # configs are well formed
pytest -q                                  # 547 tests
python scripts/00_prepare_data.py          # build new splits and manifest (needs data)
python scripts/01_smoke_test.py            # GPU and reader check
python scripts/02_run_sweep.py --config configs/runs/<new-run-id>.toml
python scripts/05_analyze.py --run-id <new-run-id>
```

Use only new run IDs, new configs and a new frozen preregistration. Old run IDs, configs and splits
are in [`legacy/`](legacy/README.md) and must not be reused. Before any paid session, follow the
preflight in `AGENTS.md` §13 and the runbook in `docs/OPERATIONS.md`.

## Data policy

- Raw SQuAD, HotpotQA and NQ text is never committed; `data/processed/` is git-ignored.
- Only `data/manifest.json` and `data/README.md` are tracked: IDs, versions, licences, checksums.
- Run-level CSVs stay under `runs/<run_id>/` (git-ignored). The aggregated ledger is
  `artifacts/ledger.csv`; the claim-to-evidence map is `artifacts/claims_evidence.csv`.
- Model weights are never committed. Record name, quantisation and digest in the manifest.
- Upstream licences (CC BY-SA 4.0) remain in force; see [`DATA_LICENSE.md`](DATA_LICENSE.md).

## Website

<https://energy-optimal-rag-web.vercel.app> — the research site in [`web/`](web/README.md). Its
current content describes the historical Study 1 and will be updated to the replacement study at
P15; treat it as historical until then.
