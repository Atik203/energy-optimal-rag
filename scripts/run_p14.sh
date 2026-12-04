#!/usr/bin/env bash
# P14: temporary-registry smoke, then the frozen 500-ID session on the 3080 Ti.
# Every gate is unchanged; a failure aborts with the run directory immutable.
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

echo "P14_CHAIN_START $(date -u +%FT%TZ) commit=$(git rev-parse --short HEAD)"
if [ -e "runs/${ID}_n1" ]; then echo "P14_ABORT: run dir exists"; exit 2; fi
if [ -n "$(status_of "${ID}_n1")" ]; then echo "P14_ABORT: registry row exists"; exit 2; fi

rm -rf /tmp/p14_smoke /tmp/p14_smoke_registry.csv
"$PY" scripts/02_run_sweep.py --config "configs/runs/${ID}.toml" --limit 2 \
  --out /tmp/p14_smoke --registry /tmp/p14_smoke_registry.csv \
  > /tmp/p14_smoke.log 2>&1
rc=$?
sr=$(count_rows "/tmp/p14_smoke/${ID}/raw.csv")
sv=$(valid_rows "/tmp/p14_smoke/${ID}/raw.csv")
echo "P14_SMOKE rc=$rc rows=$sr valid=$sv"
if [ "$rc" -ne 0 ] || [ "$sr" != "2" ] || [ "$sv" != "2" ]; then
  echo "P14_ABORT: smoke"
  exit 2
fi

"$PY" scripts/45_run_session.py --config "configs/runs/${ID}.toml" \
  --night 1 --limit 500 --cooldown 120 --manual-lock --settle-s 30 \
  > "runs/${ID}.session.log" 2>&1
rc=$?
rows=$(count_rows "runs/${ID}_n1/raw.csv")
valid=$(valid_rows "runs/${ID}_n1/raw.csv")
st=$(status_of "${ID}_n1")
echo "P14_FULL rc=$rc rows=$rows valid=$valid status=$st"
if [ "$rc" -ne 0 ] || [ "$rows" != "1000" ] || [ "$valid" != "1000" ] || [ "$st" != "completed" ]; then
  echo "P14_ABORT: full"
  exit 2
fi
echo "P14 complete $(date -u +%FT%TZ); host not stopped" > "$DONE"
echo "P14_DONE $(date -u +%FT%TZ)"
