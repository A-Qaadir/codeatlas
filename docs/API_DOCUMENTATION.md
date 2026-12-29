# API Documentation

FastAPI serves interactive docs at `/docs` (Swagger) and `/redoc`. The OpenAPI
schema is at `/openapi.json` and is the source for the frontend's typed client.

Base URL (dev): `http://localhost:8000`. All feature endpoints are under `/api`.

## Endpoints

### `GET /`
Service metadata and useful links.

```json
{ "name": "CodeAtlas API", "version": "0.1.0", "docs": "/docs", "health": "/api/health" }
```

### `GET /api/health`
Liveness + database connectivity probe (used by the dashboard).

```json
{ "status": "ok", "app": "CodeAtlas API", "environment": "development",
  "version": "0.1.0", "database": "ok" }
```

## Projects & intake (phase 2 — implemented)

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/projects` | List projects (newest first) with status + counts |
| `POST` | `/api/projects/git` | Import a public HTTPS Git URL `{url, name?}` (400 if unsafe) |
| `POST` | `/api/projects/zip` | Import a ZIP (multipart `file`, `name?`; 413 if too large) |
| `GET` | `/api/projects/{id}` | Project detail (status, file/finding counts, latest run) |
| `GET` | `/api/projects/{id}/status` | Analysis status + latest run |
| `GET` | `/api/projects/{id}/files` | Discovered file manifest |
| `POST` | `/api/projects/{id}/reanalyze` | Re-run analysis |
| `DELETE` | `/api/projects/{id}` | Delete project + all analysis data (and stored source) |

## Graph queries (phase 4 — implemented)

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/projects/{id}/graph` | File nodes + resolved internal IMPORTS edges `{source, target}` |
| `GET` | `/api/projects/{id}/files/{file_id}/dependencies` | Direct `dependencies`, `dependents` (reverse deps), and `external` specifiers |
| `GET` | `/api/projects/{id}/findings` | Findings: circular dependencies, highly-connected modules, skipped secrets, parse issues, limits |

## Source, symbols & search (phase 5 — implemented)

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/projects/{id}/files/{file_id}/content` | Stored source text (size-capped, traversal-guarded) + line count |
| `GET` | `/api/projects/{id}/symbols?file_id=&kind=` | Symbols (optionally filtered by file or kind), each with its file path |
| `GET` | `/api/projects/{id}/search?q=` | Case-insensitive file-path and symbol-name matches |

## Insights & reports (phase 6 — implemented)

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/projects/{id}/routes` | Detected API routes (method, path, framework, file, handler) |
| `GET` | `/api/projects/{id}/metrics` | Counts by language, symbol kind, edge type, route method, finding category |
| `GET` | `/api/projects/{id}/report?format=json\|md` | Reproducible analysis report; `md` downloads as a Markdown file |
| `GET` | `/api/projects/{id}/summary` | **Optional** AI summary. Returns `{enabled:false}` when no AI provider is configured; otherwise generates on demand from the report |

Import endpoints create the project and schedule a background analysis job
(intake → discovery → parsing). Clients poll `/status` until `status` is
`completed` or `failed`. Project detail and status include `file_count`,
`symbol_count`, `edge_count` and `finding_count`.

## Optional AI

The AI summary is strictly optional. Set `CODEATLAS_AI_PROVIDER`
(`anthropic` | `openai` | `openai-compatible`) and `CODEATLAS_AI_API_KEY` to enable
it; the key stays server-side and is never returned to the browser. Only the
deterministic analysis report (metrics, routes, cycles, hotspots) is sent to the
provider — never raw source code, and secret files are never indexed. The summary
is generated on demand, so it only incurs provider cost when explicitly requested.

The full API is now implemented; phase 8 covers release packaging only (no new
endpoints).
