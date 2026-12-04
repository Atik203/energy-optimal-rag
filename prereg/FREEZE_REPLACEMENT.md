# Freeze record — replacement study preregistrations

**Frozen:** 2026-12-01 · **Recorded UTC:** 2026-12-01T17:24:12Z · **Tag:** `replacement-freeze-v1`
**Authority:** D-045, D-046, D-049, D-050. These are design intents, not results.

The files below were written before any replacement data. Their SHA-256 sidecars are
authoritative: any edit after this record is an amendment in `prereg/amendments.md`,
mirrored in `docs/DECISIONS.md`. Pre-data fields (model revisions, engine version, frame
digests, index and corpus hashes) are recorded in `data/manifest.json` before the first row
and hashed into the run sidecar; filling them is not a preregistration edit.

| File | Tag | SHA-256 |
|---|---|---|
| `prereg-replacement-master-v1.md` | `replacement-master-v1` | `bd28f7ec9a25efa06f326459b63e7bd9a1efb1f48d949acf3784f76e27765d35` |
| `prereg-p12-v1.md` | `p12-v1` | `838bcc1aa56d0b1aefac6de25eafd07cbf0defecd5bf20247bea545c37aadc1f` |
| `prereg-p13-v1.md` | `p13-v1` | `54c79945185ae21d297ecddf2875b1a0278aff1bda457be7d5889971aac33328` |
| `prereg-p16-v1.md` | `p16-v1` | `6cbb70e2aaa7f09f897c52a45f8a634ae9753e2e3ded23153ba1d22c57487039` |
| `prereg-p14-v1.md` | `p14-v1` | `99773ef9b18c26f25fa502ad0c595ec28cc14fac228962026777852143336914` |

| `prereg-p2-v1.md` | `p2-v1` | `c410b68e317bbf8383a6f698f30fb69eb598ca5bc3be58eef9f9269e3d075b54` |

`prereg-p2-v1.md` was added on **2026-12-02** to close the P2a/P2b coverage gap found in the H200
readiness audit; its hash was recorded before any P2 row and its frozen batch size is fixed by the
200-question pilot. P14 remains blocked until the owner signs the new descriptive gate label. No
paid session may start until `AGENTS.md` §13 is complete, including the 200-question pilot.

**Update 2026-12-04:** the owner adopted the descriptive G14 label in A-033/D-088. The table above
is unchanged; the frozen hashes still apply. P14 is launch-ready under that amendment.
