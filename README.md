# Energy-Optimal Retrieval Depth in Retrieval-Augmented Generation

[![CI](https://github.com/Atik203/energy-optimal-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/Atik203/energy-optimal-rag/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Docs: CC BY 4.0](https://img.shields.io/badge/Docs-CC%20BY%204.0-lightgrey.svg)](LICENSE-DOCS)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)

How many retrieved passages should a RAG system put in the prompt? Every extra passage costs GPU
energy while accuracy rises and then plateaus. This repository measures the trade-off as
**joules per correct answer** and asks the decision question: can an interior depth replace `k=32`
at an accuracy cost we are willing to accept?

**Current status (2026-12-04): zero-based replacement study; no confirmatory result yet.**
P0/P1/P11 `_v2` are complete under `replacement-rerun-v1` with **19,540 valid rows** (D-082);
the `_v1` rows remain invalid (`model_reload`, D-081). P11m is a **negative metrology result**
(repeat CV 0.175 > 0.15, not re-thresholded; A-032/D-087). The expansion completed 7,000 rows
but only **6,999 valid** (one over-context `k=32` row); it is an **incomplete exploratory arm**
(A-035/D-090). The missing cell was measured separately at 4,608 context (`p1b_overflow_qwen8b_v2`,
`valid=1`) but is not merged. P8 completed 600/600; the 3060 host was destroyed after local
verification. P14 on the 3080 Ti was **aborted** (idle drift 0.1164, repeat CV 0.2120); its
1,000 valid sweep rows give a descriptive accuracy contrast only. The fresh **energy-v2** session
completed 13,140/13,140 valid and **G11-R passed**: accuracy -2.65 pp (one-sided lower -3.45 > -5)
and block saving **72.56 %** [69.97, 74.83] >= 20 %, with repeat CV 0.1456/0.0665 and idle drift
1.49 % (`paper/main.tex`; host destroyed after hash verification). The H200
Qwen arms remain blocked on VRAM;
their collected predictions are unusable (unclosed `<think>`) and are not analysed.

The replacement runs Qwen3-8B AWQ on a paid RTX 3060 12 GB as the only confirmatory energy
condition, with an H200 accuracy-only panel and a separate RTX 3080 Ti P14 condition that is
never pooled. Selected execution is Scenario A under D-077/A-019: 1,000 nested seven-depth
questions, then the 1,000-ID expansion (2,000 nested total). Hard paid cap **$8.00**. See
[`UPDATE_PLAN.md`](UPDATE_PLAN.md), [`ROADMAP.md`](ROADMAP.md) and
[`docs/DECISIONS.md`](docs/DECISIONS.md) D-045–D-088. Every result field stays `TBD` until a valid
new run produces it; historical Study 1 numbers are cited only as historical evidence from
[`legacy/`](legacy/).

## What the repository contains

| Area | Contents |
|---|---|
| `src/rag_energy/` | Installable package: data prep, BM25/dense retrieval, readers, NVML energy, ratio estimands, power, identity, policy |
| `scripts/` | Live pipeline: prepare, smoke, sweep, blocks, session runner, analyse, deck figures |
| `tests/` | 675 tests; smoke and `validate` run without numpy, pandas or a GPU |
| `configs/` | Live schema only: `base.toml`, `analysis/prereg.toml`; new run configs go here |
| `prereg/` | Frozen historical preregs (read-only) plus `README.md`; new preregs required before data |
| `paper/` | Draft `main.tex` (accuracy + metrology, 6 pages) and reusable LaTeX class/bibliography; old draft in `legacy/paper/` |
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
pytest -q                                  # 675 tests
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
