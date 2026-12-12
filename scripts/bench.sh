#!/usr/bin/env bash
# One concurrency point: warm-up inside each call, then three measured runs.
# Usage: scripts/bench.sh <concurrency>
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VLLM="${VLLM_BIN:-$HOME/.venv-vllm-metal/bin/vllm}"
CONFIG="$ROOT/workloads/concurrency-01.yaml"
CONCURRENCY="${1:?usage: scripts/bench.sh <concurrency>}"

if [[ ! -x "$VLLM" ]]; then
  echo "vllm not found at $VLLM" >&2
  exit 1
fi

read_config() {
  python3 - "$CONFIG" "$1" <<'PY'
import sys
path, key = sys.argv[1], sys.argv[2]
for line in open(path):
    line = line.split("#", 1)[0].strip()
    if not line or ":" not in line:
        continue
    name, value = line.split(":", 1)
    if name.strip() == key:
        print(value.strip())
        break
else:
    sys.exit(f"missing {key} in {path}")
PY
}

MODEL="$(read_config model)"
HOST="$(read_config host)"
PORT="$(read_config port)"
PROMPT_TOKENS="$(read_config prompt_tokens)"
OUTPUT_TOKENS="$(read_config output_tokens)"
TEMPERATURE="$(read_config temperature)"
SEED="$(read_config seed)"
NUM_PROMPTS="$(read_config num_prompts)"
NUM_WARMUPS="$(read_config num_warmups)"

OUT="$ROOT/results/c${CONCURRENCY}"
mkdir -p "$OUT"

for RUN in 1 2 3; do
  echo "concurrency=${CONCURRENCY} run=${RUN}"
  "$VLLM" bench serve \
    --backend openai-chat \
    --host "$HOST" \
    --port "$PORT" \
    --endpoint /v1/chat/completions \
    --model "$MODEL" \
    --dataset-name random \
    --random-input-len "$PROMPT_TOKENS" \
    --random-output-len "$OUTPUT_TOKENS" \
    --random-range-ratio 0 \
    --num-prompts "$NUM_PROMPTS" \
    --num-warmups "$NUM_WARMUPS" \
    --max-concurrency "$CONCURRENCY" \
    --request-rate inf \
    --temperature "$TEMPERATURE" \
    --seed "$SEED" \
    --ignore-eos \
    --extra-body '{"chat_template_kwargs":{"enable_thinking":false}}' \
    --percentile-metrics ttft,tpot,itl,e2el \
    --metric-percentiles 50,95,99 \
    --save-result \
    --save-detailed \
    --result-dir "$OUT" \
    --result-filename "run-${RUN}.json" \
    --metadata "concurrency=${CONCURRENCY}" "run=${RUN}" "seed=${SEED}"
done
