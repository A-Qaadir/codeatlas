"""Shared, framework-agnostic dataclasses for repository discovery results."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class DiscoveredFile:
    """One source file that passed discovery filtering."""

    path: str  # repository-relative, POSIX separators
    language: str | None
    size: int
    sha256: str


@dataclass
class DiscoveryResult:
    """Outcome of walking a repository tree."""

    files: list[DiscoveredFile] = field(default_factory=list)
    total_bytes: int = 0
    skipped_secrets: list[str] = field(default_factory=list)
    truncated: bool = False  # a configured limit was hit
    notes: list[str] = field(default_factory=list)

    @property
    def file_count(self) -> int:
        return len(self.files)
