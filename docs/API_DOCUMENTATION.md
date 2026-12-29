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

## Planned endpoints (later phases)

| Phase | Endpoint | Purpose |
|---|---|---|
| 2 | `POST /api/projects` | Create a project (Git URL or ZIP) |
| 2 | `GET /api/projects` / `GET /api/projects/{id}` | List / fetch projects |
| 2 | `DELETE /api/projects/{id}` | Delete a project + all analysis data |
| 2 | `POST /api/projects/{id}/analyze` | Start an analysis run |
| 2 | `GET /api/projects/{id}/status` | Analysis progress |
| 2 | `GET /api/projects/{id}/files` | Repository manifest / tree |
| 3–4 | `GET /api/projects/{id}/symbols` · `/graph` | Symbols and dependency graph |
| 5 | `GET /api/projects/{id}/search` | File/symbol search |
| 6 | `GET /api/projects/{id}/routes` · `/findings` · `/report` | Routes, findings, exports |

These are the planned contract; each is specified and tested as its phase lands.
