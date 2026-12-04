#!/usr/bin/env bash
# replacement-rerun-v1 independent tail (A-032/D-087): expansion -> settle -> P8.
# P11m is a recorded negative metrology result; these two arms do not depend on it.
set -uo pipefail
cd /root/energy-optimal-rag || exit 2
export HF_HUB_OFFLINE=1
export VLLM_USE_FLASHINFER_SAMPLER=0
PY=/root/energy-optimal-rag/.venv/bin/python
LOG=/root/energy-optimal-rag/runs/rerun_exp_p8.log
MARK=/root/energy-optimal-rag/runs/rerun_exp_p8_armed.txt
DONE=/root/energy-optimal-rag/runs/ALL_RERUN_DONE.txt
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

sweep_stage() {
  local id="$1" cfg="$2" proc="$3" smoke_n="$4" full_n="$5"
  echo "STAGE ${id} START $(date -u +%FT%TZ)"
  rm -rf "runs/_${id}_smoke" "runs/_${id}_smoke_registry.csv"
  "$PY" scripts/02_run_sweep.py --config "configs/runs/${cfg}.toml" --processed "$proc" --limit 2 \
    --out "runs/_${id}_smoke" --registry "runs/_${id}_smoke_registry.csv" \
    > "runs/_${id}_smoke.log" 2>&1
  local rc=$? sr sv
  sr=$(count_rows "runs/_${id}_smoke/${id}/raw.csv")
  sv=$(valid_rows "runs/_${id}_smoke/${id}/raw.csv")
  echo "${id}_SMOKE rc=$rc rows=$sr valid=$sv"
  if [ "$rc" -ne 0 ] || [ "$sr" != "$smoke_n" ] || [ "$sv" != "$smoke_n" ]; then
    echo "RERUN_ABORT: ${id} smoke"; exit 2
  fi
  if [ -e "runs/${id}" ]; then echo "RERUN_ABORT: ${id} run dir already exists"; exit 2; fi
  if [ -n "$(status_of "$id")" ]; then echo "RERUN_ABORT: ${id} registry row already exists"; exit 2; fi
  "$PY" scripts/02_run_sweep.py --config "configs/runs/${cfg}.toml" --processed "$proc" \
    > "runs/${id}.log" 2>&1
  rc=$?; local rows st valid
  rows=$(count_rows "runs/${id}/raw.csv")
  valid=$(valid_rows "runs/${id}/raw.csv")
  st=$(status_of "$id")
  echo "${id}_FULL rc=$rc rows=$rows valid=$valid status=$st"
  if [ "$rc" -ne 0 ] || [ "$rows" != "$full_n" ] || [ "$valid" != "$full_n" ] || [ "$st" != "completed" ]; then
    echo "RERUN_ABORT: ${id} full"; exit 2
  fi
  echo "STAGE ${id} DONE $(date -u +%FT%TZ)"
}

if [ -f "$MARK" ]; then echo "EXP_P8_ALREADY_ARMED $(date -u +%FT%TZ)"; exit 0; fi
echo "EXP_P8_CHAIN_START $(date -u +%FT%TZ) study=replacement-rerun-v1 commit=$(git rev-parse --short HEAD)"
echo "started $(date -u +%FT%TZ)" > "$MARK"

sweep_stage p1b_expansion1000_qwen8b_v2 p1b_expansion1000_qwen8b_v2 data/p1b1000_processed 14 7000

# Let the GPU settle after the 7,000-row sweep before P8's 0.05 idle gate.
echo "SETTLE 180s before P8 $(date -u +%FT%TZ)"
sleep 180

sweep_stage p8_padding_qwen8b_v2 p8_padding_qwen8b_v2 data/p8_processed 10 600

echo "expansion and P8 complete $(date -u +%FT%TZ); host not stopped" > "$DONE"
echo "RERUN_DONE $(date -u +%FT%TZ)"
