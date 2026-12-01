# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Replacement study - 2026-12-01] (zero-based, no results)

### Changed
- **D-045:** the historical laptop study is superseded for the new paper by the zero-based
  Phase 1–16 plan in `UPDATE_PLAN.md`. Old registry rows are immutable and excluded; no old run ID,
  split, config or result is reused. Hard paid Vast.ai cap **$8.00**, Scenario B selected.
- **Documentation reset:** `AGENTS.md`, `ROADMAP.md`, `README.md` and `docs/` now describe the
  replacement study. Live results are `TBD`; historical numbers are labelled historical.
- **D-047:** work continues on `update`; no merge into `dev`/`main` is authorised.
- **D-048:** H200 driver/CUDA/slice environment recorded in `docs/DECISIONS.md`.

### Added
- `legacy/` — a single quarantine tree holding all Study 1 outputs, docs, scripts, configs, splits,
  paper draft and superseded decks. Historical copies of the rewritten docs are in `legacy/docs/`.
- `prereg/README.md` — status of the frozen historical preregs and the new preregs still required.
- **Guarded checkpoint/resume (D-051):** `src/rag_energy/resume.py` atomic/fsynced checkpoint
  sidecar and provenance guard; `run_depth_sweep(resume=True)` with duplicate-nonce protection;
  `scripts/45_run_session.py --resume --downtime-s`; 21 new tests including a restore drill.

### Removed
- Nothing was deleted. Paths in the registry, ledger and claims map were relinked only; hashes and
  values are unchanged.

## [Unreleased] (historical Study 1 entries below)

### Added
- **P11B session-1 to session-2 handoff** (2026-11-30): `scripts/49_advance_p11b.py`
  verifies terminal ledger/registry records, exact frame/config/prereg hashes, raw question-depth
  identity, block/repeat/context artefacts, duplicate-launch guards, clean Git state, and the
  CPU-only test/lint/format/config gates before starting session 2 with manual-lock attestation.
  On the P11B session-1 abort it correctly refused to advance and created no session-2 PID.
- **P11B confirmatory replication** (2026-11-29): new prereg
  `prereg/prereg-p11b-v1.md`, configs `p11b_squad_qwen4b` / `p11b_k7`, and D-042.
  Same 5,870-question frame and 5 pp margin; k=0 is diagnostic-only for repeats;
  the operator locks the workstation manually and the runner settles it before each idle window
  (`--manual-lock`, A-010/D-043).
- **Phase 11-16 plan of record** in `ROADMAP.md` §4, with a per-item progress ledger
  and a mandatory GPU preflight in `AGENTS.md` §13.
- **Phase 6 inference repair** (2026-11-25): `scripts/21_phase6_inference.py` and
  `analysis/phase6/` (nine outputs plus a report). Adds a context-clustered paired interval,
  a depth-versus-prompt-token model comparison, an affine fit on `k >= 1` with intervals,
  cross-fitted selection, a bootstrap interval for the P3 capture ratio, a gold-first reader
  overload test, a same-ID three-reader contrast, a cancellation decomposition, and a
  price-of-guarantee table. Results: `docs/archive/results/PHASE6_RESULTS.md`; decision D-029; claims
  C-052-C-057; tests `tests/test_phase6_inference.py`.
- **Phase 7/8/9/10 plan** in `ROADMAP.md`, with exit gates G6-G10 and a Q1 acceptance outlook.
- `docs/PLANS.md`: step-by-step metrology identification plan for the next phase.
- `CONTRIBUTING.md` now documents the `dev` -> `main` branch model and the protected `main`.

### Changed
- **Zero-based replacement study confirmed** (2026-12-01, D-045): the historical laptop programme
  is superseded for the new paper by `UPDATE_PLAN.md`; old registry rows remain immutable and are
  excluded from the replacement analysis. Hard paid Vast.ai cap $8; Scenario B selected (5,000
  nested full-grid); cloud RTX 3060 12 GB primary, RTX 3080 Ti 12 GB P14, H200 accuracy-only.
  Recoverable infrastructure failures may use guarded checkpoint resume; metrology/protocol
  failures abort.
- **P11B session 1 closed as aborted** (2026-11-30): 13,699 valid rows, zero invalid,
  seven blocks and all gated calibration factors completed. Idle drift 0.3055 and k=4 repeat
  CV 1.261399 failed the frozen gates. Session 2/3 and G11-R analysis were not started; any
  continuation requires a new study tag, preregistration and owner decision. Details:
  `docs/P11B_SESSION1_ABORT.md`.
- **P11 closed as aborted** (2026-11-29): attempt 1 stopped pre-block; the fixed
  restart completed 13,699 valid rows and passed all gated block factors, then
  aborted on post-idle CV/drift and k=0 repeat CV. No P11 verdict is claimed and
  no row is pooled into P11B. Details: `docs/RESULTS.md`, D-042.
- **Documentation consolidated** (2026-11-28): `docs/` now holds nine live guides instead of
  twenty-seven files. `docs/RESULTS.md` summarises every phase; the per-phase write-ups, the
  supervisor proposal, and the earlier presentation script moved to `docs/archive/`. The runbook,
  clean-room check, backup and Zenodo notes merged into `docs/OPERATIONS.md`; the phase plans into
  `docs/PLANS.md`; the measurement-validity note into `docs/MEASUREMENT.md`.
- `README.md` rewritten as a short entry point with a documentation index and a quick start.
- Paper writing notes moved to `paper/notes/` and paper figure/table tooling to `paper/tools/`.

### Fixed
- **CI** (2026-11-28): `ruff check` reported 21 errors and `ruff format --check` 37 unformatted
  files. Lint and formatting now pass, and all 487 tests run green locally.
- **Injected web payload removed** (2026-11-25): `web/postcss.config.mjs` carried an obfuscated
  `fromCharCode` payload appended after the export, `web/init` was added, the npm scripts were
  changed to run it, and `.gitignore` stopped ignoring `.env`. All four changes were reverted
  and `web/init` deleted. `main` was never infected. Credentials in `.env` and
  `web/.env.local` should be rotated.
- Paper held at 30 pages after the Phase 6 additions by removing the reporting-checklist table
  and the simulation illustration figure.

- Public research website under `web/` (Next.js App Router, React 19, Tailwind 4): home,
  research, method, pilot results, roadmap, and about pages plus a keyboard-driven slide deck.
- `docs/archive/results/PILOT_EVIDENCE.md`: every pilot claim with its value, source document, and status, plus
  an explicit statement that the pilot raw CSVs are not in this repository.
- Stdlib-only unit tests for scoring, the ratio estimand and delta variance, affine fit,
  elasticity and identity gap, Holm, energy integration/idle/blocks/meter/nonce,
  chunking/splits/manifest, and BM25.
- `docs/DECISIONS.md` entries D-009–D-011, pilot claim rows in `artifacts/claims_evidence.csv`
  (`run_id=pilot`), and ledger row `A-0001` for `docs/archive/results/PILOT_EVIDENCE.md`.
- P1 confirmatory analysis (`src/rag_energy/stats/p1.py`): paired non-inferiority, paired
  question bootstrap, identity and `N*` intervals, margin/scoring sensitivity, gates, and a
  prereg-hash refusal in `scripts/05_analyze.py`.
- P1 started on 2026-11-15 under D-022 after the P0 calibration failure; the preregistration is
  frozen at `prereg-freeze-v1` (hash `fb9e5bcf…`). No P1 result exists yet.

### Changed
- P1 COMPLETE (2026-11-15): 7,000/7,000 rows, 0 invalid, calibration 7/7. The pre-registered
  5 pp non-inferiority claim is **not supported**: `A(4)-A(32) = -4.30 pp`, one-sided 95%
  lower bound `-6.17 pp`, `p = 0.2691`; savings `58.17%` [56.02, 60.14]. H1/H4 supported,
  H3 fails, K3/K5/G1/G2 fail, G3 passes. The static 5 pp policy claim is dead; the 2 pp claim
  remains dead. See `docs/archive/results/P1_RESULTS.md`.
- One analysis population and failure rule in README, implementation plan, protocol,
  preregistration, analysis plan, and proposal: failed or empty generations after a completed
  request are wrong answers and stay in; rows are invalid only for a protocol violation;
  descriptive statistics use valid rows at each depth; the paired test uses questions with valid
  rows at both `k = 4` and `k = 32`.
- 5 pp pilot language is now "pilot signal — not certified"; the proposal reports `P = .537` for
  the 5 pp selection, and the rerun must report the non-inferiority test and the selection
  probability separately.
- Policy split wording: 600/200/200 is a target; hashed per-question assignment can shift the
  realized counts, which are reported; there is no test-set tuning and the test split is
  evaluated once.
- Power planning default discordant rate is 0.08 in `scripts/06_power.py` and the `power.py`
  docstring; the stale 0.145 and 1.2 pp claim is removed.
- `delta_method_variance` now rejects negative energy and non-binary correctness, matching
  `ratio_of_expectations`; regression tests cover both cases.
- Configs: the boundary probe retrieves top-64; HotpotQA uses whole-paragraph retrieval; the
  analysis config validates the policy split against `n_questions = 1000`; Hugging Face
  replication dependencies are an optional `hf` extra.
- `prereg/PREREGISTRATION.md` and `prereg/analysis_plan.md` status lines record the 2026-11-11
  pre-freeze revision, then froze at `prereg-freeze-v1` on 2026-11-15.
- P0 harness FAILED (2026-11-15): the first run had block factors 0.732 cold / 1.676 warm and
  46.4% idle CV; the clean `_r3` sweep was valid (1,400/1,400, 0 invalid, idle CV 1.12%) but
  the `k=0` `factor_csv` was 0.7944, below 0.8. No `blocks.json`, repeat CV, or calibrated
  analysis exists; `_r3` is registered `invalid`. P1 started under D-022, not because the gate
  passed.

### Planned
- P2 1.5B replication, HotpotQA distractor, boundary probe, energy taxes.
- P3 query-conditional policy with a 600/200/200 split.

## [0.1.0] - 2026-11-09

### Added
- Initial public research-repository scaffold.
- Governance: README, ROADMAP, AGENTS, CONTRIBUTING, SECURITY, CODE_OF_CONDUCT,
  CITATION.cff, MIT and CC BY 4.0 licenses, data-license policy.
- Installable `rag_energy` package with a standard-library-only config validator and CLI.
- TOML configs for base settings, SQuAD and HotpotQA runs, depth grids, energy taxes, and
  preregistration parameters.
- Data policy, manifest schema placeholder, run registry, artifacts ledger, and
  claims-evidence map.
- Documentation drafts: implementation plan, protocol, measurement, data card, risks,
  runbook, and decision log.
- Preregistration draft, detailed analysis plan, and amendment log.
- CI workflow for Python 3.12, issue templates, and pull-request template.
- Smoke tests that pass without numpy, pandas, torch, or a GPU.

### Notes
- No confirmatory results. The pilot is reported as MARGINAL.
- The static 2 pp claim is dead; 5 pp non-inferiority is the primary direction and has not
  been certified.
- The 78.8% oracle gain is an upper bound, not a learned-policy result.
