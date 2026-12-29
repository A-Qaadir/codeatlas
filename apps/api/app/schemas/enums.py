"""Centralised allowed string values for model columns.

Stored as plain strings in the database (SQLite-friendly, migration-light) but
constrained in application code via these enums.
"""

from __future__ import annotations

from enum import StrEnum


class SourceType(StrEnum):
    GIT = "git"
    ZIP = "zip"


class ProjectStatus(StrEnum):
    CREATED = "created"
    ANALYZING = "analyzing"
    COMPLETED = "completed"
    FAILED = "failed"


class RunStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class SymbolKind(StrEnum):
    CLASS = "class"
    FUNCTION = "function"
    METHOD = "method"
    IMPORT = "import"
    EXPORT = "export"
    VARIABLE = "variable"
    MODULE = "module"


class EdgeType(StrEnum):
    CONTAINS = "CONTAINS"
    IMPORTS = "IMPORTS"
    EXPORTS = "EXPORTS"
    DECLARES = "DECLARES"
    INHERITS = "INHERITS"
    CALLS = "CALLS"
    DECLARES_ROUTE = "DECLARES_ROUTE"


class NodeKind(StrEnum):
    REPOSITORY = "repository"
    DIRECTORY = "directory"
    FILE = "file"
    SYMBOL = "symbol"
    ROUTE = "route"


class FindingSeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
