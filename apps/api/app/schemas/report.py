"""Schemas for metrics, routes and the analysis report."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class LanguageStat(BaseModel):
    language: str | None
    count: int
    bytes: int


class FileMetrics(BaseModel):
    total: int
    total_bytes: int
    by_language: list[LanguageStat]


class SymbolMetrics(BaseModel):
    total: int
    by_kind: dict[str, int]


class EdgeMetrics(BaseModel):
    total: int
    by_type: dict[str, int]
    imports_resolved: int
    imports_unresolved: int


class RouteMetrics(BaseModel):
    total: int
    by_method: dict[str, int]


class Metrics(BaseModel):
    files: FileMetrics
    symbols: SymbolMetrics
    edges: EdgeMetrics
    routes: RouteMetrics
    findings: dict[str, int]


class RouteRead(BaseModel):
    id: int
    method: str
    path: str
    framework: str | None
    line: int | None
    file: str
    handler: str | None


class ReportRead(BaseModel):
    project: dict[str, Any]
    metrics: Metrics
    routes: list[RouteRead]
    findings: list[dict[str, Any]]
    cycles: list[list[str]]
    hotspots: list[dict[str, Any]]


class SummaryRead(BaseModel):
    """Optional AI summary. ``enabled`` is False when no AI provider is configured."""

    enabled: bool
    provider: str | None = None
    summary: str | None = None
