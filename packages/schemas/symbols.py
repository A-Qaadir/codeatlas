"""Normalized, language-independent extraction schema.

Parser adapters produce these dataclasses so the rest of the system never needs
to know which language or grammar produced a symbol.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import PurePosixPath


@dataclass(frozen=True)
class ParsedSymbol:
    kind: str  # class | function | method | variable | export (see schemas.enums)
    name: str
    qualified_name: str
    start_line: int
    end_line: int
    bases: tuple[str, ...] = ()  # base classes / superclass names, when detectable


@dataclass(frozen=True)
class ParsedImport:
    module: str  # imported module/specifier (e.g. "os", "./utils", "react")
    names: tuple[str, ...] = ()  # imported names, when detectable
    is_relative: bool = False
    start_line: int = 0
    raw: str = ""  # original statement text (provenance)


@dataclass(frozen=True)
class ParsedRoute:
    method: str  # GET | POST | ... | * (any)
    path: str
    handler: str | None = None  # handler/function name, when detectable
    framework: str | None = None  # fastapi | flask | express | nextjs
    line: int = 0


@dataclass
class ParseResult:
    language: str
    symbols: list[ParsedSymbol] = field(default_factory=list)
    imports: list[ParsedImport] = field(default_factory=list)
    routes: list[ParsedRoute] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def module_name_from_path(path: str) -> str:
    """Derive a dotted module name from a repository-relative POSIX path.

    ``src/app/main.py`` -> ``src.app.main``; ``pkg/__init__.py`` -> ``pkg``.
    """
    p = PurePosixPath(path)
    parts = list(p.parts[:-1]) + [p.stem]
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)
