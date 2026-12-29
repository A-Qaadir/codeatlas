"""Resolve parsed imports/inheritance to concrete files and symbols.

Import strings are resolved **by file path**, not by assuming the parser's
path-based qualified names equal real module names. A match is only made when it
is unambiguous; otherwise the reference is left unresolved (honest over guessed).
"""

from __future__ import annotations

from pathlib import PurePosixPath

from schemas.symbols import module_name_from_path

_PY_SUFFIXES = (".py", ".pyi")
_JS_EXTS = ("", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")
_JS_INDEX = ("/index.ts", "/index.tsx", "/index.js", "/index.jsx")


def _normalize(path: str) -> str:
    """Collapse '.' and '..' segments in a POSIX-style path."""
    parts: list[str] = []
    for part in path.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if parts:
                parts.pop()
        else:
            parts.append(part)
    return "/".join(parts)


class ImportResolver:
    def __init__(self, file_paths: set[str]):
        self.files = set(file_paths)
        # Map path-derived dotted module -> path, for absolute Python matching.
        self._module_index: dict[str, str] = {}
        for p in self.files:
            self._module_index.setdefault(module_name_from_path(p), p)

    # -- Python -----------------------------------------------------------
    def _match_python(self, dotted_or_path: str) -> str | None:
        base = dotted_or_path
        for suffix in _PY_SUFFIXES:
            cand = f"{base}{suffix}"
            if cand in self.files:
                return cand
        for suffix in _PY_SUFFIXES:
            cand = f"{base}/__init__{suffix}"
            if cand in self.files:
                return cand
        return None

    def resolve_python(self, importer: str, module: str, is_relative: bool) -> str | None:
        if is_relative:
            level = len(module) - len(module.lstrip("."))
            rest = module[level:]
            pkg = PurePosixPath(importer).parent
            for _ in range(level - 1):  # level 1 == importer's own package
                pkg = pkg.parent
            target = pkg
            if rest:
                target = pkg.joinpath(*rest.split("."))
            return self._match_python(_normalize(str(target)))

        # Absolute import: try the exact path-derived module first.
        direct = self._match_python(_normalize("/".join(module.split("."))))
        if direct:
            return direct
        # Fall back to a unique suffix match (handles src/-style roots).
        matches = [
            p
            for p in self.files
            if (m := module_name_from_path(p)) == module or m.endswith("." + module)
        ]
        return matches[0] if len(matches) == 1 else None

    # -- JavaScript / TypeScript -----------------------------------------
    def resolve_js(self, importer: str, module: str) -> str | None:
        if not module.startswith("."):
            return None  # bare specifier -> external package
        base = PurePosixPath(importer).parent.as_posix()
        target = _normalize(f"{base}/{module}")
        for ext in _JS_EXTS:
            cand = f"{target}{ext}"
            if cand in self.files:
                return cand
        for idx in _JS_INDEX:
            cand = f"{target}{idx}"
            if cand in self.files:
                return cand
        return None

    def resolve(self, importer: str, language: str | None, module: str, is_relative: bool) -> str | None:
        if language == "python":
            return self.resolve_python(importer, module, is_relative)
        if language in ("javascript", "typescript"):
            return self.resolve_js(importer, module)
        return None


def base_simple_name(base: str) -> str:
    """Reduce an inheritance base expression to a bare class name.

    ``pkg.Base`` -> ``Base``; ``Store<User>`` -> ``Store``; ``pkg.Store<T>`` -> ``Store``.
    """
    name = base.split("<", 1)[0].strip()
    return name.rsplit(".", 1)[-1]
