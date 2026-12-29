"""Turn parsed symbols/imports + the file set into typed graph edges.

Pure: operates on plain dataclasses with integer ids (assigned by the caller),
and returns edge specifications the caller persists. Keeps the database and the
graph algorithm cleanly separated.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from schemas.symbols import ParsedImport

from graph.resolver import ImportResolver, base_simple_name


@dataclass(frozen=True)
class FileInfo:
    id: int
    path: str
    language: str | None


@dataclass(frozen=True)
class SymbolInfo:
    id: int
    file_id: int
    kind: str
    name: str
    qualified_name: str
    bases: tuple[str, ...] = ()


@dataclass(frozen=True)
class EdgeSpec:
    type: str
    source_kind: str
    source_id: int
    target_kind: str | None
    target_id: int | None
    resolved: bool
    target_hint: str | None
    confidence: float
    provenance: str


def _import_targets(
    resolver: ImportResolver, importer: str, language: str | None, imp: ParsedImport
) -> list[tuple[str | None, str]]:
    """Expand one import statement into ``(target_path, hint)`` pairs.

    A bare Python relative import (``from . import a, b``) names submodules of the
    package, so each name is resolved as its own submodule (``.a``, ``.b``) rather
    than mapping the ``"."`` module to the package ``__init__`` (which produced a
    self-edge). A name that is not a submodule falls back to the package itself.
    Every other import maps to a single target from its module string.
    """
    is_bare_relative = (
        language == "python"
        and imp.is_relative
        and imp.module != ""
        and all(ch == "." for ch in imp.module)
    )
    if is_bare_relative and imp.names:
        targets: list[tuple[str | None, str]] = []
        for name in imp.names:
            submodule = f"{imp.module}{name}"
            resolved = resolver.resolve_python(importer, submodule, True)
            if resolved is not None:
                targets.append((resolved, submodule))
            else:
                # Not a submodule file: the dependency is on the package itself.
                targets.append((resolver.resolve_python(importer, imp.module, True), imp.module))
        return targets

    target = resolver.resolve(importer, language, imp.module, imp.is_relative)
    return [(target, imp.module)]


def build_edges(
    files: list[FileInfo],
    symbols: list[SymbolInfo],
    imports_by_file: dict[int, list[ParsedImport]],
) -> list[EdgeSpec]:
    edges: list[EdgeSpec] = []

    path_by_id = {f.id: f.path for f in files}
    id_by_path = {f.path: f.id for f in files}
    lang_by_id = {f.id: f.language for f in files}
    resolver = ImportResolver(set(id_by_path))

    # Index class symbols by bare name for inheritance resolution.
    classes_by_name: dict[str, list[SymbolInfo]] = defaultdict(list)
    for s in symbols:
        if s.kind == "class":
            classes_by_name[s.name].append(s)

    # CONTAINS: file -> symbol it declares.
    for s in symbols:
        edges.append(
            EdgeSpec(
                type="CONTAINS",
                source_kind="file",
                source_id=s.file_id,
                target_kind="symbol",
                target_id=s.id,
                resolved=True,
                target_hint=None,
                confidence=1.0,
                provenance="graph",
            )
        )

    # IMPORTS: file -> file (resolved) or file -> external module (unresolved).
    for file_id, imports in imports_by_file.items():
        importer_path = path_by_id.get(file_id)
        if importer_path is None:
            continue
        language = lang_by_id.get(file_id)
        seen: set[tuple[int | None, str]] = set()
        for imp in imports:
            for target_path, hint in _import_targets(resolver, importer_path, language, imp):
                target_id = id_by_path.get(target_path) if target_path else None
                if target_id == file_id:
                    continue  # a file importing itself is not a real dependency
                key = (target_id, hint)
                if key in seen:
                    continue
                seen.add(key)
                edges.append(
                    EdgeSpec(
                        type="IMPORTS",
                        source_kind="file",
                        source_id=file_id,
                        target_kind="file" if target_id is not None else None,
                        target_id=target_id,
                        resolved=target_id is not None,
                        target_hint=None if target_id is not None else hint,
                        confidence=1.0,
                        provenance="graph",
                    )
                )

    # INHERITS: class symbol -> base class symbol (resolved when unambiguous).
    for s in symbols:
        if s.kind != "class":
            continue
        for base in s.bases:
            simple = base_simple_name(base)
            candidates = [c for c in classes_by_name.get(simple, []) if c.id != s.id]
            if len(candidates) == 1:
                edges.append(
                    EdgeSpec(
                        type="INHERITS",
                        source_kind="symbol",
                        source_id=s.id,
                        target_kind="symbol",
                        target_id=candidates[0].id,
                        resolved=True,
                        target_hint=None,
                        confidence=0.9,
                        provenance="graph",
                    )
                )
            else:
                edges.append(
                    EdgeSpec(
                        type="INHERITS",
                        source_kind="symbol",
                        source_id=s.id,
                        target_kind=None,
                        target_id=None,
                        resolved=False,
                        target_hint=base,
                        confidence=0.9,
                        provenance="graph",
                    )
                )

    return edges


def import_adjacency(edges: list[EdgeSpec]) -> dict[int, set[int]]:
    """Adjacency of the resolved, internal file-import graph."""
    adj: dict[int, set[int]] = defaultdict(set)
    for e in edges:
        if e.type == "IMPORTS" and e.resolved and e.target_id is not None:
            adj[e.source_id].add(e.target_id)
    return adj
