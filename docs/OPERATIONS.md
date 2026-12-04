# Operations — run, reproduce, release

**Status:** runbook for the zero-based replacement study. **Authoritative plan:** [`UPDATE_PLAN.md`](../UPDATE_PLAN.md).
The Study 1 runbook is preserved at
[`legacy/docs/HISTORICAL_OPERATIONS.md`](../legacy/docs/HISTORICAL_OPERATIONS.md). Instance
`63891410` is active for the 3060 `_v2` tail; P14 is launch-ready under A-033/D-088; no result is
claimed.

## 1. Setup (local CPU)

```powershell
Set-Location E:\PROJECT\energy-optimal-rag
conda env create -f environment.yml
conda activate energy-optimal-rag
python -m pip install -e ".[dev]"
python -m rag_energy.cli validate
pytest -q
```

If the named environment is absent, use `C:\ProgramData\anaconda3\python.exe` directly and record
`sys.executable` in the run manifest. `validate` and the smoke test must pass without numpy, pandas
or a GPU.

## 2. Preflight — mandatory before any paid session

Work through `AGENTS.md` §13 and `ROADMAP.md` §4.1. In short:

1. New master and phase preregs frozen; hashes in the manifest.
2. Code committed; registry names that commit — a dirty tree is invalid provenance.
3. `pytest -q`, `ruff check`, `ruff format --check`, `cli validate` green.
4. Two independent read-only audits; findings fixed and re-audited.
5. End-to-end smoke with a **temporary registry**, never `runs/registry.csv`.
6. Exact run IDs and frames; no prefix glob that can match an old or aborted run.
7. Checkpoint/resume and restore drill tested.
8. Live quote projects the campaign at or below **$8.00**.

## 3. Paid RTX 3060 primary

- Default offer `60500163` at $0.0516/h; fallback `59241170` only for disk/price reasons.
- One host for the whole campaign; download image and Qwen3-8B AWQ weights once; no re-download
  per phase. No spot market.
- Pin vLLM 0.34.0 (the single engine, D-054), model revision, tokenizer, chat template and quant in
  the manifest. Ollama is not used.
- Batch size 1, `--max-num-seqs 1`, no prefix cache, no speculative decoding, 4,096 context,
  temperature 0, 120 s cooldown.

```powershell
python scripts\01_smoke_test.py
python scripts\00_prepare_data.py
python scripts\02_run_sweep.py --config configs\runs\<new-run-id>.toml
python scripts\04_run_blocks.py --config configs\runs\<new-run-id>.toml
python scripts\45_run_session.py --config configs\runs\<new-run-id>.toml
python scripts\05_analyze.py --run-id <new-run-id>
```

Replace `<new-run-id>` with an exact registered ID. Never reuse an ID from `legacy/`.

## 4. Free H200 accuracy work

- Access only through the `uiu-h200` SSH alias; MIG `1g.18gb`, driver `580.178.04`, CUDA `13.5`.
- One job at a time in `tmux`/`screen`; stop idle jobs; project space only; ≤200 GB.
- No energy claim, no GPU clock/power/MIG changes, no sudo, no other users' files.
- Pin model revision, tokenizer, chat template, vLLM version and quant; thinking disabled.
- Batch size from the 200-question pilot; drop a model that OOMs.
- Record CPU RAM, disk and quota in `docs/DECISIONS.md` before accuracy-only work (D-048).

## 5. P14 RTX 3080 Ti

- Offer `59438739` at $0.16046/h plus a 50 GB disk (~$0.1646/h all-in). Projected P14 cost is
  **$1.32 for 8 h**; the frozen spending cap is **$1.40**. Separate hardware condition, never pooled
  with the 3060. 500 paired IDs, `k=4/32` plus blocks: **1,000 raw + 800 block + 180 repeat =
  1,980 windows** (A-033/D-088).
- Bootstrap `scripts/setup_p14_host.sh <commit>` after copying `/root/p14_data.tgz`; then
  `scripts/run_p14.sh` runs a 2-question end-to-end temporary-registry smoke (4 sweep rows, 4
  block windows, 18 repeat windows; plumbing only) and the 500-ID session under an 8 h `timeout`.
  After download and verification, **stop (do not destroy)** the 3080 Ti host.

## 6. Checkpoint, resume and failure

- The sweep fsyncs raw rows every 25 rows by default and writes `checkpoint.json` atomically with
  last `(question_id,k)`, row count, raw SHA-256, config/model/prereg hash, host ID and git commit.
- Copy raw + checkpoint + ledger to local/NAS each checkpoint interval; a restore drill from copied
  artifacts into a temporary root/registry is tested in `tests/test_resume_integration.py`.
- Resume only for recoverable infrastructure failures: `run_depth_sweep(resume=True, host_id=...,
  downtime_s=...)` or `scripts/45_run_session.py --resume --downtime-s N`. Mismatched config, model,
  prereg, host, raw hash or row count are refused; completed rows and nonces are never duplicated;
  the ledger records `resumed` and `downtime_s`.
- Idle, calibration, repeat, session-stability, provenance or terminal-row failure: terminal
  `aborted`, zero retries, immutable evidence. A rerun needs a new study tag, prereg and owner
  decision.

## 7. Reproduce and release

```powershell
.\tasks.ps1 test
.\tasks.ps1 validate
python -m rag_energy.cli validate
```

Reproduction uses `environment.yml`, the pinned manifest, exact run IDs and the frozen preregs.
Before release (P15/G15): clean-room repro, secret scan, per-question outputs, lock/manifest,
one-command repro, cell→artifact→hash map and key rotation. D-A retitle and the Zenodo token are
owner actions; DOI status remains TBD until the token works.

## 8. Change control

Any change to a gate, margin, frame, model or hardware condition after freezing goes into
`prereg/amendments.md` and `docs/DECISIONS.md` with date, original text, replacement, reason and
whether outcome data had been seen. No silent edit, no re-threshold, no branch merge without an
explicit owner decision (D-047).
