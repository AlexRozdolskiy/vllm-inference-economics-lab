#!/usr/bin/env bash
# Start the iteration-1 server on this Mac. Metal runs on the host.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VLLM="${VLLM_BIN:-$HOME/.venv-vllm-metal/bin/vllm}"
MODEL="${MODEL:-mlx-community/Qwen3-4B-4bit}"

if [[ ! -x "$VLLM" ]]; then
  echo "vllm not found at $VLLM" >&2
  exit 1
fi

exec "$VLLM" serve "$MODEL" \
  --host 127.0.0.1 \
  --port 8000 \
  --gpu-memory-utilization 0.5 \
  --max-model-len 1024 \
  --disable-prefix-caching
