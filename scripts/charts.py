"""Write SVG charts for the primary series. Values come from aggregate.py."""

from __future__ import annotations

import html
import sys
from pathlib import Path

from aggregate import diminishing_return, primary_series

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "images"

WIDTH = 760
HEIGHT = 440
LEFT = 72
RIGHT = 28
TOP = 56
BOTTOM = 64


def _esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def _xs(count: int) -> list[float]:
    plot = WIDTH - LEFT - RIGHT
    if count == 1:
        return [LEFT + plot / 2]
    step = plot / (count - 1)
    return [LEFT + index * step for index in range(count)]


def _y(value: float, low: float, high: float) -> float:
    plot = HEIGHT - TOP - BOTTOM
    if high == low:
        return TOP + plot / 2
    return TOP + plot * (1 - (value - low) / (high - low))


def _frame(title: str, ylabel: str, xs: list[float], labels: list[str]) -> list[str]:
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img">',
        f"<title>{_esc(title)}</title>",
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#fafaf9"/>',
        f'<text x="{LEFT}" y="32" fill="#1c1917" font-family="system-ui, sans-serif" font-size="18" font-weight="600">{_esc(title)}</text>',
    ]
    axis_top = TOP
    axis_bottom = HEIGHT - BOTTOM
    parts.append(
        f'<line x1="{LEFT}" y1="{axis_top}" x2="{LEFT}" y2="{axis_bottom}" stroke="#a8a29e" stroke-width="1"/>'
    )
    parts.append(
        f'<line x1="{LEFT}" y1="{axis_bottom}" x2="{WIDTH - RIGHT}" y2="{axis_bottom}" stroke="#a8a29e" stroke-width="1"/>'
    )
    for x, label in zip(xs, labels):
        parts.append(
            f'<text x="{x:.1f}" y="{HEIGHT - 28}" text-anchor="middle" fill="#44403c" font-family="system-ui, sans-serif" font-size="13">{_esc(label)}</text>'
        )
    parts.append(
        f'<text x="{WIDTH / 2:.0f}" y="{HEIGHT - 8}" text-anchor="middle" fill="#57534e" font-family="system-ui, sans-serif" font-size="13">Concurrency</text>'
    )
    parts.append(
        f'<text x="18" y="{HEIGHT / 2:.0f}" text-anchor="middle" fill="#57534e" font-family="system-ui, sans-serif" font-size="13" transform="rotate(-90 18 {HEIGHT / 2:.0f})">{_esc(ylabel)}</text>'
    )
    return parts


def _ticks(low: float, high: float, count: int = 4) -> list[float]:
    return [low + (high - low) * step / count for step in range(count + 1)]


def _grid_and_labels(parts: list[str], ticks: list[float], low: float, high: float, formatter) -> None:
    for tick in ticks:
        y = _y(tick, low, high)
        parts.append(
            f'<line x1="{LEFT}" y1="{y:.1f}" x2="{WIDTH - RIGHT}" y2="{y:.1f}" stroke="#e7e5e4" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{LEFT - 8}" y="{y + 4:.1f}" text-anchor="end" fill="#57534e" font-family="system-ui, sans-serif" font-size="12">{_esc(formatter(tick))}</text>'
        )


def _polyline(parts: list[str], coords: list[tuple[float, float]], color: str) -> None:
    points = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
    parts.append(
        f'<polyline fill="none" stroke="{color}" stroke-width="2.5" points="{points}"/>'
    )
    for x, y in coords:
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{color}"/>')


def throughput_svg(points: list[dict]) -> str:
    labels = [str(point["concurrency"]) for point in points]
    values = [point["output_tokens_per_second"] for point in points]
    high = max(values) * 1.18
    xs = _xs(len(points))
    parts = _frame("Output throughput", "Output tokens per second", xs, labels)
    _grid_and_labels(parts, _ticks(0, high), 0, high, lambda v: f"{v:.0f}")
    coords = [(x, _y(value, 0, high)) for x, value in zip(xs, values)]
    _polyline(parts, coords, "#1d4ed8")
    gain = diminishing_return(points)
    note = (
        f"1 to 8: +{gain['throughput_gain_1_to_8']:.1f} tok/s. "
        f"8 to 16: +{gain['throughput_gain_8_to_16']:.1f} tok/s."
    )
    parts.append(
        f'<text x="{WIDTH - RIGHT}" y="54" text-anchor="end" fill="#1e3a8a" font-family="system-ui, sans-serif" font-size="13">{_esc(note)}</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def latency_svg(points: list[dict], slo_ms: float) -> str:
    labels = [str(point["concurrency"]) for point in points]
    values = [point["ttft_p95_ms"] for point in points]
    high = max(max(values), slo_ms) * 1.12
    xs = _xs(len(points))
    parts = _frame("Time to first token, p95", "Milliseconds", xs, labels)
    _grid_and_labels(parts, _ticks(0, high), 0, high, lambda v: f"{v:.0f}")
    slo_y = _y(slo_ms, 0, high)
    parts.append(
        f'<line x1="{LEFT}" y1="{slo_y:.1f}" x2="{WIDTH - RIGHT}" y2="{slo_y:.1f}" stroke="#b45309" stroke-width="1.5" stroke-dasharray="5 4"/>'
    )
    parts.append(
        f'<text x="{WIDTH - RIGHT}" y="{slo_y - 6:.1f}" text-anchor="end" fill="#9a3412" font-family="system-ui, sans-serif" font-size="13">SLO {slo_ms:.0f} ms</text>'
    )
    coords = [(x, _y(value, 0, high)) for x, value in zip(xs, values)]
    _polyline(parts, coords, "#9a3412")
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def occupancy_svg(points: list[dict]) -> str:
    labels = [str(point["concurrency"]) for point in points]
    values = [point["hardware_seconds_per_million_output_tokens"] for point in points]
    high = max(values) * 1.18
    xs = _xs(len(points))
    parts = _frame(
        "Hardware occupancy",
        "Hardware-seconds / million output tokens",
        xs,
        labels,
    )
    _grid_and_labels(parts, _ticks(0, high), 0, high, lambda v: f"{v / 1000:.0f}k")
    coords = [(x, _y(value, 0, high)) for x, value in zip(xs, values)]
    _polyline(parts, coords, "#0f766e")
    parts.append(
        f'<text x="{WIDTH - RIGHT}" y="54" text-anchor="end" fill="#115e59" font-family="system-ui, sans-serif" font-size="13">Measurement-window occupancy. Not dollars and not watt-hours.</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def chart_bodies(root: Path = ROOT) -> dict[str, str]:
    points = primary_series(root)
    return {
        "throughput.svg": throughput_svg(points),
        "ttft-p95.svg": latency_svg(points, 500),
        "hardware-seconds.svg": occupancy_svg(points),
    }


def write_charts(root: Path = ROOT) -> dict[str, str]:
    images = chart_bodies(root)
    destination = root / "docs" / "images"
    destination.mkdir(parents=True, exist_ok=True)
    for name, body in images.items():
        (destination / name).write_text(body)
    return images


def check_charts(root: Path = ROOT) -> int:
    expected = chart_bodies(root)
    destination = root / "docs" / "images"
    stale = []
    for name, body in expected.items():
        path = destination / name
        if not path.is_file() or path.read_text() != body:
            stale.append(name)
    if stale:
        print("charts differ from results/catalog.json:", ", ".join(stale), file=sys.stderr)
        print("regenerate with: python scripts/charts.py", file=sys.stderr)
        return 1
    print("charts match")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        raise SystemExit(check_charts())
    write_charts()
    print("wrote", OUT)
