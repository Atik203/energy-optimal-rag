# Implementation plan — zero-based replacement study

**Status:** design document for the replacement study. **Authoritative plan:** [`UPDATE_PLAN.md`](../UPDATE_PLAN.md).
Old Study 1 design is preserved at
[`legacy/docs/HISTORICAL_IMPLEMENTATION_PLAN.md`](../legacy/docs/HISTORICAL_IMPLEMENTATION_PLAN.md).
No results exist yet.

## 1. Scope

One confirmatory energy condition: Qwen3-8B AWQ on a paid RTX 3060 12 GB. One accuracy-only panel
on the free H200 slice. One separate hardware condition on an RTX 3080 Ti 12 GB. Local CPU does all
preparation, analysis, figures and writing. Hard paid cap **$8.00**; Scenario B is selected.

## 2. Repository layout

| Path | Role |
|---|---|
| `src/rag_energy/` | Installable package: config, data, retrieval, readers, energy, runner, stats, registry, prereg |
| `scripts/` | Live numbered pipeline and figure generators (the old one-off scripts are in `legacy/scripts/`) |
| `tests/` | Unit and protocol tests; smoke and `validate` need no GPU or third-party numerics |
| `configs/` | Live schema: `base.toml`, `analysis/prereg.toml`; new run TOMLs go here |
| `prereg/` | New master and phase preregs plus hashes; old frozen preregs stay read-only |
| `runs/` | `registry.csv` tracked; `runs/<run_id>/` raw CSVs git-ignored |
| `artifacts/` | `ledger.csv`, `claims_evidence.csv` and the evidence map |
| `data/` | `manifest.json`, `README.md`, git-ignored processed text and indexes |
| `docs/` | Results (`TBD`), measurement, protocol, operations, decisions, risks, data card |
| `paper/`, `Slides/`, `web/` | New paper, 13-slide methodology deck, public site |
| `legacy/` | All Study 1 material, quarantined and excluded |

## 3. Data pipeline

1. **Frame** — fixed seed selects 10,570 dev, the nested 5,000, 10,500 train, 500 HotpotQA,
   1,000 NQ and 200 pilot train IDs. Record frame digests; no old split is reused.
2. **Passage pool** — SQuAD train+dev contexts chunked to the same 70-word passages as the Study 1
   manifest; record passage count and SHA-256. P13 dense and BM25 use the same pool and IDs.
3. **Index** — BM25 once for the primary; dense `BAAI/bge-base-en-v1.5` once for P13; NQ 1M-passage
   sparse index once for P16. Each index gets a hash and a passage count.
4. **Manifest** — dataset IDs, versions, licences, checksums, split digests, model and engine
   revisions in `data/manifest.json`.

## 4. Run pipeline (one row)

The system measured is the full RAG call, not a cached retrieval:

```
frame → index → retrieve@32 → shuffle depth order → nonce prompt → generate → score
      → NVML integrate → subtract idle → block-calibrate → gates → ΣJ/ΣC → paired NI → claim map
```

- Retrieve once at `k=32`; depth is how many of those passages enter the prompt, so depth is a
  within-question contrast.
- Shuffle depth order per question; thermal drift becomes a nuisance, not a depth confound.
- Fresh 10-hex nonce per request prevents KV-cache reuse. Missing nonce ⇒ row invalid.
- Greedy decoding, 4,096 context, batch size 1, fixed max tokens, thinking disabled.
- Record normalized EM (primary), lenient span, token F1, prompt/output tokens, temperature,
  clocks, latency, validity and the per-query NVML integral.

## 5. Energy model

`J_k(q) = J_ret + J_pre + J_dec + J_fix`. NVML `power.draw` at 100 ms with a 0.3 s tail,
trapezoidal integral, minus `idle_power × duration`, clipped at zero. BM25 runs on CPU and is a
time-to-joules proxy reported as an upper bound. Details in `docs/MEASUREMENT.md`.

Aggregate as a ratio of sums:

```
E(k) = Σ_q J_qk / Σ_q C_qk
Sav(k) = 1 − E(k)/E(32)
```

Never the mean of per-question ratios: at low depth most answers are wrong and the ratio explodes.
The `1 −` makes saving bounded, level-independent and calibration-invariant.

## 6. Gates and decisions

| Gate | Criterion | Role |
|---|---|---|
| G11-R | context-clustered one-sided bound > −5 pp AND block saving ≥ 20 % | confirmatory |
| G11b | dev+train pooled sensitivity, 21,070 pairs, CI only | cannot overturn G11-R |
| K3 / K5 | selection stability diagnostics | not confirmatory |
| G4 / G8 | conditional no-gain; router capture vs 2 pp + ≥10 % headroom | descriptive |
| G12 / G13 / G14 / G16 | train direction; dense DiD; 3080 Ti; NQ smallest depth | descriptive |
| G15 | clean-room repro, secret scan, DOI | release |

Calibration uses `factor_csv` in `[0.8, 1.4]`, all-or-nothing across depths. Repeat gate covers
`k=4/32`; `k=0` is diagnostic. Idle CV ≤ 0.05, drift < 0.10, repeat CV ≤ 0.15, session CV ≤ 0.10.
A failed gate aborts; it is never relabelled and never re-thresholded.

## 7. Failure handling and resume

Recoverable infrastructure failure may resume; metrology, protocol, model or provenance failure
must abort. The runner must gain an append-only raw CSV with atomic writes and `fsync`, a sidecar
checkpoint (last `(question_id,k)`, row count, raw SHA-256, config/model/prereg hash, host ID, git
commit), a local/NAS copy each interval, and a resume guard that rejects any mismatch and never
duplicates a nonce. At most three attempts per transient query and three host attempts; zero
retries for gate or provenance failures. Tests on a temporary registry are a prerequisite.

## 8. Hardware and cost

| Device | Use | Rate |
|---|---|---:|
| RTX 3060 12 GB (`60500163`) | primary energy | $0.0516/h |
| RTX 3080 Ti 12 GB (`59438739`) | P14 only | $0.16046/h (+50 GB disk) |
| H200 `1g.18gb` via `uiu-h200` | accuracy only | $0 |

One 3060 host for the whole campaign; one 3080 Ti host for P14; H200 one job at a time; CPU work
local. Scenario B plans at $5.2–$6.8, leaving $1.2–$2.8 under the hard $8 cap. No spot market,
H100, 4090/5090 or A5000 for the primary. If the live quote exceeds $8, use the 4-core fallback or
drop P12e — never remove a pilot or metrology gate to force the number.

## 9. Release

D-A (retitle) and the P15 verifier-usable release plan are still open. The release must include
per-question outputs, lock/manifest, a one-command repro, a cell→artifact→hash map, a secret scan
and key rotation. DOI creation is blocked on a Zenodo token (owner action). Until then no release
claim is made.
