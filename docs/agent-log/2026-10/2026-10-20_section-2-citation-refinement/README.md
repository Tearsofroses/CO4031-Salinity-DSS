# 2026-10-20: refine Section 2 citations and academic writing

- **Requested by:** repository user
- **Branch / PR:** `dangsinhhung2109/section-2-business-problem` / [#2](https://github.com/Tearsofroses/CO4031-Salinity-DSS/pull/2)

## What was asked

Make Section 2 a concise business problem analysis with selective theoretical
attribution and evidence for external factual claims. Preserve its three
subsections, useful tables, and the other report sections.

## What was done

- Shortened all four existing Section 2 source files while retaining the two
  tables, central question, illustrative example, and analytical qualifications.
- Consolidated three `turban2011dss` citations into one at the initial introduction
  of the decision frameworks. Removed its repeated citations from the process
  application and warehouse justification.
- Added one Inmon citation for the warehouse characteristics, supported by the
  publisher's Chapter 1 excerpt. The agricultural applications remain the
  group's own analysis without textbook citations.
- Added Resolution 202/2025/QH15 for the administrative restructuring and
  Le Thanh Hung's FAO-hosted contribution for the seasonal salinity context.
- Retained the existing bibliography entry, which is still used in the report
  and both slide decks. No bibliography entries were removed.
- Compiled the full report successfully with XeLaTeX/Biber through `latexmk`.
  All four cited keys resolve; Section 2 has no overfull boxes. The pre-existing
  template header and appendix warnings remain.

## Sources checked

- [Resolution metadata and signed original](https://chinhphu.vn/?classid=1&docid=213930&orggroupid=1&pageid=27160): issuing body, title, and date; restructuring of the provincial units.
- [FAO contribution](https://www.fao.org/4/y1187e/y1187e23.htm) and [publication contents](https://www.fao.org/4/y1187e/y1187e00.htm): author, title, publication year, and seasonal rice/shrimp context.
- [Inmon publisher's excerpt](https://catalogimages.wiley.com/images/db/pdf/9780764599446.excerpt.pdf): historical, integrated, subject-oriented decision-support data and stable analytical records.

## Open items / to check by a human

- Member 4 remains the designated Chapter 2 reviewer; their GitHub handle is not
  recorded in `TASKS.md`, so the PR remains a draft pending that handoff.
- Section 3 is still on its separate branch. Its bibliography entries were
  inspected but were not imported or removed as part of this revision.
- The earlier log's missing reference for the restructuring context is addressed
  by the new official resolution entry. The Department remains the planning
  organization adopted for this project, without claims of an empirical audit
  of its internal systems or procedures.
