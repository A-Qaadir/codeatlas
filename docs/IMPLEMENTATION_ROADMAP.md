# Implementation Roadmap

Eight phases → the blueprint's eight-week plan. Each phase ends with tests run and
results recorded in [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md).

| Phase | Deliverable | Acceptance | Status |
|---|---|---|---|
| **1 Foundation** | Monorepo; Next.js + FastAPI; SQLite + SQLAlchemy models; Alembic; `/api/health`; FE↔BE wiring | Both start; health passes; DB initialises; FE reaches BE | ✅ Done |
| **2 Repository intake** | Project CRUD; Git-HTTPS + ZIP intake (SSRF/zip-bomb/traversal defenses); discovery + manifest; job status | Import a small repo → see its file tree | ✅ Done |
| **3 Static analysis** | Python + JS/TS parsing → normalized symbols/imports; fixture tests | Sample repo → correct files/classes/functions/imports | ✅ Done |
| **4 Graph engine** | Graph construction; direct + reverse deps; cycle detection; queries | Sample project → meaningful, testable graph | ✅ Done |
| **5 Frontend integration** | Overview, explorer, source viewer, symbol detail, search, interactive graph | Graph node → jump to source + symbol | ✅ Done |
| **6 Advanced insights** | Metrics; route/API detection; findings; summaries; MD/JSON export | Reproducible analysis reports | ✅ Done |
| **7 Testing + optional AI** | Full test suites; security tests; benchmarks; AI provider adapter | Core works with no AI provider | ✅ Done |
| **8 Release** | Docs; install; CI; screenshots; demo repo; release notes | A stranger can clone → run successfully | ✅ Done |

## Working rules

- Build a thin vertical slice per phase; no large untested dumps.
- Run tests after each feature; fix regressions before moving on.
- Update docs when architecture changes; add an ADR for significant decisions.
