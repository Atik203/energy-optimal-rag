# Risk register — replacement study

**Status:** design-stage register; no outcome data. **Authoritative plan:** [`UPDATE_PLAN.md`](../UPDATE_PLAN.md).
Historical register: [`legacy/docs/HISTORICAL_RISKS.md`](../legacy/docs/HISTORICAL_RISKS.md).

| ID | Risk | Mitigation | Escalation |
|---|---|---|---|
| R1 | Dev-only power is ~0.64, so a true 5 pp loss may not be certified | Report the power plainly; keep G11b pooled sensitivity as CI only; pre-commit the non-rejection wording | Owner if a non-rejection is misread as evidence of >5 pp loss |
| R2 | Live Vast quote exceeds $8 | Use the 4-core fallback or drop optional P12e; never remove pilot or metrology gates | Owner before launch |
| R3 | Checkpoint/resume not implemented or unsafe | Implement atomic append, sidecar, hash guards and restore drill on a temporary registry; no paid run until green | Owner if restore drill fails |
| R4 | Metrology gate fails and session is aborted | Terminal `aborted`, immutable evidence; new study tag, prereg and owner decision for any rerun | Owner |
| R5 | 3080 Ti is not same-family 3060 | Frame as same-generation/different-tier sensitivity; never pool; descriptive G14 label adopted 2026-12-04 (A-033/D-088) | Owner |
| R6 | Four-model panel is unbalanced | Descriptive only; no universal reader-independence claim | — |
| R7 | H200 has no usable per-instance power telemetry | Accuracy only; no energy claim from H200, P13 or 16k probe | — |
| R8 | H200 storage exceeds 200 GB or quota unclear | Confirm CPU RAM, disk, quota (D-048); one NQ index built once; `du -sh` before downloads | Owner before accuracy work |
| R9 | Old rows/configs leak into the new analysis | New exact run IDs only; no prefix glob; `legacy/` read-only; registry/ledger relinked | Owner if any old row is staged |
| R10 | Prereg or gate changed after outcome | Amendments file with date/reason/outcome-seen flag; mirror in DECISIONS; no re-threshold | Owner |
| R11 | NQ licence, corpus hash or index hash missing | P16 prereg fixes snapshot, SHA-256, licence and size before indexing; D-F fixes NQ-open | Owner if snapshot unavailable |
| R12 | P13 dense retriever is weak or index mismatched | Same pool/chunks/IDs; index hashes and passage count gated; weak-retriever label if recall >10 pp below BM25 | — |
| R13 | Release blocked by Zenodo token | DOI TBD; owner action; no release claim until G15 passes | Owner |
| R14 | No merge authorised but work continues on `update` | Keep `dev`/`main` untouched; no PR or force-push without a new owner decision (D-047) | Owner |
| R15 | Block/repeat nonterminal guard reads the default registry, not a redirected `--registry` | `run_depth_sweep` checks the redirected registry first; thread `registry_path` through the guard before confirmatory analysis | Owner before P11 |
| R16 | No explicit coverage gate over the frozen window | Add a gate that every `(qid,k)` has exactly one valid row and bounded retries; analysis currently filters `valid=1`, so no double count | Owner before P11 |

Every escalation is recorded in `docs/DECISIONS.md`. Gate failures are findings, not tuning targets.
