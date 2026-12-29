"""Metrics, route listing and the reproducible analysis report.

The report is a pure function of the stored analysis (no wall-clock time), so the
same analysis always serializes to the same document.
"""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Edge, File, Finding, Project, Route, Symbol
from app.services.graph import list_findings
from app.services.projects import latest_run


def compute_metrics(db: Session, project_id: int) -> dict:
    lang_rows = db.execute(
        select(File.language, func.count(), func.coalesce(func.sum(File.size), 0))
        .where(File.project_id == project_id)
        .group_by(File.language)
    ).all()
    by_language = sorted(
        [{"language": lang, "count": int(c), "bytes": int(b)} for lang, c, b in lang_rows],
        key=lambda x: (-x["count"], x["language"] or ""),
    )

    kind_rows = db.execute(
        select(Symbol.kind, func.count())
        .join(File, Symbol.file_id == File.id)
        .where(File.project_id == project_id)
        .group_by(Symbol.kind)
    ).all()
    by_kind = {k: int(c) for k, c in kind_rows}

    etype_rows = db.execute(
        select(Edge.type, func.count())
        .where(Edge.project_id == project_id)
        .group_by(Edge.type)
    ).all()
    by_type = {t: int(c) for t, c in etype_rows}
    imports_resolved = (
        db.scalar(
            select(func.count())
            .select_from(Edge)
            .where(
                Edge.project_id == project_id,
                Edge.type == "IMPORTS",
                Edge.resolved.is_(True),
            )
        )
        or 0
    )
    imports_total = by_type.get("IMPORTS", 0)

    method_rows = db.execute(
        select(Route.method, func.count())
        .join(File, Route.file_id == File.id)
        .where(File.project_id == project_id)
        .group_by(Route.method)
    ).all()
    by_method = {m: int(c) for m, c in method_rows}

    find_rows = db.execute(
        select(Finding.category, func.count())
        .where(Finding.project_id == project_id)
        .group_by(Finding.category)
    ).all()
    findings_by_cat = {c: int(n) for c, n in find_rows}

    return {
        "files": {
            "total": sum(x["count"] for x in by_language),
            "total_bytes": sum(x["bytes"] for x in by_language),
            "by_language": by_language,
        },
        "symbols": {"total": sum(by_kind.values()), "by_kind": by_kind},
        "edges": {
            "total": sum(by_type.values()),
            "by_type": by_type,
            "imports_resolved": int(imports_resolved),
            "imports_unresolved": imports_total - int(imports_resolved),
        },
        "routes": {"total": sum(by_method.values()), "by_method": by_method},
        "findings": findings_by_cat,
    }


def get_routes(db: Session, project_id: int) -> list[dict]:
    rows = db.execute(
        select(Route, File.path, Symbol.name)
        .join(File, Route.file_id == File.id)
        .join(Symbol, Route.handler_symbol_id == Symbol.id, isouter=True)
        .where(File.project_id == project_id)
        .order_by(Route.path, Route.method)
    ).all()
    return [
        {
            "id": r.id,
            "method": r.method,
            "path": r.path,
            "framework": r.framework,
            "line": r.line,
            "file": path,
            "handler": handler,
        }
        for r, path, handler in rows
    ]


def _hotspots(db: Session, project_id: int, limit: int = 10) -> list[dict]:
    edges = db.execute(
        select(Edge.source_id, Edge.target_id).where(
            Edge.project_id == project_id,
            Edge.type == "IMPORTS",
            Edge.resolved.is_(True),
        )
    ).all()
    fan_in: dict[int, int] = {}
    fan_out: dict[int, int] = {}
    ids: set[int] = set()
    for src, tgt in edges:
        fan_out[src] = fan_out.get(src, 0) + 1
        fan_in[tgt] = fan_in.get(tgt, 0) + 1
        ids.add(src)
        ids.add(tgt)
    if not ids:
        return []
    paths = {
        i: p
        for i, p in db.execute(select(File.id, File.path).where(File.id.in_(ids))).all()
    }
    items = [
        {
            "path": paths.get(i, str(i)),
            "fan_in": fan_in.get(i, 0),
            "fan_out": fan_out.get(i, 0),
        }
        for i in ids
    ]
    items.sort(key=lambda x: (-(x["fan_in"] + x["fan_out"]), x["path"]))
    return items[:limit]


def build_report(db: Session, project: Project) -> dict:
    run = latest_run(db, project.id)
    findings = list_findings(db, project.id)
    cycles = [
        list(f["evidence"].get("files", []))
        for f in findings
        if f["category"] == "circular_dependency"
    ]
    return {
        "project": {
            "id": project.id,
            "name": project.name,
            "source_type": project.source_type,
            "source_ref": project.source_ref,
            "analyzed_at": (
                run.finished_at.isoformat() if run and run.finished_at else None
            ),
        },
        "metrics": compute_metrics(db, project.id),
        "routes": get_routes(db, project.id),
        "findings": findings,
        "cycles": cycles,
        "hotspots": _hotspots(db, project.id),
    }


def _table(headers: list[str], rows: list[list[str]]) -> list[str]:
    out = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return out


def render_markdown(report: dict) -> str:
    p = report["project"]
    m = report["metrics"]
    lines: list[str] = [f"# CodeAtlas report — {p['name']}", ""]
    lines.append(f"- Source: {p['source_type']} · `{p['source_ref']}`")
    lines.append(f"- Analyzed at: {p['analyzed_at'] or 'n/a'}")
    lines.append("")

    lines.append("## Overview")
    lines += _table(
        ["Metric", "Value"],
        [
            ["Files", str(m["files"]["total"])],
            ["Source bytes", str(m["files"]["total_bytes"])],
            ["Symbols", str(m["symbols"]["total"])],
            ["Relationships", str(m["edges"]["total"])],
            ["Imports resolved / unresolved", f"{m['edges']['imports_resolved']} / {m['edges']['imports_unresolved']}"],
            ["Routes", str(m["routes"]["total"])],
        ],
    )
    lines.append("")

    if m["files"]["by_language"]:
        lines.append("## Languages")
        lines += _table(
            ["Language", "Files", "Bytes"],
            [[str(x["language"] or "unknown"), str(x["count"]), str(x["bytes"])] for x in m["files"]["by_language"]],
        )
        lines.append("")

    if report["routes"]:
        lines.append(f"## Routes ({len(report['routes'])})")
        lines += _table(
            ["Method", "Path", "Framework", "File"],
            [[r["method"], r["path"], r["framework"] or "", r["file"]] for r in report["routes"]],
        )
        lines.append("")

    if report["hotspots"]:
        lines.append("## Dependency hotspots")
        lines += _table(
            ["File", "Imported by", "Imports"],
            [[h["path"], str(h["fan_in"]), str(h["fan_out"])] for h in report["hotspots"]],
        )
        lines.append("")

    if report["cycles"]:
        lines.append(f"## Circular dependencies ({len(report['cycles'])})")
        for cyc in report["cycles"]:
            lines.append("- " + " → ".join(cyc + cyc[:1]))
        lines.append("")

    if m["findings"]:
        lines.append("## Findings")
        lines += _table(
            ["Category", "Count"],
            [[cat, str(n)] for cat, n in sorted(m["findings"].items())],
        )
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"
