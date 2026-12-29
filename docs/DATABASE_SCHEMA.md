# Database Schema

SQLite via SQLAlchemy 2.0. **Alembic migrations are the source of truth**
(`apps/api/alembic/versions`). `init_db()` / `create_all` exist only for local
dev and tests.

## Entities

| Table | Key fields | Purpose |
|---|---|---|
| `projects` | id, name, source_type (`git`/`zip`), source_ref, status, created_at | One analysed repository |
| `analysis_runs` | id, project_id→, status, started_at, finished_at, errors | Processing/progress of one run |
| `files` | id, project_id→, path, language, size, hash (sha-256) | An indexed source file |
| `symbols` | id, file_id→, kind, name, qualified_name, start_line, end_line, language | Class/function/method/import/… |
| `edges` | id, project_id→, type, source_(kind,id), target_(kind,id), confidence, provenance, resolved, target_hint | Typed code relationship |
| `routes` | id, file_id→, method, path, handler_symbol_id→ | Detected API endpoint |
| `findings` | id, project_id→, category, severity, evidence_json | Cycles, unresolved imports, metrics |

`→` marks a foreign key. Deleting a project cascades to all of its runs, files,
symbols, routes, edges and findings.

## Design notes

- **Integer primary keys** are the stable internal IDs.
- **Heterogeneous edge endpoints.** Graph nodes live in different tables (file,
  symbol, route, …), so an edge stores each endpoint as a `(kind, id)` pair rather
  than a single foreign key. This faithfully represents the blueprint's generic
  `source_id`/`target_id` while keeping referential meaning explicit.
- **Unresolved edges** keep `target_id` NULL, set `resolved = false`, and record
  the raw reference (e.g. an unresolved import string) in `target_hint` — the
  pipeline marks uncertainty instead of guessing.
- **Provenance & confidence** on every edge support honest reporting of static
  inference limits.
- Allowed string values (statuses, kinds, edge types, severities) are defined in
  `app/schemas/enums.py` and stored as plain strings (SQLite-friendly).

## Indexes

`project_id` on child tables; `(project_id, path)` and `hash` on files; `name` and
`qualified_name` on symbols; `(source_kind, source_id)`, `(target_kind, target_id)`
and `(project_id, type)` on edges.
