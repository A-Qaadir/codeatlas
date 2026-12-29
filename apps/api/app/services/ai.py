"""Optional AI provider adapter.

The entire platform works with **no** AI configured — this module only adds a
natural-language project summary on top of the deterministic analysis. AI is
enabled only when both ``ai_provider`` and ``ai_api_key`` are set; otherwise
``ai_enabled`` is False and callers report that AI is disabled.

Only the deterministic Markdown report (metrics, routes, cycles, hotspots) is sent
to the provider — never raw source code, and secret files are never indexed in the
first place. The user supplies their own key and provider, so the call happens on
their account and at their choice.
"""

from __future__ import annotations

from app.core.config import Settings
from app.services.insights import render_markdown

# Default model per provider; overridable via ``ai_model``. Cost-conscious
# defaults (the summary is optional); callers can point at a larger model.
_DEFAULT_MODELS = {
    "anthropic": "claude-haiku-5-5",
    "openai": "gpt-4.1-mini",
    "openai-compatible": "gpt-4.1-mini",
}

_SYSTEM = (
    "You are a senior software architect. Given a factual analysis report of a "
    "codebase, write a concise architecture overview (120-200 words). Cover the "
    "main languages, how the code is structured, notable API surface, and any risks "
    "such as circular dependencies or heavily-coupled hotspots. Use only the facts "
    "in the report; do not invent file names, routes, or features. Plain prose, no "
    "preamble."
)


class AIError(Exception):
    """Raised when an AI summary is requested but cannot be produced."""


def ai_enabled(settings: Settings) -> bool:
    """True only when a provider and an API key are both configured."""
    return bool(settings.ai_provider and settings.ai_api_key)


def build_summary_prompt(report: dict) -> str:
    """Compose the user prompt from the deterministic report (pure, testable)."""
    return (
        "Summarize the architecture of this project based on the analysis report "
        "below.\n\n"
        + render_markdown(report)
    )


def generate_summary(settings: Settings, report: dict) -> str:
    """Generate a natural-language summary via the configured provider.

    Raises AIError if AI is not configured or the provider call fails.
    """
    if not ai_enabled(settings):
        raise AIError("AI is not configured")

    provider = (settings.ai_provider or "").lower()
    prompt = build_summary_prompt(report)
    model = settings.ai_model or _DEFAULT_MODELS.get(provider)
    if model is None:
        raise AIError(f"Unknown AI provider: {settings.ai_provider!r}")

    if provider == "anthropic":
        return _call_anthropic(settings, model, prompt)
    if provider in ("openai", "openai-compatible"):
        return _call_openai(settings, model, prompt)
    raise AIError(f"Unknown AI provider: {settings.ai_provider!r}")


def _http_post(url: str, headers: dict, json_body: dict, timeout: int) -> dict:
    # Imported lazily so the dependency is only needed when AI is actually used.
    import httpx

    try:
        resp = httpx.post(url, headers=headers, json=json_body, timeout=timeout)
        resp.raise_for_status()
        return resp.json()
    except httpx.HTTPStatusError as exc:  # pragma: no cover - network path
        raise AIError(
            f"AI provider returned {exc.response.status_code}"
        ) from exc
    except httpx.HTTPError as exc:  # pragma: no cover - network path
        raise AIError(f"AI provider request failed: {exc}") from exc


def _call_anthropic(settings: Settings, model: str, prompt: str) -> str:  # pragma: no cover - network path
    data = _http_post(
        "https://api.anthropic.com/v1/messages",
        headers={
            # api.anthropic.com accepts x-api-key (REST) and the SDK uses
            # Authorization: Bearer — send both so either path works.
            "x-api-key": settings.ai_api_key or "",
            "authorization": f"Bearer {settings.ai_api_key or ''}",
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        json_body={
            "model": model,
            "max_tokens": 1024,
            "system": _SYSTEM,
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=settings.ai_timeout_seconds,
    )
    blocks = data.get("content") or []
    text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
    if not text.strip():
        raise AIError("AI provider returned an empty response")
    return text.strip()


def _call_openai(settings: Settings, model: str, prompt: str) -> str:  # pragma: no cover - network path
    base = (settings.ai_base_url or "https://api.openai.com/v1").rstrip("/")
    data = _http_post(
        f"{base}/chat/completions",
        headers={
            "Authorization": f"Bearer {settings.ai_api_key or ''}",
            "content-type": "application/json",
        },
        json_body={
            "model": model,
            "messages": [
                {"role": "system", "content": _SYSTEM},
                {"role": "user", "content": prompt},
            ],
        },
        timeout=settings.ai_timeout_seconds,
    )
    choices = data.get("choices") or []
    if not choices:
        raise AIError("AI provider returned no choices")
    text = (choices[0].get("message") or {}).get("content", "")
    if not text.strip():
        raise AIError("AI provider returned an empty response")
    return text.strip()
