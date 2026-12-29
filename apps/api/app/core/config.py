"""Application configuration.

All settings are read from environment variables (prefixed ``CODEATLAS_``) or an
optional ``.env`` file. Nothing here is secret by default; optional AI provider
keys, when set, stay server-side and are never returned to the browser.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="CODEATLAS_",
        extra="ignore",
    )

    # --- General -----------------------------------------------------------
    app_name: str = "CodeAtlas API"
    environment: str = "development"

    # --- Persistence -------------------------------------------------------
    # SQLite for the single-user MVP. PostgreSQL can be swapped in later by
    # pointing this at a postgresql+psycopg URL.
    database_url: str = "sqlite:///./codeatlas.db"

    # Where cloned/extracted repositories are stored (gitignored).
    data_dir: str = "./data"

    # --- CORS --------------------------------------------------------------
    frontend_origin: str = "http://localhost:3000"

    # --- Analysis safety limits (enforced from phase 2 onward) -------------
    max_archive_bytes: int = 100_000_000      # 100 MB compressed upload cap
    max_uncompressed_bytes: int = 500_000_000  # zip-bomb guard
    max_file_bytes: int = 2_000_000           # skip files larger than 2 MB
    max_total_source_bytes: int = 200_000_000
    max_file_count: int = 50_000
    analysis_timeout_seconds: int = 600
    git_clone_timeout_seconds: int = 300

    # A file whose (fan_in + fan_out) in the import graph is >= this is flagged
    # as a highly-connected module.
    hub_degree_threshold: int = 8

    # --- Optional AI (never required for core features) --------------------
    # The whole platform works with no AI configured. When a provider AND an
    # api key are both set, the project summary endpoint becomes available;
    # otherwise it reports that AI is disabled. Keys stay server-side.
    ai_provider: str | None = None            # "anthropic" | "openai" | "openai-compatible"
    ai_api_key: str | None = None             # user-supplied; stays server-side
    ai_model: str | None = None               # optional; sensible default per provider
    ai_base_url: str | None = None            # for "openai-compatible" gateways
    ai_timeout_seconds: int = 30


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
