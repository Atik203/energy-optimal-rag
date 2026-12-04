#!/usr/bin/env bash
# Bootstrap a fresh RTX 3060 host for the energy-v2 session. Run after
# /root/energy_data.tgz is copied. Usage: bash setup_energy_host.sh <commit>
set -euo pipefail
trap 'echo "ENERGY_SETUP_FAIL line $LINENO rc=$?" >&2' ERR

COMMIT="${1:?usage: setup_energy_host.sh <commit>}"
REPO=/root/energy-optimal-rag
DATA_TGZ=/root/energy_data.tgz
export MODEL_REV=4da05a8edb55c6046cce958586c33b61da07bb79
# The host may expose more than one GPU. The prereg condition is one measured
# GPU, so pin the visible device for every stage (vLLM and the NVML sampler).
export CUDA_VISIBLE_DEVICES=0

export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y git tmux rsync curl

# Fail fast before installing vLLM or downloading weights on a wrong host.
EARLY_GPU=$(nvidia-smi --query-gpu=name --format=csv,noheader | sed -n "1p")
EARLY_MEM=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | sed -n "1p")
EARLY_CORES=$(nproc)
EARLY_DISPLAY=$(nvidia-smi --query-gpu=display_active --format=csv,noheader | sed -n "1p")
case "$EARLY_DISPLAY" in
  *Enabled*|*enabled*) echo "ENERGY_SETUP_FAIL: display active on GPU 0: $EARLY_DISPLAY" >&2; exit 3 ;;
esac
case "$EARLY_GPU" in
  *Laptop*|*laptop*) echo "ENERGY_SETUP_FAIL: laptop GPU $EARLY_GPU" >&2; exit 3 ;;
  *"RTX 3060"*) ;;
  *) echo "ENERGY_SETUP_FAIL: GPU $EARLY_GPU, expected RTX 3060" >&2; exit 3 ;;
esac
[ "$EARLY_MEM" -ge 12000 ] && [ "$EARLY_MEM" -le 13000 ] || { echo "ENERGY_SETUP_FAIL: VRAM $EARLY_MEM" >&2; exit 3; }
[ "$EARLY_CORES" -ge 6 ] || { echo "ENERGY_SETUP_FAIL: cores $EARLY_CORES" >&2; exit 3; }

if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi
export PATH="$HOME/.local/bin:$PATH"
uv python install 3.12

if [ ! -d "$REPO/.git" ]; then
  git clone https://github.com/Atik203/energy-optimal-rag.git "$REPO"
fi
cd "$REPO"
git fetch origin
git checkout "$COMMIT"

if [ ! -x "$REPO/.venv/bin/python" ]; then
  uv venv --python 3.12 "$REPO/.venv"
fi
"$REPO/.venv/bin/python" -c 'import sys; assert sys.version_info[:2] == (3, 12), sys.version'
uv pip install --python "$REPO/.venv/bin/python" "vllm==0.34.0"
uv pip install --python "$REPO/.venv/bin/python" -e "$REPO"

if [ ! -f "$DATA_TGZ" ]; then
  echo "missing $DATA_TGZ" >&2
  exit 2
fi
TAR_LIST=$(mktemp)
tar tzf "$DATA_TGZ" > "$TAR_LIST"
if ! grep -Fq 'data/processed/squad_splits.json' "$TAR_LIST"; then
  rm -f "$TAR_LIST"
  echo "ENERGY_SETUP_FAIL: data tar missing squad_splits.json" >&2
  exit 3
fi
rm -f "$TAR_LIST"
tar xzf "$DATA_TGZ" -C "$REPO"
echo "2e90a63a170a0b4d58a377be753ca8575ab41bdb4dabb9034152bb716a55b71e  $REPO/data/processed/squad_questions.parquet" | sha256sum -c -
echo "43b1f3a099a950a7f18cf709cc7426d18e6a6e9c3485fcd6a85c71cdd3ce43b7  $REPO/data/processed/squad_corpus.parquet" | sha256sum -c -
"$REPO/.venv/bin/python" "$REPO/scripts/merge_energy_split.py"

"$REPO/.venv/bin/python" - <<'PY'
import os

from huggingface_hub import snapshot_download

snapshot_download(repo_id="Qwen/Qwen3-8B-AWQ", revision=os.environ["MODEL_REV"])
print("model snapshot ready")
PY

"$REPO/.venv/bin/python" -m rag_energy.cli validate

GPU_NAME=$(nvidia-smi --query-gpu=name --format=csv,noheader | sed -n "1p")
GPU_MEM=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | sed -n "1p")
DRIVER=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | sed -n "1p")
GPU_COUNT=$(CUDA_VISIBLE_DEVICES= nvidia-smi -L | wc -l | tr -d ' ')
DISPLAY_STATE=$(nvidia-smi --query-gpu=display_active --format=csv,noheader | sed -n "1p")
CUDA_VER=$(nvidia-smi | sed -n "s/.*CUDA Version: \([0-9.]*\).*/\1/p" | sed -n "1p")
case "$DISPLAY_STATE" in
  *Enabled*|*enabled*) echo "ENERGY_SETUP_FAIL: display active on GPU 0: $DISPLAY_STATE" >&2; exit 3 ;;
esac
[ "$GPU_COUNT" -ge 1 ] || { echo "ENERGY_SETUP_FAIL: no visible GPU" >&2; exit 3; }
RAM_KB=$(awk '/MemTotal/ {print $2}' /proc/meminfo)
RAM_MIB=$((RAM_KB / 1024))
DISK_GB=$(df -BG --output=size / | tail -n 1 | tr -dc '0-9')
CORES=$(nproc)
POWER_LIMIT=$(nvidia-smi --query-gpu=power.limit --format=csv,noheader,nounits | sed -n "1p")
CLOCK_MAX=$(nvidia-smi --query-gpu=clocks.max.sm --format=csv,noheader,nounits | sed -n "1p")
HOSTNAME=$(hostname)
VLLM_VER=$("$REPO/.venv/bin/python" -c "import vllm; print(vllm.__version__)")
TORCH_VER=$("$REPO/.venv/bin/python" -c "import torch; print(torch.__version__)")

case "$GPU_NAME" in
  *Laptop*|*laptop*)
    echo "ENERGY_SETUP_FAIL: $GPU_NAME is the laptop variant" >&2
    exit 3
    ;;
  *"RTX 3060"*) ;;
  *) echo "ENERGY_SETUP_FAIL: GPU is $GPU_NAME, expected RTX 3060" >&2; exit 3 ;;
esac
[ "$GPU_MEM" -ge 12000 ] && [ "$GPU_MEM" -le 13000 ] || {
  echo "ENERGY_SETUP_FAIL: GPU memory $GPU_MEM MiB, expected 12 GB desktop" >&2
  exit 3
}
[ "$RAM_MIB" -ge 14648 ] || { echo "ENERGY_SETUP_FAIL: RAM $RAM_MIB MiB" >&2; exit 3; }
[ "$DISK_GB" -ge 49 ] || { echo "ENERGY_SETUP_FAIL: disk ${DISK_GB} GB" >&2; exit 3; }
[ "$CORES" -ge 6 ] || { echo "ENERGY_SETUP_FAIL: only $CORES cores" >&2; exit 3; }

cat > /root/energy_setup.json <<EOF
{
  "commit": "$(git rev-parse HEAD)",
  "commit_arg": "$COMMIT",
  "checked_utc": "$(date -u +%FT%TZ)",
  "gpu": "$GPU_NAME",
  "gpu_mem_mib": $GPU_MEM,
  "gpu_count_physical": $GPU_COUNT,
  "cuda_visible_devices": "$CUDA_VISIBLE_DEVICES",
  "display_active": "$DISPLAY_STATE",
  "cuda_version": "$CUDA_VER",
  "driver": "$DRIVER",
  "ram_mib": $RAM_MIB,
  "disk_gb": $DISK_GB,
  "cores": $CORES,
  "hostname": "$HOSTNAME",
  "power_limit_w": "$POWER_LIMIT",
  "clock_max_mhz": "$CLOCK_MAX",
  "vllm": "$VLLM_VER",
  "torch": "$TORCH_VER",
  "model_revision": "$MODEL_REV"
}
EOF

"$REPO/.venv/bin/python" -c "import vllm, torch; print('vllm', vllm.__version__, 'torch', torch.__version__)"
nvidia-smi --query-gpu=name,memory.total,driver_version,display_active --format=csv,noheader
echo "cuda $CUDA_VER"
df -h / | tail -n 1
cat /root/energy_setup.json
echo "ENERGY_SETUP_OK $(date -u +%FT%TZ) commit=$COMMIT"
