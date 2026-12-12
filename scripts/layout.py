"""Immutable result directories. A second write to the same session refuses."""

from __future__ import annotations

import sys
from pathlib import Path


def run_directory(root: Path, session: str, concurrency: int) -> Path:
    if not session or session in {".", ".."} or "/" in session or "\\" in session:
        raise ValueError(f"invalid session id: {session!r}")
    if concurrency < 1:
        raise ValueError(f"invalid concurrency: {concurrency}")
    return root / "results" / "sessions" / session / f"c{concurrency}"


def allocate_run_directory(root: Path, session: str, concurrency: int) -> Path:
    path = run_directory(root, session, concurrency)
    if path.exists():
        raise FileExistsError(f"refusing to overwrite {path}")
    path.mkdir(parents=True)
    return path


def main(argv: list[str]) -> int:
    if len(argv) != 4 or argv[0] != "allocate":
        print("usage: layout.py allocate <root> <session> <concurrency>", file=sys.stderr)
        return 2
    try:
        path = allocate_run_directory(Path(argv[1]), argv[2], int(argv[3]))
    except (ValueError, FileExistsError) as exc:
        print(exc, file=sys.stderr)
        return 1
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
