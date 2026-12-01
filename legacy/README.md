# Legacy — all historical Study 1 material (quarantined)

**Quarantined:** 2026-12-01 · **Authority:** D-045 (`docs/DECISIONS.md`), zero-based replacement
plan (`UPDATE_PLAN.md`). **Status:** immutable historical evidence, **excluded from the replacement
study**. Nothing here may be reused as a run ID, split, config, model revision, gate, result or
claim in the new Phase 1–16 programme.

This is a move, not a deletion: files are preserved verbatim and only their paths changed.
`dev`/`main` still hold the original layout; `update` carries this single quarantine tree. Because
`update` is a descendant of `dev`, merging it propagates the new layout.

## Layout — one folder, old paths in the left column

| Before | Now | Contents |
|---|---|---|
| `analysis/` | `legacy/analysis/` | 116 registered Study 1 analysis outputs + its README |
| `artifacts/release/` | `legacy/release/` | 9 sanitized per-query tables + its README |
| `configs/runs/`, `configs/grid/`, `configs/taxes/` | `legacy/configs/` | Old run, grid and energy-tax TOMLs |
| `data/splits/` | `legacy/splits/` | 6 old SQuAD/HotpotQA/P11/P11B/QC split ID lists |
| `docs/archive/`, `docs/PLANS.md`, `docs/P11B_*.md` | `legacy/docs/` | Historical plans, results, proposals and P11B reports |
| `docs/DECISIONS.md` (2026-12-02 snapshot) | `legacy/docs/DECISIONS_full_history.md` | Full original decision log (56 entries); live file is a quick index |
| `paper/main.tex`, `paper/figures/`, `paper/tools/`, `paper/notes/` | `legacy/paper/` | Old manuscript, figures, table generators and writing notes |
| `scripts/12_*` … `scripts/47_*` (old analyses) and `scripts/49_*` … `scripts/89_*` (one-off patches) | `legacy/scripts/` | 77 old-study scripts; the live pipeline keeps `00`–`11`, `19`, `20`, split/session/smoke scripts and deck figure generators |
| `Slides/Energy_Methodology_Presentation.pptx`, `Slides/reference/` | `legacy/Slides/` | Superseded deck v1 and external reference deck |

## Deliberately **not** here (still live)

- `src/`, `tests/` — code under test; `_split_path()` in `runner.py` resolves both split trees.
- `configs/base.toml`, `configs/analysis/prereg.toml` — live schema; new run configs go in `configs/`.
- `prereg/` — frozen preregistrations, hashes and amendments; the audit trail stays put per
  `AGENTS.md` §4.
- `runs/registry.csv`, `artifacts/ledger.csv`, `artifacts/claims_evidence.csv`,
  `data/manifest.json`, `data/README.md` — tracked-by-design provenance (`AGENTS.md` §3).
- `README.md`, `ROADMAP.md`, `UPDATE_PLAN.md`, `AGENTS.md`, `CHANGELOG.md`, licences and releases.
- `docs/DECISIONS.md`, `MEASUREMENT.md`, `PROTOCOL.md`, `RESULTS.md`, `IMPLEMENTATION_PLAN.md`,
  `OPERATIONS.md`, `RISKS.md`, `DATA_CARD.md` — read-first and measurement rules.
- `paper/` — only the reusable LaTeX class, bibliography and a fresh-paper README remain.
- `Slides/` — current 13-slide deck, speaker script, GPU guide and figures.
- `web/` — the public site.

## Pointer maintenance done with the move

- `artifact_path` in `artifacts/ledger.csv` and `artifacts/claims_evidence.csv`:
  `analysis/...` → `legacy/analysis/...`.
- `config_path` in `runs/registry.csv`: `configs/...` → `legacy/configs/...`.
- Tests that exercise old scripts, splits or configs now load them from `legacy/`.
- `test_smoke` now requires the 2 live schema configs instead of the old 32-config tree.

**No row content, hash, count, p-value or estimate was changed** — only file paths, so every
historical number still resolves to the same byte-identical artifact. Historical prose may still
quote pre-quarantine paths; use the path map above.

## Rule for agents

Everything here is read-only historical evidence. For new work read `UPDATE_PLAN.md`, `AGENTS.md`
and the live preregistrations. Per `AGENTS.md` §5, no number from this directory may appear in the
new paper unless explicitly labelled historical and cited through the evidence map.
