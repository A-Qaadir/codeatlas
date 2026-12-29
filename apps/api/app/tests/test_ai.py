"""Tests for the optional AI adapter.

The core must work with no AI configured, so these verify the disabled path and the
provider-response parsing without ever making a network call.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import app
from app.services import ai


def _report() -> dict:
    return {
        "project": {
            "id": 1,
            "name": "demo",
            "source_type": "zip",
            "source_ref": "demo.zip",
            "analyzed_at": "2026-01-01T00:00:00",
        },
        "metrics": {
            "files": {
                "total": 2,
                "total_bytes": 100,
                "by_language": [{"language": "python", "count": 2, "bytes": 100}],
            },
            "symbols": {"total": 3, "by_kind": {"function": 3}},
            "edges": {
                "total": 1,
                "by_type": {"IMPORTS": 1},
                "imports_resolved": 1,
                "imports_unresolved": 0,
            },
            "routes": {"total": 1, "by_method": {"GET": 1}},
            "findings": {},
        },
        "routes": [
            {
                "id": 1,
                "method": "GET",
                "path": "/health",
                "framework": "fastapi",
                "line": 1,
                "file": "api/main.py",
                "handler": "health",
            }
        ],
        "findings": [],
        "cycles": [],
        "hotspots": [],
    }


def test_ai_disabled_by_default() -> None:
    assert ai.ai_enabled(Settings(ai_provider=None, ai_api_key=None)) is False
    assert ai.ai_enabled(Settings(ai_provider="anthropic", ai_api_key=None)) is False
    assert ai.ai_enabled(Settings(ai_provider=None, ai_api_key="k")) is False


def test_ai_enabled_when_both_set() -> None:
    assert ai.ai_enabled(Settings(ai_provider="anthropic", ai_api_key="k")) is True


def test_build_summary_prompt_contains_report_facts() -> None:
    prompt = ai.build_summary_prompt(_report())
    assert "demo" in prompt
    assert "/health" in prompt
    assert "python" in prompt


def test_generate_summary_raises_when_disabled() -> None:
    with pytest.raises(ai.AIError):
        ai.generate_summary(Settings(), _report())


def test_generate_summary_unknown_provider() -> None:
    settings = Settings(ai_provider="mystery", ai_api_key="k")
    with pytest.raises(ai.AIError):
        ai.generate_summary(settings, _report())


def test_generate_summary_anthropic_parses_response(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict = {}

    def fake_post(url, headers, json_body, timeout):
        captured["url"] = url
        captured["headers"] = headers
        return {"content": [{"type": "text", "text": "A tidy FastAPI service."}]}

    monkeypatch.setattr(ai, "_http_post", fake_post)
    out = ai.generate_summary(Settings(ai_provider="anthropic", ai_api_key="k"), _report())
    assert out == "A tidy FastAPI service."
    assert captured["url"].endswith("/v1/messages")
    # Both auth headers are sent so either REST (x-api-key) or SDK (Bearer) works.
    assert captured["headers"]["x-api-key"] == "k"
    assert captured["headers"]["authorization"] == "Bearer k"


def test_generate_summary_openai_parses_response(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_post(url, headers, json_body, timeout):
        assert url.endswith("/chat/completions")
        assert headers["Authorization"] == "Bearer k"
        return {"choices": [{"message": {"content": "An Express API."}}]}

    monkeypatch.setattr(ai, "_http_post", fake_post)
    out = ai.generate_summary(Settings(ai_provider="openai", ai_api_key="k"), _report())
    assert out == "An Express API."


def test_generate_summary_empty_response_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai, "_http_post", lambda *a, **k: {"content": []})
    with pytest.raises(ai.AIError):
        ai.generate_summary(Settings(ai_provider="anthropic", ai_api_key="k"), _report())


def test_summary_endpoint_reports_disabled() -> None:
    # Default settings have no AI provider, so the endpoint reports disabled (200).
    archive_project = _make_project()
    with TestClient(app) as client:
        resp = client.get(f"/api/projects/{archive_project}/summary")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body == {"enabled": False, "provider": None, "summary": None}


def _make_project() -> int:
    import io
    import zipfile

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("a.py", "def f():\n    return 1\n")
    with TestClient(app) as client:
        resp = client.post(
            "/api/projects/zip",
            files={"file": ("x.zip", buf.getvalue(), "application/zip")},
        )
        return resp.json()["id"]
