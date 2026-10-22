# 2026-10-22: remove editorial placeholders from Chapter 2

- **Requested by:** repository user
- **Branch / PR:** `dangsinhhung2109/section-2-business-problem` / [#2](https://github.com/Tearsofroses/CO4031-Salinity-DSS/pull/2)

## Request and changes

Remove confirmation markers from the report instead of leaving reviewer tasks
in its body. Revised all four Chapter 2 files into normal academic prose:

- Planning zones, the calendar, baseline process and stakeholder functions are
  explicitly defined as the project's analytical assumptions and proposed workflow.
- KPI targets remain proposals, and the worked case remains illustrative.
- Implementation describes organizational execution and feedback without making
  an unsupported claim about an implemented monitoring feature.
- The annual rice-floor interpretation and restricted shadow-price calculation
  are stated directly. The existing footnote preserves the provenance limit of
  the quoted rice-first water total; no missing coefficient was invented.
- Removed editorial requests about obtaining files and resolving the separate
  Chapter 3 draft. Earlier logs remain historical records of the review.

## Validation

The full report builds successfully with XeLaTeX/Biber through `latexmk`.
No confirmation or work-to-do macros remain in the four Chapter 2 source files.
No Chapter 2 overfull boxes or unresolved references/citations are introduced.
Four sections, labels, six tables, numerical inputs and the supporting Python
model/tests are preserved. Existing global template/appendix warnings remain.
