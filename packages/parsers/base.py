"""Parser adapter helpers and the set of languages with symbol extraction."""

from __future__ import annotations

# Languages for which a structural parser exists (phase 3).
SUPPORTED_LANGUAGES: frozenset[str] = frozenset({"python", "javascript", "typescript"})


def is_supported(language: str | None) -> bool:
    return language in SUPPORTED_LANGUAGES
