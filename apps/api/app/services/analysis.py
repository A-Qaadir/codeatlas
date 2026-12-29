"""Background analysis job: intake, discover, parse and build the graph.

Runs outside the request lifecycle (FastAPI background task) with its own
database session. Pipeline: intake -> discovery -> parsing (symbols + imports)
-> graph construction (resolve imports/inheritance, add containment) -> graph
analysis (cycles, highly-connected modules) -> findings.
"""

from __future__ import annotations

import datetime as dt
import json
import shutil
from pathlib import Path

from analyzer.discovery import DiscoveryLimits, discover
from analyzer.intake import IntakeError, ZipLimits, clone_repository, safe_extract_zip
from graph.analysis import find_cycles, highly_connected
from graph.builder import EdgeSpec, FileInfo, SymbolInfo, build_edges, import_adjacency
from parsers.base import is_supported
from parsers.registry import parse_source
from schemas.symbols import ParsedImport, ParsedRoute

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.storage import project_source_dir, upload_zip_path
from app.models import AnalysisRun, Edge, File, Finding, Project, Route, Symbol

_NEXT_VERBS = {"GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"}


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _add_finding(db, project_id: int, category: str, severity: str, evidence: dict) -> None:
    db.add(
        Finding(
            project_id=project_id,
            category=category,
            severity=severity,
            evidence_json=json.dumps(evidence),
        )
    )


def run_analysis(project_id: int) -> None:
    """Analyse a single project. Safe to call from a background task."""
    settings = get_settings()
    db = SessionLocal()
    run_id: int | None = None
    try:
        project = db.get(Project, project_id)
        if project is None:
            return

        run = AnalysisRun(project_id=project_id, status="running", started_at=_utcnow())
        db.add(run)
        project.status = "analyzing"
        # Clear any previous analysis data for a clean re-run.
        db.query(File).filter(File.project_id == project_id).delete()
        db.query(Finding).filter(Finding.project_id == project_id).delete()
        db.query(Edge).filter(Edge.project_id == project_id).delete()
        db.commit()
        db.refresh(run)
        run_id = run.id

        source = project_source_dir(settings, project_id)
        shutil.rmtree(source, ignore_errors=True)

        if project.source_type == "git":
            clone_repository(
                project.source_ref, source, timeout=settings.git_clone_timeout_seconds
            )
        else:  # zip
            zip_path = upload_zip_path(settings, project_id)
            if not zip_path.exists():
                raise IntakeError("uploaded archive is missing")
            source.mkdir(parents=True, exist_ok=True)
            safe_extract_zip(
                zip_path,
                source,
                ZipLimits(
                    max_entries=settings.max_file_count,
                    max_total_bytes=settings.max_uncompressed_bytes,
                    max_file_bytes=settings.max_file_bytes,
                ),
            )

        result = discover(
            source,
            DiscoveryLimits(
                max_file_bytes=settings.max_file_bytes,
                max_total_bytes=settings.max_total_source_bytes,
                max_file_count=settings.max_file_count,
            ),
        )

        file_rows: list[File] = [
            File(
                project_id=project_id,
                path=f.path,
                language=f.language,
                size=f.size,
                hash=f.sha256,
            )
            for f in result.files
        ]
        db.add_all(file_rows)
        db.flush()  # assign File.id values

        # --- Parsing: symbols + imports (phase 3) --------------------------
        symbol_infos, imports_by_file = _parse_files(db, project_id, source, file_rows)

        # --- Graph: resolve edges + analyse (phase 4) ----------------------
        file_infos = [FileInfo(id=f.id, path=f.path, language=f.language) for f in file_rows]
        edges = build_edges(file_infos, symbol_infos, imports_by_file)
        _persist_edges(db, project_id, edges)
        _graph_findings(db, project_id, file_rows, edges, settings.hub_degree_threshold)

        for secret_path in result.skipped_secrets:
            _add_finding(
                db, project_id, "secret", "warning",
                {"path": secret_path, "reason": "likely secret; not indexed"},
            )

        if result.truncated:
            _add_finding(db, project_id, "limit", "info", {"notes": result.notes})

        run.status = "completed"
        run.finished_at = _utcnow()
        project.status = "completed"
        db.commit()

    except Exception as exc:  # noqa: BLE001 - record any failure on the run
        db.rollback()
        message = str(exc) or exc.__class__.__name__
        project = db.get(Project, project_id)
        if project is not None:
            project.status = "failed"
        if run_id is not None:
            run = db.get(AnalysisRun, run_id)
            if run is not None:
                run.status = "failed"
                run.finished_at = _utcnow()
                run.errors = message[:1000]
        db.commit()
    finally:
        db.close()


def _next_segment(seg: str) -> str | None:
    """Normalize one Next.js path segment; None drops it (route group)."""
    if seg.startswith("(") and seg.endswith(")"):
        return None  # route group, not part of the URL
    if seg.startswith("[") and seg.endswith("]"):
        return ":" + seg[1:-1].lstrip(".")  # [id] -> :id, [...slug] -> :slug
    return seg


def _nextjs_routes(path: str, export_names: list[str]) -> list[ParsedRoute]:
    """Detect Next.js file-based routes (app-router route handlers + pages/api)."""
    parts = path.split("/")
    stem = parts[-1].rsplit(".", 1)[0]

    if stem == "route" and "app" in parts:
        i = parts.index("app")
        segs = [s for raw in parts[i + 1 : -1] if (s := _next_segment(raw)) is not None]
        route_path = "/" + "/".join(segs)
        verbs = [n for n in export_names if n.upper() in _NEXT_VERBS]
        return [
            ParsedRoute(method=v.upper(), path=route_path, handler=v, framework="nextjs")
            for v in verbs
        ]

    if "pages" in parts:
        i = parts.index("pages")
        tail = parts[i + 1 :]
        if tail and tail[0] == "api":
            dirs = tail[:-1]
            if stem != "index":
                dirs = dirs + [stem]
            segs = [s for raw in dirs if (s := _next_segment(raw)) is not None]
            return [
                ParsedRoute(method="*", path="/" + "/".join(segs), handler="default", framework="nextjs")
            ]

    return []


def _parse_files(
    db, project_id: int, source: Path, file_rows: list[File]
) -> tuple[list[SymbolInfo], dict[int, list[ParsedImport]]]:
    """Parse supported files, persist Symbol rows, and return graph inputs."""
    symbol_infos: list[SymbolInfo] = []
    imports_by_file: dict[int, list[ParsedImport]] = {}

    for file_row in file_rows:
        if not is_supported(file_row.language):
            continue

        abs_path = source / file_row.path
        try:
            text = abs_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        try:
            parsed = parse_source(file_row.path, file_row.language, text)
        except Exception as exc:  # noqa: BLE001 - defensive around parsers
            _add_finding(
                db, project_id, "parse_error", "info",
                {"path": file_row.path, "error": str(exc)[:300]},
            )
            continue

        if parsed is None:
            continue

        pairs: list[tuple[object, Symbol]] = []
        for ps in parsed.symbols:
            symbol = Symbol(
                file_id=file_row.id,
                kind=ps.kind,
                name=ps.name,
                qualified_name=ps.qualified_name,
                start_line=ps.start_line,
                end_line=ps.end_line,
                language=parsed.language,
            )
            db.add(symbol)
            pairs.append((ps, symbol))

        if pairs:
            db.flush()  # assign Symbol.id values

        for ps, symbol in pairs:
            symbol_infos.append(
                SymbolInfo(
                    id=symbol.id,
                    file_id=file_row.id,
                    kind=ps.kind,
                    name=ps.name,
                    qualified_name=ps.qualified_name,
                    bases=ps.bases,
                )
            )

        if parsed.imports:
            imports_by_file[file_row.id] = list(parsed.imports)

        # Routes: parser-detected (FastAPI/Flask/Express) + Next.js file-based.
        handler_ids = {ps.name: sym.id for ps, sym in pairs}
        export_names = [ps.name for ps, _ in pairs if ps.kind == "export"]
        routes = list(parsed.routes) + _nextjs_routes(file_row.path, export_names)
        for r in routes:
            db.add(
                Route(
                    file_id=file_row.id,
                    method=r.method,
                    path=r.path,
                    framework=r.framework,
                    line=r.line or None,
                    handler_symbol_id=handler_ids.get(r.handler) if r.handler else None,
                )
            )

        if parsed.errors:
            _add_finding(
                db, project_id, "parse_error", "info",
                {"path": file_row.path, "errors": parsed.errors[:5]},
            )

    return symbol_infos, imports_by_file


def _persist_edges(db, project_id: int, edges: list[EdgeSpec]) -> None:
    db.add_all(
        Edge(
            project_id=project_id,
            type=e.type,
            source_kind=e.source_kind,
            source_id=e.source_id,
            target_kind=e.target_kind,
            target_id=e.target_id,
            resolved=e.resolved,
            target_hint=e.target_hint,
            confidence=e.confidence,
            provenance=e.provenance,
        )
        for e in edges
    )


def _graph_findings(
    db, project_id: int, file_rows: list[File], edges: list[EdgeSpec], hub_threshold: int
) -> None:
    path_by_id = {f.id: f.path for f in file_rows}
    adjacency = import_adjacency(edges)

    for cycle in find_cycles(adjacency):
        paths = [path_by_id.get(n, str(n)) for n in cycle]
        _add_finding(
            db, project_id, "circular_dependency", "warning",
            {"files": paths, "size": len(paths)},
        )

    for node, fan_in, fan_out in highly_connected(
        adjacency, list(path_by_id), hub_threshold
    ):
        _add_finding(
            db, project_id, "highly_connected", "info",
            {"path": path_by_id.get(node, str(node)), "fan_in": fan_in, "fan_out": fan_out},
        )
