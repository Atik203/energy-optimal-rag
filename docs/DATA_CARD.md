# Data Card — replacement study

**Project:** Energy-Optimal Retrieval Depth in Retrieval-Augmented Generation (zero-based replacement study)
**Status:** design data card; no new data has been prepared yet. **Authoritative plan:** [`UPDATE_PLAN.md`](../UPDATE_PLAN.md).
Historical Study 1 card: [`legacy/docs/HISTORICAL_DATA_CARD.md`](../legacy/docs/HISTORICAL_DATA_CARD.md).

**Policy:** no raw question or passage text is committed. This card describes provenance, sampling
and limits; it is not a redistribution of the data.

## 1. Datasets at a glance

| Dataset | Questions | Role | Licence |
|---|---:|---|---|
| SQuAD v1.1 dev | 10,570 | Primary confirmatory frame | CC BY-SA 4.0 |
| — nested full-grid subset | 5,000 | Scenario B seven-depth mechanism grid | CC BY-SA 4.0 |
| — remaining | 5,570 | `k=4/32` only | CC BY-SA 4.0 |
| SQuAD v1.1 train | 10,500 sample of 87,599 | P12 secondary; G11b pooled sensitivity | CC BY-SA 4.0 |
| HotpotQA dev distractor subset | 500 | P2a transport | CC BY-SA 4.0 |
| NQ-open | 1,000 | P16 second corpus | CC BY-SA 4.0 |
| NQ scoped Wikipedia | 1M passages | Persisted sparse index for P16 | CC BY-SA 4.0 |
| P0 pilot (SQuAD train) | 200 | Engine choice only; excluded from analysis | CC BY-SA 4.0 |

Scenario A fallback is 1,000 nested questions with 26,140 unique primary rows; it may be used only
if Scenario B cannot fit the $8 cap, and the choice cannot be made after seeing the outcome.

## 2. Sampling and reuse

- All frames are drawn with a fixed seed at freeze; frame digests are recorded in the manifest.
- The 5,000 nested questions are **included** in the 10,570 dev frame. Their `k=4/32` rows are
  measured once and reused by P11; no duplicate confirmatory run.
- Because the primary uses all 10,570 dev questions, P2/P8/P13/P14 reuse pre-specified dev subsets.
  They are **not fresh**. P12 train and P16 NQ are separate populations.
- P12 contamination kill-gate: train `k=0` above dev by > +3 pp, or train `A(32)` above dev by
  > +10 pp, voids the pooled estimate (G11b) and no pooled number is reported.
- No old P0–P16 run, split, frame or row is reused. All historical material is in `legacy/`.

## 3. Passage pools and indexes

- SQuAD: train+dev contexts chunked to the same 70-word passages as the Study 1 manifest; record
  passage count and SHA-256. BM25 is built once for the primary; P13 dense uses the same pool,
  chunks and passage IDs.
- P13 dense encoder: `BAAI/bge-base-en-v1.5`, 768-d, L2-normalised cosine, query instruction
  `Represent this sentence for searching relevant passages: `; passages encoded with no
  instruction; revision pinned at freeze. Index SHA-256 and passage count are preregistered.
- NQ: fixed 1M-passage Wikipedia snapshot; corpus and index SHA-256 recorded; index built once and
  reused. Store size and licence recorded before use.

## 4. Metrics

- Primary: normalized exact match. Secondary: lenient span match and token F1.
- P16 uses normalized EM and token-F1; no magnitude pooling across corpora.
- Energy is reported as joules per correct answer, `E(k) = ΣJ/ΣC`, and saving `1 − E(k)/E(32)`.
- R×Q mechanism requires retained passage IDs and gold containment: `R(k)` is recall of gold
  evidence, `Q(k)` is answer utilization given retrieval.

## 5. Limits

- SQuAD is a closed corpus: strong internal validity, limited external validity. HotpotQA is a
  transport check, not a replication. NQ-open is a second corpus with different answer style.
- Dev-only power is about 0.64 at d = −4.30 pp; the 21,070-pair pooled estimate (about 0.86) is
  sensitivity only and cannot overturn G11-R.
- H200 work is accuracy-only. No energy comparison across readers or hardware conditions.
- The 3080 Ti is same-generation/different-tier, not a same-family replication of the 3060.
