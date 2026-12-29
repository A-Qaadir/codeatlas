"""Schemas for graph, dependency and findings queries."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class GraphNode(BaseModel):
    id: int
    path: str
    language: str | None


class GraphEdge(BaseModel):
    source: int
    target: int


class GraphRead(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class DepItem(BaseModel):
    id: int
    path: str | None


class DependencyRead(BaseModel):
    file_id: int
    dependencies: list[DepItem]  # files this file imports (resolved)
    dependents: list[DepItem]    # files that import this file
    external: list[str]          # unresolved / external module specifiers


class FindingRead(BaseModel):
    id: int
    category: str
    severity: str
    evidence: dict[str, Any]
