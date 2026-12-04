#!/usr/bin/env bash
# Bootstrap a fresh RTX 3080 Ti host for P14. Run once after the data tarball
# has been copied to /root/p14_data.tgz. Usage: bash setup_p14_host.sh <commit>
set -euo pipefail

COMMIT="${1:?usage: setup_p14_host.sh <commit>}"
REPO=/root/energy-optimal-rag
DATA_TGZ=/root/p14_data.tgz
MODEL_REV=4da05a8edb55c6046cce958586c33b61da07bb79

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
from huggingface_hub import snapshot_download

snapshot_download(
    repo_id="Qwen/Qwen3-8B-AWQ",
    revision="4da05a8edb55c6046cce958586c33b61da07bb79",
)
print("model snapshot ready")
PY

"$REPO/.venv/bin/python" -m rag_energy.cli validate
"$REPO/.venv/bin/python" -c "import vllm, torch, transformers; print('vllm', vllm.__version__, 'torch', torch.__version__, 'transformers', transformers.__version__)"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
df -h / | tail -n 1
echo "P14_SETUP_OK $(date -u +%FT%TZ) commit=$COMMIT"
