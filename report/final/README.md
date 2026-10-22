# Final report (LaTeX)

## Compile
- Engine: **XeLaTeX** (Vietnamese names), bibliography **biblatex + biber**. `latexmkrc` selects both.
- Local build: `latexmk main.tex` in this folder → `main.pdf`. Manually: `xelatex main`, `biber main`, `xelatex main` twice.
- Clean: `latexmk -c` (keeps the PDF), `latexmk -C` (removes it too).
- Needs TeX Live (2023+) or MiKTeX with `latexmk`, `biber`, the TeX Gyre fonts (`tex-gyre`) and the packages in `main.tex`. Font: TeX Gyre Termes everywhere, so page breaks match between machines.
- Use `latexmk` (or Overleaf), not a single XeLaTeX pass: without biber and the reruns, citations show as bold keys and references as `??`.
- **Reference PDF:** CI builds the report on every pull request and push to `main` (TeX Live 2025) and fails on undefined citations or references. Download `report-pdf` from the run's *Artifacts*; that is the copy to review and submit.
- Overleaf works too: Menu → Compiler → XeLaTeX.

## Structure (CO4031 project description)

| Chapter | Folder | Owner |
|---|---|---|
| Abstract | `sections/abstract.tex` | Member 1 |
| 1 Introduction | `sections/1.Introduction/` | Member 1 |
| 2 Business problem definition | `sections/2.BusinessProblem/` | Member 1 |
| 3 Proposed solution (3.1 data + ETL, 3.2 DW design, 3.3 models) | `sections/3.ProposedSolution/` | Members 2, 3, 1+2+4 |
| 4 Application development | `sections/4.ApplicationDevelopment/` | Member 3 + each page's owner |
| 5 Evaluation | `sections/5.Evaluation/` | Member 4 (+ Member 2 for data quality) |
| 6 Conclusion | `sections/6.Conclusion/` | Member 1 |
| Appendix 1 Teamwork report | `sections/appendixes/A1.Teamwork.tex` | Member 1 |

## Conventions
- `\TODO{…}` (red): work still to do. `\TBC{…}` (orange): awaiting confirmation. Search for both before each submission; the final PDF has none.
- Labels: `chapter:`, `sec:`, `tab:`, `fig:`, `eq:`, `app:` + kebab-case. Check duplicates: `grep -rhoE '\\label\{[^}]+\}' sections | sort | uniq -d`.
- Figures go in `images/figures/` with their source in `images/figures/src/`.
