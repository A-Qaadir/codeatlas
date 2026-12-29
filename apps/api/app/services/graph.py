"""Read-side queries over the persisted graph (edges/findings)."""

from __future__ import annotations

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Edge, File, Finding


def get_graph(db: Session, project_id: int) -> dict:
    files = db.scalars(select(File).where(File.project_id == project_id)).all()
    file_ids = {f.id for f in files}
    nodes = [{"id": f.id, "path": f.path, "language": f.language} for f in files]

    import_edges = db.scalars(
        select(Edge).where(
            Edge.project_id == project_id,
            Edge.type == "IMPORTS",
            Edge.resolved.is_(True),
        )
    ).all()
    edges = [
        {"source": e.source_id, "target": e.target_id}
        for e in import_edges
        if e.target_id in file_ids
    ]
    return {"nodes": nodes, "edges": edges}


def get_dependencies(db: Session, project_id: int, file_id: int) -> dict:
    out_edges = db.scalars(
        select(Edge).where(
            Edge.project_id == project_id,
            Edge.type == "IMPORTS",
            Edge.source_kind == "file",
            Edge.source_id == file_id,
        )
    ).all()

    direct_ids: list[int] = []
    external: list[str] = []
    for e in out_edges:
        if e.resolved and e.target_id is not None:
            direct_ids.append(e.target_id)
        elif e.target_hint:
            external.append(e.target_hint)

    # A file may import the same target via several statements; collapse to one
    # entry per file while preserving first-seen order.
    direct_ids = list(dict.fromkeys(direct_ids))

    in_edges = db.scalars(
        select(Edge).where(
            Edge.project_id == project_id,
            Edge.type == "IMPORTS",
            Edge.resolved.is_(True),
            Edge.target_kind == "file",
            Edge.target_id == file_id,
        )
    ).all()
    dependent_ids = list(dict.fromkeys(e.source_id for e in in_edges))

    ids = set(direct_ids) | set(dependent_ids)
    paths: dict[int, str] = {}
    if ids:
        paths = {
            fid: path
            for fid, path in db.execute(
                select(File.id, File.path).where(File.id.in_(ids))
            ).all()
        }

    return {
        "file_id": file_id,
        "dependencies": [{"id": i, "path": paths.get(i)} for i in direct_ids],
        "dependents": [{"id": i, "path": paths.get(i)} for i in dependent_ids],
        "external": sorted(set(external)),
    }


def list_findings(db: Session, project_id: int) -> list[dict]:
    rows = db.scalars(
        select(Finding).where(Finding.project_id == project_id).order_by(Finding.id)
    ).all()
    out: list[dict] = []
    for f in rows:
        try:
            evidence = json.loads(f.evidence_json) if f.evidence_json else {}
        except (ValueError, TypeError):
            evidence = {}
        if not isinstance(evidence, dict):
            evidence = {"value": evidence}
        out.append(
            {"id": f.id, "category": f.category, "severity": f.severity, "evidence": evidence}
        )
    return out
