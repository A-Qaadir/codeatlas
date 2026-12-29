"""Background analysis job: intake a repository and discover its files.

Runs outside the request lifecycle (FastAPI background task) with its own
database session. Phase 2 performs intake + discovery; parsing and graph
construction are added in later phases.
"""

from __future__ import annotations

import datetime as dt
import json
import shutil

from analyzer.discovery import DiscoveryLimits, discover
from analyzer.intake import IntakeError, ZipLimits, clone_repository, safe_extract_zip

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.storage import project_source_dir, upload_zip_path
from app.models import AnalysisRun, File, Finding, Project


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

        for f in result.files:
            db.add(
                File(
                    project_id=project_id,
                    path=f.path,
                    language=f.language,
                    size=f.size,
                    hash=f.sha256,
                )
            )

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
