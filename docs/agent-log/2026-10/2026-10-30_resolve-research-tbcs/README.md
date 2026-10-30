# 2026-10-30: resolve research-only TBCs in the report

- **Requested by:** thanh
- **Branch / PR:** claude/project-thread-umysxd / see PR

## What was asked

Resolve every `\TBC` in the report that research can settle; leave those that need the group's input.

## What was done

Based on the findings of 23 Oct 2026 (`agri-project/report-drafts/tbc-research/tbc-findings-2026-10-23.md` in the project files), checked against current `main`:

- 1.1: cited Nguyen 2017 (VJSTE) for 2016 and Park et al. 2022 (Ambio) for 2020; the 70 km Hậu River figure is from Nguyen 2017.
- 2.2: unit names from Decision 08/2025/QĐ-UBND (Sub-departments of Crop Production and Plant Protection, and of Irrigation).
- 3.2: SQL Server sentence rewritten from Microsoft's SQL Server 2025 editions page (Express 50 GB, no Agent, 1.4 GB memory; Developer for dev/test only), table row now SQL Server 2025 Express; replaced the dead dbt "trusted adapters" link with the PyPI pages of dbt-postgres and dbt-sqlserver; merger dates from Art. 2 of Resolution 202/2025/QH15 (in force 12 Jun 2025, new governments from 1 Jul 2025); Kimball pages 150–153 for type 2 (Wiley TOC).
- Slides: group 3, member names from the cover page, in-class date 10 Nov 2026, final deck dated December 2026.

Left for another thread (it is editing the same lines): weather row counts (3.2), D5 licence (3.1), mart names (3.2).

## Open items / to check by a human

- TBCs that need the group: zones (2.1, 4.1 demo inputs), the group acting for the Department (1.2), current practice (2.1), Implementation phase / monitoring view (2.4, 3.0), KPI targets (2.3), candidate scores (3.0), scenario classification rule (3.1), weighted-sum scaling (3.3), fifth AHP criterion (3.3), member roles and contributions (Appendix 1).
- No local LaTeX: the PDF build is checked by CI.
