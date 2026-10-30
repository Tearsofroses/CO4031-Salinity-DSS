# 2026-10-30: tighten report chapters 1–3

- **Requested by:** Thành (tearsofrose)
- **Branch / PR:** claude/project-thread-byomz9 / see PR

## What was asked

Make Chapters 1–3 concise, after reading Group 7's report. Remove the overlap between Ch1 and Ch2 so each fact appears in one place. Reduce the salinity and weather detail in 2.1 to the gist of each zone. Decide whether the worked case is worth keeping. Go through every subsection and keep, shorten, merge or cut it. A draft was reviewed on 22 Oct (project files `agri-project/report-drafts/tighten-ch1-3/`), then reapplied on top of main after the PostgreSQL (#5) and NASA POWER / demo (#6, #7) merges.

## What was done

- Ch1: 1.1.1 keeps the motivation only; 1.1.2's four reasons became one paragraph that points to Ch2–3; 1.2 scope points to 2.1, 2.2, 3.2; 1.3 is one paragraph.
- Ch2: 2.1 has a three-row zones table (`tab:zones`) and two sentences on salinity; 2.2 classification merged into one paragraph, and its variables paragraph now points to `tab:model-variables`; 2.3.3 dropped the data-category table, which duplicated `tab:data-sources`; 2.4.1 worked case trimmed to the payoff table plus one sentence comparing the plans (coefficients and shadow price to go to 5.2 as the LP hand-check).
- Ch3: repetition removed only. 3.2.5 Load schedule merged into 3.2.2 (`sec:load-schedule` references in 4.1 and 4.7 now point to `sec:etl-pipeline`); the Kimball four-step list became one sentence; the Kimball citation moved from Ch1 to 3.3.1 and 3.3.5. PostgreSQL and NASA POWER content from main is kept, and the platform comparison is unchanged.
- The zones TBC was in three places and is now only in 2.1. The "group acts for the Department" TBC moved to 1.2. All other TODO and TBC markers are kept.

## Result

Report 60 → 52 pages; Ch1–3 38 → 30 pages (Ch1 4 → 2, Ch2 9 → 6, Ch3 25 → 22). No undefined references.

## Open items / to check by a human

- Table 2.1 places the transition band in former Sóc Trăng (as the worked case does); confirm.
- Move the cut worked-case arithmetic (rice and water coefficients, 3.1 M VND/t shadow price) into 5.2 Model validation.
