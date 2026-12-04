#!/usr/bin/env bash
# energy-v2: end-to-end temporary-registry smoke, then the fresh 6,570-question
# 3060 session. The protocol fix is frozen in prereg-energy-v2; gates unchanged.
set -uo pipefail
cd /root/energy-optimal-rag || exit 2
export HF_HUB_OFFLINE=1
export VLLM_USE_FLASHINFER_SAMPLER=0
# The host exposes two physical GPUs; the prereg condition is one measured GPU.
export CUDA_VISIBLE_DEVICES=0
PY=/root/energy-optimal-rag/.venv/bin/python
ID=energy_3060_6570_qwen8b_v1
LOG=/root/energy-optimal-rag/runs/${ID}.log
DONE=/root/energy-optimal-rag/runs/ALL_ENERGY_DONE.txt
exec > >(tee -a "$LOG") 2>&1

count_rows() {
  "$PY" - "$1" <<'PY'
import csv, os, sys
p = sys.argv[1]
print(sum(1 for _ in csv.DictReader(open(p, encoding='utf-8'))) if os.path.isfile(p) else 0)
PY
}

valid_rows() {
  "$PY" - "$1" <<'PY'
import csv, os, sys
p = sys.argv[1]
if not os.path.isfile(p):
    print(0)
    raise SystemExit
rows = list(csv.DictReader(open(p, encoding='utf-8')))
print(sum(1 for r in rows if r.get('valid', '1') == '1'))
PY
}

unique_rows() {
  "$PY" - "$1" <<'PY'
import csv, os, sys
p = sys.argv[1]
if not os.path.isfile(p):
    print(0)
    raise SystemExit
rows = list(csv.DictReader(open(p, encoding='utf-8')))
print(len({(r['question_id'], r['k']) for r in rows}))
PY
}

status_of() {
  "$PY" - "$1" <<'PY'
import csv, sys
st = ''
for row in csv.DictReader(open('runs/registry.csv', encoding='utf-8')):
    if row.get('run_id') == sys.argv[1]:
        st = row.get('status', '')
print(st)
PY
}

artifact_check() {
  "$PY" - "$1" "$2" <<'PY'
import json, os, sys
mode, base = sys.argv[1], sys.argv[2]
run = f"{base}/energy_3060_6570_qwen8b_v1_n1"
blocks_p = f"{run}/blocks-night-1.json"
repeat_p = f"{run}/repeat-night-1.json"
session_p = f"{run}/sessions/night-1/session.json"
for p in (blocks_p, repeat_p, session_p):
    if not os.path.isfile(p):
        print(f"MISSING {p}")
        raise SystemExit(1)
blocks = json.load(open(blocks_p, encoding='utf-8'))
repeat = json.load(open(repeat_p, encoding='utf-8'))
session = json.load(open(session_p, encoding='utf-8'))
b_depths = sorted(int(x['k']) for x in blocks.get('depths', []))
block_windows = sum(int(x.get('n_queries', 0)) for x in blocks.get('depths', []))
r_depths = sorted(int(k) for k in repeat.get('depths', {}))
repeat_windows = sum(
    int(x.get('n_blocks', 0)) * int(x.get('queries_per_block', 0))
    for x in repeat.get('depths', {}).values()
)
if mode == 'smoke':
    ok = (
        b_depths == [4, 32] and block_windows == 4
        and blocks.get('block_warmup_queries') == 6
        and r_depths == [0, 4, 32] and repeat_windows == 24
        and repeat.get('repeat_warmup_queries') == 6
        and repeat.get('cooldown_s') == 1
        and session.get('quiet', {}).get('settle_s') == 30
        and session.get('status') == 'completed'
        and session.get('gates_evaluated') is False
    )
else:
    ok = (
        b_depths == [4, 32] and block_windows == 800
        and blocks.get('block_warmup_queries') == 6
        and blocks.get('all_passed') is True
        and r_depths == [0, 4, 32] and repeat_windows == 360
        and repeat.get('repeat_warmup_queries') == 6
        and repeat.get('cooldown_s') == 120
        and repeat.get('threshold') == 0.15
        and repeat.get('all_depths_passed') is True
        and session.get('raw_gate', {}).get('passed') is True
        and session.get('quiet', {}).get('settle_s') == 300
        and session.get('status') == 'completed'
        and session.get('gates_evaluated') is True
    )
print('OK' if ok else f'BAD blocks={b_depths} block_windows={block_windows} '
      f'repeat={r_depths} repeat_windows={repeat_windows} '
      f'blocks_pass={blocks.get("all_passed")} repeat_pass={repeat.get("all_depths_passed")} '
      f'status={session.get("status")} gates={session.get("gates_evaluated")}')
raise SystemExit(0 if ok else 1)
PY
}

echo "ENERGY_CHAIN_START $(date -u +%FT%TZ) commit=$(git rev-parse --short HEAD)"
if [ -n "$(git status --porcelain)" ]; then echo "ENERGY_ABORT: dirty tree"; exit 2; fi
SETUP_COMMIT=$("$PY" -c "import json; print(json.load(open('/root/energy_setup.json'))['commit'])" 2>/dev/null) || {
  echo "ENERGY_ABORT: setup.json missing"; exit 2;
}
if [ "$(git rev-parse HEAD)" != "$SETUP_COMMIT" ]; then
  echo "ENERGY_ABORT: setup commit $SETUP_COMMIT != checkout $(git rev-parse HEAD)"; exit 2;
fi
if [ ! -s runs/registry.csv ]; then echo "ENERGY_ABORT: registry missing"; exit 2; fi
"$PY" - <<'PY' || { echo "ENERGY_ABORT: registry header"; exit 2; }
import csv
header = next(csv.reader(open('runs/registry.csv', encoding='utf-8')))
assert 'run_id' in header and 'status' in header, header
PY
if [ -e "runs/${ID}_n1" ]; then echo "ENERGY_ABORT: run dir exists"; exit 2; fi
if [ -n "$(status_of "${ID}_n1")" ]; then echo "ENERGY_ABORT: registry row exists"; exit 2; fi

rm -rf /tmp/energy_smoke /tmp/energy_smoke_registry.csv
"$PY" scripts/45_run_session.py --config "configs/runs/${ID}.toml" \
  --smoke --limit 2 --cooldown 1 --manual-lock --settle-s 30 \
  --out-root /tmp/energy_smoke --registry /tmp/energy_smoke_registry.csv \
  > /tmp/energy_smoke.log 2>&1
rc=$?
sr=$(count_rows "/tmp/energy_smoke/${ID}_n1/raw.csv")
sv=$(valid_rows "/tmp/energy_smoke/${ID}_n1/raw.csv")
su=$(unique_rows "/tmp/energy_smoke/${ID}_n1/raw.csv")
sc=$(artifact_check smoke /tmp/energy_smoke)
echo "ENERGY_SMOKE rc=$rc rows=$sr valid=$sv unique=$su check=$sc"
if [ "$rc" -ne 0 ] || [ "$sr" != "4" ] || [ "$sv" != "4" ] || [ "$su" != "4" ] || [ "$sc" != "OK" ]; then
  echo "ENERGY_ABORT: smoke"
  exit 2
fi

timeout -s INT -k 60 36000 "$PY" scripts/45_run_session.py --config "configs/runs/${ID}.toml" \
  --night 1 --limit 6570 --cooldown 120 --manual-lock --settle-s 300 \
  > "runs/${ID}.session.log" 2>&1
rc=$?
rows=$(count_rows "runs/${ID}_n1/raw.csv")
valid=$(valid_rows "runs/${ID}_n1/raw.csv")
unique=$(unique_rows "runs/${ID}_n1/raw.csv")
st=$(status_of "${ID}_n1")
ac=$(artifact_check full runs)
echo "ENERGY_FULL rc=$rc rows=$rows valid=$valid unique=$unique status=$st check=$ac"
if [ "$rc" -ne 0 ] || [ "$rows" != "13140" ] || [ "$valid" != "13140" ] || [ "$unique" != "13140" ] || [ "$st" != "completed" ] || [ "$ac" != "OK" ]; then
  echo "ENERGY_ABORT: full"
  exit 2
fi
echo "energy-v2 complete $(date -u +%FT%TZ); host not stopped" > "$DONE"
echo "ENERGY_DONE $(date -u +%FT%TZ)"
