# System Architecture

CodeAtlas is a modular monorepo. Responsibilities are separated so the analysis
core can be tested without a server or browser.

## Layers

```
Web UI (Next.js + TS + Tailwind + React Flow)
      │  REST (typed client, OpenAPI)
API layer (FastAPI + Pydantic)
      │
  ┌───┴───────────────┬───────────────────┐
Intake            Analyzer            Query services
(Git/ZIP,         (parsers →          (search, reverse
 safe checks)      graph builder)      deps, impact)
      │                │                   │
      └──────── Persistence (SQLAlchemy → SQLite) ───────┘
                       │
             Optional AI adapter (bring-your-own key)
```

## Components

- **apps/web** — Next.js App Router frontend. Dark-first developer UI. Talks to the
  API through `src/lib/api.ts` (`NEXT_PUBLIC_API_URL`).
- **apps/api** — FastAPI application. `app/api` routers, `app/core` (config,
  database), `app/models` (ORM), `app/schemas` (Pydantic + enums), `app/services`
  (orchestration, added per phase).
- **packages/** — framework-agnostic analysis core:
  - `parsers/` — Tree-sitter adapters + Python `ast`, normalising output to one
    internal schema.
  - `analyzer/` — pipeline orchestration (intake → discovery → parse → graph).
  - `graph/` — edge construction, cycle detection, reverse dependencies, queries.
  - `schemas/` — shared normalized node/edge contracts.
- **Persistence** — SQLite via SQLAlchemy 2.0; Alembic migrations are the schema
  source of truth. PostgreSQL can be adopted later by changing `CODEATLAS_DATABASE_URL`.

## Principles

1. Separate ingestion, parsing, graph construction, querying and presentation.
2. Treat all repository contents as untrusted data; never execute them.
3. Keep analysis deterministic and testable.
4. AI is an optional adapter, not a dependency.
5. Long analyses run as background jobs with progress and cancellation
   (in-process worker first; no Redis in the MVP).

## Phase 1 state

Frontend, backend, database, migrations and the `/api/health` contract are wired
and verified end-to-end. The analysis packages are scaffolded and filled in from
phase 3 onward.
