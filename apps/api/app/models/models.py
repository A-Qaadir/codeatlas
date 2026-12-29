"""CodeAtlas relational schema.

This mirrors the data model in the project blueprint (section 5):

    Project -< AnalysisRun
    Project -< File -< Symbol
    Project -< File -< Route
    Project -< Edge   (typed relationships between graph nodes)
    Project -< Finding

Design notes
------------
* Integer primary keys are used as the stable internal IDs.
* ``Edge`` endpoints are heterogeneous (a File, Symbol, Route, ...), so they are
  stored as ``(kind, id)`` pairs rather than hard foreign keys. Unresolved
  edges keep ``target_id`` NULL and record the raw reference in ``target_hint``
  instead of guessing — as required by the blueprint (Stage D).
* Deleting a Project cascades to all of its analysis data.

Allowed string values are centralised in ``app.schemas.enums``.
"""

from __future__ import annotations

import datetime as dt

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


class Project(Base):
    """One analyzed repository."""

    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(16), nullable=False)  # git | zip
    source_ref: Mapped[str] = mapped_column(String(2048), nullable=False)  # url or filename
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="created")
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, server_default=func.now()
    )

    runs: Mapped[list["AnalysisRun"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    files: Mapped[list["File"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    edges: Mapped[list["Edge"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    findings: Mapped[list["Finding"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class AnalysisRun(Base):
    """Tracks the processing/progress of a single analysis of a project."""

    __tablename__ = "analysis_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    started_at: Mapped[dt.datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    finished_at: Mapped[dt.datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    errors: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped["Project"] = relationship(back_populates="runs")


class File(Base):
    """An indexed source file."""

    __tablename__ = "files"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    path: Mapped[str] = mapped_column(String(2048), nullable=False)
    language: Mapped[str | None] = mapped_column(String(32), nullable=True)
    size: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    hash: Mapped[str | None] = mapped_column(String(64), nullable=True)  # sha-256 hex

    project: Mapped["Project"] = relationship(back_populates="files")
    symbols: Mapped[list["Symbol"]] = relationship(
        back_populates="file", cascade="all, delete-orphan"
    )
    routes: Mapped[list["Route"]] = relationship(
        back_populates="file", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_files_project_path", "project_id", "path"),
        Index("ix_files_hash", "hash"),
    )


class Symbol(Base):
    """A class, function, method, import, export, etc. extracted from a file."""

    __tablename__ = "symbols"

    id: Mapped[int] = mapped_column(primary_key=True)
    file_id: Mapped[int] = mapped_column(
        ForeignKey("files.id", ondelete="CASCADE"), index=True, nullable=False
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)  # class|function|method|...
    name: Mapped[str] = mapped_column(String(512), nullable=False)
    qualified_name: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    start_line: Mapped[int | None] = mapped_column(Integer, nullable=True)
    end_line: Mapped[int | None] = mapped_column(Integer, nullable=True)
    language: Mapped[str | None] = mapped_column(String(32), nullable=True)

    file: Mapped["File"] = relationship(back_populates="symbols")

    __table_args__ = (
        Index("ix_symbols_name", "name"),
        Index("ix_symbols_qualified_name", "qualified_name"),
    )


class Edge(Base):
    """A typed relationship between two graph nodes (CONTAINS, IMPORTS, ...).

    Endpoints are ``(kind, id)`` pairs because nodes live in different tables.
    Unresolved edges keep ``target_id`` NULL and store the raw reference in
    ``target_hint`` rather than guessing.
    """

    __tablename__ = "edges"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    type: Mapped[str] = mapped_column(String(32), nullable=False)

    source_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    source_id: Mapped[int] = mapped_column(Integer, nullable=False)
    target_kind: Mapped[str | None] = mapped_column(String(32), nullable=True)
    target_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Provenance / uncertainty (blueprint Stage D).
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    provenance: Mapped[str | None] = mapped_column(String(255), nullable=True)
    resolved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    target_hint: Mapped[str | None] = mapped_column(String(2048), nullable=True)

    project: Mapped["Project"] = relationship(back_populates="edges")

    __table_args__ = (
        Index("ix_edges_source", "source_kind", "source_id"),
        Index("ix_edges_target", "target_kind", "target_id"),
        Index("ix_edges_project_type", "project_id", "type"),
    )


class Route(Base):
    """A detected API endpoint (framework route)."""

    __tablename__ = "routes"

    id: Mapped[int] = mapped_column(primary_key=True)
    file_id: Mapped[int] = mapped_column(
        ForeignKey("files.id", ondelete="CASCADE"), index=True, nullable=False
    )
    method: Mapped[str] = mapped_column(String(16), nullable=False)
    path: Mapped[str] = mapped_column(String(2048), nullable=False)
    framework: Mapped[str | None] = mapped_column(String(32), nullable=True)
    line: Mapped[int | None] = mapped_column(Integer, nullable=True)
    handler_symbol_id: Mapped[int | None] = mapped_column(
        ForeignKey("symbols.id", ondelete="SET NULL"), nullable=True
    )

    file: Mapped["File"] = relationship(back_populates="routes")


class Finding(Base):
    """A diagnostic: circular dependency, unresolved import, complexity, etc."""

    __tablename__ = "findings"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False, default="info")
    evidence_json: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON blob

    project: Mapped["Project"] = relationship(back_populates="findings")
