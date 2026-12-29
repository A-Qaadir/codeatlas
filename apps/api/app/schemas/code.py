"""Schemas for source content, symbol listing and search."""

from __future__ import annotations

from pydantic import BaseModel


class FileContentRead(BaseModel):
    id: int
    path: str
    language: str | None
    content: str
    truncated: bool
    lines: int


class SymbolRead(BaseModel):
    id: int
    file_id: int
    path: str
    kind: str
    name: str
    qualified_name: str
    start_line: int
    end_line: int


class SearchFile(BaseModel):
    id: int
    path: str
    language: str | None


class SearchResult(BaseModel):
    files: list[SearchFile]
    symbols: list[SymbolRead]
