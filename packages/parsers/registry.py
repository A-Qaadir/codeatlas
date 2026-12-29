"""Dispatch a file to the correct language parser and return normalized symbols."""

from __future__ import annotations

from schemas.symbols import ParseResult, module_name_from_path

from parsers.base import is_supported
from parsers.javascript_parser import parse_js_ts
from parsers.python_parser import parse_python


def parse_source(path: str, language: str | None, source: str) -> ParseResult | None:
    """Parse ``source`` for a file at ``path``; return None if unsupported."""
    if not is_supported(language):
        return None

    module = module_name_from_path(path)

    if language == "python":
        return parse_python(source, module)

    # javascript / typescript
    tsx = path.lower().endswith((".tsx", ".jsx"))
    return parse_js_ts(source, module, language, tsx=tsx)
