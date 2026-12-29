"""Project management and repository intake endpoints."""

from __future__ import annotations

from pathlib import Path

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File as FileUpload,
    Form,
    HTTPException,
    UploadFile,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from analyzer.intake import IntakeError, validate_git_url

from app.core.config import get_settings
from app.core.database import get_db
from app.core.storage import project_dir, remove_project_dir, upload_zip_path
from app.models import File, Project
from fastapi.responses import PlainTextResponse

from app.schemas.code import FileContentRead, SearchResult, SymbolRead
from app.schemas.graph import DependencyRead, FindingRead, GraphRead
from app.schemas.report import Metrics, RouteRead, SummaryRead
from app.schemas.project import (
    FileRead,
    GitImportRequest,
    ProjectDetail,
    ProjectStatusRead,
)
from app.services.explore import get_file_content, list_symbols, search
from app.services.graph import get_dependencies, get_graph, list_findings
from app.services.insights import (
    build_report,
    compute_metrics,
    get_routes,
    render_markdown,
)
from app.services.ai import AIError, ai_enabled, generate_summary
from app.services.analysis import run_analysis
from app.services.projects import (
    detail_payload,
    edge_count,
    file_count,
    finding_count,
    latest_run,
    name_from_git_url,
    route_count,
    symbol_count,
)

router = APIRouter(prefix="/projects", tags=["projects"])

_UPLOAD_CHUNK = 1 << 20  # 1 MiB


def _get_project_or_404(db: Session, project_id: int) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def _get_file_or_404(db: Session, project_id: int, file_id: int) -> File:
    _get_project_or_404(db, project_id)
    file = db.get(File, file_id)
    if file is None or file.project_id != project_id:
        raise HTTPException(status_code=404, detail="File not found")
    return file


@router.get("", response_model=list[ProjectDetail])
def list_projects(db: Session = Depends(get_db)) -> list[dict]:
    projects = db.scalars(select(Project).order_by(Project.created_at.desc())).all()
    return [detail_payload(db, p) for p in projects]


@router.post("/git", response_model=ProjectDetail, status_code=201)
def import_git(
    payload: GitImportRequest,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
) -> dict:
    try:
        url = validate_git_url(payload.url)
    except IntakeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    project = Project(
        name=payload.name or name_from_git_url(url),
        source_type="git",
        source_ref=url,
        status="created",
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    background.add_task(run_analysis, project.id)
    return detail_payload(db, project)


@router.post("/zip", response_model=ProjectDetail, status_code=201)
async def import_zip(
    background: BackgroundTasks,
    name: str | None = Form(default=None),
    file: UploadFile = FileUpload(...),
    db: Session = Depends(get_db),
) -> dict:
    filename = file.filename or ""
    if not filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Expected a .zip archive")

    settings = get_settings()
    project = Project(
        name=name or Path(filename).stem or "repository",
        source_type="zip",
        source_ref=filename,
        status="created",
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    pdir = project_dir(settings, project.id)
    pdir.mkdir(parents=True, exist_ok=True)
    zip_path = upload_zip_path(settings, project.id)

    size = 0
    try:
        with zip_path.open("wb") as out:
            while chunk := await file.read(_UPLOAD_CHUNK):
                size += len(chunk)
                if size > settings.max_archive_bytes:
                    raise HTTPException(
                        status_code=413, detail="Archive exceeds the size limit"
                    )
                out.write(chunk)
    except HTTPException:
        remove_project_dir(settings, project.id)
        db.delete(project)
        db.commit()
        raise

    background.add_task(run_analysis, project.id)
    return detail_payload(db, project)


@router.get("/{project_id}", response_model=ProjectDetail)
def get_project(project_id: int, db: Session = Depends(get_db)) -> dict:
    project = _get_project_or_404(db, project_id)
    return detail_payload(db, project)


@router.get("/{project_id}/status", response_model=ProjectStatusRead)
def get_status(project_id: int, db: Session = Depends(get_db)) -> ProjectStatusRead:
    project = _get_project_or_404(db, project_id)
    return ProjectStatusRead(
        project_id=project.id,
        status=project.status,
        file_count=file_count(db, project.id),
        symbol_count=symbol_count(db, project.id),
        edge_count=edge_count(db, project.id),
        route_count=route_count(db, project.id),
        finding_count=finding_count(db, project.id),
        latest_run=latest_run(db, project.id),
    )


@router.get("/{project_id}/files", response_model=list[FileRead])
def list_files(project_id: int, db: Session = Depends(get_db)) -> list[File]:
    _get_project_or_404(db, project_id)
    return list(
        db.scalars(
            select(File).where(File.project_id == project_id).order_by(File.path)
        ).all()
    )


@router.get("/{project_id}/graph", response_model=GraphRead)
def project_graph(project_id: int, db: Session = Depends(get_db)) -> dict:
    _get_project_or_404(db, project_id)
    return get_graph(db, project_id)


@router.get("/{project_id}/files/{file_id}/dependencies", response_model=DependencyRead)
def file_dependencies(
    project_id: int, file_id: int, db: Session = Depends(get_db)
) -> dict:
    _get_file_or_404(db, project_id, file_id)
    return get_dependencies(db, project_id, file_id)


@router.get("/{project_id}/files/{file_id}/content", response_model=FileContentRead)
def file_content(
    project_id: int, file_id: int, db: Session = Depends(get_db)
) -> dict:
    file = _get_file_or_404(db, project_id, file_id)
    settings = get_settings()
    data = get_file_content(settings, project_id, file, settings.max_file_bytes)
    if data is None:
        raise HTTPException(status_code=404, detail="File content unavailable")
    return data


@router.get("/{project_id}/symbols", response_model=list[SymbolRead])
def project_symbols(
    project_id: int,
    file_id: int | None = None,
    kind: str | None = None,
    db: Session = Depends(get_db),
) -> list[dict]:
    _get_project_or_404(db, project_id)
    return list_symbols(db, project_id, file_id=file_id, kind=kind)


@router.get("/{project_id}/search", response_model=SearchResult)
def project_search(
    project_id: int, q: str, db: Session = Depends(get_db)
) -> dict:
    _get_project_or_404(db, project_id)
    return search(db, project_id, q)


@router.get("/{project_id}/findings", response_model=list[FindingRead])
def project_findings(project_id: int, db: Session = Depends(get_db)) -> list[dict]:
    _get_project_or_404(db, project_id)
    return list_findings(db, project_id)


@router.get("/{project_id}/metrics", response_model=Metrics)
def project_metrics(project_id: int, db: Session = Depends(get_db)) -> dict:
    _get_project_or_404(db, project_id)
    return compute_metrics(db, project_id)


@router.get("/{project_id}/routes", response_model=list[RouteRead])
def project_routes(project_id: int, db: Session = Depends(get_db)) -> list[dict]:
    _get_project_or_404(db, project_id)
    return get_routes(db, project_id)


@router.get("/{project_id}/report")
def project_report(
    project_id: int, format: str = "json", db: Session = Depends(get_db)
):
    project = _get_project_or_404(db, project_id)
    report = build_report(db, project)
    if format == "md":
        filename = f"{project.name}-report.md".replace("/", "_")
        return PlainTextResponse(
            render_markdown(report),
            media_type="text/markdown",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    return report


@router.get("/{project_id}/summary", response_model=SummaryRead)
def project_summary(project_id: int, db: Session = Depends(get_db)) -> SummaryRead:
    """Natural-language summary. Returns ``enabled=False`` when AI is not configured.

    When enabled, this calls the user-configured AI provider on their account, so it
    may incur cost — it is generated on demand, never automatically.
    """
    project = _get_project_or_404(db, project_id)
    settings = get_settings()
    if not ai_enabled(settings):
        return SummaryRead(enabled=False)
    report = build_report(db, project)
    try:
        summary = generate_summary(settings, report)
    except AIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return SummaryRead(enabled=True, provider=settings.ai_provider, summary=summary)


@router.post("/{project_id}/reanalyze", response_model=ProjectDetail)
def reanalyze(
    project_id: int,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
) -> dict:
    project = _get_project_or_404(db, project_id)
    project.status = "created"
    db.commit()
    background.add_task(run_analysis, project.id)
    return detail_payload(db, project)


@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: int, db: Session = Depends(get_db)) -> None:
    project = _get_project_or_404(db, project_id)
    settings = get_settings()
    db.delete(project)  # cascades to runs, files, symbols, routes, edges, findings
    db.commit()
    remove_project_dir(settings, project_id)
