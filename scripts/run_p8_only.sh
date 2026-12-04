#!/usr/bin/env bash
# Independent P8 tail: run after the expansion chain stops, whether the
# expansion passed or aborted. P8 is descriptive and does not read P1b rows.
set -uo pipefail
cd /root/energy-optimal-rag || exit 2
export HF_HUB_OFFLINE=1
export VLLM_USE_FLASHINFER_SAMPLER=0
PY=/root/energy-optimal-rag/.venv/bin/python
ID=p8_padding_qwen8b_v2
LOG=/root/energy-optimal-rag/runs/p8_only.log
DONE=/root/energy-optimal-rag/runs/ALL_P8_DONE.txt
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

echo "P8_ONLY_START $(date -u +%FT%TZ) commit=$(git rev-parse --short HEAD)"
if pgrep -f '02_run_sweep.py.*p1b_expansion' >/dev/null 2>&1; then
  echo "P8_ABORT: expansion sweep still running"
  exit 2
fi
if [ -e "runs/${ID}" ]; then echo "P8_ABORT: run dir exists"; exit 2; fi
if [ -n "$(status_of "$ID")" ]; then echo "P8_ABORT: registry row exists"; exit 2; fi

echo "SETTLE 180s after the expansion $(date -u +%FT%TZ)"
sleep 180

rm -rf "runs/_${ID}_smoke" "runs/_${ID}_smoke_registry.csv"
"$PY" scripts/02_run_sweep.py --config "configs/runs/${ID}.toml" --processed data/p8_processed \
  --limit 10 --out "runs/_${ID}_smoke" --registry "runs/_${ID}_smoke_registry.csv" \
  > "runs/_${ID}_smoke.log" 2>&1
rc=$?
sr=$(count_rows "runs/_${ID}_smoke/${ID}/raw.csv")
sv=$(valid_rows "runs/_${ID}_smoke/${ID}/raw.csv")
echo "P8_SMOKE rc=$rc rows=$sr valid=$sv"
if [ "$rc" -ne 0 ] || [ "$sr" != "10" ] || [ "$sv" != "10" ]; then
  echo "P8_ABORT: smoke"
  exit 2
fi

"$PY" scripts/02_run_sweep.py --config "configs/runs/${ID}.toml" --processed data/p8_processed \
  > "runs/${ID}.log" 2>&1
rc=$?
rows=$(count_rows "runs/${ID}/raw.csv")
valid=$(valid_rows "runs/${ID}/raw.csv")
st=$(status_of "$ID")
echo "P8_FULL rc=$rc rows=$rows valid=$valid status=$st"
if [ "$rc" -ne 0 ] || [ "$rows" != "600" ] || [ "$valid" != "600" ] || [ "$st" != "completed" ]; then
  echo "P8_ABORT: full"
  exit 2
fi
echo "P8 complete $(date -u +%FT%TZ); host not stopped" > "$DONE"
echo "P8_DONE $(date -u +%FT%TZ)"
