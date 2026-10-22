# 2026-10-22: resolve reviews and merge Sections 1–3

- **Requested by:** thanh
- **Branch / PR:** `intro-chapter1` / #3, `dangsinhhung2109/section-2-business-problem` / #2, `claude/section-3-proposed-solution-fvx9a9` / #1

## What was asked

Fix the open review findings on the Chapter 1 and Chapter 2 PRs, then merge #3, #2 and the Chapter 3 PR into `main` and confirm the report builds.

## What was done

- **#3 (Chapter 1):** 1.1 rewritten from a data warehouse tutorial into context (dry-season salinity and the 4 g/l line, the 2025 merger, the seasonal planning decision) and "why a DSS"; Inmon 4e and Turban 9e instead of Inmon 3e and Turban 7e; four DSS subsystems; zones, full data scope and References line in 1.2–1.3; overfull lines fixed. Squash-merged.
- **#2 (Chapter 2):** crop A's coefficients (15.5 t/ha, 7,500 m³/ha) added to `src/models/worked_case.py` from the group's case-model script, so the rice-first 6.0 M m³ is reproduced and the "unverified" footnote removed; tests updated (4 pass, ruff clean). `\TBC` restored on zones, current practice, unit names, KPI targets and Implementation scope; "resource use" in the central question. Marked ready for review and squash-merged.
- **#1 (Chapter 3):** merged `main`; `ref.bib` and this index resolved as the union of entries. Requirements coverage now points to `sec:requirements`; the worked case is referenced at `sec:worked-case`. `\emergencystretch` added in `main.tex` and one `\path` to remove most overfull lines.
- Full report builds with XeLaTeX + Biber, no undefined references or citations.

## Open items / to check by a human

- Chapter 1: `\TODO` for a source on the 2016 and 2020 salinity events (no source in the project files could be opened to check the figures).
- Kimball (2013) is cited in 1.1 without page numbers; confirm with the member who has the book.
- Zones (former provinces or salinity bands) remain `\TBC` in Chapters 1–3.
