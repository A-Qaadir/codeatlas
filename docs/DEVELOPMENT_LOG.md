# Development Log

Newest first. One entry per milestone or notable decision.

## 2026-12-29 — Phase 8: Release (complete)

**CI.** `.github/workflows/ci.yml` runs on push/PR to `main`: a backend job
(Python 3.12 → install deps + editable core, `alembic upgrade head` as a migration
smoke test, `pytest`) and a frontend job (Node 20 → `npm ci`, `npm run test`,
`npm run build`). A CI badge was added to the README.

**Demo + screenshots.** Added `examples/sample-project` — a small, intentionally
non-runnable repo spanning Python/JS/TS with FastAPI, Express and Next.js routes and
a deliberate `services ↔ models` circular dependency. Imported it end-to-end to
verify (7 files, 19 symbols, 8 routes, 1 circular-dependency finding) and captured
real screenshots of the overview and explorer into `docs/images/`, embedded in the
README.

**Release docs.** `docs/RELEASE_NOTES.md` (v0.1.0) summarizes features, install/run,
and an honest known-limitations list; the README now points newcomers at the example
project (or importing CodeAtlas itself via Git).

**Verification:** re-ran the exact CI commands locally (pytest, vitest, next build)
and the sample-project import; GitHub Actions runs the same on push.

## 2026-12-29 — Phase 7: Testing + optional AI (complete)

**Optional AI adapter (off by default).** `services/ai.py` adds a provider-agnostic
summary generator: `ai_enabled(settings)` is True only when both `ai_provider` and
`ai_api_key` are set, so the core works with no AI. Providers: `anthropic` (POST
/v1/messages), `openai` and `openai-compatible` (chat/completions, custom base URL).
`httpx` is imported lazily so it is only needed when AI is actually used. The
Anthropic call sends both `x-api-key` (REST) and `Authorization: Bearer` (SDK) so
either auth path works; default models are pinned to current cost-conscious ones
(`claude-haiku-5-5`, `gpt-4.1-mini`), overridable via `ai_model`. New
endpoint `GET /{id}/summary` returns `{enabled:false}` when unconfigured and
generates on demand otherwise (502 on provider error). **Only the deterministic
Markdown report is sent to the provider** — never raw source; secret files are never
indexed. Overview gained an on-demand "Generate AI summary" control that degrades to
a clear "not configured" message.

**Expanded tests.**
- Backend: `test_ai.py` (disabled-by-default, prompt building, provider-response
  parsing via a monkeypatched HTTP layer — no network), `test_security.py` (the
  file-content reader rejects relative and absolute path traversal, reads contained
  files), and a ZIP-symlink-skip test added to `test_intake.py`. **62 passed.**
- Frontend: introduced **Vitest** (node env, pure-logic only). Extracted the graph
  layout maths into `lib/graph-layout.ts` (testable, no JSX) consumed by
  `dependency-graph.tsx`, and tested layering, isolated-node hiding, cycle safety,
  and the report-URL builder. **8 passed.** (Used vitest 5 with `@types/node` bumped
  to ^22 to avoid the older esbuild/vite advisories in the 2.x line — 0 vulns.)

**Benchmark.** `scripts/benchmark.py` generates synthetic files in memory and times
the two CPU-bound stages (parsing, cycle detection), reporting throughput. It never
touches the DB/API/network and never executes analyzed code. Local run: ~7,000
files/s parsing on 1,000 synthetic files.

**Verification:** backend `pytest` 62 passed; frontend `vitest` 8 passed;
`next build` + typecheck clean; live check confirmed the summary endpoint reports
disabled and the overview's AI control shows the graceful message.

## 2026-12-29 — Phase 6: Advanced insights (complete)

**Route/API detection.** Parsers now emit `ParsedRoute`s:
- Python (`ast`): FastAPI/Starlette decorators (`@router.get("/x")`, `api_route`,
  `websocket`) and Flask (`@app.route(..., methods=[...])`). Keyed on the decorator
  attribute name, so arbitrary app/router variable names work.
- JS/TS (Tree-sitter): Express-style `app.get("/x", ...)` calls — a full-tree walk
  requiring an HTTP verb, a `/`-leading string path, **and** a router-like object
  (`app`/`router`/`api`/`server`, a `*Router`/`*app` suffix, `this.router`, or an
  `express()`/`Router()` call). This excludes HTTP *client* calls such as
  `httpClient.get("/users")` / `axios.post(...)`, as well as `map.get("k")`/`.use()`.
- Next.js (in the pipeline, path-based): app-router `route.ts` exporting HTTP-verb
  functions, and `pages/api/**`; dynamic `[id]`→`:id`, route groups `(x)` dropped.
Routes persist to the `routes` table (new `framework` + `line` columns); handlers
are resolved to symbols by name where possible.

**Metrics + report.** `services/insights.py` computes language/symbol-kind/edge/
route/finding breakdowns and dependency hotspots, and assembles a **reproducible**
report (a pure function of the stored analysis — no wall-clock time) rendered as
JSON or downloadable Markdown. New endpoints `/metrics`, `/routes`,
`/report?format=json|md`; `route_count` added to detail/status. Overview gained a
routes panel, a Routes metric, and a "Report ↓" download link.

**Fixed a Phase 1 defect found here.** The baseline Alembic migration's `upgrade()`
was a no-op (`pass`) — tables were only ever created by `create_all`, so
`alembic upgrade head` on a fresh DB built nothing and the new `ALTER TABLE routes`
failed. Regenerated a real autogenerated baseline that creates all 7 tables
(routes incl. `framework`/`line`); `alembic upgrade head` now builds the full schema
from empty. Migrations are finally the real source of truth.

**Verification (this session):**
- `pytest` → **48 passed** (adds route-parser unit tests + an end-to-end
  routes/metrics/report test).
- `alembic upgrade head` on an empty DB → all 7 tables, `routes` has `framework`/`line`.
- Frontend build + typecheck clean.
- **Live smoke test** (uvicorn + `next dev`, sample with FastAPI/Flask/Express/Next
  files): `/routes` returned all 6 routes with correct methods, frameworks and
  resolved handlers; the Markdown report rendered Overview/Languages/Routes tables
  with the right counts; the overview showed the routes panel and Report link.

## 2026-12-29 — Phase 5: Frontend integration (complete)

**Backend (new read endpoints).** `services/explore.py` + `schemas/code.py`:
`/files/{id}/content` (size-capped, `is_relative_to` traversal guard, returns text
+ line count), `/symbols?file_id=&kind=` (symbols with their file path), and
`/search?q=` (case-insensitive `ilike` over file paths and symbol names, capped).
Added `_get_file_or_404` and reused it for the dependencies + content routes.

**Frontend (React Flow explorer).** Installed `@xyflow/react`. New route
`/projects/[id]/explore` with a `GraphExplorer` orchestrating:
- `DependencyGraph` — React Flow view with a deterministic **cycle-safe BFS
  (shortest-path) layering**, isolated files hidden (with a count), cycle nodes
  outlined amber and hubs tinted, selection + connected-edge highlighting.
- `DetailPanel` — per-file symbols (click → highlight range in source), direct
  imports, **reverse deps** (imported-by), and external specifiers (clickable to
  navigate), plus `SourceView` (line-numbered, range highlight, scroll-to-line).
- `SearchBox` — debounced file/symbol search with a results dropdown.
Overview page gained an "Explore graph" link (shown when analysis is complete).

**Layout fix found via smoke test.** The first layering used longest-path, which
pushed cycle members arbitrarily far right; switched to BFS shortest-path so a
cycle no longer inflates columns.

**Verification (this session):**
- Backend `pytest` → **44 passed** (adds content/symbols/search end-to-end test).
- Frontend `npm run build` + TypeScript → clean; new `/projects/[id]/explore` route.
- **Live smoke test** (real uvicorn + `next dev`, sample package imported via HTTP):
  graph rendered with the `models ↔ service` cycle and `util.py` hidden; clicking a
  node switched the detail panel; clicking the `compute` symbol highlighted its
  source lines; searching "User" surfaced the class and navigated to it. The
  acceptance flow — graph node → jump to source + symbol — works end to end.

## 2026-12-29 — Phase 4: Graph engine (complete)

**Graph core (`packages/graph`).**
- `resolver` — path-based import resolution (the carefully-handled concern from
  the phase 3 review). Python: relative imports against the importer's package by
  dot level; absolute imports try the path-derived module then a *unique* suffix
  match (handles src/-style roots). JS/TS: relative specifiers with extension and
  `index.*` fallbacks. Bare/external specifiers (`react`, `os`) stay unresolved.
  `base_simple_name` reduces inheritance bases (`pkg.Store<T>` → `Store`).
- `builder` — pure `build_edges(files, symbols, imports_by_file)` producing typed
  `EdgeSpec`s: `CONTAINS` (file→symbol), `IMPORTS` (file→file or external hint),
  `INHERITS` (class→class, resolved only when the base name is unambiguous).
- `analysis` — iterative Tarjan SCC `find_cycles` (incl. self-edges), `degrees`
  and `highly_connected` over the resolved internal import graph.

**Pipeline.** `run_analysis` refactored: parse all files first (collecting symbols
+ imports), then build edges globally, persist them, and emit
`circular_dependency` (warning) and `highly_connected` (info) findings.

**API/UI.** New read endpoints: `/graph` (nodes + resolved import edges),
`/files/{id}/dependencies` (direct + reverse deps + external specifiers), and
`/findings`. Overview page gained a Findings panel.

**Verification (this session):**
- `pytest` → **40 passed**, including resolver tests (Python relative/parent/
  absolute/suffix, JS extension+index, external unresolved), Tarjan cycle +
  hub tests, builder tests (resolved cycle, unresolved external, ambiguous
  inheritance), and an end-to-end ZIP of two mutually-importing files asserting a
  `circular_dependency` finding and correct graph/dependency query results.
- Frontend build + typecheck pass.

**Design decision.** Import resolution matches by **file path**, never by assuming
parser qualified names equal real module names, and only resolves unambiguous
references — external deps and ambiguous bases are left unresolved with hints,
rather than guessed.

**Real-repo sanity check + fix.** Imported `psf/requests` end-to-end through the
real pipeline (117 files, 979 symbols, 94 resolved internal import edges): it
detected the known `requests` package cycle and ranked `__init__`/`models`/
`sessions`/`compat` as the hubs — all correct. The check surfaced one bug: a bare
`from . import utils` mapped the `"."` module to the package `__init__`, creating a
self-edge instead of an edge to `utils.py`. Fixed in `builder._import_targets` —
bare relative imports now resolve each name as a submodule (falling back to the
package only for non-submodule names), and self-edges are dropped. After the fix:
0 self-import edges and `__init__` resolves to `utils`/`packages` correctly.

## 2026-12-29 — Phase 3: Static analysis (complete)

**Normalized schema.** `schemas.symbols` defines `ParsedSymbol`, `ParsedImport`,
`ParseResult` and `module_name_from_path` — a language-independent extraction
contract.

**Parsers (`packages/parsers`).**
- `python_parser` (stdlib `ast`): classes with base classes, functions, methods,
  module/class variables, and `import` / `from … import` statements with source
  lines and module-qualified names. Syntax errors are reported, not raised.
- `javascript_parser` (Tree-sitter): classes with `extends` targets (handles both
  the JS direct form and the TS `extends_clause`; ignores `implements`), methods,
  function declarations, arrow/function consts, imports and exports (incl.
  `export { … }` and `export default`). Grammar chosen per file: JS / TS / TSX.
- `registry.parse_source` dispatches by language and derives the module name.

**Pipeline.** `run_analysis` now parses every supported discovered file, persists
`Symbol` rows, and stores **unresolved** `IMPORTS` (file → module) and `INHERITS`
(class → base) edges with `provenance`/`confidence`; resolution is deferred to the
graph phase. Parse failures become `parse_error` findings without aborting the run.

**API/UI.** Project detail + status now include `symbol_count` and `edge_count`;
the overview page shows Files / Symbols / Relationships / Findings metrics.

**Verification (this session):**
- `pytest` → **24 passed**, including parser fixtures (Python: classes, methods,
  variables, inheritance, relative imports; TS/JS: classes+extends, methods, arrow
  functions, exports, named imports) and an end-to-end ZIP import asserting
  `symbol_count >= 3` and `edge_count >= 1`.
- Frontend build + typecheck pass.
- Probed the installed Tree-sitter grammars directly to pin the exact node types
  (fixed TS superclass extraction under `extends_clause`).

**Notes / limitations.** Interfaces, TS type aliases and enums are not yet
extracted. Edges are intentionally unresolved until phase 4. JS/TS export tracking
covers the common declaration and clause forms, not every re-export shape.

## 2026-12-29 — Phase 2: Repository intake (complete)

**Analysis core (`packages/`).** Added a framework-agnostic discovery + intake
layer, installed into the backend venv as an editable package
(`codeatlas-analyzer`):
- `analyzer.languages` — extension/filename → language map; binary-extension set.
- `analyzer.exclusions` — excluded dirs (node_modules, .git, dist, .venv, …),
  lockfiles and minified assets.
- `analyzer.secrets` — likely-secret detection (`.env`, `*.pem`, `id_rsa`, …),
  with `.example`/`.sample`/`.template` treated as safe.
- `analyzer.discovery` — read-only tree walk → manifest (POSIX paths, language,
  size, sha-256), null-byte binary sniff, symlink-skip, size/count limits.
- `analyzer.intake` — `safe_extract_zip` (path-traversal, bomb and symlink
  defenses, streamed per-entry caps) and `validate_git_url` + `clone_repository`
  (HTTPS-only, DNS-resolved private/reserved-IP rejection, standard-port-only,
  non-interactive clone with hooks/symlinks/redirects disabled, timeout).

**Backend.** Project CRUD + intake router (`/api/projects`, `/git`, `/zip`,
`/{id}`, `/status`, `/files`, `/reanalyze`, DELETE). Background analysis job
(own DB session) runs intake → discovery, persists `File` rows, records skipped
secrets and limit hits as `Finding`s, and tracks an `AnalysisRun`. Stored
sources live under a gitignored `data/` dir and are removed on project delete.

**Frontend.** Add-repository form (Git URL / ZIP tabs), dashboard project list
with live polling + delete, and a project overview page (status polling, metrics,
language distribution, collapsible file-tree explorer).

**Verification (this session):**
- `pytest` → **19 passed** (health, models, 4 project/intake API tests, 12 core
  discovery/intake tests incl. traversal, zip-bomb, SSRF).
- Frontend production build + typecheck pass (dynamic `/projects/[id]` route via
  Suspense for Cache Components).
- Live HTTP check: ZIP import on a running server → status `completed`, 4 files
  indexed, `node_modules`/lockfile/`.env` correctly excluded, `.env` recorded as
  a finding.

**Decisions / notes.** Background jobs use FastAPI `BackgroundTasks` (in-process,
no Redis). `validate_git_url` guards SSRF at submit time; a residual DNS-rebinding
/ redirect TOCTOU risk is mitigated (redirects disabled, re-validation) and
documented. Actual Git cloning needs network + `git` and is exercised manually,
not in the unit suite.

## 2026-12-29 — Phase 0 & Phase 1

**Phase 0 — planning.** Read the project blueprint; inspected the environment
(Node 26, npm 11, Git 2.56, Python 3.12.10). Noted the Windows Store `python` alias
shadowing the real interpreter — standardised on `py -3.12`. Chose Python 3.12 over
3.15 for reliable tree-sitter wheels. Produced architecture, folder structure,
roadmap, dependency list, security plan and risks.

**Phase 1 — foundation (complete).**
- Monorepo scaffolded per blueprint §11 (`apps/`, `packages/`, `tests/`, `docs/`,
  `scripts/`, `.github/`).
- Backend: FastAPI app with `GET /` and `GET /api/health`; `pydantic-settings`
  config; SQLAlchemy 2.0 engine/session; the 7 blueprint entities (Project,
  AnalysisRun, File, Symbol, Edge, Route, Finding) with indexes and cascade delete;
  centralised enums.
- Migrations: Alembic configured to read metadata from the models; baseline
  migration autogenerated and applied — all 7 tables (+ `alembic_version`) created.
- Frontend: Next.js (App Router, TS, Tailwind v4) dark-first shell with nav,
  dashboard, and placeholder Add/Settings pages (no dead controls). A live
  "Backend connection" card calls `/api/health` to prove FE↔BE connectivity.
  `reactflow` installed ahead of the graph phase.
- Docs: README, SECURITY, CONTRIBUTING, and the required docs set created.

**Verification (this session):**
- `pytest` → 3 passed (health endpoint, root links, ORM roundtrip + cascade delete).
- `alembic upgrade head` → baseline applied; 7 tables present.
- tree-sitter (python/js/ts) wheels install cleanly on Windows + Python 3.12.
- Backend served and `/api/health` returns `{"status":"ok","database":"ok"}`;
  frontend production build succeeds. (See session notes.)

**Known limitations / next:** no repository intake yet (phase 2). No CI workflow yet
(phase 8, though a lint/test workflow may land earlier).
