"""Tests for import resolution (the careful part of the graph phase)."""

from __future__ import annotations

from graph.resolver import ImportResolver, base_simple_name

FILES = {
    "app/main.py",
    "app/models.py",
    "app/sub/mod.py",
    "app/sub/helpers.py",
    "web/a.ts",
    "web/b.ts",
    "web/dir/index.ts",
    "src/pkg/thing.py",
}


def test_python_absolute_import() -> None:
    r = ImportResolver(FILES)
    assert r.resolve_python("app/main.py", "app.models", False) == "app/models.py"


def test_python_absolute_external_is_unresolved() -> None:
    r = ImportResolver(FILES)
    assert r.resolve_python("app/main.py", "os", False) is None


def test_python_absolute_suffix_match_for_src_layout() -> None:
    r = ImportResolver(FILES)
    # Import "pkg.thing" should match src/pkg/thing.py uniquely.
    assert r.resolve_python("app/main.py", "pkg.thing", False) == "src/pkg/thing.py"


def test_python_relative_same_package() -> None:
    r = ImportResolver(FILES)
    assert r.resolve_python("app/sub/mod.py", ".helpers", True) == "app/sub/helpers.py"


def test_python_relative_parent_package() -> None:
    r = ImportResolver(FILES)
    assert r.resolve_python("app/sub/mod.py", "..models", True) == "app/models.py"


def test_js_relative_with_extension_and_index() -> None:
    r = ImportResolver(FILES)
    assert r.resolve_js("web/a.ts", "./b") == "web/b.ts"
    assert r.resolve_js("web/a.ts", "./dir") == "web/dir/index.ts"


def test_js_bare_specifier_is_external() -> None:
    r = ImportResolver(FILES)
    assert r.resolve_js("web/a.ts", "react") is None


def test_base_simple_name() -> None:
    assert base_simple_name("Base") == "Base"
    assert base_simple_name("pkg.models.Base") == "Base"
    assert base_simple_name("Store<User>") == "Store"
    assert base_simple_name("pkg.Store<T>") == "Store"
