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


def test_bare_relative_import_resolves_to_submodules() -> None:
    # pkg/__init__.py does `from . import utils, models` -> submodule edges,
    # not a self-edge on __init__.
    files = [
        FileInfo(id=1, path="pkg/__init__.py", language="python"),
        FileInfo(id=2, path="pkg/utils.py", language="python"),
        FileInfo(id=3, path="pkg/models.py", language="python"),
    ]
    imports_by_file = {
        1: [ParsedImport(module=".", names=("utils", "models"), is_relative=True)],
    }
    edges = build_edges(files, [], imports_by_file)
    imports = [e for e in edges if e.type == "IMPORTS"]

    assert all(e.resolved for e in imports)
    assert {e.target_id for e in imports} == {2, 3}
    assert all(e.source_id != e.target_id for e in imports)  # no self-edge


def test_bare_relative_import_non_submodule_falls_back_to_package() -> None:
    # `from . import helper` where helper is defined in __init__, not a submodule.
    files = [
        FileInfo(id=1, path="pkg/__init__.py", language="python"),
        FileInfo(id=2, path="pkg/api.py", language="python"),
    ]
    imports_by_file = {
        2: [ParsedImport(module=".", names=("helper",), is_relative=True)],
    }
    edges = build_edges(files, [], imports_by_file)
    imp = next(e for e in edges if e.type == "IMPORTS")
    assert imp.resolved is True
    assert imp.source_id == 2 and imp.target_id == 1  # depends on the package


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
