"""Test configuration: isolate the database and data dir before the app loads."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

_tmp = Path(tempfile.mkdtemp(prefix="codeatlas-test-")).as_posix()

# Must be set before app.core.config / app.main are imported.
os.environ.setdefault("CODEATLAS_DATABASE_URL", f"sqlite:///{_tmp}/test.db")
os.environ.setdefault("CODEATLAS_DATA_DIR", f"{_tmp}/data")
