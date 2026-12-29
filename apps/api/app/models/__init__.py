"""ORM models for CodeAtlas.

Importing this package registers every table on ``Base.metadata`` so that both
Alembic autogeneration and ``create_all`` can see the full schema.
"""

from app.models.models import (
    AnalysisRun,
    Edge,
    File,
    Finding,
    Project,
    Route,
    Symbol,
)

__all__ = [
    "Project",
    "AnalysisRun",
    "File",
    "Symbol",
    "Edge",
    "Route",
    "Finding",
]
