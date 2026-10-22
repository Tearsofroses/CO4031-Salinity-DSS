# 2026-10-22: address the Section 2 review handoff

- **Requested by:** repository user
- **Branch / PR:** `dangsinhhung2109/section-2-business-problem` / [#2](https://github.com/Tearsofroses/CO4031-Salinity-DSS/pull/2)

## What was asked

Reconcile the current Chapter 2 with four proposed LaTeX files and the review
handoff, restore four sections with the correct labels, align requirements with
Chapter 3, reproduce the worked-case numbers, and inspect the compiled PDF.
The supplied preview is a content comparison, not proof of correct layout.

## Changes by report file

- `2.1.Organization-context.tex`: restored `sec:organization`; added the three
  assumed water zones, salinity units, a qualified 4 g/l planning reference,
  three-season calendar, assumed current practice and RC1-RC5. Moved the worked
  case to 2.4. Retained the central business question and objective trade-offs.
- `2.2.Decision-makers.tex`: restored its single primary section label; added
  the six-party stakeholder table and conditional decision-under-risk and
  three-review-per-year classifications. Farmers/cooperatives are affected
  parties rather than direct system users. Unit names and roles remain TBC.
- `2.3.Goals-KPIs.tex`: restored `sec:goals-kpis`; added subsections for G1-G6,
  R1-R7, and data/warehouse requirements. Added costs and technical coefficients,
  retained Inmon and the area/revenue/environmental distinctions. Long tables
  repeat headings across pages and keep the KPI table before requirements.
- `2.4.Decision-process.tex`: restored `sec:simon-phases`; added the four-phase
  table and worked case at 2.4.1, including payoff and plan-comparison tables.
  The Expected column now fits within the text width. Numeric claims distinguish
  conditional reproduction from unverified original-model results.

## Necessary supporting changes

- `report/final/sections/ref.bib`: retained all existing entries; added the
  Department of Water Resources Management's 24 April 2026 report for official
  use of the 4 g/l boundary and Ayers/Westcot's FAO guidance for the dependence
  of irrigation suitability on conditions of use. A canal concentration is not
  a universal rice cutoff or a direct soil-extract conductivity measurement.
- `src/models/worked_case.py`: added a runnable arithmetic audit and a restricted
  B/C/E reconstruction using the repository's existing PuLP dependency. This is
  required by `CLAUDE.md` for numerical report results; it is not claimed to be
  the missing original `agri-project/reports/case-model/model.py`.
- `src/tests/test_worked_case.py`: tests unrounded aggregation and half-up
  presentation, missing-coefficient handling, and a rice-floor perturbation
  against the reconstructed model's marginal value.
- This log and the agent-log index record provenance, scope and unresolved work.
  No preamble, main input sequence, other report chapters or dependencies changed.

## Numeric provenance and verification

The handoff supplies the payoff table, probabilities and allocations. Additional
B/C/E coefficients and limits are explicitly printed in the local group analysis
`D:/Downloads/Business problem and solution options-2.pdf`, pp. 9-12 (Step 4 and
Section 7). Its SHA256 is
`20bdb9ecde8c2e3d690c37972f37e91b7e04c7bccc3a0ff01a1b620536c3fd52`.
All values remain illustrative assumptions, not official or empirical findings.

Run from `src/`: `python -m models.worked_case`.

| Quantity | Reproduced value | Qualification |
|---|---|---|
| Expected payoffs A-E | 39.03, 36.16, 68.88, 170.00, 54.80 million VND/ha/year | Report rounds to 39.0, 36.2, 68.9, 170.0, 54.8. |
| Balanced expected profit | 54.85 billion VND/year | Half-up rounding gives 54.9; use unrounded per-hectare expectations. |
| Rice-first expected profit | 37.595 billion VND/year | Rounds to 37.6. |
| Severe profits, balanced / rice-first | 42.95 / 7.0 billion VND/year | Report displays 43.0 / 7.0. |
| Balanced rice output | 7,000 t/year | B/C/E fixed annual coefficients: 11 / 4.5 / 5 t/ha; not a severe-year guarantee. |
| Balanced water demand | 2,062,500 m3 | B/C/E coefficients: 4,500 / 0 / 3,000 m3/ha; rounds to 2.1 million m3. |
| Balanced labour / investment | 133,375 days / 16,875 million VND | Within assumed limits of 160,000 days and 40,000 million VND. |
| Restricted B/C/E allocation | 375 / 500 / 125 ha | Reproduced with supplied limits and A/D excluded as assumed screens. |
| Local rice-floor marginal cost | 3.1066667 million VND/t | Reproduced by the restricted model and a 6 t perturbation; not original-model validation. |
| Rice-first water | Reported 6.0 million m3 | Not independently reproduced: A's water coefficient is absent. No coefficient was inferred from the reported total. |

The reconstructed limits are 1,000 ha, 3 million m3 water, 160,000 labour days,
40 billion VND investment, a 7,000 t rice floor, and a 500 ha cap for C.
The original model, its simulations, disease-risk screens and priority results
were not found. Their validation is not implied by the reconstruction.

## Chapter 3 compatibility and limits

- The current branch's Chapter 3 is still placeholder text. The actual draft
  inspected is `origin/claude/section-3-proposed-solution-fvx9a9`, commit `8467c6e`.
- Its 3.0 overview refers to `sec:goals-kpis` at lines 17/117 and
  `sec:simon-phases` at line 87; 3.3 refers to the case through
  `sec:simon-phases` at line 49. They now resolve to 2.3 and 2.4 respectively.
- R1-R7 follow the meanings and numbering in `tab:requirements-coverage`.
  G2 is risk and G5 is salinity damage as explicitly requested in this handoff;
  the older group PDF uses a different goal order. The inspected Chapter 3
  source does not hard-code individual G1-G6 or RC1-RC5 references.
- The remote 3.0 Implementation row explicitly leaves the monitoring view TBC.
  The same scope question remains open in 2.4.
- The remote 3.3 says the case goes through all five evaluation steps; that
  claim still needs review because the original simulation and priorities are
  not reproduced here. No Chapter 3 source was changed or merged.
- Chapter 3's direct use of canal-water g/l as soil-extract conductivity in its
  yield example also needs specialist review; Chapter 2 avoids that equivalence.

## Validation

- Full report compiled with `latexmk -interaction=nonstopmode -halt-on-error
  main.tex` (XeLaTeX + Biber). No undefined citations/references or duplicate
  labels; four main Section 2 labels resolve to 2.1, 2.2, 2.3 and 2.4.
- Opened rendered pages 8-16 of the full PDF (printed pages 2-10) and inspected
  all of Chapter 2. Stakeholder/Simon cells are separated, all payoff columns
  including Expected are visible, and six table numbers/captions are ordered.
- No Chapter 2 overfull boxes remain. Existing template header warnings, the
  duplicate page-1 PDF destination and the appendix's two 5.32 pt overfull
  alignments predate these changes; the global template remains untouched.
- Python: 6 tests pass; `ruff check .` passes. PuLP 3.3 emits deprecation
  warnings for APIs already constrained to `<4` in the project's dependency.
- Test-only `.venv` uses system packages plus PuLP/Ruff; it is ignored and not
  committed. No warehouse files changed, so a dbt build is not applicable.

## TBC items for the group

1. Three-zone delineation and local freshwater availability.
2. Local crop dates and the December-May planning window.
3. The assumed current process and RC1-RC5, especially existing model/integration capabilities.
4. Unit names, authority, responsibilities and reporting frequencies.
5. Actual recurring review cycle and evidence for scenario probabilities.
6. All G1-G6 proposed targets, including 15%, 1% and +/-5%.
7. Whether Implementation monitoring is in scope or future work.
8. Every worked-case input and the interpretation of the annual rice floor
   (nominal, expected or severe-scenario production).
9. Original case-model script, A's water coefficient, and agreement of the
   reported baseline water/shadow price with the complete original model.
10. Original risk simulation, suitability/disease screens, priorities and the
    Chapter 3 statement that all five evaluation steps are demonstrated.
