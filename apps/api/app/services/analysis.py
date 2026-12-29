"""Background analysis job: intake, discover and parse a repository.

Runs outside the request lifecycle (FastAPI background task) with its own
database session. Phases 2-3: intake + discovery + symbol/import extraction.
Import and inheritance edges are stored unresolved here; resolving them to
concrete targets is the graph phase.
"""

from __future__ import annotations

import datetime as dt
import json
import shutil
from pathlib import Path

from analyzer.discovery import DiscoveryLimits, discover
from analyzer.intake import IntakeError, ZipLimits, clone_repository, safe_extract_zip
from parsers.base import is_supported
from parsers.registry import parse_source

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.storage import project_source_dir, upload_zip_path
from app.models import AnalysisRun, Edge, File, Finding, Project, Symbol


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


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

        # --- Parsing: extract symbols and relationships (phase 3) ----------
        for file_row in file_rows:
            if not is_supported(file_row.language):
                continue
            _parse_file_into_db(db, project_id, source, file_row)

        for secret_path in result.skipped_secrets:
            db.add(
                Finding(
                    project_id=project_id,
                    category="secret",
                    severity="warning",
                    evidence_json=json.dumps(
                        {"path": secret_path, "reason": "likely secret; not indexed"}
                    ),
                )
            )

        if result.truncated:
            db.add(
                Finding(
                    project_id=project_id,
                    category="limit",
                    severity="info",
                    evidence_json=json.dumps({"notes": result.notes}),
                )
            )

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


def _parse_file_into_db(db, project_id: int, source_dir: Path, file_row: File) -> None:
    """Parse one file and persist its symbols and (unresolved) edges.

    Never raises: parse failures are recorded as findings so one bad file does
    not abort the whole analysis.
    """
    abs_path = source_dir / file_row.path
    try:
        text = abs_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return

    try:
        parsed = parse_source(file_row.path, file_row.language, text)
    except Exception as exc:  # noqa: BLE001 - defensive around third-party parsers
        db.add(
            Finding(
                project_id=project_id,
                category="parse_error",
                severity="info",
                evidence_json=json.dumps(
                    {"path": file_row.path, "error": str(exc)[:300]}
                ),
            )
        )
        return

    if parsed is None:
        return

    # Persist symbols; keep (parsed, orm) pairs to attach inheritance edges.
    pairs = []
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
        db.flush()  # assign Symbol.id values for inheritance edges

    provenance = f"parser:{parsed.language}"

    # IMPORTS edges (file -> module), unresolved; resolution is the graph phase.
    for imp in parsed.imports:
        db.add(
            Edge(
                project_id=project_id,
                type="IMPORTS",
                source_kind="file",
                source_id=file_row.id,
                target_kind=None,
                target_id=None,
                confidence=1.0,
                provenance=provenance,
                resolved=False,
                target_hint=imp.module,
            )
        )

    # INHERITS edges (class symbol -> base name), unresolved.
    for ps, symbol in pairs:
        if ps.kind == "class" and ps.bases:
            for base in ps.bases:
                db.add(
                    Edge(
                        project_id=project_id,
                        type="INHERITS",
                        source_kind="symbol",
                        source_id=symbol.id,
                        target_kind=None,
                        target_id=None,
                        confidence=0.9,
                        provenance=provenance,
                        resolved=False,
                        target_hint=base,
                    )
                )

    if parsed.errors:
        db.add(
            Finding(
                project_id=project_id,
                category="parse_error",
                severity="info",
                evidence_json=json.dumps(
                    {"path": file_row.path, "errors": parsed.errors[:5]}
                ),
            )
        )
