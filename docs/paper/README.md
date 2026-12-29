# CodeAtlas — IEEE paper

An IEEE-conference-style paper describing CodeAtlas: its architecture, analysis
methodology, security model, and how it differs from prior comprehension and
architecture-reconstruction tools, with references.

- **[codeatlas.pdf](codeatlas.pdf)** — pre-rendered, ready to read.
- **[codeatlas.tex](codeatlas.tex)** — IEEEtran LaTeX source. Compile on
  [Overleaf](https://www.overleaf.com) (new project → upload this file → it uses
  the built-in `IEEEtran` class), or locally with `pdflatex codeatlas` (run twice
  so references resolve).
- **[build_pdf.py](build_pdf.py)** — regenerates `codeatlas.pdf` without a LaTeX
  toolchain:

  ```bash
  pip install reportlab
  python docs/paper/build_pdf.py
  ```

The `.tex` is the authoritative version for submission; the PDF mirrors its
content for readers who don't have LaTeX installed.
