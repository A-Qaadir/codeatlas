"""Tests for edge construction from symbols + imports."""

from __future__ import annotations

from schemas.symbols import ParsedImport

from graph.analysis import find_cycles
from graph.builder import (
    EdgeSpec,
    FileInfo,
    SymbolInfo,
    build_edges,
    import_adjacency,
)


def test_build_edges_resolves_imports_inheritance_and_cycle() -> None:
    files = [
        FileInfo(id=1, path="a.py", language="python"),
        FileInfo(id=2, path="b.py", language="python"),
    ]
    symbols = [
        SymbolInfo(id=10, file_id=1, kind="class", name="Foo", qualified_name="a.Foo"),
        SymbolInfo(
            id=11, file_id=2, kind="class", name="Bar", qualified_name="b.Bar",
            bases=("Foo",),
        ),
    ]
    imports_by_file = {
        1: [ParsedImport(module="b", is_relative=False)],
        2: [ParsedImport(module="a", is_relative=False)],
    }

    edges = build_edges(files, symbols, imports_by_file)

    imports = [e for e in edges if e.type == "IMPORTS"]
    assert len(imports) == 2
    assert all(e.resolved for e in imports)
    assert {(e.source_id, e.target_id) for e in imports} == {(1, 2), (2, 1)}

    contains = [e for e in edges if e.type == "CONTAINS"]
    assert len(contains) == 2

    inherits = [e for e in edges if e.type == "INHERITS"]
    assert len(inherits) == 1
    assert inherits[0].resolved is True
    assert inherits[0].source_id == 11 and inherits[0].target_id == 10

    # a <-> b is a cycle.
    assert find_cycles(import_adjacency(edges)) == [[1, 2]]


def test_unresolved_external_import_is_kept_as_hint() -> None:
    files = [FileInfo(id=1, path="a.py", language="python")]
    edges = build_edges(
        files, [], {1: [ParsedImport(module="os", is_relative=False)]}
    )
    imp = next(e for e in edges if e.type == "IMPORTS")
    assert imp.resolved is False
    assert imp.target_hint == "os"


def test_ambiguous_inheritance_is_unresolved() -> None:
    files = [FileInfo(id=1, path="a.py", language="python")]
    symbols = [
        SymbolInfo(id=10, file_id=1, kind="class", name="Base", qualified_name="a.Base"),
        SymbolInfo(id=11, file_id=1, kind="class", name="Base", qualified_name="a.Base2"),
        SymbolInfo(
            id=12, file_id=1, kind="class", name="Child", qualified_name="a.Child",
            bases=("Base",),
        ),
    ]
    edges = build_edges(files, symbols, {})
    inherits = [e for e in edges if e.type == "INHERITS"]
    assert len(inherits) == 1
    assert inherits[0].resolved is False  # two "Base" classes -> ambiguous
    assert inherits[0].target_hint == "Base"
