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

**C — Parsing.** Select a parser by extension (Tree-sitter adapters; Python `ast`
as a reliable second Python parser). Extract normalized nodes — Repository,
Directory, File, Class, Function, Method, Import, Export, Route, Package — each with
`path`, `start_line`, `end_line` where available.

**D — Relationship construction.** Build typed edges: `CONTAINS`, `IMPORTS`,
`EXPORTS`, `DECLARES`, `INHERITS`, `DECLARES_ROUTE`, and `CALLS` **only** when
statically inferable. Resolve relative imports where possible; mark unresolved
edges (`resolved = false`, `target_hint` set) instead of guessing. Record
`confidence` and `provenance`.

**E — Query & presentation.** Repository overview, file/symbol search, dependency
graph, reverse dependencies, route inventory, complexity proxies and exportable
(Markdown/JSON) reports.

## Honesty constraints

- No complete call graph is claimed; static-inference limits are labelled.
- Uncertain or unresolved relationships are surfaced as such in the UI and reports.

## Language support

Phase 3 ships Python and JavaScript/TypeScript. Java is added later, through a new
adapter, only after the end-to-end pipeline is stable.
