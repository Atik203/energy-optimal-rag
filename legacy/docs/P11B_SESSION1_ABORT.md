# P11B session 1 — terminal abort record

- **Run ID:** `squad_qwen4b_p11b_n1`
- **Status:** `aborted`
- **Producing commit:** `be6e5ec`
- **Prereg SHA-256:** `ecddab85764337ad26894059229dbc2e3082e8c6dab39add07c063b64800b93a`
- **Effective config SHA-256:** `568e2ed096b135a120084abfbdf1cf4a96db4a483526dbcf29b43886383d9636`
- **Frame digest:** `541adda9d3310018d8c66e47e3d2aac97a179e56e7758e70828978a658ec5ef5`
- **Started UTC:** `2026-11-29T18:43:53Z`
- **Finished UTC:** `2026-11-29T23:43:00Z`
- **Manual-lock attestation:** recorded; no automatic lock command
- **Settle:** 30 s

## Measurement completion

- Raw rows: **13,699**
- Unique questions: **1,957**
- Invalid rows: **0**
- Seven 200-question blocks completed.
- Repeats measured at k=0, k=4 and k=32.
- All six gated calibration factors passed:
  k=1 1.126917, k=2 1.153663, k=4 1.250923, k=8 1.309731,
  k=16 1.319954, k=32 1.142810.
- k=0 factor 0.604082 is recorded but diagnostic-only.

## Terminal gates

| Gate | Observed | Frozen rule | Result |
|---|---:|---:|---|
| Pre-idle CV | 0.0083 | ≤ 0.05 | pass |
| Post-idle CV | 0.0073 | ≤ 0.05 | pass |
| Idle drift | 0.3055 | < 0.10 | **fail** |
| k=4 repeat CV | 1.261399 | ≤ 0.15 | **fail** |
| k=32 repeat CV | 0.036015 | ≤ 0.15 | pass |
| k=0 repeat CV | null | diagnostic-only | not gated |

The terminal reason is:

```text
idle drift 0.306 >= 0.1; repeat CV at k=4 is 1.261399 > 0.15
```

## Consequences

- P11B is closed as `aborted`; session 2 and session 3 were not started.
- The handoff guard refused to advance and created no session-2 PID.
- No G11-R analysis was run and no confirmatory accuracy or energy verdict is claimed.
- The aborted ledger and raw rows remain immutable and are not pooled with P1 or P11.
- Any continuation requires a new study tag, a new frozen preregistration and an owner decision.
  No threshold, frame, sample-size or gate relaxation is permitted.

## Artefact hashes

| Artefact | Bytes | SHA-256 |
|---|---:|---|
| `raw.csv` | 2,883,368 | `f0960eb45ecac023f952d95838e296046ae73ff8aca6d91ef8204243f04f088a` |
| `blocks-night-1.json` | 281,412 | `fe2d6ebeb51b55599b9161074f9d6632c49cddacd5af35b7d7a2825ed1d27895` |
| `repeat-night-1.json` | 13,097 | `be92ed2a7f9492490e2bca56347eb15d274c019c04af321195503b02c91e833e` |
| `manifest.json` | 1,751 | `f4e0afffac1c1fad419c2e2817dc8306bc2bff8f1f3774b0cde76a5e2e55966a` |
| `context_map.json` | 242,807 | `8b35efe11467cd69d7e95be8a00e903f3fe06bfe1586e1840e51f7e1994a42c2` |
| `session.json` | 1,209 | `bb5e27173f03ab68e6ab5b4384c5183d8e6239865ad681996347f48b7df781d0` |
