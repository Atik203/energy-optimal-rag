#!/usr/bin/env bash
# replacement-rerun-v1 continuation (A-030/D-085): full P11m -> expansion -> P8.
# P11m is run directly at its intended 200-question block size: the 2-question
# smoke already proved the plumbing (28/28 valid) and its statistical gates are
# noise at that size. Every full stage is gated on row count, all-rows-valid and
# completed status. A failure stops the chain; nothing is deleted or retried.
set -uo pipefail
cd /root/energy-optimal-rag || exit 2
export HF_HUB_OFFLINE=1
export VLLM_USE_FLASHINFER_SAMPLER=0
PY=/root/energy-optimal-rag/.venv/bin/python
LOG=/root/energy-optimal-rag/runs/rerun_p11m_chain.log
MARK=/root/energy-optimal-rag/runs/rerun_p11m_armed.txt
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

if [ -f "$MARK" ]; then echo "P11M_CHAIN_ALREADY_ARMED $(date -u +%FT%TZ)"; exit 0; fi
echo "P11M_CHAIN_START $(date -u +%FT%TZ) study=replacement-rerun-v1 commit=$(git rev-parse --short HEAD)"
echo "started $(date -u +%FT%TZ)" > "$MARK"

echo "STAGE p11m START $(date -u +%FT%TZ)"
if [ -e "runs/p11m_scenario_a_qwen8b_v2_n1" ]; then echo "RERUN_ABORT: p11m dir exists"; exit 2; fi
if [ -n "$(status_of p11m_scenario_a_qwen8b_v2_n1)" ]; then echo "RERUN_ABORT: p11m registry row exists"; exit 2; fi
"$PY" scripts/45_run_session.py --config configs/runs/p11m_scenario_a_qwen8b_v2.toml \
  --night 1 --limit 200 --cooldown 120 --manual-lock --settle-s 30 \
  > runs/p11m_scenario_a_qwen8b_v2.log 2>&1
rc=$?; rows=$(count_rows runs/p11m_scenario_a_qwen8b_v2_n1/raw.csv)
valid=$(valid_rows runs/p11m_scenario_a_qwen8b_v2_n1/raw.csv)
st=$(status_of p11m_scenario_a_qwen8b_v2_n1)
echo "P11M_FULL rc=$rc rows=$rows valid=$valid status=$st"
if [ "$rc" -ne 0 ] || [ "$rows" != "1400" ] || [ "$valid" != "1400" ] || [ "$st" != "completed" ]; then
  echo "RERUN_ABORT: p11m full"; exit 2
fi
echo "STAGE p11m DONE $(date -u +%FT%TZ)"

sweep_stage p1b_expansion1000_qwen8b_v2 p1b_expansion1000_qwen8b_v2 data/p1b1000_processed 14 7000
sweep_stage p8_padding_qwen8b_v2 p8_padding_qwen8b_v2 data/p8_processed 10 600

echo "all replacement-rerun-v1 runs complete $(date -u +%FT%TZ); host not stopped" > "$DONE"
echo "RERUN_DONE $(date -u +%FT%TZ)"
