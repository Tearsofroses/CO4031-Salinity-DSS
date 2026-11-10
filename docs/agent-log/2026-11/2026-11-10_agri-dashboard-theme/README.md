# 2026-11-10: agricultural, projector-friendly colours for the dashboard

- **Requested by:** Toàn
- **Branch / PR:** toan/agri-theme / not opened yet

## What was asked

Re-colour the Streamlit dashboard with an agricultural theme. Text, figures and images must contrast strongly with the background so the app stays readable on a projector.

## What was done

- `src/.streamlit/config.toml` (new): light theme on a warm "rice paper" page (`#fbfaf5`) with near-black ink (`#17200f`, 16:1), deep paddy-green accents, a dark-green sidebar (text 10:1), visible widget borders (3.4:1), 17 px base font and bold metric values. Alert, badge and delta colours are redefined so their text is at least 7:1 on its tinted background (the insight boxes use `st.info`). Streamlit reads the file when it is started from `src/`, as in the build instructions.
- `src/app/ui.py`, colours: named agricultural hues (paddy green, ripe-rice brown, brackish teal, shrimp orange, fresh-water blue, vegetable purple), each at least 3:1 on the page. Land uses and AHP criteria get colours that mean something (A three rice crops = paddy green, C rice-shrimp = brackish teal, D shrimp only = shrimp orange; profit = harvest brown, downside risk = shrimp orange, food security = paddy green, resource use = water blue). Every pair drawn side by side (all land-use pairs that can share a zone's bar, the AHP stack, the first three line colours) was checked with the dataviz palette validator: OKLab ΔE ≥ 8 under simulated protanopia and deuteranopia, ≥ 15 under normal vision.
- `src/app/ui.py`, charts: a Plotly template `agri` (15–17 px text in ink, solid axis lines, light grid, 3 px lines, 2 px page-coloured gaps between bars, horizontal bar labels, darker dotted reference lines with a page-coloured label box) and `plot(fig)`, used by every page instead of `st.plotly_chart`. It picks ink or white for the numbers inside each bar, whichever contrasts more (≥ 4.9:1 for every hue).
- `src/app/ui.py`, text: `page_setup(title)` replaces `st.set_page_config` on every page and removes the 60 % opacity Streamlit puts on captions (4.4:1 → 9.4:1). `show_table(df, fmt)` replaces `st.dataframe` where the index holds labels: Streamlit draws index cells faded (4.4:1) and ignores Styler colours on them, so the labels become an ordinary column. The Optimizer's zone table shows the zone as a locked column for the same reason.
- Pages: grey reference lines → `REFERENCE` (9.7:1); weather bars → severe salinity years in shrimp orange, other years in water blue; Risk mean vs worst 5 % → paddy green vs shrimp orange, chart 380 px high so its labels fit; dry-month highlight → straw tint (ink 12.9:1).

## Result

`ruff check` clean. pytest: 35 passed; `test_ahp_page` timed out at its 60 s limit on this machine, but the same page's first run takes 262 s here with the code before and after this change, and the test's own steps pass on the final code with a 900 s timeout, so the timeout is the machine, not the theme. Screenshots at 1600 × 900 of Home, Optimizer, Risk and AHP from the running app; OLAP Explorer and Data Quality were checked with random stand-in data because no warehouse was running (Docker was off).

## Open items / to check by a human

- Later the same day the warehouse was built from the dataset bundle (`src/co4031-datasets`, dbt PASS=39) and all six pages loaded without errors. That run found and fixed a `show_table` crash on the Data Quality pivot (two-level index).
- The screenshots in `report/final/images/figures/app/` and the slides still show the old colours; retake them.
- The theme keys were checked on Streamlit 1.67. An older Streamlit (the minimum in `pyproject.toml` is 1.46) ignores keys it does not know, with a warning, and keeps its defaults for those.
- With the 17 px font the Optimizer's zone table scrolls sideways at 1600 px; lower `baseFontSize` to 16 if that matters more than text size.
