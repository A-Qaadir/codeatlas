"""Fixture tests for the Python parser."""

from __future__ import annotations

from parsers.registry import parse_source

SOURCE = '''\
import os
from .utils import helper, Thing

VERSION = "1.0"


class Animal(Base):
    kind = "animal"

    def speak(self):
        return "..."


class Dog(Animal):
    def speak(self):
        return "woof"


def main():
    return Dog()
'''


def test_python_extracts_symbols_and_imports() -> None:
    result = parse_source("pkg/mod.py", "python", SOURCE)
    assert result is not None
    assert result.errors == []

    kinds = {(s.kind, s.name) for s in result.symbols}
    assert ("class", "Animal") in kinds
    assert ("class", "Dog") in kinds
    assert ("method", "speak") in kinds
    assert ("function", "main") in kinds
    assert ("variable", "VERSION") in kinds

    qns = {s.qualified_name for s in result.symbols}
    assert "pkg.mod.Dog" in qns
    assert "pkg.mod.Dog.speak" in qns
    assert "pkg.mod.Animal.kind" in qns  # class-level variable

    dog = next(s for s in result.symbols if s.kind == "class" and s.name == "Dog")
    assert "Animal" in dog.bases

    modules = {i.module for i in result.imports}
    assert "os" in modules
    assert ".utils" in modules

    rel = next(i for i in result.imports if i.module == ".utils")
    assert rel.is_relative is True
    assert "helper" in rel.names and "Thing" in rel.names


def test_python_syntax_error_is_reported_not_raised() -> None:
    result = parse_source("broken.py", "python", "def oops(:\n")
    assert result is not None
    assert result.errors
    assert result.symbols == []


def test_unsupported_language_returns_none() -> None:
    assert parse_source("README.md", "markdown", "# hi") is None
