# Energy-Optimal Retrieval Depth in Retrieval-Augmented Generation

[![CI](https://github.com/Atik203/energy-optimal-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/Atik203/energy-optimal-rag/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Docs: CC BY 4.0](https://img.shields.io/badge/Docs-CC%20BY%204.0-lightgrey.svg)](LICENSE-DOCS)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24352803.svg)](https://doi.org/10.5281/zenodo.24352803)

How many retrieved passages should a RAG system put in the prompt? Every extra passage costs GPU
energy, while accuracy rises and then plateaus. This repository measures that trade-off as
**joules per correct answer**, then asks the decision question: can an interior depth replace the
retriever's ceiling at an accuracy cost we are willing to accept?

The historical Study 1 answer was a preregistered **negative**. At a 5 pp margin, `k=4` loses **4.30 pp** against
`k=32` (one-sided lower bound **-6.17 pp**), so the accuracy guarantee is not established, even
though the same contrast saves **58.17%** of GPU energy per correct answer on the window
estimator and **65.25%** on the block estimator that supersedes it. Depth reduction has a real
accuracy cost; the saving is large and reproducible.

**Current programme status (2026-12-01):** the historical laptop study is closed and superseded
for the new paper by a zero-based replacement plan, D-045. Old P0–P16 rows remain immutable
historical evidence and are excluded from the replacement analysis. The new plan uses the full
SQuAD dev and train sets, a four-model reader panel, HotpotQA, and NQ-open, with a hard $8 paid
Vast.ai cap and H200 accuracy-only work. The selected execution is Scenario B: 10,570 dev at
k=4/32 plus a 5,000-question nested full-grid. See [`UPDATE_PLAN.md`](UPDATE_PLAN.md) and
[`docs/DECISIONS.md`](docs/DECISIONS.md) D-045.

## What the repository contains

| Area | Contents |
|---|---|
| `src/rag_energy/` | Installable package: data prep, BM25 retrieval, readers, NVML energy, ratio estimands, power, identity, policy |
| `scripts/` | Numbered pipeline: prepare → smoke → sweep → calibrate → analyse → figures |
| `tests/` | 547 tests; the smoke test and `validate` run without numpy, pandas, or a GPU |
| `configs/` | Live schema: base config and frozen analysis parameters; new run configs go here |
| `prereg/` | Frozen preregistration, analysis plan, amendment log (immutable audit trail) |
| `paper/` | Fresh manuscript area; reusable LaTeX class and bibliography; old draft is in `legacy/` |
| `Slides/` | Presentation deck, speaker script, and GPU-server guide |
| `docs/` | Results, measurement, protocol, decisions, operations, data card, risks |
| `runs/registry.csv`, `artifacts/` | Run registry, energy ledger, claim-evidence map (tracked by design) |
| `legacy/` | **All** Study 1 outputs, docs, scripts and results, quarantined and excluded from the replacement study — see [`legacy/README.md`](legacy/README.md) |
| `web/` | Public research site (Next.js) |

Raw dataset text and model weights are never committed; see [Data policy](#data-policy).

## Quick start

Python 3.12 is required. Experiments additionally need a CUDA GPU and Ollama.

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
smoke test must pass without numpy, pandas, or a GPU, which is what CI enforces.

## Documentation

Read in this order:

| Document | What it answers |
|---|---|
| [`UPDATE_PLAN.md`](UPDATE_PLAN.md) | The zero-based Phase 1–16 replacement study; read this first for new work |
| [`docs/RESULTS.md`](docs/RESULTS.md) | What was found, phase by phase, and what may not be claimed |
| [`docs/MEASUREMENT.md`](docs/MEASUREMENT.md) | How GPU energy is measured, calibrated, and audited |
| [`docs/PROTOCOL.md`](docs/PROTOCOL.md) | Design, run order, per-query record, pre-run checklist |
| [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md) | System design, repository layout, power analysis |
| [`docs/PLANS.md`](docs/PLANS.md) | Phase 7 and 8 plans, Q1 strengthening |
| [`docs/OPERATIONS.md`](docs/OPERATIONS.md) | Runbook, clean-room reproduction, backup, release |
| [`docs/DECISIONS.md`](docs/DECISIONS.md) | Every decision and reversal, with dates and reasons |
| [`docs/DATA_CARD.md`](docs/DATA_CARD.md) | Datasets, splits, checksums, privacy |
| [`docs/RISKS.md`](docs/RISKS.md) | Risk register and escalation |
| [`ROADMAP.md`](ROADMAP.md) | Phases, gates K1–K7 / G1–G5, budget, out-of-scope items |
| [`prereg/PREREGISTRATION.md`](prereg/PREREGISTRATION.md) | Frozen analysis intent (`prereg-freeze-v1`) |
| [`CHANGELOG.md`](CHANGELOG.md) | Release notes |

Detailed per-phase write-ups, the supervisor proposal, and the earlier presentation script live in
[`legacy/docs/archive/`](legacy/docs/archive/); they are kept for provenance, not for reading first.

## Reproducing a result

Each result traces to a run registry row, a config, and a registered analysis output. The short
path:

```bash
python -m rag_energy.cli validate          # configs are well formed
pytest -q                                  # 487 tests
python scripts/00_prepare_data.py          # build splits and manifest (needs data)
python scripts/01_smoke_test.py            # GPU and reader check
python scripts/02_run_sweep.py --config configs/runs/<new-run-id>.toml
python scripts/05_analyze.py --run-id <new-run-id>
```

Use only new run IDs, new configs and a new frozen preregistration. Old run IDs, configs and splits
are in [`legacy/`](legacy/README.md) and must not be reused. Exact commands, gates, and stop rules
are in [`docs/OPERATIONS.md`](docs/OPERATIONS.md), [`UPDATE_PLAN.md`](UPDATE_PLAN.md) and
[`ROADMAP.md`](ROADMAP.md). Run directories are local-only; the registry and ledger are tracked.

## Data policy

- Raw SQuAD and HotpotQA text is never committed; `data/processed/` is git-ignored.
- Only `data/manifest.json` and `data/README.md` are tracked: IDs, versions, licences, checksums.
- Run-level CSVs stay under `runs/<run_id>/` (git-ignored). The aggregated ledger is
  `artifacts/ledger.csv`; the claim-to-evidence map is `artifacts/claims_evidence.csv`.
- Model weights are never committed. Record name, quantisation, and digest in the manifest.
- Upstream licences (CC BY-SA 4.0) remain in force; see [`DATA_LICENSE.md`](DATA_LICENSE.md).

## Website

<https://energy-optimal-rag-web.vercel.app> — the research site in [`web/`](web/README.md):
overview, research question, method, pilot evidence, roadmap, and a keyboard-driven slide deck.

## Citation and licence

Cite via [`CITATION.cff`](CITATION.cff). The archived code and analysis package is at DOI
`10.5281/zenodo.24352803`.

- Code: [MIT](LICENSE), © 2026 Atikur Rahaman and contributors.
- Documentation and derived data: [CC BY 4.0](LICENSE-DOCS).
- Upstream datasets: their own licences, which remain in force ([`DATA_LICENSE.md`](DATA_LICENSE.md)).
