#!/usr/bin/env bash
# Bootstrap a fresh RTX 3080 Ti host for P14. Run once after the data tarball
# has been copied to /root/p14_data.tgz. Usage: bash setup_p14_host.sh <commit>
set -euo pipefail

COMMIT="${1:?usage: setup_p14_host.sh <commit>}"
REPO=/root/energy-optimal-rag
DATA_TGZ=/root/p14_data.tgz
export MODEL_REV=4da05a8edb55c6046cce958586c33b61da07bb79

export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y git tmux rsync curl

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
tar xzf "$DATA_TGZ" -C "$REPO"
"$REPO/.venv/bin/python" "$REPO/scripts/merge_p14_split.py"

"$REPO/.venv/bin/python" - <<'PY'
import os

from huggingface_hub import snapshot_download

snapshot_download(
    repo_id="Qwen/Qwen3-8B-AWQ",
    revision=os.environ["MODEL_REV"],
)
print("model snapshot ready")
PY

"$REPO/.venv/bin/python" -m rag_energy.cli validate

GPU_NAME=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -n 1)
GPU_MEM=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -n 1)
DRIVER=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -n 1)
RAM_KB=$(awk '/MemTotal/ {print $2}' /proc/meminfo)
RAM_MIB=$((RAM_KB / 1024))
DISK_GB=$(df -BG --output=size / | tail -n 1 | tr -dc '0-9')
VLLM_VER=$("$REPO/.venv/bin/python" -c "import vllm; print(vllm.__version__)")
TORCH_VER=$("$REPO/.venv/bin/python" -c "import torch; print(torch.__version__)")

case "$GPU_NAME" in
  *Laptop*|*laptop*)
    echo "P14_SETUP_FAIL: $GPU_NAME is the laptop variant, not the desktop 12 GB card" >&2
    exit 3
    ;;
  *"RTX 3080 Ti"*) ;;
  *) echo "P14_SETUP_FAIL: GPU is $GPU_NAME, expected RTX 3080 Ti" >&2; exit 3 ;;
esac
[ "$GPU_MEM" -ge 12000 ] && [ "$GPU_MEM" -le 13000 ] || {
  echo "P14_SETUP_FAIL: GPU memory $GPU_MEM MiB, expected 12 GB desktop" >&2
  exit 3
}
[ "$RAM_MIB" -ge 14648 ] || { echo "P14_SETUP_FAIL: RAM $RAM_MIB MiB" >&2; exit 3; }
[ "$DISK_GB" -ge 49 ] || { echo "P14_SETUP_FAIL: disk ${DISK_GB} GB" >&2; exit 3; }

cat > /root/p14_setup.json <<EOF
{
  "commit": "$COMMIT",
  "checked_utc": "$(date -u +%FT%TZ)",
  "gpu": "$GPU_NAME",
  "gpu_mem_mib": $GPU_MEM,
  "driver": "$DRIVER",
  "ram_mib": $RAM_MIB,
  "disk_gb": $DISK_GB,
  "vllm": "$VLLM_VER",
  "torch": "$TORCH_VER",
  "model_revision": "$MODEL_REV"
}
EOF

"$REPO/.venv/bin/python" -c "import vllm, torch, transformers; print('vllm', vllm.__version__, 'torch', torch.__version__, 'transformers', transformers.__version__)"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
df -h / | tail -n 1
cat /root/p14_setup.json
echo "P14_SETUP_OK $(date -u +%FT%TZ) commit=$COMMIT"
