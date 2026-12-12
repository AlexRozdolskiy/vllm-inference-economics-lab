#!/usr/bin/env bash
# Start the iteration-1 server on this Mac. Metal runs on the host.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CONFIG="$ROOT/workloads/concurrency-01.yaml"
VLLM="${VLLM_BIN:-$HOME/.venv-vllm-metal/bin/vllm}"

read_config() {
  python3 "$ROOT/scripts/config.py" "$CONFIG" "$1"
}

if [[ ! -x "$VLLM" ]]; then
  echo "vllm not found at $VLLM" >&2
  echo "Set VLLM_BIN to the vllm-metal binary." >&2
  exit 1
fi

exec "$VLLM" serve "$(read_config model)" \
  --host "$(read_config host)" \
  --port "$(read_config port)" \
  --gpu-memory-utilization "$(read_config gpu_memory_utilization)" \
  --max-model-len "$(read_config max_model_len)" \
  --disable-prefix-caching
