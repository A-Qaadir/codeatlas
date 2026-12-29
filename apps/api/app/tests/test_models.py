"""Smoke tests for the ORM schema: create a project graph and cascade-delete it."""

from __future__ import annotations

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.core.database import Base
from app.models import Edge, File, Project, Symbol


def _memory_session() -> Session:
    engine = create_engine("sqlite://", future=True)
    Base.metadata.create_all(engine)
    return Session(engine, future=True)


def test_project_graph_roundtrip_and_cascade_delete() -> None:
    db = _memory_session()

    project = Project(name="demo", source_type="zip", source_ref="demo.zip")
    db.add(project)
    db.flush()

    f = File(project_id=project.id, path="pkg/mod.py", language="python", size=120)
    db.add(f)
    db.flush()

    db.add(Symbol(file_id=f.id, kind="function", name="main", qualified_name="pkg.mod.main"))
    db.add(
        Edge(
            project_id=project.id,
            type="IMPORTS",
            source_kind="file",
            source_id=f.id,
            target_kind=None,
            target_id=None,
            resolved=False,
            target_hint="os",
            provenance="python-ast",
            confidence=0.9,
        )
    )
    db.commit()

    assert db.scalar(select(func.count()).select_from(Symbol)) == 1
    assert db.scalar(select(func.count()).select_from(Edge)) == 1

    # Deleting the project removes all associated analysis data.
    db.delete(project)
    db.commit()

    assert db.scalar(select(func.count()).select_from(File)) == 0
    assert db.scalar(select(func.count()).select_from(Symbol)) == 0
    assert db.scalar(select(func.count()).select_from(Edge)) == 0
