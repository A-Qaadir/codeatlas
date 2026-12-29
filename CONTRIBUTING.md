# Contributing to CodeAtlas

## Development setup

See [README.md](README.md) for backend and frontend setup. In short:

- Backend: `apps/api`, Python 3.12 venv, `pip install -r requirements.txt`.
- Frontend: `apps/web`, `npm install`.

## Principles

1. **Never execute analysed repository code.** See [SECURITY.md](SECURITY.md).
2. **AI stays optional.** The core pipeline must work with no provider configured.
3. **Deterministic and honest.** Do not invent relationships; mark uncertain ones
   with confidence/provenance, and leave unresolved edges unresolved.
4. **Separation of concerns.** The analysis core (`packages/`) stays independent
   of FastAPI and of the frontend.

## Workflow

- Branch from `main`; keep changes scoped to one phase/feature.
- Add or update tests for behaviour you change. Backend: `pytest`. Frontend:
  `vitest` / Playwright (added in later phases).
- Run `pytest` and `npm run build` (typecheck) before opening a PR.
- Update the relevant docs when architecture changes, and add a line to
  [docs/DEVELOPMENT_LOG.md](docs/DEVELOPMENT_LOG.md) when a milestone completes.
- Significant technical decisions get an ADR in `docs/decisions/`.

## Code style

- Python: type hints throughout; keep functions small and testable.
- TypeScript: strict types; reusable components; no dead/decorative controls.
