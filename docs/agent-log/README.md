# Agent log

One folder per agent (Claude) session: `docs/agent-log/YYYY-MM/YYYY-MM-DD_<topic>/README.md` (copy `_TEMPLATE.md`). Newest first.

| Date | Folder | Summary |
|---|---|---|
| 2026-11-11 | [2026-11/2026-11-11_lecturer-feedback](2026-11/2026-11-11_lecturer-feedback/) | Lecturer's feedback: dss decision store with AHP sessions and saved plans, AHP-weighted LP, AHP-S vs AHP-P, stakeholder evidence log, KPI gap marts, Chapter 2 rebuilt (gap analysis, problem tree). |
| 2026-11-10 | [2026-11/2026-11-10_agri-dashboard-theme](2026-11/2026-11-10_agri-dashboard-theme/) | Agricultural, projector-friendly theme: Streamlit config, validated land-use and criteria colours, Plotly template, full-contrast captions and table labels. |
| 2026-10-30 | [2026-10/2026-10-30_resolve-research-tbcs](2026-10/2026-10-30_resolve-research-tbcs/) | Resolved the research-only TBCs (2016/2020 sources, Department unit names, SQL Server 2025 terms, merger dates, Kimball pages, slide title pages); listed the group-decision TBCs. |
| 2026-10-30 | [2026-10/2026-10-30_demo-run-ahp-sliders](2026-10/2026-10-30_demo-run-ahp-sliders/) | Fresh setup and demo rehearsal on PostgreSQL (dbt 39/39, all pages load); fixed AHP sliders silently flipping other pairs on rerun (duplicate labels), with a regression test. |
| 2026-10-27 | [2026-10/2026-10-27_report-demo-dashboard](2026-10/2026-10-27_report-demo-dashboard/) | Chapter 4 written around the demo app with five screenshots and illustrative-input labels; weather source switched from Open-Meteo to NASA POWER in Chapter 3 and the architecture figure. |
| 2026-10-27 | [2026-10/2026-10-27_demo-dashboard](2026-10/2026-10-27_demo-dashboard/) | Working Streamlit demo on PostgreSQL: real NSO/NASA POWER/WFP data through dbt facts and marts, per-zone LP, Monte Carlo and AHP pages built on the Sóc Trăng worked case. |
| 2026-10-23 | [2026-10/2026-10-23_postgres-warehouse](2026-10/2026-10-23_postgres-warehouse/) | After lecturer feedback, compared six DW platforms and moved the warehouse from DuckDB to PostgreSQL 16 (Docker, raw loader, read-only app role, CI); report 3.3.2 platform comparison. |
| 2026-10-22 | [2026-10/2026-10-22_report-front-matter](2026-10/2026-10-22_report-front-matter/) | Cover page members, abstract, short header, biber magic comment; pinned TeX Gyre Termes and added a CI job that builds the report PDF. |
| 2026-10-22 | [2026-10/2026-10-22_merge-sections-1-3](2026-10/2026-10-22_merge-sections-1-3/) | Fixed review findings on Chapters 1–2, merged PRs #3, #2 and #1, aligned Chapter 3 links to Chapter 2, checked the full build. |
| 2026-10-22 | [2026-10/2026-10-22_section-2-final-prose](2026-10/2026-10-22_section-2-final-prose/) | Removed editorial confirmation markers from Chapter 2 and expressed assumptions, scope and verification limits in normal academic prose. |
| 2026-10-22 | [2026-10/2026-10-22_section-2-review-handoff](2026-10/2026-10-22_section-2-review-handoff/) | Restored four Section 2 sections, aligned goals and requirements with Chapter 3, reconstructed worked-case arithmetic with explicit limits, and inspected the full Chapter 2 PDF. |
| 2026-10-20 | [2026-10/2026-10-20_section-2-citation-refinement](2026-10/2026-10-20_section-2-citation-refinement/) | Shortened Section 2, consolidated repeated textbook citations, added verified official/domain references and Inmon attribution, and checked the LaTeX build. |
| 2026-10-20 | [2026-10/2026-10-20_section-2-business-problem](2026-10/2026-10-20_section-2-business-problem/) | Finalized Section 2 with three subsections and two tables, verified the LaTeX build, and prepared the feature branch for review and synchronization. |
| 2026-10-18 | [2026-10/2026-10-18_section-3-draft](2026-10/2026-10-18_section-3-draft/) | Draft of report Section 3 Proposed Solution (3.0–3.3), three TikZ figures, data-source bibliography entries. |
| 2026-10-18 | [2026-10/2026-10-18_repo-setup](2026-10/2026-10-18_repo-setup/) | Repository created from the approved structure (modelled on DACN): report + two Beamer decks, src skeleton (ingestion, dbt + DuckDB, models, Streamlit), workflow docs, CI. |
