# Research Methodology

**Working title:** *CodeAtlas: A Static Analysis and Graph-Based Platform for
Interactive Software Architecture Understanding.*

## Research objectives

1. Design a language-neutral representation of source files, symbols and
   dependencies.
2. Evaluate extraction quality across selected languages and repository sizes.
3. Investigate graph-based navigation and reverse-dependency analysis for code
   comprehension.
4. Measure analysis performance and resource usage on constrained hardware
   (a 16 GB laptop, integrated graphics, no GPU).
5. Evaluate whether optional AI explanations improve comprehension while remaining
   grounded in static-analysis evidence.

## Method

- **Benchmark corpus.** A fixed set of small, medium and larger public repositories
  with known structure, including Python, JavaScript and TypeScript fixtures (under
  `tests/fixtures`).
- **Ground truth.** Manually annotate a sample of symbols and dependencies.
- **Procedure.** Run the parser over the corpus; compare extracted results against
  ground truth; record runtime and peak memory; document failure cases.
- **Metrics.** Symbol extraction precision/recall; import-resolution rate; route
  detection precision/recall; analysis duration by repository size; peak memory;
  graph query latency; UI workflow completion.
- **Reproducibility.** Scripts under `scripts/` regenerate all measurements;
  results are published in the repository.

## Honesty

Report limitations plainly. Do not claim a complete call graph unless the
implementation demonstrably produces one. Clearly label uncertain or unresolved
relationships.
