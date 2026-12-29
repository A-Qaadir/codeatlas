"""Fixture tests for the JavaScript / TypeScript parser."""

from __future__ import annotations

from parsers.registry import parse_source

TS_SOURCE = """\
import React from 'react';
import { foo, bar } from './util';

export class A extends B {
  greet() {
    return 1;
  }
}

export function run() {
  return 2;
}

const compute = () => 3;
let count = 4;

export default run;
"""


def test_typescript_extracts_symbols_imports_exports() -> None:
    result = parse_source("src/app.ts", "typescript", TS_SOURCE)
    assert result is not None

    by = {(s.kind, s.name) for s in result.symbols}
    assert ("class", "A") in by
    assert ("method", "greet") in by
    assert ("function", "run") in by
    assert ("function", "compute") in by  # arrow function const
    assert ("variable", "count") in by
    assert ("export", "A") in by
    assert ("export", "run") in by
    assert ("export", "default") in by

    a = next(s for s in result.symbols if s.kind == "class" and s.name == "A")
    assert "B" in a.bases

    qns = {s.qualified_name for s in result.symbols}
    assert "src.app.A.greet" in qns

    modules = {i.module for i in result.imports}
    assert "react" in modules
    assert "./util" in modules

    util = next(i for i in result.imports if i.module == "./util")
    assert util.is_relative is True
    assert "foo" in util.names and "bar" in util.names


def test_javascript_basic() -> None:
    js = "export function hello() { return 'hi'; }\nconst n = 5;\n"
    result = parse_source("app.js", "javascript", js)
    assert result is not None
    by = {(s.kind, s.name) for s in result.symbols}
    assert ("function", "hello") in by
    assert ("export", "hello") in by
    assert ("variable", "n") in by
