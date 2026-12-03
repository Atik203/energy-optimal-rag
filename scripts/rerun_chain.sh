#!/usr/bin/env bash
# replacement-rerun-v1 (D-082/D-083): P0 -> P1 -> P11 -> P11m -> expansion -> P8.
# Every stage has a temporary-registry smoke, a row-count gate AND a valid-row gate.
# A failed stage stops the chain; nothing is deleted or retried.
set -uo pipefail
cd /root/energy-optimal-rag || exit 2
export HF_HUB_OFFLINE=1
export VLLM_USE_FLASHINFER_SAMPLER=0
PY=/root/energy-optimal-rag/.venv/bin/python
LOG=/root/energy-optimal-rag/runs/rerun_chain.log
MARK=/root/energy-optimal-rag/runs/rerun_chain_armed.txt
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

if [ -f "$MARK" ]; then echo "RERUN_ALREADY_ARMED $(date -u +%FT%TZ)"; exit 0; fi
echo "RERUN_START $(date -u +%FT%TZ) study=replacement-rerun-v1 commit=$(git rev-parse --short HEAD)"
echo "started $(date -u +%FT%TZ)" > "$MARK"

sweep_stage p0_pilot_qwen8b_v2 p0_pilot_qwen8b_v2 data/pilot_processed 14 1400
sweep_stage p1_scenario_a_qwen8b_v2 p1_scenario_a_qwen8b_v2 data/p1_processed 14 7000
sweep_stage p11_scenario_a_qwen8b_v2 p11_scenario_a_qwen8b_v2 data/p11_processed 4 11140

echo "STAGE p11m START $(date -u +%FT%TZ)"
if [ -e "runs/p11m_scenario_a_qwen8b_v2_n1" ]; then echo "RERUN_ABORT: p11m dir exists"; exit 2; fi
if [ -n "$(status_of p11m_scenario_a_qwen8b_v2_n1)" ]; then echo "RERUN_ABORT: p11m registry row exists"; exit 2; fi
rm -rf /root/p11m_v2_smoke_out /root/p11m_v2_smoke_registry.csv
sed 's/block_size = 200/block_size = 2/; s/repeat_queries_per_block = 20/repeat_queries_per_block = 2/' \
  configs/runs/p11m_scenario_a_qwen8b_v2.toml > configs/runs/_p11m_v2_smoke.toml
"$PY" scripts/45_run_session.py --smoke --config configs/runs/_p11m_v2_smoke.toml \
  --night 1 --limit 4 --cooldown 0 --manual-lock --settle-s 120 \
  --out-root /root/p11m_v2_smoke_out --registry /root/p11m_v2_smoke_registry.csv \
  > /root/p11m_v2_smoke.log 2>&1
rc=$?; sr=$(count_rows /root/p11m_v2_smoke_out/p11m_scenario_a_qwen8b_v2_n1/raw.csv)
sv=$(valid_rows /root/p11m_v2_smoke_out/p11m_scenario_a_qwen8b_v2_n1/raw.csv)
echo "P11M_SMOKE rc=$rc rows=$sr valid=$sv"; tail -4 /root/p11m_v2_smoke.log
rm -f configs/runs/_p11m_v2_smoke.toml
if [ "$rc" -ne 0 ] || [ "$sr" != "28" ] || [ "$sv" != "28" ]; then
  echo "RERUN_ABORT: p11m smoke"; exit 2
fi

"$PY" scripts/45_run_session.py --config configs/runs/p11m_scenario_a_qwen8b_v2.toml \
  --night 1 --limit 200 --cooldown 120 --manual-lock --settle-s 30 \
  > runs/p11m_scenario_a_qwen8b_v2.log 2>&1
rc=$?; rows=$(count_rows runs/p11m_scenario_a_qwen8b_v2_n1/raw.csv)
valid=$(valid_rows runs/p11m_scenario_a_qwen8b_v2_n1/raw.csv)
st=$(status_of p11m_scenario_a_qwen8b_v2_n1)
echo "P11M_FULL rc=$rc rows=$rows valid=$valid status=$st"
# raw.csv holds the sweep only: 200 questions x 7 depths = 1,400 rows.
if [ "$rc" -ne 0 ] || [ "$rows" != "1400" ] || [ "$valid" != "1400" ] || [ "$st" != "completed" ]; then
  echo "RERUN_ABORT: p11m full"; exit 2
fi
echo "STAGE p11m DONE $(date -u +%FT%TZ)"

sweep_stage p1b_expansion1000_qwen8b_v2 p1b_expansion1000_qwen8b_v2 data/p1b1000_processed 14 7000
sweep_stage p8_padding_qwen8b_v2 p8_padding_qwen8b_v2 data/p8_processed 10 600

echo "all replacement-rerun-v1 runs complete $(date -u +%FT%TZ); host not stopped" > "$DONE"
echo "RERUN_DONE $(date -u +%FT%TZ)"
