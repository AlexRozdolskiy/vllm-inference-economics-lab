#!/usr/bin/env python3
"""Summarize one vllm bench serve JSON file.

Mac-seconds per million output tokens
= (measurement window seconds / successful output tokens) * 1_000_000
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path


def mac_seconds_per_million(window_seconds: float, output_tokens: float) -> float | None:
    if output_tokens <= 0:
        return None
    return (window_seconds / output_tokens) * 1_000_000


def success_rate(completed: float, failed: float) -> float:
    total = completed + failed
    if total <= 0:
        return 0.0
    return completed / total


def _percentile(result: dict, metric: str, percentile: int) -> float | None:
    key = f"p{percentile}_{metric}_ms"
    if key in result:
        return float(result[key])
    nested = result.get(f"percentiles_{metric}_ms")
    if isinstance(nested, dict) and str(percentile) in nested:
        return float(nested[str(percentile)])
    return None


def summarize(result: dict, slo_ttft_p95_ms: float, slo_success: float) -> dict:
    completed = float(result.get("completed", 0))
    failed = float(result.get("failed", 0))
    output_tokens = float(result.get("total_output_tokens", 0))
    window = float(result.get("duration", 0))
    rate = success_rate(completed, failed)
    cost = mac_seconds_per_million(window, output_tokens)
    ttft_p95 = _percentile(result, "ttft", 95)
    meets = (
        ttft_p95 is not None
        and ttft_p95 <= slo_ttft_p95_ms
        and rate >= slo_success
        and cost is not None
    )
    return {
        "completed": completed,
        "failed": failed,
        "success_rate": rate,
        "window_seconds": window,
        "output_tokens": output_tokens,
        "ttft_p50_ms": _percentile(result, "ttft", 50),
        "ttft_p95_ms": ttft_p95,
        "ttft_p99_ms": _percentile(result, "ttft", 99),
        "tpot_p50_ms": _percentile(result, "tpot", 50),
        "tpot_p95_ms": _percentile(result, "tpot", 95),
        "e2el_p50_ms": _percentile(result, "e2el", 50),
        "e2el_p95_ms": _percentile(result, "e2el", 95),
        "output_tokens_per_second": result.get("output_throughput"),
        "mac_seconds_per_million_output_tokens": cost,
        "meets_slo": meets,
    }


def format_summary(summary: dict) -> str:
    cost = summary["mac_seconds_per_million_output_tokens"]
    cost_text = "undefined" if cost is None else f"{cost:.1f}"
    lines = [
        f"completed: {summary['completed']:.0f}",
        f"failed: {summary['failed']:.0f}",
        f"success_rate: {summary['success_rate']:.4f}",
        f"window_seconds: {summary['window_seconds']:.3f}",
        f"output_tokens: {summary['output_tokens']:.0f}",
        f"ttft_p50_ms: {summary['ttft_p50_ms']}",
        f"ttft_p95_ms: {summary['ttft_p95_ms']}",
        f"ttft_p99_ms: {summary['ttft_p99_ms']}",
        f"mac_seconds_per_million_output_tokens: {cost_text}",
        f"meets_slo: {summary['meets_slo']}",
    ]
    return "\n".join(lines)


def self_test() -> None:
    assert mac_seconds_per_million(30, 0) is None
    assert mac_seconds_per_million(30, 1_000_000) == 30
    assert math.isclose(success_rate(99, 1), 0.99)
    good = summarize(
        {
            "completed": 16,
            "failed": 0,
            "total_output_tokens": 2048,
            "duration": 30,
            "p50_ttft_ms": 100,
            "p95_ttft_ms": 400,
            "p99_ttft_ms": 450,
            "output_throughput": 68.2,
        },
        slo_ttft_p95_ms=500,
        slo_success=0.99,
    )
    assert good["meets_slo"] is True
    assert math.isclose(good["mac_seconds_per_million_output_tokens"], 30 / 2048 * 1_000_000)
    missed = summarize(
        {
            "completed": 10,
            "failed": 0,
            "total_output_tokens": 1280,
            "duration": 40,
            "p95_ttft_ms": 800,
        },
        slo_ttft_p95_ms=500,
        slo_success=0.99,
    )
    assert missed["meets_slo"] is False
    empty = summarize(
        {"completed": 0, "failed": 4, "total_output_tokens": 0, "duration": 5},
        slo_ttft_p95_ms=500,
        slo_success=0.99,
    )
    assert empty["mac_seconds_per_million_output_tokens"] is None
    assert empty["meets_slo"] is False


def main(argv: list[str]) -> int:
    if argv == ["--self-test"]:
        self_test()
        print("ok")
        return 0
    parser = argparse.ArgumentParser()
    parser.add_argument("result_json", type=Path)
    parser.add_argument("--slo-ttft-p95-ms", type=float, default=500)
    parser.add_argument("--slo-success", type=float, default=0.99)
    args = parser.parse_args(argv)
    result = json.loads(args.result_json.read_text())
    print(format_summary(summarize(result, args.slo_ttft_p95_ms, args.slo_success)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
