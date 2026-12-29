"""Heuristics for likely secret-bearing files.

Discovery skips these entirely: it never reads or stores their contents, and
records only the path so the file can be surfaced as a finding.
"""

from __future__ import annotations

import fnmatch
from pathlib import PurePosixPath

# Exact names that commonly hold credentials.
SECRET_FILE_NAMES: frozenset[str] = frozenset(
    {
        ".npmrc",
        ".pypirc",
        ".netrc",
        ".git-credentials",
        "credentials",
        "credentials.json",
        "id_rsa",
        "id_dsa",
        "id_ecdsa",
        "id_ed25519",
        ".htpasswd",
    }
)

# Glob patterns matched against the base file name.
SECRET_GLOBS: tuple[str, ...] = (
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
    "*.pfx",
    "*.p12",
    "*.keystore",
    "*.jks",
    "id_rsa*",
    "*_rsa",
    "*.ppk",
)

# Suffixes that make an ".env"-style name safe (templates, not real secrets).
_SAFE_SUFFIXES: tuple[str, ...] = (".example", ".sample", ".template", ".dist")


def is_likely_secret(name: str) -> bool:
    base = PurePosixPath(name).name
    low = base.lower()

    if low.endswith(_SAFE_SUFFIXES):
        return False

    if base in SECRET_FILE_NAMES:
        return True

    return any(fnmatch.fnmatch(low, pattern) for pattern in SECRET_GLOBS)
