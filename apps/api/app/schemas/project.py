"""Pydantic request/response schemas for projects and intake."""

from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, ConfigDict, Field


class GitImportRequest(BaseModel):
    url: str = Field(..., description="Public HTTPS Git URL")
    name: str | None = Field(None, description="Optional display name")


class LatestRun(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    started_at: dt.datetime | None
    finished_at: dt.datetime | None
    errors: str | None


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    source_type: str
    source_ref: str
    status: str
    created_at: dt.datetime


class ProjectDetail(ProjectRead):
    file_count: int
    symbol_count: int
    edge_count: int
    route_count: int
    finding_count: int
    latest_run: LatestRun | None


class ProjectStatusRead(BaseModel):
    project_id: int
    status: str
    file_count: int
    symbol_count: int
    edge_count: int
    route_count: int
    finding_count: int
    latest_run: LatestRun | None


class FileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    path: str
    language: str | None
    size: int
