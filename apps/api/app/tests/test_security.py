"""Security-focused tests: the file-content reader must contain path traversal.

Intake-level defenses (ZIP traversal/bomb/symlink, Git SSRF) live in
packages/tests/test_intake.py; secret-file skipping is covered end-to-end in
test_projects.py. This file guards the read-side content endpoint.
"""

from __future__ import annotations

from app.core.config import Settings
from app.models import File
from app.services.explore import get_file_content


def _settings(tmp_path) -> Settings:
    return Settings(data_dir=str(tmp_path))


def test_file_content_rejects_relative_traversal(tmp_path) -> None:
    settings = _settings(tmp_path)
    evil = File(id=1, project_id=1, path="../../../../etc/passwd", language="text")
    assert get_file_content(settings, 1, evil, 1_000_000) is None


def test_file_content_rejects_absolute_path(tmp_path) -> None:
    settings = _settings(tmp_path)
    evil = File(id=1, project_id=1, path="C:/Windows/System32/drivers/etc/hosts", language="text")
    assert get_file_content(settings, 1, evil, 1_000_000) is None


def test_file_content_reads_contained_file(tmp_path) -> None:
    settings = _settings(tmp_path)
    from app.core.storage import project_source_dir

    src = project_source_dir(settings, 1)
    src.mkdir(parents=True, exist_ok=True)
    (src / "ok.py").write_text("print(1)\n", encoding="utf-8")

    good = File(id=1, project_id=1, path="ok.py", language="python")
    data = get_file_content(settings, 1, good, 1_000_000)
    assert data is not None
    assert data["content"].strip() == "print(1)"
