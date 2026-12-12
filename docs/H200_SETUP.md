# H200 setup — accuracy-only condition

**Date:** 2026-12-02 · **Access:** SSH alias `uiu-h200` only · **No energy claim from this host.**
This records the free shared-server setup done in parallel with the paid-host offer search. No
Vast.ai instance has been created and no cloud spend has occurred.

## Environment observed

| Item | Value |
|---|---|
| GPU | NVIDIA H200, MIG `1g.18gb`, driver `580.178.04`, CUDA `13.5` |
| OS | Linux, Python 3.12.3, `git`, `tmux` available |
| Disk | `/home` 839 GB total; 416 GB free at setup (200 GB project cap still applies) |
| Project | `/home/mnh/energy-optimal-rag`, branch `update`, commit `7cbfd13` |
| venv | `/home/mnh/energy-optimal-rag/.venv`, installed with `.[dev]`, `huggingface_hub 2.5.0` and `vllm 0.34.0` (verified by import) |

## Data synced (git-ignored on both sides)

- `data/raw/` 568 MB, `data/processed/` 424 MB — includes the full SQuAD train/dev, HotpotQA
  validation, NQ-open validation and the fixed 1M-passage DPR corpus. No raw text is committed.
- `data/splits/` and `data/manifest.json` came from the tracked repo; all frames and corpus/index
  hashes are pinned there.

## Models downloaded (git-ignored)

HF_TOKEN was supplied through SSH stdin for each download and **not written to disk**, committed, or
 echoed. All downloads used the pinned revisions in `data/manifest.json`:

| Path | Repo / revision |
|---|---|
| `models/Qwen3-8B-AWQ` | `Qwen/Qwen3-8B-AWQ` @ `4da05a8e…` |
| `models/Llama3.1-8B-AWQ-INT4` | `hugging-quants/Meta-Llama-3.1-8B-Instruct-AWQ-INT4` @ `db1f81ad…` |
| `models/Qwen3-14B-AWQ` | `Qwen/Qwen3-14B-AWQ` @ `31c69efc…` |
| `models/gemma-4-12B-qat-w4a16` | `google/gemma-4-12B-it-qat-w4a16-ct` @ `1d2c2d7f…` |
| `models/bge-base-en-v1.5` | `BAAI/bge-base-en-v1.5` @ `a5beb1e3…` |

## Verification on H200

- `python -m rag_energy.cli validate` → all configs valid.
- `python -m pytest -q` → **575 passed, 1 failed**.
- The one failure is `tests/test_prereg_map.py::test_repository_phase_11_prereg_matches_its_witness`.
  The historical P11 sidecar was computed over CRLF bytes on Windows, while `.gitattributes`
  checks out `.md` as LF on Linux; the historical file is frozen and must not be rewritten. All
  five **replacement** prereg hashes match on H200 exactly. On this Linux host, deselect that one
  historical test:
  `python -m pytest -q --deselect tests/test_prereg_map.py::test_repository_phase_11_prereg_matches_its_witness`.
- No GPU job is running; `tmux` will be used when accuracy work starts, one job at a time.

## Shared-slice contention observed (2026-12-02)

The advertised `1g.18gb` slice reports 18,432 MiB total, but `nvidia-smi` showed four compute
processes from another account using ~13–14 GB of that memory. Our account cannot list GPU or
compute instances (`Insufficient Permissions`) and cannot address the MIG UUID, so it cannot prove
whether the allocation is misconfigured or deliberately shared. We did not touch those processes.
Free memory was 1.6–2.7 GB, below the ~12 GB needed for vLLM, so the P2a start watcher remains in
`WAIT`. The operator/admin must resolve ownership if a dedicated slice is required; our code and
process state are clean (no tmux session, no GPU job of ours).

## P2a overnight run started (2026-12-02)

The other account's `v28_train.py` jobs ended on their own; the MIG slice then showed 1 MiB used /
15,928 MiB free. With the owner's confirmation that those jobs were misplaced, no process was
killed. Login-origin evidence for the admin: sessions from `103.101.98.226` (current) and earlier
`10.15.27.39`. No project files of the other account were read.

P2a was started in tmux session `h200_p2a` on the free H200 with the pinned vLLM reader and
`--no-mark-completed`, so the registry stays non-terminal and `--resume` remains available if the
run is interrupted. Log: `runs/h200_p2a_night.log`. No energy is sampled and no Vast instance is
involved.

## Known H200 vLLM pitfalls — fixed (do not repeat)

1. **GPU utilisation 0.90 fails.** vLLM requires `0.90 × 17.8 GiB = 16.02 GiB`, but only ~15.36 GiB
   is free at startup even when the slice looks idle. Use **`gpu_memory_utilization = 0.85`**
   (15.13 GiB) in `configs/runs/h200_*.toml` and the run script.
2. **Triton cannot compile without `Python.h`.** `sudo`/apt is not available. Local headers already
   exist at `/home/mnh/tool-observation/.deps/pyheaders/usr/include`. Start the job with
   `CPATH=<that dir>:<that dir>/python3.12` so `gcc` finds `Python.h` and `pyconfig.h`. Do not try
   to install `python3-dev`.
3. **`enforce_eager=True` alone is not enough** — the Triton failure happens during KV-cache setup,
   not only `torch.compile`. Keep `CPATH`.
4. **`--resume` needs an existing `raw.csv`.** On a first run, do not pass `--resume`; use it only
   after an interruption produced rows.
5. **Reader import:** `01b_run_h200_accuracy.py` must import `load_run_spec` from `rag_energy.runner`,
   not `rag_energy.config` (regression test exists).
6. **Check the slice before starting:** other accounts may be using the 18 GB MIG memory. Never kill
   or signal their processes; wait until at least 12 GB is free, then start with `CPATH` and 0.85.

A successful start log (`runs/h200_p2a_night7.log`) shows prompts being processed and a growing
`raw.csv`; that is the stable state to expect.

## Still required before H200 accuracy work

- New run configs for P2a/P2b/P12/P12b/P12d/P13/P16 with pinned model revisions and batch sizes.
- vLLM 0.34.0 is the selected engine (D-054); Ollama is not used. The P14 G14 label was adopted on
  2026-12-04 (A-033/D-088); P14 is not an H200 blocker.
- H200 CPU RAM/disk/quota confirmation is recorded above; recheck `df -h` before large downloads.

## Host cleared after the rerun (2026-12-06)

The H200 queue finished and was verified locally: 27 `runs/h200*/raw.csv` files matched the host
`sha256sum`, all 27 `checkpoint.json` `raw_sha256` values matched their local CSV, and the 14 rerun
arms (plus three supplements) are terminal `completed` in `runs/registry.csv`. A final archive of the
whole host `runs/` tree (193 MB, SHA-256 `8b2e2c5d9075a2cb…`) was downloaded and extracted, and then
`/home/mnh/energy-optimal-rag` was removed at the owner's instruction, freeing 43 GB (32 GB of model
weights, 10 GB of virtual environment, 997 MB of data, 193 MB of runs). Free space on `/home` went
from 366 GB to 408 GB; the MIG slice is idle.

Nothing on the host was unique after the archive: configs, preregistrations and documentation are in
git, and `models/`, `data/processed/` and `.venv` are reproducible with this document. A future H200
session must re-stage them before running; the registry rows name the commit that produced each file.

A second purge on the same day removed the per-user build caches as well: `~/.cache` (26 GB of model
and pip cache), `~/tool-observation` (11 GB of header dependencies used for the vLLM build),
`~/.local`, `~/.nv`, `~/.humming`, `~/.triton`, `~/.tilelang`, `~/.ollama` and the stray logs. The
home directory now holds 292 KB of login and shell files only (`~/.ssh`, `~/.config`, `~/.bashrc`,
`~/.profile`, `~/.zshrc`), which were deliberately kept so the account can still be accessed. Free
space on `/home` is 447 GB, and the MIG slice stays idle.

## Server-112: the shared host behind `uiu-h200` (2026-12-07)

The alias `uiu-h200` now resolves to a new shared host, Server-112. It was re-pointed in the local
SSH config at the owner's instruction, and key-based access was installed from the existing
`~/.ssh/uiu_h200` key; no credential is stored in this repository. The host reports hostname
`gpu-110-112`, Ubuntu 24.04.5 LTS, one H200 MIG `1g.18gb` slice with 18,432 MiB, 94 GB RAM and
892 GB free on `/home`.

This host is stricter than the old one: **GPU work must be submitted through Task Spooler, never run
directly**. Task Spooler v2.0.0 is at `/usr/local/bin/ts` and is GPU-aware, so jobs are queued and
serialised by device rather than racing for the slice:

```bash
ts -G 1 <command>          # enqueue a single-GPU job
ts -l                      # list the queue and its states
ts -c <id>                 # full output of a job
ts -t <id>                 # follow a running job
ts -S 1                    # cap the per-user concurrency at one job
```

`TS_VISIBLE_DEVICES` restricts which devices the queue may use; on this host the only slice is device
0, so a session should export `TS_VISIBLE_DEVICES=0` and request `-G 1`. A long vLLM session belongs
inside a `ts` job, not in an interactive shell.

Nothing of this study runs on the new host yet: the project directory, the virtual environment and
the model weights are not staged there. Any future H200 work first clones the repository at the
commit it intends to record, rebuilds the environment as above, re-stages the models, and submits
the run through `ts`. The registry rows remain the evidence for the completed study.

## Checking whether someone is holding the GPU

`scripts/gpu_hold_check.sh` answers the question an administrator actually asks: is the slice free,
busy with real work, or parked by a hold? It is strictly read-only — `nvidia-smi`, `ps`, `stat`, and
the optional `ts -l` — and it never signals, kills or writes to another user's files.

```bash
scp scripts/gpu_hold_check.sh <host>:~/
ssh <host> 'bash ~/gpu_hold_check.sh'
THRESH_MB=500 SAMPLES=3 INTERVAL=10 bash gpu_hold_check.sh   # stricter/longer
```

It reports devices and MIG slices, every compute process with its owner, elapsed time and command
line, a short utilization series, hold-like files, and the caller's Task Spooler queue. Exit codes
are scriptable: `0` free (or only your own processes), `1` busy with processes that are not
hold-shaped, `2` hold suspected, `3` no `nvidia-smi`.

The verdict is deliberately conservative, because a false "hold" accusation is worse than a missed
one on a shared machine. A process is called a hold only when its command line names an explicit hold
program (`hold.py`, `gpu-hold.py`, `keepalive.sh`, and similar, anchored on the basename so that
`holdout_eval.py` or `household_budget.py` do not match), or when a hold file with an exact name is
present (`/tmp/gpu.lock`, `/tmp/gpu_hold`, `~/.gpu_hold`, and a short fixed list; a broad `*hold*`
glob is not used). Everything else is reported as a working process.

Two things are reported as observations and never as holds. A large allocation with low average CPU
is often just a GPU-bound job, and on this MIG slice `utilization.gpu` returns `[N/A]`, so idleness
cannot be inferred from utilization either. The report prints those facts and says to ask the owner.
The classifier can be checked without touching the GPU:

```bash
SELFTEST=1 bash gpu_hold_check.sh
```

which runs ten labelled command lines, including near-misses such as `holdout_eval.py`, `household.py`
and `bash -c 'sleep 600'`, and fails if any ordinary workload is classified as a hold.

## Admin view: checking every account

Run the same script with `sudo`. Root switches it to an all-accounts view automatically; `ALL_USERS=1`
or `ADMIN=1` force it when the caller has the rights to read other homes and sockets.

```bash
sudo bash gpu_hold_check.sh
sudo USER_FILTER=alice bash gpu_hold_check.sh        # one account only
```

The admin view adds four things. It prints a **memory total per account** so a large allocation is
attributed to its owner. It scans every readable home for an exact hold file name, not just the
caller's. It searches **all** processes for hold-shaped programs with `pgrep`, so a hold is found even
when its memory sits in another MIG slice that this account cannot see. And it lists the **Task
Spooler queue of each account** by reading `/tmp/socket-ts.<uid>`, but only when that account's `ts`
server is already running: querying a dead socket can start a server and change another user's queue
state, so the script reports an idle socket instead of touching it.

Two honest limits remain. Without root, other users' `/proc` entries and sockets are protected by the
kernel, so the script tells you it is degraded rather than pretending the result is complete. And the
verdict only recognises the *named* convention: a process that grabs memory and sleeps without a
hold-shaped name or marker file is reported as BUSY with an observation, not as a hold. That is the
deliberate trade: a false accusation is worse than a missed one, so the admin should read the memory
and CPU columns for anything that looks parked.

Two honest limits remain. Without root, other users' `/proc` entries and sockets are protected by the
kernel, so the script tells you it is degraded rather than pretending the result is complete. And a
socket that is not served by a running Task Spooler reports "cannot connect" — that is a stopped
queue, not an error in the check.
