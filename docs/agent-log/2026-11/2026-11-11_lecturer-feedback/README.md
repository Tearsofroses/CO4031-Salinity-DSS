# 2026-11-11: Lecturer's feedback after the in-class talk (workstreams A-D)

- **Requested by:** Châu Kiến Toàn
- **Branch / PR:** toan/lecturer-feedback (9 commits, not pushed) / not opened yet

## What was asked

Carry out the plan in `docs/meetings/2026-11-10/Group3_KeHoach_SauGiuaKy_2026-11-11.pdf`, which answers the lecturer's four comments of 10 Nov 2026, without going beyond it:
1. AHP priorities in the model base: move the weights into the data warehouse (C).
2. The AHP on the dashboard differs from the AHP on the slide that chose the solution: keep both, separate them clearly (D).
3. Problem definition: gather the problems from users and stakeholders (A, secondary sources only).
4. Problem = gap between the current state and the target (B).

## What was done

**C: AHP weights in the warehouse**
- `src/warehouse/init/02-decision-store.sh`: schema `dss` (ahp_session, ahp_judgement, ahp_weight, plan_run, plan_allocation) and role `dss_writer` (insert into dss only; reads dw, marts). Run by hand on an existing volume; added to CI, `.env.example`, `docker-compose.yml`, README.
- Seeds in `dw`: `ahp_criterion`, `ahp_default_judgement` (replaces the `DEFAULTS` dict in the AHP page), `decision_maker`. dss declared as a dbt source with tests (weights sum to 1, accepted iff CR <= 0.10, weighted plans use accepted AHP-P sessions).
- `models/ahp.py`: `matrix_from_judgements`, `judgements_from_matrix`, `lambda_max`, `combine` (geometric mean).
- `models/zone_plan.py`: weighted objective of report eq. `lp-weighted` (`objective="weighted"`, `goal_scales`, `LP_GOALS`), `zone_from_dict`.
- `app/db.py`: `get_writer()` and the decision-store read/write functions. AHP page: who is judging, start from seed or a saved session, save (CR <= 0.10 only), combine sessions. Optimizer: "AHP-weighted goals" objective from a saved session, "Save this plan". Risk Simulator and Home test the saved plan with the zone inputs it was saved with (`ui.plans_to_test`).
- `app/record_solution_ahp.py`: stores AHP-S as session #1 (CR 0.0022, weights 0.327/0.188/0.188/0.099x3, reproducing report Table tab:solution-scores; the 6x6 judgements were not recorded before and were reconstructed so they give exactly those weights, lambda_max 6.014 and CR 0.002).

**D: two AHPs**
- Report 3.0: Table `tab:two-ahp` (AHP-S vs AHP-P), architecture text and figure (decision store, save/read arrows), meeting flow, staged delivery. 3.3 and 4.5 open with "AHP-P". App: note on the AHP page and a read-only AHP-S expander. In-class slide 6 title now starts "AHP-S"; final deck has a two-AHP slide.

**A: stakeholder problems**
- Evidence log `docs/reference/stakeholder-evidence.md` (25 entries E01-E25, opened 2026-11-11 by a research subagent) and `stakeholder-evidence.bib`, merged into `ref.bib`. Spot-checked in this session: Report 315/BC-STC rice figures, Nhân Dân 2023 (28,000 ha in 2015-16), Thanh Tra 2020 (2,160 ha, 185,000 ha).
- Report Ch. 2 restructured (as in the plan): 2.1 Organization context, 2.2 Stakeholders and the problems they report (old decision-makers table + Table `tab:stakeholder-problems`), 2.3 Gap analysis (new), 2.4 Root causes and problem statement (new; problem tree figure; root causes 5 -> 4), 2.5 Goals/KPIs, 2.6 Decision process. Labels kept, so cross-references still resolve. Limitation added in 6.2.

**B: gap analysis**
- Seeds `kpi_target`, `kpi_evidence`; marts `mart_kpi_current`, `mart_kpi_gap` (G5 share = cited hectares / NSO planted area in the warehouse). Home page block "Why plan differently" with chart, sentence (`insights.gap_sentence`) and table. Report Table `tab:gap-analysis` and Figure `fig:gap-chart` (`figures/src/gap-chart.tex`, data exported from the mart to `figures/src/data/kpi-gap.csv`).

**Checks:** `ruff check` clean; `pytest` 49 passed (11 new in `tests/test_decision_store.py`, incl. AHP -> LP -> MC end to end and AppTest of three pages with a saved plan); `dbt build` 64 PASS; report and final slides build without undefined references. Test rows were deleted afterwards; the store holds only AHP-S #1.

## Open items / to check by a human

- Screenshots of the AHP page and Optimizer are out of date (`\TODO` in 4.5); the numbers in 4.5 for the weighted LP use case-model inputs.
- `\TBC`: weighted objective with ideal-value scaling; targets for G2, G4 (60 days is the group's proposal), G5, G6.
- Nhân Dân article E04 (`nhandan2025adapt`): displayed date conflicts with its content; check before relying on the date.
- 2015-16 damaged share (14.79%) is an upper estimate (whole dry season vs winter-spring area).
- Plans are saved by a button rather than on every solve (avoids a row per rerun).
- `models/worked_case.py` is not ruff-formatted (pre-existing, untouched).
