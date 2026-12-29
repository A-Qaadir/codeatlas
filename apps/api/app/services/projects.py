"""Helpers for assembling project response payloads."""

from __future__ import annotations

from urllib.parse import urlparse

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AnalysisRun, Edge, File, Finding, Project, Route, Symbol


def file_count(db: Session, project_id: int) -> int:
    return db.scalar(
        select(func.count()).select_from(File).where(File.project_id == project_id)
    ) or 0


def finding_count(db: Session, project_id: int) -> int:
    return db.scalar(
        select(func.count()).select_from(Finding).where(Finding.project_id == project_id)
    ) or 0


def symbol_count(db: Session, project_id: int) -> int:
    return db.scalar(
        select(func.count())
        .select_from(Symbol)
        .join(File, Symbol.file_id == File.id)
        .where(File.project_id == project_id)
    ) or 0


def edge_count(db: Session, project_id: int) -> int:
    return db.scalar(
        select(func.count()).select_from(Edge).where(Edge.project_id == project_id)
    ) or 0


def route_count(db: Session, project_id: int) -> int:
    return db.scalar(
        select(func.count())
        .select_from(Route)
        .join(File, Route.file_id == File.id)
        .where(File.project_id == project_id)
    ) or 0


def latest_run(db: Session, project_id: int) -> AnalysisRun | None:
    return db.scalar(
        select(AnalysisRun)
        .where(AnalysisRun.project_id == project_id)
        .order_by(AnalysisRun.id.desc())
        .limit(1)
    )


def detail_payload(db: Session, project: Project) -> dict:
    return {
        "id": project.id,
        "name": project.name,
        "source_type": project.source_type,
        "source_ref": project.source_ref,
        "status": project.status,
        "created_at": project.created_at,
        "file_count": file_count(db, project.id),
        "symbol_count": symbol_count(db, project.id),
        "edge_count": edge_count(db, project.id),
        "route_count": route_count(db, project.id),
        "finding_count": finding_count(db, project.id),
        "latest_run": latest_run(db, project.id),
    }


def name_from_git_url(url: str) -> str:
    path = urlparse(url).path.rstrip("/")
    last = path.rsplit("/", 1)[-1] if path else ""
    if last.endswith(".git"):
        last = last[:-4]
    return last or "repository"
