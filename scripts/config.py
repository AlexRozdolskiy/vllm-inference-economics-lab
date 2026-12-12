"""Read the flat workload file. No extra dependencies."""

from __future__ import annotations

import sys
from pathlib import Path


def load_config(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in path.read_text().splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        name, value = line.split(":", 1)
        values[name.strip()] = value.strip()
    return values


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: config.py <file> <key>", file=sys.stderr)
        return 2
    values = load_config(Path(argv[0]))
    key = argv[1]
    if key not in values:
        print(f"missing {key} in {argv[0]}", file=sys.stderr)
        return 1
    print(values[key])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
