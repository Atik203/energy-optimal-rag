# Preregistration status

**Replacement study (D-045):** no new preregistration is frozen yet. **No replacement data may be
collected, and no confirmatory analysis may run, until the new preregs below exist and their hashes
are recorded.**

## Live requirements (all open)

| File | Must fix before |
|---|---|
| new master preregistration + phase tags | any replacement data |
| `prereg-p12-v1.md` | P12 train work |
| `prereg-p13-v1.md` | P13 dense-vs-BM25 |
| `prereg-p16-v1.md` | P16 NQ-open indexing |
| P14 prereg or amendment | P14 3080 Ti work |

The master must record the plan hash, config hash, exact run IDs, question frames, engine/model
revisions, the 5 pp margin, the 20 % savings floor, the 120 s cooldown and the gate definitions in
`UPDATE_PLAN.md` §5–§6. Phase preregs must follow the itemised lists in `UPDATE_PLAN.md` §12.

## Historical files — read-only

`PREREGISTRATION.md`, `analysis_plan.md`, `FREEZE.md`, `amendments.md`,
`measurement_hardening_prereg.md`, `prereg-p11-v1.md`, `prereg-p11b-v1.md`, `qc_prereg.md`,
`qc_router_prereg.md` and their `.sha256` sidecars belong to the closed Study 1. They are frozen
audit evidence: **do not edit them directly** (`AGENTS.md` §4). Their runs and rows are excluded.
Deviations for the new study go into new files; any deviation from a new frozen prereg goes into
`amendments.md` with date, original text, replacement, reason and whether outcome data had been
seen, and is mirrored in `docs/DECISIONS.md`.

Never re-threshold a gate after seeing an outcome.
