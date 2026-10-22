# 2026-10-22: Report front matter, header and build fixes

- **Requested by:** Nguyễn Duy Thành
- **Branch / PR:** thanh/report-front-matter / not opened yet

## What was asked
1. Members, group number (3) and month (October) on the cover page.
2. An abstract.
3. Fix the page header, where the university name and course name overlapped.
4. Citations showing as bold keys instead of numbers.
5. Cross-references showing as `??`.

## What was done
- `sections/cover-page.tex`: four members with student IDs, October 2026; `\groupno` set to 3 in `main.tex`.
- `sections/abstract.tex`: one paragraph (decision, decision makers, DW, four tools, Simon phases) plus keywords. The only figure quoted is the AHP solution score 4.32 from Table `tab:solution-scores` (`src/models/ahp.py`).
- Header: left side shortened to "HCMUT"; course name kept in full on the right.
- Items 4 and 5 had one cause: the editor ran a single XeLaTeX pass (because of the `% !TeX program` magic comment) without biber or reruns. Added `% !BIB program = biber` to `main.tex` so LaTeX Workshop/TeXstudio run the full cycle. `latexmk main.tex` already resolved every citation and reference.
- Same PDF for everyone: `main.tex` now always loads TeX Gyre Termes by file name (it used to fall back from Times New Roman to Termes to DejaVu Serif depending on the machine, which changed page breaks). New `report` job in `.github/workflows/ci.yml` builds the report in the frozen `texlive/texlive:TL2025-historic` image, fails on undefined citations or references, and uploads `report-pdf` as an artifact. `report/final/README.md` updated.
- Added `\pagenumbering{Alph}` before the cover to remove the duplicate `page.1` anchor warning.

## Open items / to check by a human
- Abstract ends with a `\TODO` for the main evaluation result; fill it in once Chapter 5 has results.
- 20 overfull-box warnings were already there before this session (e.g. an overfull `\vbox` on page 22); not touched.
- Appendix A1 still has `\TBC{Member N}` placeholders.
