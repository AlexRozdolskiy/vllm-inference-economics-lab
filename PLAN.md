# Iteration 1: local concurrency sweep on this Mac

**Status:** Plan only. No benchmark has been run.
**Machine:** MacBook Pro, Apple M4, 16 GB unified memory, macOS 27.2.1.
**Specification:** [vLLM Inference Economics Lab](https://app.notion.com/p/434e0a9accd081d39a6bc96d4fcd77cf)

Iteration 1 answers the spec's question on hardware that is already here. A rented NVIDIA box is a later iteration.

## Question

How does concurrency change latency, throughput, memory, and cost per million output tokens for one pinned model on this M4?

```text
vllm bench serve → vLLM on 127.0.0.1 → vllm-metal / MLX → M4 unified memory → raw JSON + a decision note
```

[vllm-metal](https://vllm.ai/blog/2026-09-22-vllm-metal-v0-28-0) is upstream vLLM's scheduler and OpenAI server, with MLX executing the model on Apple Silicon. Install is Homebrew, on the host. Docker is the wrong runtime: Metal is not available inside a container.

## Decisions for this iteration

| Decision | Choice |
| --- | --- |
| Engine | `vllm-metal` from Homebrew. Do not `pip install vllm` into the conda `(base)` env. The CUDA wheels will not run here. [Install guide](https://github.com/vllm-project/vllm-metal/blob/main/docs/installation.md). |
| Model | [`mlx-community/Qwen3-4B-4bit`](https://huggingface.co/mlx-community/Qwen3-4B-4bit). Converted from `Qwen/Qwen3-4B`, 4-bit, 2.26 GB. Qwen3 is a supported family; the documented example checkpoint is the smaller `Qwen/Qwen3-0.6B`, and other sizes in the family are expected to load ([supported models](https://github.com/vllm-project/vllm-metal/blob/main/docs/supported_models.md)). Record the revision SHA when the weights download. |
| Why 4-bit | BF16 Qwen3-4B is about 8 GB of weights before KV cache. This Mac has 16 GB shared with macOS. 4-bit is the checkpoint that leaves room for a concurrency sweep. The published result says 4-bit. |
| Memory budget | `--gpu-memory-utilization 0.5` and `--max-model-len 1024`. Half of 16 GB stays available for the OS and the benchmark client. Context is capped just above the workload. |
| Thinking | Off on every request: `"chat_template_kwargs": {"enable_thinking": false}`, plus `max_tokens` equal to the output length. Same field used in the vllm-metal 4-bit report ([issue 1183](https://github.com/vllm-project/vllm-metal/issues/1183)). |
| Client | `vllm bench serve` from the same install, aimed at `http://127.0.0.1:8000`. One tool for the whole grid. |
| Workload | 256 prompt tokens, 128 output tokens, temperature 0, seed 42. Same profile at every concurrency. |
| Grid | 1, 2, 4, 8, 16, then concurrency 1 again. The last point is a thermal check, not another candidate. |
| Window | Warm-up, then 3 measured runs of 30 seconds (or 100 successful requests, whichever comes later, cap 60 seconds). |
| SLO, written down before the sweep | TTFT p95 ≤ 500 ms and success ≥ 99%. Also record TTFT p50/p99, TPOT, and end-to-end p50/p95/p99. If concurrency 1 misses the SLO, that is the result. |
| Cost | Mac-seconds per million successful output tokens. An optional `hourly_usd` in the workload file turns that into dollars. Any flat hourly rate ranks the points the same way, so the winner does not depend on picking a cloud price. Session wall time is reported separately from the measurement windows. |
| Stop conditions | Server crash, swap, success under 99%, or the machine becoming unusable. Keep the logs of the point that failed. |

Do not use vLLM's MFU memory-traffic counters as a result. On this 4-bit checkpoint they have been reported against bf16 weight size, about 3.6× the real checkpoint ([issue 1183](https://github.com/vllm-project/vllm-metal/issues/1183)).

## Experiment contract

Hypothesis, still unmeasured: raising concurrency first improves tokens per second and lowers Mac-seconds per million output tokens, until queueing and unified-memory pressure make TTFT worse.

| Item | Contract |
| --- | --- |
| Fixed | Model revision, vllm and vllm-metal versions, macOS build, M4, 16 GB, memory flags, workload, seed, thinking off |
| Independent variable | `--max-concurrency` only |
| Early stop | Crash, swap, or success under 99% |
| Decision | Among points that meet the SLO, the lowest Mac-seconds per million output tokens. Publish the runner-up and the first point that misses the SLO. The trailing concurrency-1 run is a drift check. If it moved a lot, say so and do not pretend the grid was stationary. |

Mac-seconds per million output tokens = (measurement-window seconds / successful output tokens) × 1,000,000.

Dollars, when `hourly_usd` is set = that quantity × hourly_usd / 3600.

Warm-up seconds are excluded from the decision figure and listed on their own line. This number is occupancy of this Mac during the window. It is not an AWS invoice and not a fully loaded business cost.

## What gets built

```text
README.md
workloads/concurrency-01.yaml    lengths, seed, grid, SLO, optional hourly_usd
scripts/serve.sh                 vllm serve with the flags above, bound to 127.0.0.1
scripts/bench.sh                 one concurrency: warm-up, three runs, JSON into results/
scripts/report.py                SLO check, Mac-seconds, summary table
results/                         raw bench JSON, server version, model SHA
experiments/01-concurrency.md    hypothesis, then the decision after the runs
```

GPU samples are optional. `ps` RSS of the server process needs no extra privilege and is enough for iteration 1. `powermetrics` needs sudo; add it only if it is already easy to run. Latency and tokens come from `vllm bench serve`.

## Phases

### 1. Install and pin — about 30 minutes, plus the weight download

- [ ] `brew tap vllm-project/vllm-metal https://github.com/vllm-project/vllm-metal`
- [ ] `brew install vllm-project/vllm-metal/vllm-metal`
- [ ] Record `vllm --version` and the vllm-metal version in the experiment note.
- [ ] Confirm `which vllm` is the Homebrew binary.

### 2. One successful completion — about 15 minutes after weights are local

- [ ] Start `vllm serve mlx-community/Qwen3-4B-4bit --host 127.0.0.1 --gpu-memory-utilization 0.5 --max-model-len 1024`.
- [ ] Wait until the server is accepting requests.
- [ ] Send one chat completion with thinking off and `max_tokens` 32.
- [ ] If the process is killed or the machine swaps hard at startup, stop. Lower `--gpu-memory-utilization` or close other apps and try once more. If 4B still will not stay up, switch the written model to `Qwen/Qwen3-0.6B` and label the run as the smaller model. Do not describe a 0.6B run as a 4B result.
- [ ] Quit the server when the smoke test is done. Teardown is stopping that process.

### 3. Harness on concurrency 1 — about 30 minutes

- [ ] `workloads/concurrency-01.yaml` with the contract values.
- [ ] `scripts/bench.sh 1` runs warm-up and three measured runs against the local server.
- [ ] Raw JSON lands in `results/` with version, model repo, and SHA.
- [ ] `scripts/report.py` prints TTFT percentiles, tokens/s, success, and Mac-seconds per million output tokens from a fixture and from that JSON. Include a fixture with zero successful tokens.

### 4. Sweep — about 20–40 minutes of measurement

Write the SLO into `experiments/01-concurrency.md` before this phase.

- [ ] Run 1, 2, 4, 8, 16, then 1 again. Three measured runs at each point the grid reaches.
- [ ] Early-stop rules apply. A partial grid is a valid iteration-1 result.
- [ ] Leave the charger plugged in. Note the start and end of the sweep so thermal drift has a timestamp.

### 5. Write the finding — about 2 hours

- [ ] Decision from the raw files: winner, SLO, cost definition, where latency or memory turned, and what the trailing concurrency-1 run did.
- [ ] README: how to repeat it on this Mac, pins, results, and limits.
- [ ] Limits to state: one M4, 16 GB, 4-bit weights, synthetic constant lengths, closed-loop concurrency, 30-second windows, laptop thermals, no NVIDIA utilization counter.

## Definition of done

- The server starts on this Mac and answers one request with thinking off.
- One concurrency sweep, or a partial sweep that stopped on a written rule.
- Raw JSON and version metadata saved.
- A tradeoff stated from those measurements, including "no point met the SLO" if that is what happened.
- README a maintainer can follow on another Apple Silicon Mac without a cloud account.

## Later, not this iteration

NVIDIA, Docker, GuideLLM, Kubernetes, and a cloud hourly bill answer the same question on a different device. They wait until this sweep has a result worth comparing.

## Sources

- [vLLM Inference Economics Lab](https://app.notion.com/p/434e0a9accd081d39a6bc96d4fcd77cf) (fetched 2026-12-12)
- [Announcing vllm-metal](https://vllm.ai/blog/2026-09-22-vllm-metal-v0-28-0) (2026-09-22)
- [vllm-metal installation](https://github.com/vllm-project/vllm-metal/blob/main/docs/installation.md)
- [vllm-metal supported models](https://github.com/vllm-project/vllm-metal/blob/main/docs/supported_models.md)
- [mlx-community/Qwen3-4B-4bit](https://huggingface.co/mlx-community/Qwen3-4B-4bit)
- [vllm-metal issue 1183](https://github.com/vllm-project/vllm-metal/issues/1183) (4-bit serve command, thinking flag, MFU caveat)
- [vLLM Benchmark CLI](https://docs.vllm.ai/en/latest/benchmarking/cli/)
