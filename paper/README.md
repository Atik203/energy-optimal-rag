# Paper

> **Quarantined 2026-12-01 (D-045).** The old Study 1 manuscript, figures and table generators
> were moved to [`legacy/paper/`](../legacy/README.md). They are historical evidence and are
> excluded from the replacement paper described in `UPDATE_PLAN.md`.

Kept here because they are reusable infrastructure, not old results:

- `cas-sc.cls`, `cas-common.sty` — journal LaTeX class;
- `refs.bib` — bibliography;
- `notes/` — figure, format and writing notes. These quote pre-quarantine paths; resolve them
  with the path map in `legacy/README.md`.

The new paper is `main.tex` (CAS class). It reports the verified 3060 and 3080 Ti accuracy
contrasts, the two failed energy-metrology sessions, and the valid **energy-v2** G11-R result
(block saving 72.56 %; accuracy -2.65 pp). Build with `pdflatex main.tex`, `bibtex main`, then
`pdflatex` twice. Do not patch the old manuscript to carry the replacement claim.
