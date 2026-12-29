# ADR 0001: Foundational stack and project structure

- **Status:** Accepted
- **Date:** 2026-12-29

## Context

CodeAtlas is a solo, ~8-week, zero-cost static-analysis platform targeting a
16 GB Windows laptop with no GPU. It must safely analyse untrusted repositories,
work without any AI provider, and be demonstrable as a final-year project. The
blueprint prescribes a recommended stack and a monorepo layout.

## Decision

- **Monorepo** (`apps/web`, `apps/api`, `packages/*`, `tests`, `docs`, `scripts`)
  so the frontend, API and analysis contracts evolve together while staying
  separated in code.
- **Frontend:** Next.js (App Router) + TypeScript + Tailwind + React Flow; dark-first.
- **Backend:** FastAPI + Pydantic; **Python 3.12** (not 3.15) for reliable
  pre-built tree-sitter wheels on Windows — avoids requiring a C toolchain.
- **Persistence:** SQLite + SQLAlchemy 2.0, with **Alembic migrations as the schema
  source of truth**. PostgreSQL is a later swap via `CODEATLAS_DATABASE_URL`.
- **Analysis core** lives in framework-agnostic `packages/` so it is testable
  without a server.
- **Jobs:** in-process worker first; **no Redis/Docker services** in the MVP.
- **AI:** optional provider adapter; never a dependency of the core pipeline.

## Schema note

Graph edges connect heterogeneous nodes (file, symbol, route, …). We store each
endpoint as a `(kind, id)` pair rather than a single typed foreign key, and keep
unresolved edges explicit (`resolved=false`, `target_hint`). This realises the
blueprint's generic `source_id`/`target_id` while preserving referential meaning
and honesty about uncertainty.

## Consequences

- Pre-built wheels keep setup friction low on the target hardware.
- The analysis core can be unit-tested against fixtures independently of FastAPI.
- Edge endpoints are not enforced by database-level FKs; application code and tests
  are responsible for their integrity (documented in DATABASE_SCHEMA.md).
- Revisit PostgreSQL and an out-of-process job queue only if multi-user hosting
  becomes a real requirement.
