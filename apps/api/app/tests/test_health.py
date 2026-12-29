"""Tests for the health endpoint and application wiring."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import __version__
from app.main import app


def test_health_endpoint_reports_ok() -> None:
    # Using TestClient as a context manager runs the lifespan (init_db).
    with TestClient(app) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "ok"
    assert data["version"] == __version__


def test_root_endpoint_lists_links() -> None:
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    data = response.json()
    assert data["health"] == "/api/health"
