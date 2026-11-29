# AGENTS.md — operating instructions for AI agents

This file is for any AI coding agent working in this repository. Read it before editing.
It is project-specific and overrides generic habits.

## 1. Read first

Before changing code or analysis, read:

1. `README.md` — claim boundary and current status.
2. `ROADMAP.md` — **§4 is the plan of record for Phases 11–16**, one tick per item; §2 is the
   claim boundary; §10 says how to keep the ticks honest.
3. `docs/RESULTS.md` — what each phase found and what may not be claimed.
4. `docs/IMPLEMENTATION_PLAN.md` — the full design.
5. `docs/MEASUREMENT.md` — how energy is measured.
6. `prereg/PREREGISTRATION.md` — the analysis intent (frozen 2026-11-15 at
`prereg-freeze-v1`). `prereg/prereg-p11b-v1.md` is now aborted history: P11B
session 1 failed idle drift and k=4 repeat gates and the study is closed. P11
and P11B rows must not be reused; any continuation needs a new study tag,
preregistration and owner decision.

If a request conflicts with the claim boundary, say so before implementing it. Do not
silently strengthen a claim, add a "certified" result, or introduce a universal `k*`.

## 2. Environment

- Python 3.12 at `C:\ProgramData\anaconda3\python.exe`.
- Conda environment: `energy-optimal-rag` (`conda activate energy-optimal-rag`).
- GPU: local RTX 3060 Laptop 6 GB. Single GPU, batch size 1, no concurrent jobs.
- Reader: Ollama `qwen3.5:4b` (Q4, 4096 context). Confirmatory replication:
  `Qwen2.5-1.5B-Instruct`. Exploratory third reader: Ollama `llama3.2:3b`
  (Q4_K_M, 4096 context; 8k validated ceiling). The 16k context-budget probe
  uses Qwen3.5-4B Q4 and is diagnostic, not a new `k*`.
- OS: Windows. Shell examples use PowerShell; `Makefile` is for POSIX/CI parity.
- Do not install CUDA toolkits, download model weights, or change the GPU power mode
  without asking.

### Shared university GPU server

Use only for this project. Rules apply to every agent and session. If an action is not
explicitly allowed here, ask the user for permission first.

- **Access:** SSH via the local alias `uiu-h200` only. Do not expose ports or create another
  connection method.
- **GPU:** H200 MIG `1g.18gb`, **18 GB VRAM maximum**. Use only this slice.
- **Driver / CUDA:** NVIDIA driver `580.178.04`; CUDA `13.5`. Do not change, overwrite,
  reinstall, or upgrade either; do not replace system libraries.
- Do not change GPU clocks, power limits, MIG settings, SSH daemon, host keys, account name,
  login method, or other users' `authorized_keys`.
- **Storage:** **200 GB maximum**. Check `df -h` and `du -sh`; stay inside the project space;
  do not change mounts, quotas, or permissions; do not delete other users' files.
- **Python:** use a project-local `venv` or conda environment only. No system-wide packages
  or `sudo` without administrator approval.
- **Jobs:** use `tmux` or `screen`; stop idle GPU jobs. No mining, public services, port
  scanning, or unrelated workloads.
- **Secrets:** never commit a server address, hostname, username, account ID, password, SSH
  key, or host fingerprint. Allowed identifiers: `uiu-h200`, H200 `1g.18gb`, driver
  `580.178.04`, CUDA `13.5`.
- Follow the university's monitoring, acceptable-use, and data-handling policies.
- Shared-server energy results are a separate hardware condition; do not mix them with the
  local RTX 3060 results.
- Record approved hardware, driver, CUDA, or environment changes in `docs/DECISIONS.md`
  before confirmatory work.

## 3. Never commit

- `data/processed/` or any raw SQuAD/HotpotQA text.
- Model weights (`*.gguf`, `*.safetensors`, `*.bin`, `*.pt`, checkpoints).
- `.env`, tokens, API keys, credentials, Hugging Face tokens, GitHub tokens.
- Run directories `runs/<run_id>/` (raw CSVs, logs) except the documented registry.
- Large binary artifacts, parquet files, archives, or notebooks with outputs.

Tracked by design: `data/manifest.json`, `data/README.md`, `runs/registry.csv`,
`artifacts/ledger.csv`, `artifacts/claims_evidence.csv`. Do not git-ignore these.

Before any commit that touches data or configs, run a secret scan and `git status` to
confirm no raw data or model files are staged.

## 4. Preregistration discipline

- The preregistration is frozen before the P1 confirmatory analysis. After the freeze, do
  not edit `prereg/PREREGISTRATION.md` or `prereg/analysis_plan.md` directly.
- Any deviation goes in `prereg/amendments.md` with date, original text, replacement,
  reason, and whether outcome data had been seen.
- Mirror the deviation in `docs/DECISIONS.md`.
- Never re-threshold a gate after seeing the primary outcome. Label exploratory analyses as
  exploratory.
- The analysis script must record the prereg hash and config hash.

## 5. No fabricated results

Every number in a README, doc, table, figure, or paper must trace to a row in
`runs/<run_id>/raw.csv` or to a registered analysis output derived from it. If a number is
from the pilot and not yet reproduced, label it **pilot** and cite
`artifacts/claims_evidence.csv`.

Do not invent confidence intervals, p-values, effect sizes, run IDs, or dataset sizes. If a
result is missing, write `TBD` and open an issue.

## 6. Commands

```powershell
python -m rag_energy.cli validate
pytest -q
make test
.\tasks.ps1 test
.\tasks.ps1 validate
```

`validate` parses every TOML config with the standard library and checks required keys. It
must pass without numpy, pandas, or a GPU. The smoke test has the same constraint.

## 7. Code conventions

- Python 3.12, `from __future__ import annotations` where useful.
- `src/` layout; package `rag_energy`.
- Type hints on public functions; short docstrings that state units (J, J/correct, s).
- No hidden global state. Seeds come from config, not literals in functions.
- Energy values are joules; accuracy is a proportion in `[0,1]`; depths are integers.
- Prefer pure functions in `stats/` so they can be unit-tested without a GPU.
- Keep the CLI dependency-light: `cli.py` and `config.py` import stdlib only.
- Format with `ruff format`; lint with `ruff check`.

## 8. Commit conventions

Use Conventional Commits:

- `feat:` new capability
- `fix:` bug fix
- `docs:` documentation only
- `exp:` experiment config, run registration, or analysis output
- `chore:` tooling, CI, dependencies, scaffold

Examples:

```
feat: add block-calibrated NVML integrator
fix: subtract idle baseline before block scaling
docs: clarify 5pp non-inferiority estimand
exp: register squad_qwen4b_p1 sweep
chore: pin pytest in CI
```

Do not commit generated `runs/<run_id>/` data. Commit the registry row and the config.

## 9. Definition of done

A task is done only when all four hold:

1. **Code** — implemented, typed where public, and consistent with the config schema.
2. **Test** — a test that fails before and passes after, or a documented reason a test is
   impossible (e.g. GPU-only path) plus a manual check.
3. **Docs** — README/docs updated if behavior, claims, or commands changed.
4. **Ledger** — if the task produces a result, a row in `runs/registry.csv` and, where
   applicable, `artifacts/ledger.csv` and `artifacts/claims_evidence.csv`.

A PR that changes analysis code without a prereg/amendment check is not done.

## 10. When in doubt

- Preserve the claim boundary over adding features.
- Prefer a documented negative result over a tuned positive one.
- Ask the user for permission before any action not explicitly covered by these instructions.
- Ask before deleting or rewriting user work, especially under `prereg/`, `runs/`, and
  `artifacts/`.
- Stop and report if a command would download data, use a paid API, or write outside
  `E:\PROJECT\energy-optimal-rag`.

## 11. Branch workflow (dev → main, no feature branches)

- Do all work directly on `dev`. Do not create `exp/*` or other feature branches.
- **Current exception:** the Phase 11–16 programme runs on `update` (owner request,
  2026-11-29) because the P11B confirmatory programme needs an isolated,
  auditable branch and `dev` must stay releasable.
  Merge `update` → `dev` when the programme reaches a documented boundary, and
  delete `update` then.
- Release with a single PR `dev` → `main` (admin merge if `main` is protected).
  Vercel auto-deploys from `main`.
- Delete a branch immediately after its PR is merged. The only branches that
  exist are `dev`, `main`, and at most one active work branch when the owner
  explicitly asks for isolation (e.g. a running GPU study that must not be
  disturbed).

## 12. Plan progress (Phases 11–16)

`ROADMAP.md` §4 is the plan of record, and its checkboxes are the only progress tracker.
Every agent session must treat it as live state, not background reading.

**Before starting work:**

1. Read `ROADMAP.md` §4.0 (progress ledger) and the phase you are about to touch.
2. If the work you were asked for is not in that phase, say so and ask before adding it.
3. If the phase is ⏸️ blocked, name the decision it needs (`D-A`, `D-B`, `D-D`, `D-E`,
   `D-F`) instead of proceeding.

**After finishing work:**

1. Tick the item (`- [ ]` → `- [x]`) **in the same commit as the work**.
2. Update the "last updated" line at the top of `ROADMAP.md`.
3. Update §4.0 if a phase changed status (e.g. 📋 → ⏳, ⏳ → ✅).

**Rules that keep the tracker trustworthy:**

- A tick is a claim, and it is held to §5 (no fabricated results). Tick only what is
  committed and verified — a test, a registry row, a ledger entry.
- Do not tick a gate you have not evaluated, and never tick a gate that fired. ❌ is a
  finding, reported and left alone.
- ⏸️ does not become 📋 because time passed. Only the owner's signature unblocks it.
- Do not edit §4 to match what you did; do what §4 says, or file an amendment.
- If an item is finished but its evidence is not, it stays unticked and the gap goes in
  the note.

## 13. Confirmatory GPU preflight (P11B and later)

Two P11 attempts were lost before this rule existed. Do not repeat them.

- Attempt 1 was stopped before blocks: the block arm did not randomise depth order
  and recorded no correctness, so the primary estimand could not be formed.
- P11 night 1 completed its measurements but aborted: post-idle CV 0.416, idle drift
  0.114, and k=0 repeat CV 0.336. All gated block factors passed.
- P11B night 1 completed 13,699 valid rows and all gated block factors, then aborted:
  idle drift 0.3055 and k=4 repeat CV 1.261399. P11B is closed; session 2/3 were
  not started. See `docs/P11B_SESSION1_ABORT.md`.

Before **any** confirmatory GPU session, all of the following are mandatory:

1. Read `ROADMAP.md` §4.0 and the phase's own prereg. P11B is closed as aborted;
   no P11 or P11B session may be resumed, and no future study may reuse those
   rows without a new tag, preregistration and owner decision.
2. Commit the code first. The registry/manifest must name the commit that actually
   produced the data; a dirty tree is not a valid provenance record.
3. Run `pytest -q`, `ruff check`, `ruff format --check` and
   `python -m rag_energy.cli validate`, and record the result.
4. Run at least two independent read-only subagent audits of the session path and
   the prereg/plan consistency. Fix findings and re-audit before spending GPU time.
5. Run the end-to-end smoke with a **temporary registry**. A smoke must never write
   a row into `runs/registry.csv`.
6. Confirm the frozen window: three sessions tile the frame exactly, with no
   overlap or gap. P11B uses 1,957 / 1,957 / 1,956 questions.
7. The operator locks the workstation manually and allows the configured settle time
   before pre-idle and post-idle. Use `--manual-lock --settle-s 30` for P11B; the runner
   must not issue an automatic lock command (A-010, D-043). Browser/PDF/video use on
   the metered laptop is forbidden during a session; display composition is GPU work.
8. k=0 is measured but **diagnostic-only** for calibration and repeats in P11B.
   The repeat gate covers k=4 and k=32. Never widen a gate after seeing an outcome.
9. An aborted session is immutable. A rerun requires a new study tag, a new prereg
   and an owner decision — never a quiet edit to the ledger or a repeated command.
10. Update `ROADMAP.md` §4.0 and the phase checklist in the same commit as the
    verified work.
11. P11B analysis uses the exact run-id allowlist `squad_qwen4b_p11b_n1`,
    `_n2`, `_n3`; never glob `squad_qwen4b_p11*`, which also matches aborted P11.
