# Experiment 01: concurrency on this Mac

**Status:** Sweep finished. Concurrency 1 was re-run so that point has raw JSON. Server stopped.
**Hypothesis:** Raising concurrency first improves tokens per second and lowers Mac-seconds per million output tokens, until queueing and unified-memory pressure make TTFT worse.

The first server start died because the disk was full during the weight download. After space was freed, the server came up. That episode is not part of the measurement.

Smoke request, thinking off, `max_tokens` 32: content `pong`, `reasoning` null, `finish_reason` stop, 2 completion tokens. Revision `4dcb3d101c2a062e5c1d4bb173588c54ea6c4d25`. Fingerprint `vllm-0.35.0-c5a66df5`. Raw reply: `results/smoke.json`.

## SLO

Written down before the sweep:

- TTFT p95 ≤ 500 ms
- Success rate ≥ 99%

## Decision

No tested concurrency meets the SLO. Concurrency 1 already missed it, and higher concurrency made TTFT worse. There is no SLO-satisfying point to rank by cost.

The cost and throughput side of the hypothesis held through concurrency 16: output tokens per second rose, and Mac-seconds per million output tokens fell, at every step. The latency side turned immediately. Gains in throughput were large from 1 to 8 and small from 8 to 16, while TTFT p95 went from under 1.1 seconds to about 12 seconds.

The trailing concurrency-1 check was slower than the opening one, so the machine was not stationary. The gaps between concurrency points are larger than that drift.

## Opening concurrency 1

These three runs are the candidates. The later check reused the filename and overwrote the JSON. Numbers below are the benchmark printout from that first pass. Every run: 16 successes, 0 failures, 2048 output tokens.

| Run | Window (s) | Output tok/s | TTFT p95 (ms) | Mac-seconds / Mtok |
| --- | ---: | ---: | ---: | ---: |
| 1 | 75.86 | 27.00 | 1062 | 37040 |
| 2 | 66.25 | 30.91 | 798 | 32351 |
| 3 | 67.37 | 30.40 | 775 | 32895 |
| Median | 67.37 | 30.40 | 798 | 32895 |

## Concurrency 1 re-run

Same protocol, later session, after the server had been stopped. Raw JSON: `results/c1/`. This does not replace the opening row in the grid. It is the file a reader can open. It also misses the SLO.

| Run | Window (s) | Output tok/s | TTFT p95 (ms) | Mac-seconds / Mtok |
| --- | ---: | ---: | ---: | ---: |
| 1 | 74.74 | 27.40 | 986 | 36492 |
| 2 | 87.41 | 23.43 | 1845 | 42683 |
| 3 | 84.87 | 24.13 | 1082 | 41441 |
| Median | 84.87 | 24.13 | 1082 | 41441 |

## Grid

Medians of three runs. Output tokens are 2048 in every run. Success rate is 100%. Concurrency 2, 4, 8, and 16 are recomputed from `results/c2`, `results/c4`, `results/c8`, and `results/c16`. Concurrency 1 is the printout median. Hardware-seconds are the median of per-run `(window seconds / output tokens) × 1,000,000`, which rounds the concurrency-1 figure to 32,896 and the concurrency-2 TTFT p95 to 1,473 ms. Charts from this series are in `docs/images/`.

| Concurrency | Window (s) | Output tok/s | TTFT p95 (ms) | Mac-seconds / Mtok | Meets SLO |
| --- | ---: | ---: | ---: | ---: | --- |
| 1 | 67.37 | 30.40 | 798 | 32896 | no |
| 2 | 38.61 | 53.04 | 1473 | 18855 | no |
| 4 | 26.78 | 76.48 | 2821 | 13075 | no |
| 8 | 22.13 | 92.55 | 6091 | 10804 | no |
| 16 | 20.90 | 97.98 | 11793 | 10206 | no |

Same medians. Each `█` is 2.5 output tokens per second. The SLO is TTFT p95 ≤ 0.50 s, which is shorter than the first row.

```text
concurrency   output tok/s                              TTFT p95
        1     ████████████                              0.80 s
        2     █████████████████████                     1.47 s
        4     ███████████████████████████████           2.82 s
        8     █████████████████████████████████████     6.09 s
       16     ███████████████████████████████████████   11.79 s
```

Mac-seconds per million output tokens, same medians. Each `█` is 1,000 Mac-seconds.

```text
concurrency   Mac-seconds / million output tokens
        1     █████████████████████████████████  32896
        2     ███████████████████                18855
        4     █████████████                      13075
        8     ███████████                        10804
       16     ██████████                         10206
```

## Trailing concurrency 1

Thermal check, not a candidate. JSON: `results/c1-after/`.

| Run | Window (s) | Output tok/s | TTFT p95 (ms) | Mac-seconds / Mtok |
| --- | ---: | ---: | ---: | ---: |
| 1 | 73.98 | 27.68 | 1240 | 36124 |
| 2 | 79.96 | 25.61 | 1157 | 39042 |
| 3 | 74.31 | 27.56 | 1028 | 36284 |
| Median | 74.31 | 27.56 | 1157 | 36284 |

Opening median window 67.4 s and TTFT p95 798 ms, versus 74.3 s and 1157 ms after the grid.

## What the numbers are

Hardware-seconds per million output tokens are occupancy: the measurement window divided by successful output tokens. They are not a dollar cost. No hourly rate was configured, so no estimated bill is reported. A positive flat hourly rate would rank the primary points in the same order and would not create an SLO pass. Energy was not measured. Actual money spent on a cloud replica was zero because the run was local. Do not quote these figures as savings.

Accelerator utilization was not sampled. Occupancy can fall while the chip is still waiting inside the window. Those are different facts.

## Planned protocol and executed protocol

| Item | Plan | Execution |
| --- | --- | --- |
| Window | About 30–60 seconds, or 100 requests, capped at 60 seconds | 16 requests. The first opening run lasted 75.86 seconds |
| Install | Homebrew vllm-metal | Upstream stable installer. The local Command Line Tools were older than Homebrew required |
| Engine | vllm-metal | vLLM `0.35.0+cpu`, vllm-metal `0.35.0`, Python 3.12.11, fingerprint `vllm-0.35.0-c5a66df5` |
| Weights | `mlx-community/Qwen3-4B-4bit`, revision recorded | Revision `4dcb3d101c2a062e5c1d4bb173588c54ea6c4d25` |
| Prompt | 256 tokens | 268 tokens after the chat template (4,288 / 16) |
| Output | 128 tokens, thinking off | 2,048 output tokens per run, `ignore_eos`, thinking off |
| Prefix cache | Off | Off |
| Utilization | Optional process sample | Not collected |
| Dollar rate | Optional | Unset |
| Concurrency 1 files | Raw JSON kept | Primary JSON overwritten by the thermal check. Printout kept. Later rerun stored separately |

## Install

- vLLM: `0.35.0+cpu`
- vllm-metal: `0.35.0`
- Python: 3.12.11
- Machine: Apple M4, 16 GB unified memory, macOS 27.2.1

Prefix caching is disabled (`--disable-prefix-caching`) so the three repeats with seed 42 do not hit cached prompts.

## Workload

See `workloads/concurrency-01.yaml`. Thinking is off via `chat_template_kwargs.enable_thinking=false`. Output length is forced with `ignore_eos`. Every run produced 2048 output tokens, which is 128 each. Prompts landed at 268 tokens (4288 / 16), not 256, because the chat template adds tokens on top of the random prompt.

`vllm bench serve` counts requests. It does not stop on a clock. `num_prompts: 16` stands in for a short concurrency-1 window. The first run was 76 seconds. The prompt count was left at 16 so the grid stays comparable.

Mac-seconds per million output tokens = (window seconds / successful output tokens) × 1,000,000. This is occupancy of this Mac during the measured window. It is not a cloud bill.
