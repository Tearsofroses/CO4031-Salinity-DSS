# 2026-11-30: resolve open items, simulated usability walkthrough, member roles

**Asked (Thành):** resolve every `\TBC` in the report (fill it if it can be verified, otherwise remove it); run the usability test of Section 5.3 with subagents; fill each member's role by speaker (1 Đặng Sinh Hùng, 2 Trần Quốc Thắng, 3 Châu Kiến Toàn, 4 Nguyễn Duy Thành).

## Done
- **TBCs filled or removed** (no `\TBC`/`\TODO` left in the PDF):
  - D5 licence: CC BY 4.0, linked from the World Bank commodity markets page ("Using this Data → Summary terms of use" → datacatalog public-licenses#cc-by), checked 2026-11-30; `ref.bib` note updated.
  - Implementation phase / monitoring view: stated as future work (consistent with 6.2).
  - Weighted-sum LP: points to `goal_scales` in `src/models/zone_plan.py`.
  - Fifth AHP criterion: kept as the shrimp-only cap.
  - Zone mapping, salinity classification, demo assumptions, KPI targets, 2–10 t/ha bound, AHP-S scores, "group acts for the Department": rephrased as stated assumptions/limitations; markers removed.
- **Usability (5.3):** three Claude Code subagents with personas (deputy director, head of crop production, business student) drove the live Streamlit app with Playwright, saw only the web pages, pressed no Save. Scored against model outputs: 14 of 15 tasks correct, 1 partly; SUS 35.0 / 60.0 / 52.5, mean 49.2 (below 68, does not pass). Section retitled and labelled as a simulated walkthrough; 6.1 and 6.2 updated. Agents' own SUS sums were wrong (40, 57.5); the report uses the standard formula.
- **Appendix A1:** roles by speaker, Share column removed (no shares were given), TODO and date TBCs removed (dates from git history; in-class submission given as its due date).
- **Slides:** 32 (walkthrough results) and 36 (roles by name), notes EN+VI; deck and script rebuilt in project files.

## For a person to check
- Hùng is listed as "Coordinator and business analyst" because TASKS.md pairs those roles with speaker 1's part; change if Thành was the coordinator.
- The walkthrough is not a human test; R6 and G6 still need Department staff.
- App problems found (not fixed): no feedback when a what-if changes nothing, zone-table edits that do not stick, no cost per tonne of rice, profit-only plan on the Optimizer vs AHP-weighted "recommended" plan elsewhere, goal-seek sentence fixed at 10%, OLAP season filter hides tags, Risk table cut off.
