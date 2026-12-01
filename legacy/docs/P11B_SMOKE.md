# P11B end-to-end smoke — 2026-11-30

- **Producing commit:** `c60d366`
- **Command:** `python scripts/48_smoke_session.py --config configs/runs/p11b_squad_qwen4b.toml --limit 3 --cooldown 2 --manual-lock --settle-s 10 --allow-metrology-abort`
- **Temporary root:** `C:\Users\atiku\AppData\Local\Temp\p11_smoke__fmh12d7`
- **Registry isolation:** temporary registry; no row written to `runs/registry.csv`
- **Screen lock:** manual attestation only; no automatic lock command
- **Result:** **PLUMBING PASS**

## Evidence

- Sweep wrote 21 rows at depths `[0, 1, 2, 4, 8, 16, 32]`.
- Block order was `[0, 8, 32, 4, 2, 16, 1]`, seed `20262139`.
- Blocks, repeat file, session ledger, manifest and context map were all created.
- Manifest recorded session `n1`, split digest prefix `541adda9d3310018`, and 2,012 contexts.
- Context/fold map contained three rows.
- Pre-idle CV was `0.0045`.

The tiny three-question smoke aborted on metrology gates, as expected:

- calibration failed at `k=[16, 1]`;
- repeat CV at `k=4` was `0.737629 > 0.15`.

The explicit `--allow-metrology-abort` waiver permits this tiny-sample metrology abort while requiring every plumbing artefact to exist. This is not a P11B confirmatory result and no real registry row was created.
