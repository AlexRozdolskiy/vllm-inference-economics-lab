# vLLM Inference Economics Lab

Iteration 1 measures how concurrency changes latency, throughput, and Mac-seconds per million output tokens for one model on this machine: MacBook Pro, Apple M4, 16 GB.

The server is vLLM 0.35.0 with vllm-metal 0.35.0. The model is `mlx-community/Qwen3-4B-4bit` (revision `4dcb3d101c2a062e5c1d4bb173588c54ea6c4d25`), served on `127.0.0.1:8000` with prefix caching off.

```mermaid
flowchart LR
  bench["vllm bench serve"] --> api["vLLM 0.35.0<br/>127.0.0.1:8000"]
  api --> metal["vllm-metal 0.35.0<br/>MLX"]
  metal --> mac["M4, 16 GB<br/>Qwen3-4B 4-bit"]
  api --> json["results/*.json"]
```

## Result

No concurrency from 1 to 16 met the SLO written down before the sweep: TTFT p95 ≤ 500 ms and at least 99% success. Concurrency 1 already missed the latency bar (median TTFT p95 798 ms) with zero failed requests. Higher concurrency kept every request, raised output throughput from about 30 tok/s to about 98 tok/s, and cut Mac-seconds per million output tokens from about 33k to about 10k. TTFT p95 rose to about 12 seconds at concurrency 16.

Medians from the original session. Each `█` is 2.5 output tokens per second. The latency bar was 0.50 s. Every row is above it.

```text
concurrency   output tok/s                              TTFT p95
        1     ████████████                              0.80 s
        2     █████████████████████                     1.47 s
        4     ███████████████████████████████           2.82 s
        8     █████████████████████████████████████     6.09 s
       16     ███████████████████████████████████████   11.79 s
```

The full table, the thermal check, and the cost definition are in [experiments/01-concurrency.md](experiments/01-concurrency.md). Raw JSON for concurrency 2, 4, 8, and 16 is under `results/`. The opening concurrency-1 JSON was overwritten during the session; `results/c1/` is a later re-run of that point, and `results/c1-after/` is the thermal check.

## Repeat

Install the stable vllm-metal environment (Homebrew on this Mac stopped on outdated Command Line Tools):

```bash
curl -fsSL https://raw.githubusercontent.com/vllm-project/vllm-metal/main/install.sh | bash -s -- --stable
```

The binary is `~/.venv-vllm-metal/bin/vllm`. Do not use the conda `(base)` `vllm`; that install does not load.

```bash
~/.venv-vllm-metal/bin/vllm serve mlx-community/Qwen3-4B-4bit \
  --host 127.0.0.1 --port 8000 \
  --gpu-memory-utilization 0.5 \
  --max-model-len 1024 \
  --disable-prefix-caching
```

In another terminal, from this directory:

```bash
scripts/bench.sh 1
python3 scripts/report.py results/c2/run-1.json
```

`scripts/bench.sh` reads `workloads/concurrency-01.yaml` and writes three runs. Stop the server with Ctrl-C when you are done. It holds a large share of the 16 GB.

## Limits

One M4, 16 GB, 4-bit weights, synthetic prompts, closed-loop concurrency, 16 requests per run. A repeat of concurrency 1 after the grid was slower than the opening run, so thermals moved during the session. Prompt length includes the chat template. The cost figure is time on this Mac, not a cloud invoice.
