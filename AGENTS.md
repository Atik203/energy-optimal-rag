# AGENTS.md — operating instructions for AI agents

This file is for any AI coding agent working in this repository. Read it before editing.
It is project-specific and overrides generic habits. `UPDATE_PLAN.md` is the plan of record for
the replacement study; this file tells you how to work inside it.

## 0. Programme state — live (2026-12-04)

**Done:**
- Documentation reset for the zero-based study; all Study 1 material quarantined in `legacy/`.
- D-045–D-053 recorded. D-049 keeps the title; D-050 confirms P16 NQ-open; A-011 fixes the G11b
  kill-gate wording without editing the frozen prereg.
- Five preregs frozen under `replacement-freeze-v1`, hashes verified. P14's new G14 label was
  adopted on 2026-12-04 (A-033/D-088).
- Guarded checkpoint/resume implemented and tested (atomic fsynced sidecar, provenance/window/idle
  guards, no duplicate nonce, interrupted-vs-aborted status, restore drill).
- All question frames locked with digests: dev 10,570 / nested 5,000 / remainder 5,570,
  HotpotQA 500, SQuAD train 10,500, pilot 200 (disjoint) and NQ-open 1,000. The fixed 1M-passage
  NQ corpus and sparse-index digest are pinned. Four H200 model revisions and vLLM 0.34.0 pinned
  from read-only metadata.
- Two independent read-only audits completed; HIGH findings fixed.

**Doing:** two post-fix read-only audits returned **code SAFE** and **documentation PASS**; total-cost
offer comparison written to `docs/CLOUD_OFFERS.md`. D-057 (2-core host) was superseded by D-058:
wait for a full RTX 3060 12 GB with **≥6 effective cores**, display inactive; the watcher
adjusted/effective ceiling is now **$0.100/h** (D-076). The $8 hard cap is unchanged.
Owner override D-077/A-019 rented offer `60800112` with `--disk 80`; instance `63891410` was active
at `$0.13926/h` and was **destroyed** on 2026-12-04 after local verification. Scenario A ran first;
the 5,000 expansion was deferred. H200 is still held by another user; the real-work chain waits for
VRAM. Free H200 setup is per `docs/H200_SETUP.md`. P14 was aborted (idle drift and repeat CV) and
its host destroyed; no 3080 Ti energy claim exists.

**Next:** P0/P1/P11 `_v2` complete (**19,540 valid rows**). P11m is a **negative metrology result**:
repeat CV at k=4 was 0.525 (v2) then 0.175 (v3, after the A-031 warmup fix), both above the frozen
0.15; it stays `aborted` and is not re-thresholded (A-032/D-087). The P1b expansion completed
7,000 rows but **6,999 valid** (one over-context `k=32` row); the all-valid gate is **NOT met**
and the arm is **incomplete exploratory only** (A-035/D-090). A supplemental 4,608-context
single-cell run (`p1b_overflow_qwen8b_v2`, `valid=1`) is kept separate and not merged (A-036/D-091).
P8 completed 600/600 valid. All `_v1` rows remain invalid (`model_reload`, D-081). The 3060 host
was verified locally and **destroyed** on 2026-12-04. H200 waits on VRAM. P14 on `64067433` was **aborted** (idle drift 0.1164, repeat CV k=4 0.2120);
its 1,000 valid sweep rows give a descriptive accuracy contrast only. Planned 3060 offers
`60500163`/`59241170` are gone; credit read **8.83 USD** before the 3060 rental and **5.18 USD**
before the energy-v2 rental.
BGE-base is pinned; Ollama is not used (D-054). P14 is aborted under A-033/D-088 and its host is
destroyed; the paper draft reports the 3060 and 3080 Ti accuracy contrasts and the failed metrology
only. The **energy-v2** campaign completed under A-037/A-038/A-039/A-041: run
`energy_3060_6570_qwen8b_v1_n1`, 13,140/13,140 valid, **G11-R PASSED** (accuracy -2.65 pp,
one-sided lower -3.45 > -5; block saving 72.56 % [69.97, 74.83] >= 20 %; repeat CV
0.1456/0.0665; idle drift 1.49 %). Instance `64090852` was verified locally and **destroyed**.
No merge into `dev`/`main` is authorised.

**H200 rerun (2026-12-06):** the corrected Qwen-only `h200r_*` queue finished **13/13 arms, 59,542
rows**, downloaded and hash-verified (26/26 `raw.csv` byte-identical to the host). All arms are
`completed`; P2b **21,139/21,140** and P12 train **20,999/21,000** each miss one `k=32` cell, which
was re-measured separately at 4,608 context (`h200s_p2b_fill_qwen14b_v1`, `h200s_p12_fill_qwen8b_v1`,
`valid=1`, not merged; A-042/A-043, D-101/D-102). P16 is **6,002/7,000** because its whole `k=32`
depth (998 of 1,000 questions) exceeds the frozen 4,096 context; that depth is re-measured at 12,288
context in `h200s_p16_k32_qwen8b_v1` (A-044/D-103). H200 remains accuracy-only and descriptive; no
arm is confirmatory and no joule claim is made from it. **The H200 host copy was deleted on
2026-12-06** after a final `runs/` archive (`8b2e2c5d…`) and 27/27 checkpoint-hash checks; the local
copy and `runs/registry.csv` are now the evidence (D-104, `docs/H200_SETUP.md`). Tail gates
G12/G13/G16 were evaluated descriptively from `paper/analysis/gate_tail.json` (G12 pass, G13 null,
G16 pass with the A-044 supplemental `k=32` disclosed). The exploratory CPU tail under
A-045/D-107 (`paper/analysis/exploratory_tail.json`) evaluated P4 R×Q and G4/G8/K3/K5 on existing
registered rows: G4 policy upper bound 3.26 pp < 5 pp; G8 router null, capture −0.75 pp; K3 0.427
< 0.80 and K5 span 5 > 1, unstable diagnostics; still no GPU spend and no confirmatory weight. G15
and the paper author fields remain open.

## 1. Read first

Before changing code or analysis, read:

1. `README.md` — current status and repository map.
2. `UPDATE_PLAN.md` — **the zero-based Phase 1–16 replacement plan** (authoritative).
3. `ROADMAP.md` — **§4 is the live progress tracker**, one tick per item; §1–2 are the claim
   boundary.
4. `docs/RESULTS.md` — what is known. For the replacement study every result is `TBD`.
5. `docs/IMPLEMENTATION_PLAN.md`, `docs/MEASUREMENT.md`, `docs/PROTOCOL.md` — design and methods.
6. `docs/DECISIONS.md` — D-045/D-046/D-047/D-048 are the current programme decisions.
7. `prereg/README.md` — preregistration status. The frozen Study 1 preregistrations under
   `prereg/` are read-only historical evidence; the replacement study needs **new** preregs.

`legacy/` is the quarantined Study 1 material. It is immutable and excluded from the new analysis.
Read it only to understand where a historical number came from — never to plan new work.

If a request conflicts with the claim boundary, say so before implementing it. Do not silently
strengthen a claim, add a "certified" result, introduce a universal `k*`, or reuse an old run ID.

## 2. Environment

- Python 3.12 at `C:\ProgramData\anaconda3\python.exe`; conda environment `energy-optimal-rag`.
- OS: Windows. Shell examples use PowerShell; `Makefile` is for POSIX/CI parity.
- **Primary energy condition:** paid Vast.ai RTX 3060 12 GB, offer `60500163`, `$0.0516/h`,
  12 CPU cores, 31.3 GB CPU RAM, 758 GB disk, reliability 0.9903. Batch size **1**, one model,
  one quant, one engine: **vLLM 0.34.0**, selected by the owner (D-054/A-012); Ollama is not used.
  Budget fallback `59241170` ($0.0681/h, 4 cores, 27 GB disk) only if the
  image/model cache does not fit. Hard paid cap **$8.00** (D-045). Both planned offers are now
  dead; no host change or paid launch is authorised until the owner signs a D-045 amendment (D-053,
  §0). The $0.051/h candidate expired; cheapest suitable on-demand is now `45602525` at
  $0.121/h (adjusted $0.132/h). Spot is forbidden for confirmatory energy by `UPDATE_PLAN.md` §11(8).
  See `docs/CLOUD_OFFERS.md` and the background watcher log. Not selected.
- **Secondary energy condition:** RTX 3080 Ti 12 GB for P14, offer `59438739`, `--disk 50`
  (~$0.1646/h all-in), 500 paired IDs at `k=4/32`, 1,980 windows, reported separately. Never pooled
  with the 3060 and not a same-family replication. G14 is descriptive (A-033/D-088).
- **Accuracy-only condition:** university H200 `1g.18gb` slice via alias `uiu-h200`, free but
  shared. Driver `580.178.04`, CUDA `13.5` (recorded in D-048). One job at a time; `tmux`/`screen`;
  stop idle jobs; project space only; ≤200 GB; no sudo, driver, clock, power-limit or MIG changes;
  no energy claim from H200.
- **Primary reader:** Qwen3-8B official AWQ 4-bit, pinned revision. H200 panel (accuracy only):
  Llama 3.1 8B Instruct AWQ-INT4, Qwen3-14B Q4/AWQ, Gemma 4 12B QAT W4A16. Thinking disabled.
  Do not use Qwen3.5-9B community "AWQ" as the primary.
- Do not install CUDA toolkits, download model weights, change GPU power modes, or launch a paid
  instance without asking. Stop and report if a command would download data, use a paid API, or
  write outside `E:\PROJECT\energy-optimal-rag`.

### Shared university GPU server

- Access: SSH via alias `uiu-h200` only. Do not expose ports or create another connection method.
  The alias resolves to the current shared host (Server-112, Ubuntu 24.04) and uses key-based auth;
  no address, account name or password is stored in the repository.
- **GPU work on this host must go through Task Spooler** (`ts`), never directly: enqueue with
  `ts -G 1 <command>`, inspect with `ts -l` / `ts -c <id>`, and keep `TS_VISIBLE_DEVICES=0` so only
  the `1g.18gb` slice is used. Interactive shells are for setup and inspection only.
- GPU: H200 MIG `1g.18gb`, **18 GB VRAM maximum**. Use only this slice.
- Do not change GPU clocks, power limits, MIG settings, SSH daemon, host keys, account name, login
  method, or other users' `authorized_keys`.
- Storage: **200 GB maximum**. Check `df -h` and `du -sh`; stay inside the project space; do not
  change mounts, quotas or permissions; do not delete other users' files.
- Python: project-local `venv` or conda environment only. No system-wide packages or `sudo` without
  administrator approval.
- Secrets: never commit a server address, hostname, username, account ID, password, SSH key or host
  fingerprint. Allowed identifiers: `uiu-h200`, H200 `1g.18gb`, driver `580.178.04`, CUDA `13.5`.
- Follow the university's monitoring, acceptable-use and data-handling policies.
- Record approved hardware, driver, CUDA or environment changes in `docs/DECISIONS.md` before
  confirmatory work.

## 3. Never commit

- `data/processed/` or any raw SQuAD/HotpotQA/NQ text.
- Model weights (`*.gguf`, `*.safetensors`, `*.bin`, `*.pt`, checkpoints).
- `.env`, tokens, API keys, credentials, Hugging Face / GitHub tokens.
- Run directories `runs/<run_id>/` (raw CSVs, logs) except the documented registry.
- Large binary artifacts, parquet files, archives, or notebooks with outputs.

Tracked by design: `data/manifest.json`, `data/README.md`, `runs/registry.csv`,
`artifacts/ledger.csv`, `artifacts/claims_evidence.csv`, and the quarantined `legacy/` tree. Do not
git-ignore these.

Before any commit that touches data or configs, run a secret scan and `git status` to confirm no
raw data or model files are staged.

## 4. Preregistration discipline

- A **new master preregistration** and phase tags must be frozen before any replacement data.
  The old `prereg/PREREGISTRATION.md`, `analysis_plan.md` and phase preregs are frozen historical
  records: do not edit them directly.
- Any deviation goes in `prereg/amendments.md` with date, original text, replacement, reason, and
  whether outcome data had been seen. Mirror it in `docs/DECISIONS.md`.
- Never re-threshold a gate after seeing an outcome. Label exploratory analyses as exploratory.
  The 5 pp margin, 20 % savings floor and 120 s cooldown are fixed (D-045).
- The analysis script must record the prereg hash and config hash.

## 5. No fabricated results

Every number in a README, doc, table, figure or paper must trace to a row in a **new**
`runs/<run_id>/raw.csv` or to a registered analysis output derived from it. The replacement study
has no results yet: write `TBD` and open an issue. Historical Study 1 numbers may be quoted only
when explicitly labelled historical and cited through `artifacts/claims_evidence.csv` or
`legacy/`.

Do not invent confidence intervals, p-values, effect sizes, run IDs or dataset sizes. Do not treat
a pilot signal as a confirmatory result.

## 6. Commands

```powershell
python -m rag_energy.cli validate
pytest -q
make test
.\tasks.ps1 test
.\tasks.ps1 validate
```

`validate` parses every TOML config with the standard library and checks required keys. It must
pass without numpy, pandas or a GPU. The smoke test has the same constraint.

## 7. Code conventions

- Python 3.12, `from __future__ import annotations` where useful.
- `src/` layout; package `rag_energy`.
- Type hints on public functions; short docstrings that state units (J, J/correct, s).
- No hidden global state. Seeds come from config, not literals in functions.
- Energy values are joules; accuracy is a proportion in `[0,1]`; depths are integers.
- Prefer pure functions in `stats/` so they can be unit-tested without a GPU.
- Keep the CLI dependency-light: `cli.py` and `config.py` import stdlib only.
- Format with `ruff format`; lint with `ruff check`. `legacy/` is excluded from both.
- New run IDs, new splits, new configs and pinned model/engine revisions only. No prefix glob that
  can match an old or aborted run.

## 8. Commit conventions

Use Conventional Commits:

- `feat:` new capability
- `fix:` bug fix
- `docs:` documentation only
- `exp:` experiment config, run registration, or analysis output
- `chore:` tooling, CI, dependencies, scaffold

Examples:

```
feat: add guarded session resume
fix: subtract idle baseline before block scaling
docs: align the roadmap with the replacement plan
exp: register squad_qwen8b_p1 sweep
chore: quarantine historical outputs
```

Do not commit generated `runs/<run_id>/` data. Commit the registry row and the config.

## 9. Definition of done

A task is done only when all four hold:

1. **Code** — implemented, typed where public, consistent with the config schema.
2. **Test** — a test that fails before and passes after, or a documented reason a test is
   impossible (GPU-only path) plus a manual check.
3. **Docs** — README/docs updated if behavior, claims or commands changed.
4. **Ledger** — if the task produces a result, a row in `runs/registry.csv` and, where applicable,
   `artifacts/ledger.csv` and `artifacts/claims_evidence.csv`.

Tick the matching `ROADMAP.md` §4 item in the **same commit**. A PR that changes analysis code
without a prereg/amendment check is not done.

## 10. When in doubt

- Preserve the claim boundary over adding features.
- Prefer a documented negative result over a tuned positive one.
- Ask the user for permission before any action not explicitly covered by these instructions.
- Ask before deleting or rewriting user work, especially under `prereg/`, `runs/`, `artifacts/`
  and `legacy/`.
- Stop and report if a command would download data, use a paid API, or write outside
  `E:\PROJECT\energy-optimal-rag`.

## 11. Branch workflow

- Work directly on `update`. No feature branches. `dev` and `main` are untouched.
- **No merge is authorised** (owner instruction, 2026-12-01). Do not merge `update` into `dev` or
  `main`, and do not open a release PR, without a new explicit owner decision.
- The historical branches still carry the original layout; `update` carries the quarantined,
  replacement-study layout. Do not force-push without asking.

## 12. Plan progress (Phases 1–16)

`ROADMAP.md` §4 is the plan of record and its checkboxes are the only progress tracker. Treat it as
live state, not background reading.

**Before starting work:**

1. Read `ROADMAP.md` §4.0 and the phase you are about to touch.
2. If the work is not in that phase, say so and ask before adding it.
3. If the phase is ⏸️ blocked, name the decision it needs instead of proceeding.

**After finishing work:**

1. Tick the item (`- [ ]` → `- [x]`) in the same commit as the work.
2. Update the "last updated" line at the top of `ROADMAP.md`.
3. Update §4.0 if a phase changed status (📋 → ⏳ → ✅).

A tick is a claim held to §5. Tick only what is committed and verified. Do not tick a gate you have
not evaluated. ⏸️ does not unblock because time passed; only an owner signature does. If work is
done but evidence is not, leave it unticked and record the gap.

## 13. Confirmatory GPU preflight

No paid session may start until every item is satisfied and recorded:

1. New master and phase preregistrations frozen; hashes recorded; no old prereg reused.
2. Code committed first — registry/manifest must name the commit that produced the data.
3. `pytest -q`, `ruff check`, `ruff format --check` and `cli validate` all green.
4. Two independent read-only subagent audits of the session path and prereg/plan consistency;
   fix findings and re-audit before spending GPU time.
5. End-to-end smoke with a **temporary registry** — never write a row into `runs/registry.csv`.
6. Exact run IDs and frozen question frames confirmed; no glob that matches an old run.
7. Checkpoint/resume tested: atomic raw append, sidecar with config/model/prereg/host/commit,
   SHA-256, no duplicate `(question_id, k)` or nonce, restore drill on a temporary registry.
8. Live Vast.ai quote projects the whole campaign at or below **$8.00**.
9. H200 environment, CPU RAM, disk and 200 GB quota recorded (D-048) before accuracy-only work.
10. `ROADMAP.md` §4 and `docs/DECISIONS.md` updated in the same commit as the verified work.

An aborted session is immutable. A rerun needs a new study tag, a new prereg and an owner decision.
Never widen a gate after seeing an outcome. Old P11/P11B run IDs and rows are historical and must
not be resumed or reused.
