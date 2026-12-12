# vLLM Inference Economics Lab

Serving an LLM is a capacity decision. A replica has a finite stream of useful tokens per second. Raising concurrency usually raises that rate, because the accelerator spends less time waiting between requests. The same queue increases time to first token. Past a point, extra concurrency buys very little throughput and spends it on tail latency.

Infrastructure cost follows the hardware-seconds required to produce tokens, not the peak token rate in a vendor table. If a latency objective rules a configuration out, its token rate is not usable capacity. SLO-constrained optimization is the search for the cheapest configuration that still meets the objective. A sweep that never states the objective can crown a saturated replica that is cheap per token and late for every request.

This repository measures that tradeoff and keeps the raw runs. The first experiment is one model on one Apple M4 laptop. It is a baseline for the method, not a claim about datacenter GPUs.

![Overview of the lab: synthetic requests at concurrency 1, 2, 4, 8, and 16 go through an OpenAI-compatible vLLM API to Qwen3-4B on an Apple M4. Throughput rises from 30.4 to 98.0 tokens per second, hardware occupancy falls from 32,896 to 10,206 seconds per million tokens, and none of the five points meet a 500 ms p95 time-to-first-token objective.](images/inference-economics-overview.png)

## Problem and motivation

Operators already trade four quantities when they set a concurrency limit:

- **Throughput.** Output tokens per second completed during the measurement window.
- **Latency.** Time to first token, especially the tail. This experiment uses p95.
- **Hardware occupancy.** How long the machine is held to produce those tokens. Here that is measurement-window seconds per million successful output tokens.
- **Utilization.** How busy the accelerator is inside that window. This experiment did not sample it. Occupancy is not utilization, and neither number is a cloud invoice or a watt-hour reading.

Without an SLO, the economic chart slopes toward saturation. With an SLO, saturation can be infeasible. The decision is then "no tested point qualifies," which is a result.

## Research questions

1. On one fixed model, GPU, and workload, how does concurrency move throughput, tail latency, and hardware-seconds per million output tokens?
2. Does any tested concurrency satisfy a latency SLO declared before the sweep?
3. Where do throughput gains flatten, relative to the latency cost of the next step?

Experiment 01 answers these for `mlx-community/Qwen3-4B-4bit` on an Apple M4 with 16 GB of unified memory. The SLO, written down first, was TTFT p95 ≤ 500 ms and a success rate of at least 99%.

## Key experimental findings

No tested concurrency met the SLO. Concurrency 1 already missed it. Median TTFT p95 there was 798 ms, with zero failed requests. Higher concurrency made the tail worse and never created a feasible point. There is no cost-optimal configuration inside this grid, because the feasible set is empty.

Throughput and occupancy still moved as the hypothesis expected, up to the top of the grid:

| Concurrency | Output tok/s | TTFT p95 (ms) | Hardware-seconds / million output tokens | Meets SLO |
| ---: | ---: | ---: | ---: | --- |
| 1 | 30.4 | 798 | 32,896 | no |
| 2 | 53.0 | 1,473 | 18,855 | no |
| 4 | 76.5 | 2,821 | 13,075 | no |
| 8 | 92.6 | 6,091 | 10,804 | no |
| 16 | 98.0 | 11,793 | 10,206 | no |

Medians of three runs. Concurrency 1 is the benchmark printout from the primary session. Its raw JSON was overwritten and is not in the tree. Concurrency 2, 4, 8, and 16 are medians recomputed from `results/c2`, `results/c4`, `results/c8`, and `results/c16`. Every run produced 2,048 output tokens.

The throughput gain from concurrency 1 to 8 is 62.2 output tokens per second. The gain from 8 to 16 is 5.4. That last step almost doubles TTFT p95, from 6.1 s to 11.8 s. On this machine and this prompt, concurrency past 8 is a poor purchase of tail latency.

A repeat of concurrency 1 at the end of the same session was slower (median TTFT p95 1,157 ms). The laptop was not thermally stationary. The gaps between concurrency points are larger than that drift. A later rerun of concurrency 1, stored separately in `results/c1/`, also missed the SLO and is not substituted for the primary row.

Hardware-seconds are occupancy of the measurement window. No hourly price was declared, no power meter was read, and no cloud bill was generated. A flat hourly price would rank these five points in the same order. It would not turn the 500 ms SLO into a pass.

The full record is [experiments/01-concurrency.md](experiments/01-concurrency.md). Session identity is [results/catalog.json](results/catalog.json).

## Visualizations

Primary session only. The horizontal positions are the five tested settings, not a continuous fit.

![Output throughput against concurrency. The gain from 8 to 16 is much smaller than the gain from 1 to 8.](docs/images/throughput.svg)

![P95 time to first token against concurrency, with the 500 ms SLO marked.](docs/images/ttft-p95.svg)

![Hardware-seconds per million output tokens against concurrency. The series falls and then flattens.](docs/images/hardware-seconds.svg)

## Architecture

![Serving workflow: vLLM benchmark workloads at concurrency 1, 2, 4, 8, and 16 enter the vLLM scheduler, then model serving on the Apple Metal backend for Qwen3-4B. Recorded metrics are output tokens per second, end-to-end latency, time to first token, and measurement-window seconds per million output tokens, including queueing.](images/inference-architecture.png)

The client is `vllm bench serve` against the OpenAI-compatible chat endpoint. The client and the server share one machine, so the latency is not a wide-area round trip. Prefix caching is off. Thinking mode is off. Output length is fixed with `ignore_eos`. The workload file [workloads/concurrency-01.yaml](workloads/concurrency-01.yaml) is the configuration for both the server flags and the client.

## Reproduction

Apple Silicon, macOS 15 or later, and enough free memory for a 4-bit 4B model plus the OS. This result used 16 GB, which is tight. The server was vLLM `0.35.0+cpu` with vllm-metal `0.35.0` on Python 3.12.11. The weights were `mlx-community/Qwen3-4B-4bit` at revision `4dcb3d101c2a062e5c1d4bb173588c54ea6c4d25`.

Install the stable vllm-metal environment from the upstream installer, then point `VLLM_BIN` at that `vllm` if it is not already the one on `PATH`:

```bash
curl -fsSL https://raw.githubusercontent.com/vllm-project/vllm-metal/main/install.sh | bash -s -- --stable
export VLLM_BIN="$HOME/.venv-vllm-metal/bin/vllm"
scripts/serve.sh
```

In another terminal, one concurrency point. Each invocation picks a new session directory and will not overwrite it:

```bash
export LAB_SESSION="$(date -u +%Y%m%dT%H%M%SZ)"
scripts/bench.sh 1
```

Use the same `LAB_SESSION` for every point in one sitting if the runs should share a directory. Stop the server when the sitting is over. It holds a large share of memory.

Regenerate the summary charts after a catalog change:

```bash
python3 scripts/charts.py
python3 -m unittest discover -s tests -v
```

## Experimental limitations

- One M4, 16 GB, one 4-bit checkpoint, one synthetic length, 16 requests per run.
- Closed-loop concurrency. This is not an open-loop arrival process.
- Prompts were requested at 256 tokens and landed at 268 after the chat template.
- No accelerator-utilization series and no energy reading.
- The primary concurrency-1 JSON does not survive. The thermal check and the later rerun are separate sessions in the catalog.
- The machine warmed up during the primary grid. Do not read the 8-to-16 gap more finely than the drift at concurrency 1.

## Research roadmap

Three follow-ups can start on the same laptop. They are specified in [docs/roadmap.md](docs/roadmap.md).

1. Repeat concurrency 1 and 8 with a rest between points, to see whether the flat throughput step survives a cooler machine.
2. Shorten the prompt, or declare a wider SLO, until the feasible set is non-empty. An empty feasible set cannot name a cheapest legal concurrency.
3. Turn prefix caching on for a repeated-prefix workload at concurrency 4. The primary grid turned caching off so identical seeds would not inflate later runs. Real sessions reuse prefixes.

## Repository metadata

Suggested GitHub description and topics are in [docs/repository.md](docs/repository.md).
