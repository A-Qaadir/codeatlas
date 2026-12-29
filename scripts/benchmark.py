"""Lightweight performance benchmark for the CodeAtlas analysis core.

Generates synthetic source files in memory and times the two dominant,
CPU-bound stages — per-file parsing (Tree-sitter / Python ast) and cycle
detection — reporting throughput. It does **not** touch the database, the API,
or the network, and never executes any analyzed code.

Usage:
    py -3.12 scripts/benchmark.py            # default 1000 files
    py -3.12 scripts/benchmark.py --files 5000
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

# Make the analysis packages importable without installing them.
_PACKAGES = Path(__file__).resolve().parent.parent / "packages"
sys.path.insert(0, str(_PACKAGES))

from graph.analysis import find_cycles  # noqa: E402
from parsers.registry import parse_source  # noqa: E402


def _py_source(i: int) -> str:
    return (
        f"import os\n"
        f"import mod{(i + 1)}\n\n"
        f"class Widget{i}:\n"
        f"    def render(self):\n"
        f"        return {i}\n\n"
        f"def build{i}():\n"
        f"    return Widget{i}()\n"
    )


def _ts_source(i: int) -> str:
    return (
        f"import {{ foo }} from './mod{i + 1}';\n"
        f"export class Comp{i} {{ run() {{ return {i}; }} }}\n"
        f"export const value{i} = {i};\n"
        f"router.get('/items/{i}', (req, res) => res.json([]));\n"
    )


def _generate(n: int) -> list[tuple[str, str, str]]:
    files: list[tuple[str, str, str]] = []
    for i in range(n):
        if i % 2 == 0:
            files.append((f"pkg/mod{i}.py", "python", _py_source(i)))
        else:
            files.append((f"web/mod{i}.ts", "typescript", _ts_source(i)))
    return files


def _benchmark(n: int) -> None:
    files = _generate(n)

    # --- Parsing -----------------------------------------------------------
    t0 = time.perf_counter()
    symbols = imports = routes = parsed_ok = 0
    for path, lang, source in files:
        result = parse_source(path, lang, source)
        if result is None:
            continue
        parsed_ok += 1
        symbols += len(result.symbols)
        imports += len(result.imports)
        routes += len(result.routes)
    parse_dt = time.perf_counter() - t0

    # --- Cycle detection ---------------------------------------------------
    # A ring so every node is in one big cycle (worst-ish case for SCC).
    adjacency = {i: [(i + 1) % n] for i in range(n)} if n else {}
    t0 = time.perf_counter()
    cycles = find_cycles(adjacency)
    cycle_dt = time.perf_counter() - t0

    rate = parsed_ok / parse_dt if parse_dt else 0.0
    print(f"CodeAtlas benchmark - {n} synthetic files")
    print("-" * 48)
    print(f"Parsed files      : {parsed_ok}")
    print(f"Symbols extracted : {symbols}")
    print(f"Imports extracted : {imports}")
    print(f"Routes extracted  : {routes}")
    print(f"Parse time        : {parse_dt:.3f} s")
    print(f"Parse throughput  : {rate:,.0f} files/s")
    print(f"Cycle detection   : {cycle_dt:.3f} s "
          f"({len(cycles)} SCC component(s) with cycles)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark the CodeAtlas core.")
    parser.add_argument("--files", type=int, default=1000, help="number of files")
    args = parser.parse_args()
    _benchmark(max(0, args.files))


if __name__ == "__main__":
    main()
