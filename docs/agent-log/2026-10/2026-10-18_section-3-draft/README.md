# 2026-10-18: Section 3 (Proposed Solution) draft

- **Requested by:** tearsofrose (@Tearsofroses)
- **Branch / PR:** claude/section-3-proposed-solution-fvx9a9 / draft PR

## What was asked

Draft report Section 3 "Proposed Solution" for review, consistent with what Section 2 (written by teammates this week) will cover, without writing Sections 1 or 2.

## What was done

- Wrote `report/final/sections/3.ProposedSolution/3.0`–`3.3` inside the existing outline (no `main.tex` changes): solution choice (S0–S5 scored with AHP weights), architecture, DSS components and classification, phase mapping, requirements coverage, scope; data sources, ELT pipeline, integration conflicts, salinity scenarios, load schedule; DW approach, bus matrix, grain, star schema, dimensions, SCD Type 2 province, measures, marts, OLAP operations, data quality; model variables, evaluation ladder, Maas–Hoffman screen, decision table, LP formulation (incl. AHP-weighted objective and shadow prices), what-if and goal seek, Monte Carlo, AHP, model integration.
- Three TikZ figures with sources in `report/final/images/figures/src/` (architecture, star schema, model flow); compiled PDFs in `images/figures/`.
- Six bibliography entries for the data sources and the Sóc Trăng study.
- Source material: `agri-project/reports/Business problem and solution options.pdf`, `DW concepts for the crop planning DSS.md`, course notes ch. 6–7, and the code in `src/`.

## Numbers and where they come from

- Table 3.1 weights (0.327 / 0.188 / 0.188 / 0.099 ×3, λmax 6.014, CR 0.002) recomputed with `src/models/ahp.py` from the group's 6×6 judgement matrix; weighted scores are the group's 1–5 scores × these weights.
- Table of `dim_province` rows follows from `dim_province.sql` and the current seed.
- No DW results are reported yet (no data downloaded).

## Open items / to check by a human

- All `\TBC{…}` items in Section 3 (criteria and scores, zones, merger date, scenario rule, mart names, weighted LP objective, 5th AHP criterion, keep the 1,000 ha case in Ch. 2 or move it).
- Bibliography entries `fao61`, `truong2024socTrang`, `wb-pinksheet`, `nso-pxweb`, `open-meteo`, `wfp-hdx` were taken from the group's research notes, not checked against the originals in this session (see their `note` fields).
- Requirement numbering R1–R7 must match Section 2.3.
