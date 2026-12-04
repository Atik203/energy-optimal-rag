# Preregistration status

**Replacement study (D-045):** the master and four phase preregs were frozen on **2026-12-01**
under tag `replacement-freeze-v1`. Hashes are in [`FREEZE_REPLACEMENT.md`](FREEZE_REPLACEMENT.md)
and in `.sha256` sidecars. **No replacement data may be collected until the pre-data fields listed
in each prereg exist in `data/manifest.json` and their manifest hash is written into the run
sidecar.** Filling those fields is not a preregistration edit; changing a frozen design is.

| File | Tag | Covers | Status |
|---|---|---|---|
| `prereg-replacement-master-v1.md` | `replacement-master-v1` | H1–H7, G11-R, frame, model, gates | frozen |
| `prereg-p12-v1.md` | `p12-v1` | 10,500 train, seeds, `k=0`, G11b/G12 | frozen |
| `prereg-p13-v1.md` | `p13-v1` | dense-vs-BM25 2×2, 16k probe, G13 | frozen |
| `prereg-p16-v1.md` | `p16-v1` | NQ-open, 1M index, G16 | frozen |
| `prereg-p2-v1.md` | `p2-v1` | P2a HotpotQA transport + P2b H200 panel | frozen 2026-12-02 (audit gap) |
| `prereg-p14-v1.md` | `p14-v1` | 3080 Ti separate condition, G14 | frozen; **G14 label adopted 2026-12-04 (A-033/D-088); A-033 supersedes the dead offer and ~3,980 estimate; A-034 pins repeat depths and launch guards - may run** |
| `prereg-rerun-v1.md` | `replacement-rerun-v1` | P0/P1/P11/P11m/P1b/P8 rerun after the `model_reload` defect | frozen 2026-12-04; `_v1` rows immutable and invalid (D-081) |
| `prereg-energy-v2.md` | `energy-v2` | Fresh 3060 6,570-question energy session after P11m/P14 metrology failures | frozen 2026-12-04; A-037/D-094; superseded by v2b under A-039 |
| `prereg-energy-v2b.md` | `energy-v2b` | Re-frozen v2 after the audit: 120 s cooldown unchanged, context-clustered accuracy, seeded random order | frozen 2026-12-04; A-039/A-040/D-097/D-098; hash `727e434f…`; thresholds unchanged |

Pre-data fields still required before the pilot: exact model/engine revisions and quant formats,
frame digests and split IDs, index and corpus SHA-256 values. They are recorded in the manifest,
not by editing a prereg.

## Historical files — read-only

`PREREGISTRATION.md`, `analysis_plan.md`, `FREEZE.md`, `measurement_hardening_prereg.md`,
`prereg-p11-v1.md`, `prereg-p11b-v1.md`, `qc_prereg.md`, `qc_router_prereg.md` and their `.sha256`
sidecars belong to the closed Study 1. They are frozen audit evidence: **do not edit them directly**
(`AGENTS.md` §4). Their runs and rows are excluded and preserved in `legacy/`. Some historical
`.sha256` sidecars were computed over CRLF bytes on Windows; they are valid on a Windows checkout
and must not be rewritten to make a Linux checkout pass. The five replacement-study hashes are
LF-portable and match on both hosts (see `docs/H200_SETUP.md`).

`amendments.md` is the **live amendment log**: A-001–A-010 are historical, A-011 is the first
replacement-study amendment. Append new entries there; never rewrite an existing entry.

Any deviation from a **new** frozen prereg goes into `amendments.md` with date, original text,
replacement, reason and whether outcome data had been seen, and is mirrored in
`docs/DECISIONS.md`. Never re-threshold a gate after seeing an outcome.
