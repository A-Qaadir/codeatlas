"""Repository discovery: walk a directory tree into a structured manifest.

Deterministic and read-only. Never executes anything. Excludes dependency and
build directories, binaries, minified assets and lockfiles; skips likely secret
files without reading them; and enforces size/count limits.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path

from analyzer.exclusions import is_excluded_dir, is_excluded_file
from analyzer.languages import detect_language, has_binary_extension
from analyzer.secrets import is_likely_secret
from schemas.manifest import DiscoveredFile, DiscoveryResult

_NULL_SNIFF_BYTES = 8192
_HASH_CHUNK = 65536


@dataclass(frozen=True)
class DiscoveryLimits:
    max_file_bytes: int = 2_000_000
    max_total_bytes: int = 200_000_000
    max_file_count: int = 50_000


def _looks_binary(path: Path) -> bool:
    try:
        with path.open("rb") as fh:
            chunk = fh.read(_NULL_SNIFF_BYTES)
    except OSError:
        return True
    return b"\x00" in chunk


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(_HASH_CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


def discover(root: str | os.PathLike[str], limits: DiscoveryLimits | None = None) -> DiscoveryResult:
    """Walk ``root`` and return a :class:`DiscoveryResult`.

    Paths in the result are repository-relative with POSIX separators.
    """
    limits = limits or DiscoveryLimits()
    root_path = Path(root).resolve()
    result = DiscoveryResult()

    if not root_path.is_dir():
        result.notes.append("root is not a directory")
        return result

    for dirpath, dirnames, filenames in os.walk(root_path, followlinks=False):
        # Prune excluded directories in place (also skips hidden VCS dirs).
        dirnames[:] = [d for d in dirnames if not is_excluded_dir(d)]

        for filename in sorted(filenames):
            abs_path = Path(dirpath) / filename

            # Never follow symlinks (avoids escaping the tree / TOCTOU).
            if abs_path.is_symlink():
                continue

            rel_path = abs_path.relative_to(root_path).as_posix()

            if is_likely_secret(filename):
                result.skipped_secrets.append(rel_path)
                continue

            if is_excluded_file(filename):
                continue

            if has_binary_extension(filename):
                continue

            try:
                size = abs_path.stat().st_size
            except OSError:
                continue

            if size > limits.max_file_bytes:
                continue

            if _looks_binary(abs_path):
                continue

            if len(result.files) >= limits.max_file_count:
                result.truncated = True
                result.notes.append("max_file_count reached")
                return result

            if result.total_bytes + size > limits.max_total_bytes:
                result.truncated = True
                result.notes.append("max_total_bytes reached")
                return result

            result.files.append(
                DiscoveredFile(
                    path=rel_path,
                    language=detect_language(filename),
                    size=size,
                    sha256=_sha256(abs_path),
                )
            )
            result.total_bytes += size

    result.files.sort(key=lambda f: f.path)
    return result
