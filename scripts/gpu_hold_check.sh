#!/usr/bin/env bash
# gpu_hold_check.sh - read-only occupancy report with conservative hold detection.
#
# Design rule: a process is called a hold only on explicit evidence. Busy-but-idle-looking
# processes are reported as observations, because on a MIG slice a GPU-bound job and a parked
# process can look identical from the host side (no per-slice utilization is exposed).
#
# Safe on a shared host: reads nvidia-smi, ps, /proc stat and a few lock paths only.
# It never signals, kills or writes to another user's files.
#
# Usage:
#   ./gpu_hold_check.sh                 # report + 2 samples 5 s apart
#   SAMPLES=3 INTERVAL=10 ./gpu_hold_check.sh
#   THRESH_MB=500 ./gpu_hold_check.sh   # memory that counts as a large allocation
#   SELFTEST=1 ./gpu_hold_check.sh      # check the classifier on sample command lines
#   sudo ./gpu_hold_check.sh            # admin view: every user, every task-spooler queue
#   sudo USER_FILTER=alice ./gpu_hold_check.sh   # restrict the admin view to one account
#
# Exit codes:
#   0  free (or only your own processes)
#   1  busy with processes that are not hold-shaped
#   2  hold suspected: an explicit hold command or hold file
#   3  nvidia-smi unavailable
#
# 2026-12-12, shared H200 host. Bash 4+.

set -uo pipefail

THRESH_MB="${THRESH_MB:-1000}"
SAMPLES="${SAMPLES:-2}"
INTERVAL="${INTERVAL:-5}"
ME="$(id -un)"
EUID_NOW="$(id -u)"
USER_FILTER="${USER_FILTER:-}"
ALL_USERS="${ALL_USERS:-0}"
if [ "${EUID_NOW}" -eq 0 ] || [ "${ALL_USERS}" = "1" ] || [ "${ADMIN:-0}" = "1" ]; then
    ALL_USERS=1
fi

say() { printf '%s\n' "$*"; }
rule() { printf '%s\n' "------------------------------------------------------------"; }

# Explicit hold program names. Anchored on the basename so that "holdout_eval.py" or
# "household.py" do not match; only hold.py, gpu-hold.py, keepalive.sh and similar do.
HOLD_CMD_RE='(^|[ /])(hold|gpu[-_]?hold|keep_?alive|keepgpu)\.(py|sh)([ ]|$)'

# Explicit hold/lock file names. Exact basenames, never a broad *hold* glob.
HOLD_FILE_NAMES='gpu_hold gpu-hold gpu_hold.lock gpu.lock hold.lock .gpu_hold .gpu-hold'

is_hold_command() { printf '%s' "$1" | grep -Eq "${HOLD_CMD_RE}"; }

# Optional self-test: proves the classifier does not fire on ordinary workloads.
if [ "${SELFTEST:-0}" = "1" ]; then
    failures=0
    check() { # expected(1 hold / 0 not) and command line
        want="$1"; shift
        got=0
        is_hold_command "$*" && got=1
        if [ "${got}" -eq "${want}" ]; then
            say "ok   (want ${want}) ${*}"
        else
            say "FAIL (want ${want}, got ${got}) ${*}"
            failures=$((failures + 1))
        fi
    }
    check 1 "/usr/bin/python3 /home/alice/gpu_hold/hold.py"
    check 1 "python /home/bob/jobs/gpu-hold.py 3600"
    check 1 "bash /home/carol/keepalive.sh"
    check 1 "python3 keepalive.py"
    check 0 "python -c 'import torch; print(torch.cuda.is_available())'"
    check 0 "/opt/venv/bin/python -m vllm.entrypoints.openai.api_server --model Qwen/Qwen3-8B-AWQ"
    check 0 "python train.py --epochs 3"
    check 0 "python3 holdout_eval.py"
    check 0 "python3 household_budget.py"
    check 0 "bash -c 'sleep 600'"
    say ""
    if [ "${failures}" -eq 0 ]; then
        say "SELFTEST: all cases correct"
        exit 0
    fi
    say "SELFTEST: ${failures} failure(s)"
    exit 1
fi

if ! command -v nvidia-smi >/dev/null 2>&1; then
    say "ERROR: nvidia-smi not found in PATH"
    exit 3
fi

say "GPU occupancy check (read-only)"
say "host      : $(hostname)"
say "utc       : $(date -u +%Y-%m-%dT%H:%M:%SZ)"
say "user      : ${ME}"
say "mode      : $([ "${ALL_USERS}" -eq 1 ] && echo 'admin (all users)' || echo 'single user')"
[ -n "${USER_FILTER}" ] && say "filter    : only processes and queues of ${USER_FILTER}"
[ "${ALL_USERS}" -eq 1 ] && [ "${EUID_NOW}" -ne 0 ] && \
    say "warning   : not root; other users' queues, homes and some /proc fields may be unreadable"
say "large-alloc: ${THRESH_MB} MiB or more is reported for review, not called a hold by itself"
rule

# ---------------------------------------------------------------- devices
say "Devices"
nvidia-smi --query-gpu=index,name,memory.total,memory.used,memory.free,utilization.gpu \
    --format=csv,noheader,nounits 2>/dev/null \
    | awk -F', ' '{printf "  GPU %-2s %-22s used %6s / %6s MiB  free %6s MiB  util %s%%\n", $1, $2, $4, $3, $5, $6}'
say ""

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
REVIEW=0
declare -A USER_MEM 2>/dev/null || true

if [ -z "${APPS}" ]; then
    say "Compute processes : none"
else
    say "Compute processes"
    while IFS=',' read -r uuid pid pname mem; do
        pid="$(printf '%s' "${pid}" | tr -d ' ')"
        mem="$(printf '%s' "${mem}" | tr -d ' ')"
        [ -z "${pid}" ] && continue

        read -r owner etime pcpu state args <<EOF
$(ps -o user= -o etime= -o pcpu= -o stat= -o args= -p "${pid}" 2>/dev/null | sed 's/^ *//')
EOF
        [ -z "${owner:-}" ] && owner="(gone)"
        if [ -n "${USER_FILTER}" ] && [ "${owner}" != "${USER_FILTER}" ]; then
            continue
        fi
        BUSY=1
        USER_MEM["${owner}"]=$(( ${USER_MEM["${owner}"]:-0} + ${mem:-0} ))

        # Only an explicitly hold-named program is treated as a hold.
        if is_hold_command "${args}"; then
            HOLD=1
            verdict="HOLD: the command is a hold/keepalive program"
        else
            verdict="working process (not hold-shaped)"
        fi

        say "  pid ${pid}  owner ${owner}  mem ${mem} MiB  elapsed ${etime}  cpu ${pcpu}%  state ${state}"
        say "    cmd: $(printf '%s' "${args}" | cut -c1-160)"
        say "    classification: ${verdict}"

        # Observation only: a large allocation at very low CPU is worth a look, but it is
        # also what a GPU-bound job looks like on a MIG slice, so it must not be a hold verdict.
        if [ "${mem:-0}" -ge "${THRESH_MB}" ] 2>/dev/null \
           && printf '%s' "${pcpu}" | awk '{exit !($1 + 0 < 1.0)}' \
           && [ "${HOLD}" -eq 0 ]; then
            REVIEW=1
            say "    observation: large allocation with <1% average CPU; could be a GPU-bound job"
            say "                 or a parked process. Ask the owner; this script does not call it a hold."
        fi
        say "    note: the memory belongs to ${owner}; do not signal it without consent."
    done <<< "${APPS}"

    if [ "${ALL_USERS}" -eq 1 ] && [ "${#USER_MEM[@]}" -gt 0 ]; then
        say ""
        say "Memory by account"
        for user in "${!USER_MEM[@]}"; do
            printf '  %-12s %6s MiB\n' "${user}" "${USER_MEM[${user}]}"
        done | sort -k2 -n -r
    fi
fi
rule

# --------------------------------------------------------- utilization trend
say "Utilization samples (${SAMPLES} x ${INTERVAL}s, reported only)"
UTIL_NA=0
UTIL_SEEN=0
i=0
while [ "${i}" -lt "${SAMPLES}" ]; do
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
    done <<< "$(nvidia-smi --query-gpu=index,utilization.gpu,memory.used --format=csv,noheader,nounits 2>/dev/null)"
    say "  t+$((i * INTERVAL))s:${line_out}"
    i=$((i + 1))
    [ "${i}" -lt "${SAMPLES}" ] && sleep "${INTERVAL}"
done
if [ "${UTIL_NA}" -eq 1 ] && [ "${UTIL_SEEN}" -eq 0 ]; then
    say "  note: this MIG slice does not expose utilization.gpu, so idleness cannot be"
    say "        inferred from utilization here. That is why it is not used for the verdict."
fi
say ""

# ------------------------------------------------------------- hold files
say "Hold / lock files (exact names only)"
FOUND_FILES=0
for dir in /tmp /var/lock; do
    for name in ${HOLD_FILE_NAMES}; do
        f="${dir}/${name}"
        [ -e "${f}" ] || continue
        FOUND_FILES=1
        HOLD=1
        say "  HOLD  ${f}  owner $(stat -c '%U' "${f}" 2>/dev/null)  modified $(stat -c '%y' "${f}" 2>/dev/null | cut -c1-19)"
    done
done
for home in /home/*; do
    [ -d "${home}" ] || continue
    for name in .gpu_hold .gpu-hold gpu_hold.lock; do
        f="${home}/${name}"
        [ -e "${f}" ] || continue
        FOUND_FILES=1
        HOLD=1
        say "  HOLD  ${f}  owner $(stat -c '%U' "${f}" 2>/dev/null)"
    done
done
[ "${FOUND_FILES}" -eq 0 ] && say "  none (checked /tmp, /var/lock and readable home directories)"
rule

# ------------------------------------------- hold-shaped processes, all users
if [ "${ALL_USERS}" -eq 1 ]; then
    say "Hold-shaped processes (all accounts, exact program names)"
    found_hold_proc=0
    for pid in $(pgrep -f "${HOLD_CMD_RE}" 2>/dev/null || true); do
        [ "${pid}" = "$$" ] && continue
        read -r owner etime args <<EOF
$(ps -o user= -o etime= -o args= -p "${pid}" 2>/dev/null | sed 's/^ *//')
EOF
        [ -z "${owner:-}" ] && continue
        if [ -n "${USER_FILTER}" ] && [ "${owner}" != "${USER_FILTER}" ]; then
            continue
        fi
        found_hold_proc=1
        HOLD=1
        say "  HOLD  pid ${pid}  owner ${owner}  elapsed ${etime}"
        say "        cmd: $(printf '%s' "${args}" | cut -c1-160)"
    done
    [ "${found_hold_proc}" -eq 0 ] && say "  none matched hold.py / gpu-hold.py / keepalive.sh"
    rule
fi

# --------------------------------------------------------------- task queue
if command -v ts >/dev/null 2>&1; then
    if [ "${ALL_USERS}" -eq 1 ]; then
        say "Task Spooler queues by account"
        found_socket=0
        for sock in /tmp/socket-ts.* /run/user/*/ts.socket; do
            [ -S "${sock}" ] || continue
            sock_owner="$(stat -c '%U' "${sock}" 2>/dev/null)"
            sock_uid="$(stat -c '%u' "${sock}" 2>/dev/null)"
            if [ -n "${USER_FILTER}" ] && [ "${sock_owner}" != "${USER_FILTER}" ]; then
                continue
            fi
            found_socket=1
            # Only query a socket whose server is already running. Running `ts -l` against a
            # dead socket can start a server, which would change another user's queue state.
            if ! pgrep -u "${sock_uid}" -x ts >/dev/null 2>&1; then
                say "  --- ${sock_owner} (${sock}): no running ts server, socket idle; not queried"
                continue
            fi
            say "  --- ${sock_owner} (${sock})"
            out="$(TS_SOCKET="${sock}" ts -l 2>&1)"
            if printf '%s' "${out}" | grep -qi 'cannot connect'; then
                say "    (queue not readable as ${ME}; run this script with sudo to see it)"
            else
                printf '%s\n' "${out}" | sed 's/^/    /'
            fi
        done
        [ "${found_socket}" -eq 0 ] && say "  no task-spooler sockets found in /tmp or /run/user"
        say "  note: a socket that is not readable/writable is skipped by the ts client; run as root."
    else
        say "Task Spooler queue (your account only; use sudo for all accounts)"
        ts -l 2>/dev/null | sed 's/^/  /' || say "  (ts server not running for ${ME})"
    fi
    rule
fi

# ------------------------------------------------------------------ verdict
if [ "${HOLD}" -eq 1 ]; then
    say "VERDICT: HOLD SUSPECTED (explicit hold program or hold file)"
    exit 2
fi
if [ "${BUSY}" -eq 1 ]; then
    say "VERDICT: BUSY (processes are not hold-shaped)"
    [ "${REVIEW}" -eq 1 ] && say "  one or more allocations have low CPU; see the observations above."
    exit 1
fi
say "VERDICT: FREE"
exit 0
