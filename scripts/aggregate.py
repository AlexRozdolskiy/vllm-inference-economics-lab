"""Build the primary series from the catalog. JSON medians are recomputed."""

from __future__ import annotations

import json
import statistics
from pathlib import Path

from report import mac_seconds_per_million

ROOT = Path(__file__).resolve().parents[1]


def _median(values: list[float]) -> float:
    return float(statistics.median(values))


def _from_printout(runs: list[dict]) -> dict:
    windows = [float(run["window_seconds"]) for run in runs]
    tokens = [float(run["output_tokens"]) for run in runs]
    return {
        "concurrency": None,
        "source": "benchmark-printout",
        "runs": len(runs),
        "window_seconds": _median(windows),
        "output_tokens_per_second": _median(
            [float(run["output_tokens_per_second"]) for run in runs]
        ),
        "ttft_p95_ms": _median([float(run["ttft_p95_ms"]) for run in runs]),
        "output_tokens": _median(tokens),
        "hardware_seconds_per_million_output_tokens": _median(
            [
                mac_seconds_per_million(window, token)
                for window, token in zip(windows, tokens)
            ]
        ),
        "completed": min(int(run["completed"]) for run in runs),
        "failed": max(int(run["failed"]) for run in runs),
    }


def _from_directory(root: Path, directory: str) -> dict:
    runs = sorted((root / directory).glob("run-*.json"))
    if len(runs) != 3:
        raise FileNotFoundError(f"{directory} has {len(runs)} run files, expected 3")
    parsed = [json.loads(path.read_text()) for path in runs]
    windows = [float(item["duration"]) for item in parsed]
    tokens = [float(item["total_output_tokens"]) for item in parsed]
    return {
        "source": "json",
        "directory": directory,
        "runs": len(parsed),
        "model_id": parsed[0].get("model_id"),
        "window_seconds": _median(windows),
        "output_tokens_per_second": _median(
            [float(item["output_throughput"]) for item in parsed]
        ),
        "ttft_p95_ms": _median([float(item["p95_ttft_ms"]) for item in parsed]),
        "output_tokens": _median(tokens),
        "hardware_seconds_per_million_output_tokens": _median(
            [
                mac_seconds_per_million(window, token)
                for window, token in zip(windows, tokens)
            ]
        ),
        "completed": min(int(item["completed"]) for item in parsed),
        "failed": max(int(item["failed"]) for item in parsed),
        "total_input_tokens": int(parsed[0]["total_input_tokens"]),
    }


def load_catalog(root: Path = ROOT) -> dict:
    return json.loads((root / "results" / "catalog.json").read_text())


def session_by_id(catalog: dict, session_id: str) -> dict:
    for session in catalog["sessions"]:
        if session["id"] == session_id:
            return session
    raise KeyError(session_id)


def series_points(root: Path, session: dict) -> list[dict]:
    points = []
    for point in session["points"]:
        if point["source"] == "benchmark-printout":
            summary = _from_printout(point["runs"])
        elif point["source"] == "json":
            summary = _from_directory(root, point["directory"])
        else:
            raise ValueError(point["source"])
        summary["concurrency"] = int(point["concurrency"])
        points.append(summary)
    return points


def primary_series(root: Path = ROOT) -> list[dict]:
    catalog = load_catalog(root)
    session = session_by_id(catalog, catalog["primary_series"])
    return series_points(root, session)


def diminishing_return(points: list[dict]) -> dict:
    by_c = {point["concurrency"]: point for point in points}
    early = by_c[8]["output_tokens_per_second"] - by_c[1]["output_tokens_per_second"]
    late = by_c[16]["output_tokens_per_second"] - by_c[8]["output_tokens_per_second"]
    return {
        "from_concurrency": 8,
        "to_concurrency": 16,
        "throughput_gain_1_to_8": early,
        "throughput_gain_8_to_16": late,
    }
