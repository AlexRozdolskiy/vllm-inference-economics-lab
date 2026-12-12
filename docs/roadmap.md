# Next experiments

These follow Experiment 01. They use the same laptop: Apple M4, 16 GB, `mlx-community/Qwen3-4B-4bit`. None of them require a rented GPU. Each one changes a single factor that the first sweep left entangled or untested.

The primary finding they start from: no concurrency from 1 to 16 met TTFT p95 ≤ 500 ms; throughput rose by 62.2 tok/s from concurrency 1 to 8 and by 5.4 tok/s from 8 to 16; a trailing concurrency-1 check was slower than the opening one.

## 1. Stationary repeat of concurrency 1 and 8

**Hypothesis.** A cooled machine, with a fixed rest between points, will still show a small throughput step from concurrency 8 relative to concurrency 1's thermal drift. If the 8-to-16 gap was mostly heat, a rested concurrency-8 run will move toward the opening concurrency-1 rate.

**Why it matters.** A capacity limit copied from a warming laptop mixes scheduling with skin temperature. The economic claim that concurrency past 8 buys almost no tokens depends on that gap being larger than the drift.

**Method.** Same workload file. Order: concurrency 1, idle 5 minutes, concurrency 8, idle 5 minutes, concurrency 1. Three measured runs at each point. New `LAB_SESSION`, so nothing is overwritten. Compare the rested concurrency-8 throughput to the primary-session 92.6 tok/s, and the two concurrency-1 medians to each other.

**Resources.** This machine. About half an hour of wall time plus the two idles. No new software.

**Decision.** Keep the "past 8 is a poor purchase" statement, narrow it to a warmed machine, or drop it until a stationary grid exists.

## 2. A feasible SLO

**Hypothesis.** The 268-token prompt cannot hit TTFT p95 ≤ 500 ms at concurrency 1 on this hardware. A shorter prompt, or an SLO set above the measured concurrency-1 tail, produces at least one legal point. Among legal points, the minimum hardware-seconds per million output tokens is the operating choice.

**Why it matters.** Optimization has an answer only when the constraint can be satisfied. Experiment 01's decision is "none qualify." The next useful number is the cheapest concurrency that does qualify, under a constraint this hardware can meet.

**Method.** Two passes, same server, prefix caching still off. Pass A: prompt length 64, concurrency 1, 2, and 4, SLO still 500 ms. Pass B: keep the original 256-token request, and declare the SLO only after writing down the pass-B rule in the experiment note before looking at new runs. Do not edit Experiment 01's 500 ms line. Three runs per point. Stop if success falls below 99%.

**Resources.** This machine. A shorter prompt should finish faster than the original grid. No new model.

**Decision.** Either name a cheapest legal concurrency for the short prompt, or record that 500 ms is still infeasible at concurrency 1. That tells a later NVIDIA comparison what "interactive" meant on the laptop.

## 3. Prefix caching at concurrency 4

**Hypothesis.** A workload with a shared prefix, served with prefix caching on, lowers hardware-seconds per million output tokens at concurrency 4 without the TTFT jump seen when concurrency went from 4 to 8 with caching off.

**Why it matters.** The primary grid disabled caching so repeated seeds would not inflate later runs. Agent and chat traffic reuse prefixes. The cheaper lever may be cache policy rather than a higher concurrency limit.

**Method.** Build a fixed prefix plus a short unique suffix. Two server settings, caching off and caching on, both at concurrency 4, three runs each, separate session directories. Report TTFT p95 and hardware-seconds. Do not mix these runs into the Experiment 01 table.

**Resources.** This machine. Two server starts. The 4-bit checkpoint is already the one that fits.

**Decision.** Whether turning caching on at concurrency 4 beats, matches, or loses to the primary session's concurrency-8 occupancy, under the same latency report. If caching wins, the next grid varies cache policy. If it loses, concurrency remains the lever that moved occupancy in Experiment 01.
