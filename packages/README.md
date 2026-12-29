# packages

Framework-agnostic analysis core, independent of FastAPI and the frontend.

- `parsers/` — Tree-sitter adapters + Python `ast`, normalised to one schema.
- `analyzer/` — pipeline orchestration (intake → discovery → parse → graph).
- `graph/` — edge construction, cycle detection, reverse deps, queries.
- `schemas/` — shared normalized node/edge contracts.

Implemented from phase 3 onward.
