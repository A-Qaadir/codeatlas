# Analysis Pipeline

Deterministic stages, each testable in isolation. Nothing in this pipeline ever
executes repository code.

## Stages

**A — Intake.** Accept a Git HTTPS URL or ZIP upload. Validate URL scheme and
archive structure; enforce file-count / per-file / total-size limits. Git fetch
defends against SSRF (HTTPS only, reject private/loopback IPs after DNS, block odd
ports, validate redirects, timeouts, no credential persistence). ZIP extraction
defends against path traversal and decompression bombs.

**B — Discovery.** Walk the tree and build a manifest. Exclude `.git`,
`node_modules`, `vendor`, `dist`, `build`, `.venv`, caches, binaries, minified
files and files over a size threshold. Detect likely secrets and never store their
contents. Record path, size and sha-256 hash per file.

**C — Parsing.** *(Implemented, phase 3.)* Dispatch by language: Python uses the
standard-library `ast`; JavaScript/TypeScript use Tree-sitter adapters. Extracts
classes (with base classes), functions, methods, module/class variables, imports
and exports into the normalized `ParsedSymbol` / `ParsedImport` schema
(`packages/schemas/symbols.py`), each with `start_line`/`end_line` and a
module-qualified name. Parse failures are recorded as `parse_error` findings and
never abort the run.

**D — Relationship construction.** *(Partial, phase 3 → completed in phase 4.)*
Phase 3 persists `IMPORTS` edges (file → module) and `INHERITS` edges (class →
base name) as **unresolved** (`resolved = false`, `target_hint` set) with
`provenance` and `confidence` — it marks relationships rather than guessing their
targets. Phase 4 resolves these to concrete files/symbols and adds `CONTAINS`,
reverse dependencies and cycle detection. `CALLS` is emitted only when statically
inferable.

**E — Query & presentation.** Repository overview, file/symbol search, dependency
graph, reverse dependencies, route inventory, complexity proxies and exportable
(Markdown/JSON) reports.

## Honesty constraints

- No complete call graph is claimed; static-inference limits are labelled.
- Uncertain or unresolved relationships are surfaced as such in the UI and reports.

## Language support

Phase 3 ships Python and JavaScript/TypeScript. Java is added later, through a new
adapter, only after the end-to-end pipeline is stable.
