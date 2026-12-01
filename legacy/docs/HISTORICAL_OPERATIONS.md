# Operations: run, reproduce, back up, release

## Contents

- Runbook
- Clean-room reproduction check
- External backup
- Zenodo deposit

---

## Runbook

**Windows-first.** Commands assume the repository root `E:\PROJECT\energy-optimal-rag` and the
conda environment `energy-optimal-rag`. POSIX equivalents are in the `Makefile`.

### 0. One-time setup

```powershell
Set-Location E:\PROJECT\energy-optimal-rag
conda env create -f environment.yml
conda activate energy-optimal-rag
python -m pip install -e ".[dev]"
python -m rag_energy.cli validate
pytest -q
```

Expected: every config prints `OK`, then `All configs valid.` and the smoke tests pass.

If conda is not on PATH, use the interpreter directly:

```powershell
C:\ProgramData\anaconda3\python.exe -m pip install -e ".[dev]"
C:\ProgramData\anaconda3\python.exe -m pytest -q
```

The named environment is the clean-room target. On this machine it is not present, so local
P0/P1 harness work uses the existing Python 3.12 Anaconda base (D-017). The run manifest records
the exact `sys.executable`; a clean-room rerun still uses `environment.yml`.

### 1. Smoke test

```powershell
python scripts\01_smoke_test.py
```

Expected: `rag_energy 0.1.0`, a Python/OS line, `configs: OK`, `smoke test: PASS`.

A failure here blocks every experiment. Fix the config or the install first.

### 2. Prepare data (P0)

```powershell
python scripts\00_prepare_data.py `
  --raw data\raw\dev-v1.1.json `
  --corpus data\raw\train-v1.1.json
```

Inputs must be downloaded from the official SQuAD source; do not commit them. The `--corpus`
file is required for the pilot-shaped corpus: dev alone has roughly 2,067 paragraphs, while
the pilot used 20,958 unique train+dev contexts and 45,651 passages.

Outputs:

- `data/processed/squad_questions.parquet`
- `data/processed/squad_corpus.parquet`
- `data/processed/squad_splits.json`
- `data/splits/squad_splits.json` (tracked IDs only)
- populated `squad` checksums and `status = prepared` in `data/manifest.json`

Verify the manifest before a run. A schema-only check is not enough; inspect the status and
the non-null checksums:

```powershell
python -c "from pathlib import Path; from rag_energy.data.manifest import load_manifest, validate_manifest; d=load_manifest(Path('data/manifest.json')); print(validate_manifest(d) or 'manifest schema OK'); [print(x['id'], x['status'], x['checksums']) for x in d['datasets']]"
```

### 3. GPU and reader check

```powershell
nvidia-smi
ollama list
ollama ps
```

Record the driver, GPU name, and model digest in `runs/<run_id>/manifest.json`; the registry
stores the model digest, not the full environment. Confirm `qwen3.5:4b` is present and that no
other job is using the GPU.

### 4. Run a sweep (P0)

```powershell
python scripts\02_run_sweep.py --config configs\runs\squad_qwen4b_p0_r3.toml
```

Before the run, confirm:

- AC power, screen off, batch size 1, no concurrent GPU job.
- The nonce is enabled in the config (`nonce_hex_chars = 10`).
- The idle baseline is 60 s, measured before warm-up; abort if its CV exceeds 0.20. The block
  size is 20, and `post_query_tail_s` is 0.3 s (D-019).

`_r3` is **closed**: sweep complete, block calibration failed at `k=0` (0.7944), no
`blocks.json`, `repeat.json`, or analysis. The registry row is final (`invalid`); do not run
steps 5-7 against `_r3`. A future P0 attempt needs a new run ID and config.

```powershell
Select-String -Path runs\registry.csv -Pattern '^golden_squad_qwen4b_p0_r3,'
```

### 5. Block calibration (P0)

```powershell
# The _r3 run is closed/invalid after the k=0 factor 0.7944 failure.
# For a future P0 attempt, use a new run ID and config.
python scripts\04_run_blocks.py --config configs\runs\squad_qwen4b_p0_r3.toml --cooldown 0
```

Expected: `runs\<run_id>\blocks.json` with `factor_csv`, `factor_block`, and `consistency` per
depth, and rewritten `j_gpu_calibrated` / `j_total` columns in `raw.csv`. Gate on `factor_csv`
in [0.8, 1.4], not the within-block factor. A `factor_csv` outside that range means the sensor
window is unreliable; stop and diagnose. Pilot factors were 1.041-1.188 under the pilot
protocol; the 20-question P0 dry run passed at 0.834-1.380.

Repeat the noise block at `k = 8` (generic; **not run for `_r3`** because calibration failed):

```powershell
python scripts\04b_repeat_cv.py --config configs\runs\sim_run.toml --cooldown 120
```

Expected: `runs\<run_id>\repeat.json` with per-query CV, median/max CV, and the K7 pass/fail.

### 6. Energy taxes (P2)

```powershell
python scripts\03_run_taxes.py --config configs\taxes\fixed_a.toml
python scripts\03_run_taxes.py --config configs\taxes\per_passage_b.toml
```

Expected: two raw CSVs and a sign test. Fixed tax should move `k*` up; per-passage tax should
move it down. If either sign is wrong, record it as a falsification, not as a null result.

### 7. Analysis (P0/P1)

```powershell
python scripts\05_analyze.py --run-id golden_squad_qwen4b_p0   # failed first run; uncalibrated
# _r3 has NO analysis directory: block calibration failed at k=0 (0.7944).
python scripts\05_analyze.py --run-id squad_qwen4b_p1
```

P0 writes `analysis\golden_squad_qwen4b_p0\`: `estimates.csv`, `p0_check.json`,
`metadata.json`, and `report.md`; it is failure evidence and uncalibrated. `_r3` has no
analysis because calibration failed first. P1 writes `estimates.csv`, `identity.csv`,
`noninferiority.json`, `bootstrap.json`, `certification.json`, `fit.json`, `sensitivity.json`,
`gates.json`, `metadata.json`, and `report.md` under `analysis\squad_qwen4b_p1\`.

The script refuses to run if the manifest's prereg hash differs from the current frozen hash.
The manifest records `prereg-freeze-v1` hash `fb9e5bcf…`; the full hash is in
`prereg/FREEZE.md`.

### 8. Power and policy (P1/P3)

```powershell
python scripts\06_power.py --margin 0.05 --discordant-rate 0.08
python scripts\07_train_policy.py --run-id squad_qwen4b_p1
```

The power table is a planning artifact. The policy script trains on 600, tunes on 200, and
evaluates once on 200.

### 9. Tables and figures (P5)

```powershell
python scripts\08_make_tables.py --run-id squad_qwen4b_p1
python scripts\09_make_figures.py --run-id squad_qwen4b_p1
```

Every table and figure records the run ID and config hash. Do not edit generated output by
hand; edit the generator.

### 10. Backup and release

The run CSVs, parquet files, and gold answers are **never committed**. The local run
directory is the only copy until this step. Create an external backup with the user's
approval; do not write outside the repository without it.

**Current P0 status (2026-11-15):** external backup deferred by the user (D-020). Treat the
raw P0 run as local-only and do not delete it.

```powershell
$stamp = Get-Date -Format "yyyyMMdd-HHmm"
$dest = "E:\backup\energy-optimal-rag\$stamp"
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Copy-Item -Recurse runs $dest\runs
Copy-Item -Recurse analysis $dest\analysis
Copy-Item -Recurse artifacts $dest\artifacts
Copy-Item -Recurse data\processed $dest\processed
Copy-Item -Recurse data\splits $dest\splits
Copy-Item data\manifest.json $dest\manifest.json
Get-ChildItem $dest\runs -Recurse -Include raw.csv,blocks.json,repeat.json,manifest.json |
  Get-FileHash -Algorithm SHA256 |
  Export-Csv $dest\sha256.csv -NoTypeInformation
```

Exclude `runs\_dry*` and `runs\_diag*` from the paper archive; they are diagnostics, not
registered runs. For the journal package keep:

- `runs/<run_id>/raw.csv`, `blocks.json`, `repeat.json`, `manifest.json` (local/USB; never git)
- `analysis/<run_id>/estimates.csv`, `p0_check.json`, `metadata.json`, `report.md` (tracked)
- `runs/registry.csv`, `artifacts/ledger.csv`, `artifacts/claims_evidence.csv` (tracked)
- `paper/tools/tables/` and `paper/figures/`, generated only from the above.

A table or figure without a registered run ID and artifact hash is not ready for the paper.

For a release:

```powershell
git tag -a v0.1.0 -m "v0.1.0 - Project scaffold"
git push origin v0.1.0
gh release create v0.1.0 --title "v0.1.0 - Project scaffold" --notes "Initial scaffold. No confirmatory results." --prerelease
```

### Troubleshooting

| Symptom | Likely cause | Action |
|---|---|---|
| `ModuleNotFoundError: rag_energy` | Package not installed | `python -m pip install -e .` |
| `validate` fails on a config | TOML syntax or a required key | Read the error; fix the config, not the validator |
| Prefill time drops at fixed depth | Prefix cache hit | Confirm the nonce is in the prompt and unique per request |
| GPU power is flat at 15 W | Reader on CPU or idle | Check `ollama ps`; confirm 100% GPU |
| Block factor > 1.4 | Sensor window or idle baseline wrong | Re-run idle and blocks; check for concurrent jobs |
| Repeat CV > 20% | Thermal drift or a background job | Cool, close other apps, re-run the repeat block |
| `tests` pass but analysis fails | Missing optional dependency | `pip install -e ".[dev]"` and re-check |
| Raw CSV has missing depths | Run aborted | Mark the run `aborted`; do not silently complete it |

### Stop conditions

Stop and report if: more than 2% of rows are invalid, the repeat CV exceeds 20%, the GPU clock
stays below 50% of its starting value, a nonce-bearing request shows a prefix-cache hit, or the
two NVML paths disagree by more than 5% on the same block (the wall meter is waived under D-031,
so this parity check is the only cross-check available).

## Clean-room reproduction check

- **Date:** 2026-11-18 (initial), re-run 2026-11-26 on `exp/phase10-repro`.
- **Source:** `git archive HEAD` (tracked files only), extracted to a fresh
  temporary directory.
- **Data:** copied `runs/`, `data/raw/`, and `data/processed/` into the clean
  tree; no repository-relative state was reused. (On the 2026-11-26 re-run the
  first copy nested runs as `runs/runs/` and misplaced processed data; fixed
  before measuring.)
- **Environment:** Python 3.12, project venv, same package set.

### Checks (2026-11-26, `exp/phase10-repro`)

| Check | Result |
|---|---|
| `pytest -q` | 483 passed (matches working tree) |
| `python -m rag_energy.cli validate` | all configs valid |
| `scripts/38_qc_token_attribution.py` | identical: R2 0.9575, 25 mJ/token |
| `scripts/33_qc_fresh_analysis.py` | identical: gap 3.00pp, saving 16.90% |

### Checks (2026-11-18)

| Check | Result |
|---|---|
| `pytest -q` | 350 passed |
| `python -m rag_energy.cli validate` | all 20 configs valid |
| `05_analyze.py` for P1, Qwen, HotpotQA | outputs match committed analysis |
| `07_train_policy.py` | outputs match |
| `11_p4_analysis.py` | outputs match after line-ending normalization |

The P4 files differ only by CRLF/LF; normalized SHA-256 values match. No
substantive output changed.

### Limit

This is a same-machine clean-room check. A second physical machine and a
second-site data copy remain part of the final `v0.2.0` release.

## External backup

- **Date:** 2026-11-18
- **Decision:** D-027 (closes the D-020 deferral)
- **Location:** `G:\energy-optimal-rag-backup\2026-11-18\`
- **Contents:** tracked code archive at `v0.2.0-rc1` plus raw run directories,
  raw datasets, processed parquet, and analysis outputs.

| File | SHA-256 | Bytes |
|---|---|---:|
| `energy-optimal-rag-code-v0.2.0.zip` | `ba0a9e3cfec69e5b73e92408c2d3f573a5f02faf7cabbeca75e6bd2584a2aceb` | 3,928,024 |
| `energy-optimal-rag-raw-v0.2.0.tar.gz` | `067f75eb50302c1a1c1b559862b5cc32cbbefcdee450a65474d0e1e7983b66e3` | 46,969,803 |

The archive is external to the repository and contains no secrets. It is a
single-copy backup on a second local drive; a second-site copy is still pending
for the final release.

## Zenodo deposit

**Status:** published. DOI: **`10.5281/zenodo.24352803`**
(https://doi.org/10.5281/zenodo.24352803).

### Files deposited

- `energy-optimal-rag-v0.2.1.zip` (tracked code, paper PDFs, supplemental PDF;
  no raw text)
- Raw runs, raw datasets, processed parquet, and analysis outputs remain in the
  external backup at `G:\energy-optimal-rag-backup\2026-11-18\`; they are not in
  the public deposit.

The v0.2.0 checksums are in `docs/OPERATIONS.md`.

### Metadata

- Use `.zenodo.json` at the repository root. It matches `CITATION.cff` and the
  release title.
- Version: `0.2.1`
- License: MIT for code; SQuAD and HotpotQA remain CC BY-SA 4.0 and are not
  redistributed.
- Do not add raw question/context text to the deposit. The archive contains the
  raw parquet files for internal reproducibility only; if the deposit must be
  public, replace the raw archive with the tracked IDs, checksums, configs,
  predictions, and aggregate outputs.

### Manual steps

1. Create a Zenodo deposit and upload the two archives.
2. Paste the DOI into `CITATION.cff`, `.zenodo.json`, and `README.md`.
3. Re-tag `v0.2.0` only after the DOI is recorded; the current tag is
   `v0.2.0-rc1`.

### v0.3.0 (pending DOI)

**Archive:** `energy-optimal-rag-v0.3.0.zip` (10,388,890 bytes)
**SHA-256:** `b65411cee708e2d88db57dad5cc74d6251e5d18bac7c9aa225aea85c8680d306`
**Contents:** 501 tracked files from `main` at the release commit (code, configs,
preregs including `prereg-qc-v1`, registered analysis outputs, paper sources) plus
`paper/out/main.pdf` (30 pages, built from the same commit). No raw SQuAD/HotpotQA
text, no `raw.csv` with predictions, no parquet, no checkpoints, no credentials.
**What's new since v0.2.1:** Phase 7 block estimator (65.25% saving, G7 failed by
construction), Phase 8 causal mechanism (dose curve, dense DiD null, padding token
result), Phase 9 token attribution (25 mJ/prefill-token), 30-page manuscript with
the replay correction.
**DOI:** pending (this section completed after publish).
