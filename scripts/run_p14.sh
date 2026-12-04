#!/usr/bin/env bash
# P14: end-to-end temporary-registry smoke, then the frozen 500-ID session.
# The smoke is 2 questions x depths [4,32] = 4 sweep rows, 4 block windows and
# 18 repeat windows; it is plumbing-only. The full session evaluates the gates.
# An 8 h timeout bounds the session; the host is stopped after download.
set -uo pipefail
cd /root/energy-optimal-rag || exit 2
export HF_HUB_OFFLINE=1
export VLLM_USE_FLASHINFER_SAMPLER=0
PY=/root/energy-optimal-rag/.venv/bin/python
ID=p14_3080ti_qwen8b_v1
LOG=/root/energy-optimal-rag/runs/${ID}.log
DONE=/root/energy-optimal-rag/runs/ALL_P14_DONE.txt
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
run = f"{base}/p14_3080ti_qwen8b_v1_n1"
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
r_depths = sorted(int(k) for k in repeat.get('depths', {}))
block_windows = sum(int(x.get('n_queries', 0)) for x in blocks.get('depths', []))
repeat_windows = sum(
    int(x.get('n_blocks', 0)) * int(x.get('queries_per_block', 0))
    for x in repeat.get('depths', {}).values()
)
if mode == 'smoke':
    ok = (
        b_depths == [4, 32]
        and block_windows == 4
        and r_depths == [0, 4, 32]
        and repeat_windows == 18
        and session.get('status') == 'completed'
        and session.get('gates_evaluated') is False
    )
else:
    ok = (
        b_depths == [4, 32]
        and block_windows == 800
        and blocks.get('all_passed') is True
        and r_depths == [0, 4, 32]
        and repeat_windows == 180
        and repeat.get('threshold') == 0.15
        and repeat.get('all_depths_passed') is True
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

echo "P14_CHAIN_START $(date -u +%FT%TZ) commit=$(git rev-parse --short HEAD)"
if [ ! -s runs/registry.csv ]; then echo "P14_ABORT: runs/registry.csv missing"; exit 2; fi
"$PY" - <<'PY' || { echo "P14_ABORT: registry header"; exit 2; }
import csv
header = next(csv.reader(open('runs/registry.csv', encoding='utf-8')))
assert 'run_id' in header and 'status' in header, header
PY
if [ -e "runs/${ID}_n1" ]; then echo "P14_ABORT: run dir exists"; exit 2; fi
if [ -n "$(status_of "${ID}_n1")" ]; then echo "P14_ABORT: registry row exists"; exit 2; fi

rm -rf /tmp/p14_smoke /tmp/p14_smoke_registry.csv
"$PY" scripts/45_run_session.py --config "configs/runs/${ID}.toml" \
  --smoke --limit 2 --cooldown 0 --manual-lock --settle-s 30 \
  --out-root /tmp/p14_smoke --registry /tmp/p14_smoke_registry.csv \
  > /tmp/p14_smoke.log 2>&1
rc=$?
sr=$(count_rows "/tmp/p14_smoke/${ID}_n1/raw.csv")
sv=$(valid_rows "/tmp/p14_smoke/${ID}_n1/raw.csv")
sc=$(artifact_check smoke /tmp/p14_smoke)
echo "P14_SMOKE rc=$rc rows=$sr valid=$sv check=$sc"
# Two questions x depths [4,32] = 4 sweep rows; blocks 4; repeats 18.
if [ "$rc" -ne 0 ] || [ "$sr" != "4" ] || [ "$sv" != "4" ] || [ "$sc" != "OK" ]; then
  echo "P14_ABORT: smoke"
  exit 2
fi

timeout 28800 "$PY" scripts/45_run_session.py --config "configs/runs/${ID}.toml" \
  --night 1 --limit 500 --cooldown 120 --manual-lock --settle-s 30 \
  > "runs/${ID}.session.log" 2>&1
rc=$?
rows=$(count_rows "runs/${ID}_n1/raw.csv")
valid=$(valid_rows "runs/${ID}_n1/raw.csv")
st=$(status_of "${ID}_n1")
ac=$(artifact_check full runs)
echo "P14_FULL rc=$rc rows=$rows valid=$valid status=$st check=$ac"
if [ "$rc" -ne 0 ] || [ "$rows" != "1000" ] || [ "$valid" != "1000" ] || [ "$st" != "completed" ] || [ "$ac" != "OK" ]; then
  echo "P14_ABORT: full"
  exit 2
fi
echo "P14 complete $(date -u +%FT%TZ); stop the host after download and verification" > "$DONE"
echo "P14_DONE $(date -u +%FT%TZ)"
