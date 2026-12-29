"""Render the CodeAtlas IEEE-style paper to a two-column PDF (no LaTeX needed).

This is the single source for the viewable PDF; `codeatlas.tex` carries the same
content in IEEEtran format for a true IEEE submission. Build:

    pip install reportlab
    python docs/paper/build_pdf.py        # writes docs/paper/codeatlas.pdf
"""

from __future__ import annotations

import os

from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    BaseDocTemplate,
    FrameBreak,
    Frame,
    NextPageTemplate,
    PageTemplate,
    Paragraph,
    Spacer,
)

OUT = os.path.join(os.path.dirname(__file__), "codeatlas.pdf")

# ---- Page geometry (US Letter, IEEE-like two-column) ----------------------
PW, PH = letter  # 612 x 792
M = 54           # margins
GUT = 18         # column gutter
CONTENT_W = PW - 2 * M           # 504
COL_W = (CONTENT_W - GUT) / 2    # 243
TITLE_H = 132

title_frame = Frame(M, PH - M - TITLE_H, CONTENT_W, TITLE_H, id="title",
                    leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
first_c1 = Frame(M, M, COL_W, PH - 2 * M - TITLE_H - 6, id="c1",
                 leftPadding=0, rightPadding=6, topPadding=0, bottomPadding=0)
first_c2 = Frame(M + COL_W + GUT, M, COL_W, PH - 2 * M - TITLE_H - 6, id="c2",
                 leftPadding=6, rightPadding=0, topPadding=0, bottomPadding=0)
later_c1 = Frame(M, M, COL_W, PH - 2 * M, id="lc1",
                 leftPadding=0, rightPadding=6, topPadding=0, bottomPadding=0)
later_c2 = Frame(M + COL_W + GUT, M, COL_W, PH - 2 * M, id="lc2",
                 leftPadding=6, rightPadding=0, topPadding=0, bottomPadding=0)

# ---- Styles ---------------------------------------------------------------
title = ParagraphStyle("title", fontName="Times-Bold", fontSize=18, leading=21,
                       alignment=TA_CENTER, spaceAfter=8)
authors = ParagraphStyle("authors", fontName="Times-Roman", fontSize=11, leading=14,
                         alignment=TA_CENTER, spaceAfter=2)
affil = ParagraphStyle("affil", fontName="Times-Italic", fontSize=9.5, leading=12,
                       alignment=TA_CENTER)
abshead = ParagraphStyle("abshead", fontName="Times-Bold", fontSize=9, leading=11,
                         alignment=TA_JUSTIFY, spaceBefore=4)
body = ParagraphStyle("body", fontName="Times-Roman", fontSize=9.3, leading=11.2,
                      alignment=TA_JUSTIFY, spaceAfter=3, firstLineIndent=10)
body0 = ParagraphStyle("body0", parent=body, firstLineIndent=0)
sec = ParagraphStyle("sec", fontName="Times-Bold", fontSize=10, leading=13,
                     spaceBefore=7, spaceAfter=2)
sub = ParagraphStyle("sub", fontName="Times-BoldItalic", fontSize=9.4, leading=12,
                     spaceBefore=4, spaceAfter=1)
ref = ParagraphStyle("ref", fontName="Times-Roman", fontSize=8.1, leading=9.6,
                     alignment=TA_JUSTIFY, spaceAfter=2, leftIndent=12,
                     firstLineIndent=-12)

story: list = []


def P(style, text):
    story.append(Paragraph(text, style))


# ---- Title block (spans both columns) -------------------------------------
P(title, "CodeAtlas: A Security-First, Zero-Cost Platform for "
         "Interactive Codebase Architecture Analysis")
P(authors, "Abdul Qaadir Shaikh")
P(affil, "Independent Research Project &mdash; "
         "github.com/A-Qaadir/codeatlas")
story.append(FrameBreak())  # move to the first body column

# ---- Abstract + index terms ----------------------------------------------
P(abshead,
  "<b><i>Abstract</i></b>&mdash;Developers routinely confront unfamiliar "
  "codebases, yet existing comprehension tools are typically commercial, "
  "cloud-hosted, or require executing project build systems. We present "
  "CodeAtlas, an open-source platform that turns a repository&mdash;supplied as a "
  "Git URL or a ZIP archive&mdash;into an interactive map of its architecture: "
  "files, symbols, imports, cross-file dependencies, circular-dependency "
  "findings, and multi-framework API routes. CodeAtlas is built on three "
  "principles that distinguish it from prior work: (i) it is "
  "<i>security-first</i>, treating every analyzed repository as untrusted data "
  "and never executing it, with defenses against SSRF, archive bombs, path "
  "traversal, and secret leakage; (ii) it is <i>deterministic and zero-cost</i>, "
  "depending on no paid API, database server, or GPU, so results are "
  "reproducible and the entire system runs on a commodity laptop; and (iii) it "
  "treats generative AI as an <i>optional</i> adapter that summarizes already-"
  "extracted facts, never as a dependency. A language-neutral core combines "
  "Tree-sitter and the Python AST for parsing, path-based import resolution, and "
  "Tarjan's algorithm for cycle detection. We describe the architecture, the "
  "analysis methodology, and the threat model, and evaluate the system on a "
  "parsing throughput benchmark and an end-to-end sample analysis.")
P(abshead,
  "<b><i>Index Terms</i></b>&mdash;program comprehension, static analysis, "
  "software architecture reconstruction, dependency graphs, secure software "
  "engineering, developer tools.")

# ---- I. Introduction ------------------------------------------------------
P(sec, "I.&nbsp;&nbsp;I<font size=8>NTRODUCTION</font>")
P(body0,
  "Understanding an unfamiliar codebase is one of the most common and most "
  "expensive activities in software maintenance; empirical studies estimate "
  "that developers spend the majority of their time reading and comprehending "
  "code rather than writing it [6]. The difficulty grows with scale: entry "
  "points are unclear, module boundaries are implicit, and harmful structures "
  "such as circular dependencies [5] are invisible without tooling.")
P(body,
  "A range of tools address parts of this problem&mdash;IDE navigation, code "
  "search engines, documentation generators, and dependency-structure "
  "analyzers&mdash;but they share recurring limitations. Many are commercial or "
  "cloud-hosted, raising cost and confidentiality concerns; some require "
  "building or running the target project, which is both operationally awkward "
  "and a security risk when the code is untrusted; and recent AI-assisted "
  "assistants can hallucinate about code they have not reliably parsed.")
P(body,
  "We present <b>CodeAtlas</b>, an open-source platform that converts a "
  "repository into an explorable architectural map. A user supplies a public "
  "HTTPS Git URL or a ZIP archive; CodeAtlas safely ingests it, extracts files, "
  "symbols, imports, and relationships, and renders an interactive dependency "
  "graph together with searchable file and symbol views, API-route inventories, "
  "project metrics, and a reproducible report. The contributions of this paper "
  "are: (1) a security-first analysis pipeline that never executes analyzed "
  "code and defends the ingestion path against a concrete threat model; (2) a "
  "deterministic, zero-cost core that reproduces identical results and runs "
  "without paid services; (3) an optional, data-minimizing AI adapter that "
  "operates only on extracted facts; and (4) an open implementation with "
  "continuous integration, a public example, and a performance evaluation.")

# ---- II. Related Work -----------------------------------------------------
P(sec, "II.&nbsp;&nbsp;R<font size=8>ELATED</font> W<font size=8>ORK AND "
       "DIFFERENTIATION</font>")
P(body0,
  "<i>Architecture reconstruction.</i> Recovering architectural views from "
  "source code is a mature research area; Ducasse and Pollet [2] survey the "
  "field and classify approaches by goal, process, inputs, and techniques. "
  "CodeAtlas occupies the bottom-up, quasi-automatic region of that taxonomy: "
  "it reconstructs file- and symbol-level structure and dependency views "
  "directly from source, without manual mapping rules.")
P(body,
  "<i>Dependency and structure analysis.</i> The Dependency Structure Matrix "
  "(DSM) and tools such as Lattix [4] let architects model and enforce "
  "allowable dependencies between subsystems. CodeAtlas shares the emphasis on "
  "inter-module dependencies and cycle detection, but targets exploratory "
  "comprehension through an interactive node-link graph rather than matrix-based "
  "governance, and requires no predefined subsystem hierarchy or design rules.")
P(body,
  "<i>Query-based static analysis.</i> Semmle's QL, the basis of GitHub CodeQL "
  "[3], models a program as a relational database queried with an "
  "object-oriented logic language, and scales to millions of lines. Such "
  "systems are powerful but demand that users learn a query language and are "
  "oriented toward defect and vulnerability hunting. CodeAtlas instead offers "
  "direct, zero-configuration visual exploration aimed at comprehension.")
P(body,
  "<i>Reengineering environments and meta-models.</i> The FAMIX family of "
  "meta-models and the Moose platform [10] provide extensible, language-"
  "independent representations for reengineering. CodeAtlas adopts a similar "
  "normalized, language-neutral schema for symbols, imports, and edges, but "
  "packages it as a self-contained web application with a fixed, opinionated "
  "workflow rather than a research toolkit.")
P(body,
  "<i>Documentation and commercial comprehension tools.</i> Doxygen [9] "
  "generates reference documentation and call/collaboration diagrams from "
  "annotated source; SciTools Understand [11] and code-search platforms such as "
  "Sourcegraph [12] provide navigation and cross-referencing. These are "
  "valuable but are variously commercial, documentation-oriented, or focused on "
  "search rather than architecture, and several integrate build systems.")
P(body,
  "<i>How CodeAtlas differs.</i> Three properties jointly separate CodeAtlas "
  "from the above. First, <b>it never executes analyzed code and hardens the "
  "whole ingestion path</b> (Section V), whereas many tools assume a buildable, "
  "trusted project. Second, <b>it is zero-cost and fully local</b>: no paid "
  "API, managed database, container orchestration, or GPU is required, and the "
  "analysis is deterministic, so a given commit always yields the same report. "
  "Third, <b>AI is optional and data-minimizing</b>: the summary feature is "
  "disabled unless the operator supplies their own key, and even then only the "
  "deterministic textual report&mdash;never raw source&mdash;is sent to the "
  "provider. We are not aware of a prior open tool that combines interactive "
  "multi-language architecture visualization, multi-framework API-route "
  "detection, and an explicit non-execution threat model in a single zero-cost "
  "package.")

# ---- III. System Architecture --------------------------------------------
P(sec, "III.&nbsp;&nbsp;S<font size=8>YSTEM</font> A<font size=8>RCHITECTURE</font>")
P(body0,
  "CodeAtlas is a modular monorepo with a strict separation between the "
  "analysis core and its delivery surfaces, so the core can be tested without a "
  "server or browser. Four tiers cooperate:")
P(body,
  "<b>1) Web UI.</b> A Next.js (App Router) and TypeScript frontend, styled with "
  "Tailwind CSS, renders the dashboard, project overview, and an interactive "
  "dependency explorer built on React Flow. It communicates with the backend "
  "through a single typed REST client.")
P(body,
  "<b>2) API layer.</b> A FastAPI service exposes project CRUD, repository "
  "intake, and read-side queries (graph, dependencies, symbols, search, routes, "
  "metrics, report, optional summary), with Pydantic models defining the "
  "contract and OpenAPI documentation generated automatically.")
P(body,
  "<b>3) Analysis core.</b> A framework-agnostic Python package set: "
  "<i>parsers</i> (Tree-sitter adapters plus the Python AST) normalizing output "
  "to one internal schema; an <i>analyzer</i> orchestrating the pipeline "
  "(intake, discovery, parse, graph); a <i>graph</i> engine performing import "
  "resolution, edge construction, cycle detection, and reverse-dependency "
  "queries; and shared <i>schemas</i> for nodes and edges.")
P(body,
  "<b>4) Persistence.</b> SQLite accessed through SQLAlchemy 2.0, with Alembic "
  "migrations as the schema source of truth; the backing store can be upgraded "
  "to PostgreSQL by changing a single connection string. An <i>optional</i> AI "
  "adapter sits beside the services and is inert unless configured.")
P(body,
  "Long analyses run as in-process background jobs that report status, so the "
  "UI can poll progress; no external queue or broker is required for the "
  "single-user deployment.")

# ---- IV. Analysis Methodology --------------------------------------------
P(sec, "IV.&nbsp;&nbsp;A<font size=8>NALYSIS</font> M<font size=8>ETHODOLOGY</font>")
P(sub, "A. Ingestion and Discovery")
P(body0,
  "A project is created from a Git URL or ZIP upload. The file set is discovered "
  "by walking the extracted tree while excluding dependency directories, build "
  "output, binary and minified assets, and files that match secret-bearing "
  "patterns. Each retained file is recorded with its path, language, size, and a "
  "content hash.")
P(sub, "B. Parsing and Normalization")
P(body0,
  "Python sources are parsed with the standard-library AST; JavaScript and "
  "TypeScript with Tree-sitter [7], an incremental parser-generator that yields "
  "concrete syntax trees robust to minor errors. Both front-ends emit a single "
  "normalized representation&mdash;symbols (classes, functions, methods, "
  "variables, exports), imports, and routes&mdash;so downstream stages are "
  "language-independent, echoing the exchange-model philosophy of FAMIX [10].")
P(sub, "C. Import Resolution and Graph Construction")
P(body0,
  "Imports are resolved to in-project files by a path-based resolver that "
  "handles Python absolute and relative modules and JavaScript/TypeScript "
  "relative paths with extension and index-file conventions. Resolved imports "
  "become directed edges; containment and inheritance produce further edges. "
  "Each edge carries resolution status and provenance, so unresolved (external) "
  "imports are counted rather than silently dropped.")
P(sub, "D. Findings: Cycles and Hubs")
P(body0,
  "Circular dependencies are detected by computing strongly connected "
  "components of the import graph with Tarjan's linear-time algorithm [1]; any "
  "component of size greater than one is reported as a cycle, violating the "
  "acyclic-dependencies principle [5]. Highly connected \"hub\" modules are "
  "flagged when their combined in- and out-degree exceeds a threshold. Findings "
  "are surfaced in the UI and highlighted in the graph.")
P(sub, "E. API-Route Detection")
P(body0,
  "CodeAtlas extracts HTTP routes across four frameworks: FastAPI/Starlette and "
  "Flask decorators from the Python AST; Express-style verb calls from the "
  "JS/TS trees, restricted to router-like objects to avoid misclassifying HTTP "
  "client calls; and Next.js App- and Pages-Router handlers inferred from file "
  "paths. Each route records its method, path, framework, source location, and "
  "best-effort handler symbol.")
P(sub, "F. Metrics and Reproducible Report")
P(body0,
  "The system aggregates metrics (language and symbol-kind distributions, edge "
  "and import-resolution statistics, route methods, and finding categories) and "
  "assembles a report as a pure function of the stored analysis&mdash;excluding "
  "wall-clock time&mdash;so the same analysis always serializes to an identical "
  "JSON or Markdown document. This reproducibility supports diffing "
  "architectural reports across commits.")

# ---- V. Security Model ----------------------------------------------------
P(sec, "V.&nbsp;&nbsp;S<font size=8>ECURITY</font> M<font size=8>ODEL</font>")
P(body0,
  "CodeAtlas treats every analyzed repository as untrusted input and adopts a "
  "non-execution stance: it parses but never runs project code, and never "
  "invokes project build, test, or install scripts. The ingestion path defends "
  "a concrete threat model:")
P(body,
  "<i>Server-side request forgery.</i> Git import accepts only HTTPS URLs, "
  "resolves the host and rejects private, loopback, and reserved address "
  "ranges, restricts the port, and disables redirects, hooks, and symlink "
  "checkout during cloning.")
P(body,
  "<i>Archive attacks.</i> ZIP extraction enforces entry-count and total-size "
  "limits (defeating decompression bombs), rejects path-traversal entries, and "
  "skips symbolic-link entries, so extraction cannot escape its sandbox "
  "directory.")
P(body,
  "<i>Secret and content safety.</i> Files matching secret patterns are not "
  "indexed; the read-side content endpoint re-validates that every requested "
  "path stays within the project's source directory, blocking both relative and "
  "absolute traversal. Credentials are never logged.")
P(body,
  "<i>AI data minimization.</i> When the optional summary is enabled, only the "
  "deterministic report is transmitted to the configured provider; raw source "
  "is never sent. Because report fields can contain repository-derived strings, "
  "the generated summary is treated as advisory text and is never executed or "
  "acted upon, limiting the impact of prompt-injection attempts [8].")

# ---- VI. Optional AI ------------------------------------------------------
P(sec, "VI.&nbsp;&nbsp;O<font size=8>PTIONAL</font> AI I<font size=8>NTEGRATION"
       "</font>")
P(body0,
  "Generative AI is a strict add-on. A single predicate gates the feature: it is "
  "active only when both a provider and an API key are configured, and the "
  "summary endpoint otherwise reports that AI is disabled while every other "
  "capability continues to work. The adapter is provider-agnostic&mdash;"
  "supporting Anthropic and OpenAI-compatible endpoints&mdash;and the HTTP "
  "dependency is imported lazily, so it is needed only when AI is actually used. "
  "Summaries are generated on demand, incurring provider cost only on explicit "
  "request, and operate solely on the extracted report, keeping the core "
  "product free and self-contained.")

# ---- VII. Implementation --------------------------------------------------
P(sec, "VII.&nbsp;&nbsp;I<font size=8>MPLEMENTATION</font>")
P(body0,
  "The backend uses FastAPI, SQLAlchemy 2.0, and Pydantic on Python 3.12; "
  "parsing uses Tree-sitter grammars for JavaScript and TypeScript and the "
  "Python AST. The frontend uses Next.js, React, TypeScript, Tailwind CSS, and "
  "React Flow. The analysis core is dependency-light and importable "
  "independently of the web stack. Continuous integration runs on every push "
  "and pull request: a backend job installs dependencies, applies all "
  "migrations from an empty database as a schema smoke test, and runs the test "
  "suite; a frontend job installs, runs unit tests, and produces a production "
  "build. The codebase ships with a public example project and getting-started "
  "documentation so a newcomer can clone and run it.")

# ---- VIII. Evaluation -----------------------------------------------------
P(sec, "VIII.&nbsp;&nbsp;E<font size=8>VALUATION</font>")
P(sub, "A. Parsing Throughput")
P(body0,
  "A reproducible benchmark generates synthetic Python and TypeScript files in "
  "memory and times the two CPU-bound stages&mdash;per-file parsing and cycle "
  "detection&mdash;without touching the database, network, or any analyzed code. "
  "On a commodity laptop (no GPU), parsing sustains on the order of 7,000 "
  "files/s for 1,000 synthetic files, and Tarjan cycle detection over a "
  "1,000-node ring completes in a few milliseconds. These figures confirm that "
  "the core stages are not a bottleneck for typical repositories.")
P(sub, "B. End-to-End Example")
P(body0,
  "A bundled multi-language example (Python, JavaScript, TypeScript) with "
  "FastAPI, Express, and Next.js routes and a deliberate circular dependency is "
  "analyzed end-to-end. CodeAtlas correctly reports seven files across three "
  "languages, nineteen symbols, twenty-three relationships, eight routes across "
  "the three frameworks with resolved handlers, and exactly one circular-"
  "dependency finding for the intended import loop, which the explorer "
  "highlights.")
P(sub, "C. Quality Assurance")
P(body0,
  "The project maintains an automated test suite&mdash;sixty-two backend tests "
  "(including security tests for traversal defenses and archive-symlink "
  "skipping, and AI-adapter tests that stub the network) and eight frontend "
  "unit tests&mdash;all passing in continuous integration alongside a clean "
  "production build and a from-scratch migration check.")

# ---- IX. Limitations ------------------------------------------------------
P(sec, "IX.&nbsp;&nbsp;L<font size=8>IMITATIONS AND</font> F<font size=8>UTURE</font> "
       "W<font size=8>ORK</font>")
P(body0,
  "Deep symbol extraction currently covers Python and JavaScript/TypeScript; "
  "other languages are discovered and counted but not parsed into symbols, and "
  "adding front-ends is the main avenue for broader coverage. Route and "
  "framework labeling is heuristic. The live AI request path is exercised in "
  "tests through a stubbed transport rather than a real provider, by design, to "
  "preserve the zero-cost guarantee. The current deployment is a single-user "
  "MVP backed by SQLite without authentication, and the source viewer and "
  "search are not yet tuned for very large repositories. Planned work includes "
  "additional language front-ends, component- and end-to-end UI tests, "
  "incremental re-analysis, and multi-user persistence.")

# ---- X. Conclusion --------------------------------------------------------
P(sec, "X.&nbsp;&nbsp;C<font size=8>ONCLUSION</font>")
P(body0,
  "CodeAtlas shows that effective, interactive codebase comprehension does not "
  "require commercial services, cloud execution, or trusting the analyzed code. "
  "By combining a deterministic, language-neutral analysis core with a "
  "security-first ingestion path and a strictly optional AI layer, it delivers "
  "architecture maps, dependency and cycle analysis, and multi-framework route "
  "detection at zero cost on commodity hardware. The open implementation, "
  "continuous integration, and bundled example make the system reproducible and "
  "immediately usable.")

# ---- References -----------------------------------------------------------
P(sec, "R<font size=8>EFERENCES</font>")
refs = [
 "R. E. Tarjan, \"Depth-first search and linear graph algorithms,\" "
 "<i>SIAM J. Comput.</i>, vol. 1, no. 2, pp. 146&ndash;160, 1972.",
 "S. Ducasse and D. Pollet, \"Software architecture reconstruction: A "
 "process-oriented taxonomy,\" <i>IEEE Trans. Softw. Eng.</i>, vol. 35, no. 4, "
 "pp. 573&ndash;591, 2009.",
 "P. Avgustinov, O. de Moor, M. Peyton Jones, and M. Sch&auml;fer, \"QL: "
 "Object-oriented queries on relational data,\" in <i>Proc. 30th Eur. Conf. "
 "Object-Oriented Program. (ECOOP)</i>, LIPIcs vol. 56, 2016, pp. 2:1&ndash;2:25.",
 "N. Sangal, E. Jordan, V. Sinha, and D. Jackson, \"Using dependency models to "
 "manage complex software architecture,\" in <i>Proc. ACM OOPSLA</i>, 2005, "
 "pp. 167&ndash;176.",
 "R. C. Martin, <i>Agile Software Development: Principles, Patterns, and "
 "Practices</i>. Upper Saddle River, NJ: Prentice Hall, 2003.",
 "A. von Mayrhauser and A. M. Vans, \"Program comprehension during software "
 "maintenance and evolution,\" <i>Computer</i>, vol. 28, no. 8, pp. 44&ndash;55, "
 "1995.",
 "M. Brunsfeld et al., \"Tree-sitter: An incremental parsing system for "
 "programming tools,\" 2018. [Online]. Available: https://tree-sitter.github.io",
 "OWASP Foundation, \"OWASP Top 10 for Large Language Model Applications,\" "
 "2025. [Online]. Available: https://owasp.org/www-project-top-10-for-large-"
 "language-model-applications/",
 "D. van Heesch, \"Doxygen: Source code documentation generator tool.\" "
 "[Online]. Available: https://www.doxygen.nl",
 "S. Ducasse, T. G&icirc;rba, and O. Nierstrasz, \"Moose: A collaborative and "
 "extensible reengineering environment,\" in <i>Tools for Software Maintenance "
 "and Reengineering</i>, 2005.",
 "SciTools, \"Understand: Static code analysis tool.\" [Online]. Available: "
 "https://scitools.com",
 "Sourcegraph, \"Universal code search and intelligence.\" [Online]. Available: "
 "https://sourcegraph.com",
]
for i, r in enumerate(refs, 1):
    P(ref, f"[{i}]&nbsp;&nbsp;{r}")


def build():
    doc = BaseDocTemplate(OUT, pagesize=letter,
                          leftMargin=M, rightMargin=M, topMargin=M, bottomMargin=M,
                          title="CodeAtlas: Security-First Codebase Architecture Analysis",
                          author="Abdul Qaadir Shaikh")
    doc.addPageTemplates([
        PageTemplate(id="first", frames=[title_frame, first_c1, first_c2]),
        PageTemplate(id="later", frames=[later_c1, later_c2]),
    ])
    # First page uses "first"; everything after uses "later".
    story.insert(0, NextPageTemplate("later"))
    doc.build(story)
    print("wrote", OUT)


if __name__ == "__main__":
    build()
