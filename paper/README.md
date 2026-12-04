# Paper

> **Quarantined 2026-12-01 (D-045).** The old Study 1 manuscript, figures and table generators
> were moved to [`legacy/paper/`](../legacy/README.md). They are historical evidence and are
> excluded from the replacement paper described in `UPDATE_PLAN.md`.

Kept here because they are reusable infrastructure, not old results:

- `cas-sc.cls`, `cas-common.sty` — journal LaTeX class;
- `refs.bib` — bibliography;
- `notes/` — figure, format and writing notes. These quote pre-quarantine paths; resolve them
  with the path map in `legacy/README.md`.

The new paper is `main.tex` (CAS class, 18 pages). It reports the verified 3060 and 3080 Ti accuracy
contrasts and the two failed energy-metrology gates, not a G11-R or savings result. Build with
`pdflatex main.tex`, `bibtex main`, then `pdflatex` twice. Do not patch the old manuscript to carry
the replacement claim.
