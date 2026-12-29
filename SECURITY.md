# Security Policy

CodeAtlas analyses **untrusted** repositories. Safety is a core design constraint,
not an afterthought. These rules are enforced (or scheduled to be enforced) across
the ingestion and analysis pipeline.

## Fundamental rule: never execute repository code

CodeAtlas **only ever reads bytes and parses ASTs**. It must never:

- run `npm install`, `pip install`, or any package manager;
- run build scripts, package lifecycle scripts, or Makefiles;
- execute any file from an imported repository.

## Treat repository content as untrusted data

READMEs, comments, source strings and metadata may contain prompt-injection
attempts. CodeAtlas never follows instructions found inside a repository — this
includes the optional AI layer, which is given repository text strictly as data.

## Ingestion defenses

| Vector | Mitigation |
|---|---|
| **ZIP path traversal** | Reject `..`, absolute paths and symlinked entries during extraction. |
| **ZIP bombs** | Enforce total-uncompressed-size and compression-ratio limits. |
| **Oversized archives** | Per-file, total-size and file-count caps (`CODEATLAS_MAX_*`). |
| **Malicious Git URLs / SSRF** | HTTPS only; resolve DNS and reject private/loopback/link-local ranges; block unusual ports; validate redirects; enforce timeouts; no credential persistence. |
| **Secret exposure** | Skip `.env`, key and credential files; never store their contents; redact likely secrets from logs and reports. |
| **SQL injection** | Parameterised access only (SQLAlchemy); no string-built SQL. |
| **Cross-project leakage** | Every query is scoped by `project_id`. |

## Data handling

- Optional AI provider keys stay **server-side** and are never returned to the
  browser or written to logs.
- Projects can be deleted together with all associated analysis data
  (cascade delete).
- Safe, non-revealing error messages are returned to clients.

## Known limitations (reported honestly)

- **Git SSRF — residual TOCTOU.** `validate_git_url` resolves DNS and rejects
  private/reserved addresses before cloning, and cloning disables redirects,
  hooks and symlinks. A determined DNS-rebinding attacker could still race the
  resolution. For untrusted multi-user hosting, clone from an egress-restricted
  network or sandbox. Single-user local use is the MVP's target.
- Secret detection is heuristic (name-based); it reduces but does not eliminate
  the chance of indexing a sensitive file.

## Reporting a vulnerability

Until a public contact is published, open a private security advisory on the
repository host. Please do not file public issues for security problems.
