"""Filesystem layout for stored repository sources (gitignored ``data/``)."""

from __future__ import annotations

import shutil
from pathlib import Path

from app.core.config import Settings


def project_dir(settings: Settings, project_id: int) -> Path:
    return Path(settings.data_dir).resolve() / "projects" / str(project_id)


def project_source_dir(settings: Settings, project_id: int) -> Path:
    return project_dir(settings, project_id) / "source"


def upload_zip_path(settings: Settings, project_id: int) -> Path:
    return project_dir(settings, project_id) / "upload.zip"


def remove_project_dir(settings: Settings, project_id: int) -> None:
    shutil.rmtree(project_dir(settings, project_id), ignore_errors=True)
