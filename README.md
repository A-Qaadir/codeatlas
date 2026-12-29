# CodeAtlas

[![CI](https://github.com/A-Qaadir/codeatlas/actions/workflows/ci.yml/badge.svg)](https://github.com/A-Qaadir/codeatlas/actions/workflows/ci.yml)

**Intelligent Codebase Analysis Platform** — turn an unfamiliar repository into an
explorable map of its architecture. CodeAtlas safely indexes source code, extracts
files, symbols, imports and relationships, and presents them as searchable views
and an interactive dependency graph.

> Core analysis is deterministic and runs locally. It **never executes** the code it
> inspects, and it works with **no AI provider** configured. Optional AI can later
> explain already-extracted facts, with citations to source locations.

---

## Monorepo layout

```
codeatlas/
├─ apps/
│  ├─ web/     # Next.js + TypeScript + Tailwind frontend
│  └─ api/     # FastAPI + SQLAlchemy backend
├─ packages/   # language-neutral analysis core (analyzer, parsers, graph, schemas)
├─ tests/      # fixtures, integration, e2e
├─ docs/       # architecture, decisions (ADRs), api, research
└─ scripts/    # benchmark + dev helpers
```

See [docs/SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md) for the design,
[docs/IMPLEMENTATION_ROADMAP.md](docs/IMPLEMENTATION_ROADMAP.md) for the 8-phase plan,
and the [IEEE paper](docs/paper/codeatlas.pdf) ([LaTeX source](docs/paper/codeatlas.tex))
for the design rationale and how CodeAtlas differs from prior tools.

## Screenshots

![Dashboard — live backend connection and imported projects](docs/images/dashboard.jpg)

| Project overview | Dependency explorer |
| --- | --- |
| ![Project overview — metrics, languages, routes](docs/images/overview.jpg) | ![Dependency explorer — cycle highlighting, source + symbols](docs/images/explorer.jpg) |

*(Analyzing the bundled [example project](examples/sample-project): three languages,
eight routes across FastAPI/Express/Next.js, and a detected circular dependency.)*

## Requirements

- **Python 3.12** (3.13+ not yet verified against the tree-sitter wheels)
- **Node.js 20+** and npm
- **Git**

## Quick start

### 1. Backend (FastAPI)

```powershell
cd apps/api
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e ..\..\packages   # the analysis core (discovery, parsers, graph)
alembic upgrade head            # create the SQLite schema
uvicorn app.main:app --reload --port 8000
```

- API root: <http://localhost:8000/>
- Interactive docs (Swagger): <http://localhost:8000/docs>
- Health check: <http://localhost:8000/api/health>

Run the backend tests:

```powershell
cd apps/api
.\.venv\Scripts\python.exe -m pytest
```

### 2. Frontend (Next.js)

```powershell
cd apps/web
npm install
copy .env.local.example .env.local   # points the UI at the backend
npm run dev
```

Open <http://localhost:3000>. The dashboard shows a live **Backend connection**
card that confirms the frontend can reach the API end-to-end.

## Usage

From the dashboard, click **Add repository** and either paste a **public HTTPS Git
URL** or upload a **ZIP** archive. CodeAtlas validates the input, safely extracts
and discovers the files (excluding dependencies, build output, binaries, minified
assets and likely secrets), and shows the repository's file tree, language mix and
findings. It never executes the imported code.

New here? Import the bundled [`examples/sample-project`](examples/sample-project)
(zip it and upload) to see routes, metrics and a circular dependency end-to-end, or
point the Git importer at this repository to watch CodeAtlas analyze itself.

## Status

- **Phase 1 — Foundation (complete):** monorepo, Next.js + FastAPI, SQLite +
  SQLAlchemy models, Alembic migrations, `/api/health`, FE↔BE wiring.
- **Phase 2 — Repository intake (complete):** project CRUD, safe Git-HTTPS + ZIP
  import (SSRF / zip-bomb / path-traversal defenses), file discovery + manifest,
  background analysis jobs with status, and the import/overview/explorer UI.
- **Phase 3 — Static analysis (complete):** Python (`ast`) and JS/TS (Tree-sitter)
  parsers extracting classes, functions, methods, variables, imports and exports
  into one normalized schema; symbol and relationship counts shown in the UI.
- **Phase 4 — Graph engine (complete):** path-based import resolution (Python
  relative/absolute, JS/TS relative with extension + index), containment and
  inheritance edges, circular-dependency detection, highly-connected modules,
  and graph / dependency / findings query endpoints with a findings panel in the UI.
- **Phase 5 — Frontend integration (complete):** an interactive dependency-graph
  explorer (React Flow) with cycle/hub highlighting, a line-numbered source viewer,
  per-file symbol detail and direct/reverse dependencies, and file/symbol search —
  click a graph node (or a search result) to jump to its source and symbols.
  Backed by new source-content, symbol-listing and search endpoints.
- **Phase 6 — Advanced insights (complete):** API route detection (FastAPI, Flask,
  Express, Next.js app/pages routers), project metrics (languages, symbol kinds,
  edge/import stats, route methods), and a reproducible analysis **report** export
  (JSON + downloadable Markdown). Routes + metrics surface on the overview.
- **Phase 7 — Testing + optional AI (complete):** expanded test suites (security
  tests for the file-content traversal guard and ZIP symlink skipping; frontend
  Vitest unit tests for the graph layout and API client), a `scripts/benchmark.py`
  performance harness, and an **optional** AI summary adapter (Anthropic / OpenAI /
  OpenAI-compatible). AI is off by default — the whole product works with no AI
  configured, and the summary endpoint reports `enabled: false` until a provider
  and key are set. Only the deterministic report is ever sent to the provider.
- **Phase 8 — Release (complete):** GitHub Actions CI (backend pytest + migration
  check, frontend Vitest + production build), a bundled example project, real
  screenshots, this getting-started guide, and [release notes](docs/RELEASE_NOTES.md).

The [roadmap](docs/IMPLEMENTATION_ROADMAP.md) and
[development log](docs/DEVELOPMENT_LOG.md) track the full history.

## Security

CodeAtlas treats every analysed repository as untrusted input. See
[SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE) © 2026 Abdul Qaadir Shaikh.
