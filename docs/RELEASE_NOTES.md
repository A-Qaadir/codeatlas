# Release notes

## v0.1.0 — first complete release

CodeAtlas turns an unfamiliar repository into an explorable map of its
architecture. Core analysis is deterministic, runs locally, **never executes** the
code it inspects, and works with **no AI provider** configured.

### Highlights

- **Safe repository intake** — import by public HTTPS Git URL or ZIP upload, with
  SSRF, zip-bomb, path-traversal and symlink defenses, secret-file skipping, and
  background analysis jobs with live status.
- **Static analysis** — Python (`ast`) and JS/TS (Tree-sitter) parsers extract
  classes, functions, methods, variables, imports and exports into one normalized
  schema.
- **Dependency graph** — path-based import resolution, containment/inheritance
  edges, circular-dependency detection, and highly-connected ("hub") modules.
- **Interactive explorer** — React Flow dependency graph with cycle/hub
  highlighting, a line-numbered source viewer, per-file symbols and direct/reverse
  dependencies, and file/symbol search.
- **Insights & reports** — API route detection (FastAPI, Flask, Express, Next.js),
  project metrics, and a reproducible analysis report (JSON + downloadable Markdown).
- **Optional AI summary** — off by default; when a provider (Anthropic / OpenAI /
  OpenAI-compatible) and key are configured, a natural-language summary can be
  generated on demand from the deterministic report only.
- **Quality** — backend pytest (62), frontend Vitest (8), a benchmark harness, and
  GitHub Actions CI running tests, a migration check, and a production build.

### Install & run

See the [Quick start](../README.md#quick-start). Requirements: Python 3.12,
Node.js 20+, Git. Nothing in the core requires paid services, a GPU, Docker, or any
AI key.

### Known limitations

- **Languages**: parsing covers Python and JS/TS. Other languages are discovered
  and counted but not parsed into symbols.
- **AI summary** is optional and unverified against a live provider in CI (the HTTP
  layer is unit-tested via a stub, not a real key); default models
  (`claude-haiku-5-5`, `gpt-4.1-mini`) are overridable via `CODEATLAS_AI_MODEL`.
- **Route/framework detection is heuristic** — Express detection is limited to
  router-like objects, and framework labels (e.g. `fastapi` vs Starlette) are
  best-effort.
- **Single-user MVP**: SQLite persistence, no authentication or multi-tenant
  isolation; intended for local/self-hosted use.
- **Frontend tests** cover pure logic (layout, API client); there is no component
  or end-to-end (Playwright) suite yet.
- **Scale**: the source viewer is not virtualized and LIKE search wildcards are not
  escaped; both are fine for typical repositories but not tuned for very large ones.

### Security

Every analyzed repository is treated as untrusted input; see [SECURITY.md](../SECURITY.md).
