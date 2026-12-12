#!/usr/bin/env bash
# gpu_hold_check.sh - read-only check for GPU occupancy and "hold" processes or files.
#
# Safe on a shared host: it only reads nvidia-smi, /proc via ps, and a few lock paths.
# It never signals, kills or changes anything, and it never touches another user's files.
#
# Usage:
#   ./gpu_hold_check.sh                # default: 2 samples 5 s apart
#   SAMPLES=3 INTERVAL=10 ./gpu_hold_check.sh
#   THRESH_MB=500 ./gpu_hold_check.sh  # memory above which an idle process looks like a hold
#
# Exit codes:
#   0  GPU free (or only our own processes)
#   1  GPU busy with what looks like real work
#   2  hold suspected: idle allocation, hold-like command, or a hold/lock file
#   3  nvidia-smi unavailable
#
# Written 2026-12-12 for the shared H200 host; POSIX-ish bash 4+.

set -uo pipefail

THRESH_MB="${THRESH_MB:-1000}"     # idle allocation that counts as suspicious
SAMPLES="${SAMPLES:-2}"
INTERVAL="${INTERVAL:-5}"
ME="$(id -un)"

say() { printf '%s\n' "$*"; }
rule() { printf '%s\n' "------------------------------------------------------------"; }

if ! command -v nvidia-smi >/dev/null 2>&1; then
    say "ERROR: nvidia-smi not found in PATH"
    exit 3
fi

say "GPU hold check"
say "host      : $(hostname)"
say "utc       : $(date -u +%Y-%m-%dT%H:%M:%SZ)"
say "user      : ${ME}"
say "threshold : ${THRESH_MB} MiB idle allocation counts as suspicious"
rule

# ---------------------------------------------------------------- devices
say "Devices"
nvidia-smi --query-gpu=index,name,memory.total,memory.used,memory.free,utilization.gpu \
    --format=csv,noheader,nounits 2>/dev/null \
    | awk -F', ' '{printf "  GPU %-2s %-22s used %6s / %6s MiB  free %6s MiB  util %s%%\n", $1, $2, $4, $3, $5, $6}'
say ""

# MIG layout, if any (useful when a slice is invisible to the other one)
MIG_LIST="$(nvidia-smi -L 2>/dev/null | grep -i 'MIG' || true)"
if [ -n "${MIG_LIST}" ]; then
    say "MIG slices"
    printf '%s\n' "${MIG_LIST}" | sed 's/^/  /'
    say ""
fi

# ------------------------------------------------------------ compute apps
APPS="$(nvidia-smi --query-compute-apps=gpu_uuid,pid,process_name,used_memory \
        --format=csv,noheader,nounits 2>/dev/null || true)"

HOLD=0
BUSY=0
FOREIGN=0

if [ -z "${APPS}" ]; then
    say "Compute processes : none"
else
    say "Compute processes"
    while IFS=',' read -r uuid pid pname mem; do
        pid="$(printf '%s' "${pid}" | tr -d ' ')"
        mem="$(printf '%s' "${mem}" | tr -d ' ')"
        [ -z "${pid}" ] && continue
        # ps fields: user, elapsed, cpu%, state, full command line
        read -r owner etime pcpu state args <<EOF
$(ps -o user= -o etime= -o pcpu= -o stat= -o args= -p "${pid}" 2>/dev/null | sed 's/^ *//')
EOF
        [ -z "${owner:-}" ] && owner="(gone)"
        if [ "${owner}" != "${ME}" ]; then FOREIGN=1; fi

        flags=""
        # 1) A command that names a hold/keepalive, or a long bare sleep.
        if printf '%s' "${args}" | grep -Eiq '(^|/)(hold|gpu_hold|keep_?alive|keepgpu)(\.py|\.sh)?( |$)|sleep [0-9]{3,}'; then
            flags="${flags}hold-command "
            HOLD=1
        fi
        # 2) A large allocation whose process averages under 1 % CPU looks like a park,
        #    not a job. pcpu is a lifetime average, so a process that grabbed memory and
        #    went to sleep reads low. This is the fallback when MIG hides utilization.
        if [ "${mem:-0}" -ge "${THRESH_MB}" ] 2>/dev/null; then
            flags="${flags}large-alloc "
            if printf '%s' "${pcpu}" | awk '{exit !($1 + 0 < 1.0)}'; then
                flags="${flags}idle-alloc(cpu<1%) "
                HOLD=1
            fi
        fi
        BUSY=1

        say "  pid ${pid}  owner ${owner}  mem ${mem} MiB  elapsed ${etime}  cpu ${pcpu}%  state ${state}"
        say "    cmd: $(printf '%s' "${args}" | cut -c1-160)"
        [ -n "${flags}" ] && say "    flags: ${flags}"
        say "    note: GPU memory belongs to ${owner}; do not signal it without their consent."
    done <<< "${APPS}"
fi
rule

# --------------------------------------------------------- utilization trend
say "Utilization samples (${SAMPLES} x ${INTERVAL}s)"
UTIL_NA=0
UTIL_SEEN=0
i=0
zero_streak=0
max_streak=0
while [ "${i}" -lt "${SAMPLES}" ]; do
    sample_idle=0
    line_out=""
    while IFS=',' read -r idx util mem; do
        idx="$(printf '%s' "${idx}" | tr -d ' ')"
        util="$(printf '%s' "${util}" | tr -d ' ')"
        mem="$(printf '%s' "${mem}" | tr -d ' ')"
        [ -z "${idx}" ] && continue
        if [ "${util}" = "[N/A]" ]; then
            UTIL_NA=1
            line_out="${line_out}  GPU ${idx}: util n/a, used ${mem} MiB;"
            continue
        fi
        UTIL_SEEN=1
        line_out="${line_out}  GPU ${idx}: util ${util}%, used ${mem} MiB;"
        if [ "${util}" -eq 0 ] 2>/dev/null && [ "${mem}" -ge "${THRESH_MB}" ] 2>/dev/null; then
            sample_idle=1
        fi
    done <<< "$(nvidia-smi --query-gpu=index,utilization.gpu,memory.used --format=csv,noheader,nounits 2>/dev/null)"
    say "  t+$((i * INTERVAL))s:${line_out}"
    if [ "${sample_idle}" -eq 1 ]; then
        zero_streak=$((zero_streak + 1))
        [ "${zero_streak}" -gt "${max_streak}" ] && max_streak="${zero_streak}"
    else
        zero_streak=0
    fi
    i=$((i + 1))
    [ "${i}" -lt "${SAMPLES}" ] && sleep "${INTERVAL}"
done
if [ "${max_streak}" -ge 2 ]; then
    HOLD=1
fi
if [ "${UTIL_NA}" -eq 1 ] && [ "${UTIL_SEEN}" -eq 0 ]; then
    say "  note: this MIG slice does not expose utilization.gpu; process CPU% above is the fallback signal."
fi
say ""

# ------------------------------------------------------------- hold files
say "Hold / lock files (readable paths only)"
FOUND_FILES=0
for pattern in /tmp/*hold* /tmp/*gpu_hold* /tmp/*.gpu.lock /var/lock/*gpu* /var/lock/*hold*; do
    for f in ${pattern}; do
        [ -e "${f}" ] || continue
        FOUND_FILES=1
        HOLD=1
        say "  ${f}  owner $(stat -c '%U' "${f}" 2>/dev/null)  modified $(stat -c '%y' "${f}" 2>/dev/null | cut -c1-19)"
    done
done
# per-user hold files that are world-readable
for home in /home/*; do
    [ -d "${home}" ] || continue
    for name in .gpu_hold .gpu-hold gpu_hold.lock; do
        f="${home}/${name}"
        [ -e "${f}" ] || continue
        FOUND_FILES=1
        HOLD=1
        say "  ${f}  owner $(stat -c '%U' "${f}" 2>/dev/null)"
    done
done
[ "${FOUND_FILES}" -eq 0 ] && say "  none found in /tmp, /var/lock or per-user homes (readable subset)"
rule

# --------------------------------------------------------------- task queue
if command -v ts >/dev/null 2>&1; then
    say "Task Spooler queue (this account only; other users' queues are private)"
    ts -l 2>/dev/null | sed 's/^/  /' || say "  (ts server not running for ${ME})"
    rule
fi

# ------------------------------------------------------------------ verdict
if [ "${HOLD}" -eq 1 ]; then
    say "VERDICT: HOLD SUSPECTED"
    say "  A hold-like command, an idle large allocation, or a hold file was found."
elif [ "${BUSY}" -eq 1 ]; then
    say "VERDICT: BUSY (looks like real work)"
else
    say "VERDICT: FREE"
fi
if [ "${max_streak}" -ge 2 ]; then
    say "  Note: ${max_streak} consecutive samples showed 0 % utilization with at least ${THRESH_MB} MiB still allocated."
fi

if [ "${HOLD}" -eq 1 ]; then exit 2; fi
if [ "${BUSY}" -eq 1 ]; then exit 1; fi
exit 0
