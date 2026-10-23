# Team workflow

Read this once, then follow it every week. Questions → ask the coordinator (Member 1) or the repo owner.

## 1. Branches

| Branch | Rule |
|---|---|
| `main` | Always builds (report compiles, CI green). Changed **only** by a pull request with **one reviewer**. Nobody pushes to it directly. |
| `<member>/<topic>` | Short-lived feature branch, e.g. `thanh/ahp-page`, `minh/nso-download`. One topic per branch; delete it after the merge. |

Work mostly in the folders you own (`TASKS.md` §1). Editing someone else's file is fine when they agree; name them in the PR.

## 2. Weekly cycle

| When | What |
|---|---|
| Check-in (30 min, day \TBC) | Look at last week's ticks in `TASKS.md`, pick this week's tasks, write notes in `docs/meetings/YYYY-MM-DD/README.md`. |
| During the week | `git switch main && git pull`, then `git switch -c <you>/<topic>`. Small commits, `git push -u origin <you>/<topic>` at the end of every work day. |
| When a task is done | Open a PR to `main`, request one reviewer (see `TASKS.md` §1 "Reviews"), merge after approval + green CI (squash or merge commit, either is fine). |
| Stuck > 2 days | Say so in the group chat; Member 1 moves work around. |

## 3. Commit messages

```
<type>(<scope>): <what changed> [<owner>]
```

- `type`: `report` (LaTeX report), `slides` (Beamer decks), `feat` (app code), `dw` (dbt models/seeds), `fix`, `test`, `docs` (Markdown, meeting notes, logs), `chore` (config, CI, gitignore).
- `scope` (optional): report section (`3.2`), page (`optimizer`), or module (`ingestion`).
- Present tense, ≤ 72 characters, one logical change per commit.
- Examples: `report(2): add decision makers table [m1]` · `dw(dims): add dim_province SCD2 [m3]` · `feat(optimizer): goal seek on target profit [m4]`

## 4. Where things go

| What | Where |
|---|---|
| Report text | `report/final/sections/<N>.<Chapter>/<N.M>.<Name>.tex` (outline changes → `main.tex`, ask the group first) |
| Bibliography (report + slides) | `report/final/sections/ref.bib` (alphabetical, every key complete or with a `note`) |
| Figures | `report/final/images/figures/` (PNG/PDF), sources in `figures/src/`; slides reuse them |
| Slides | `report/slides-inclass/sections/`, `report/slides-final/sections/` |
| Downloaders, data checks | `src/ingestion/` |
| Star schema, marts | `src/warehouse/` (dbt) |
| LP / Monte Carlo / AHP | `src/models/` (no Streamlit code here), tests in `src/tests/` |
| App pages | `src/app/pages/` (one file per page), DB access only via `src/app/db.py` |
| Prototypes | `src/notebooks/` (clear outputs before committing) |
| Meeting notes | `docs/meetings/YYYY-MM-DD/README.md` |
| Course files, papers we cite | `docs/reference/` (≤ 10 MB each), listed in its README |
| Video storyline, scripts | `video/` (the video itself on Drive) |
| Claude session logs | `docs/agent-log/YYYY-MM/YYYY-MM-DD_<topic>/` + a row in `docs/agent-log/README.md` |

**Never commit:** `src/data/` (raw files, Parquet, `agri.dump`), `.env`, API keys, recordings, LaTeX build outputs. Share the warehouse dump `agri.dump` through Drive (link in `src/data/README.md`).

## 5. Before opening a pull request

```bash
cd report/final && latexmk main.tex                        # if you touched the report
cd src && pytest -q && ruff check .                        # if you touched code
cd src/warehouse && dbt build --profiles-dir .             # if you touched the warehouse
```

Then fill in the PR template.

## 6. Git cheat sheet

```bash
git switch main && git pull                 # get everyone's merged work
git switch -c m2/nso-download               # start a feature branch
git add <files> && git commit -m "feat(ingestion): download NSO crop table [m2]"
git push -u origin m2/nso-download          # first push; later just `git push`
git merge origin/main                       # bring new main into your branch (no rebase after pushing)
git merge --abort                           # cancel a merge that went wrong
git restore <file>                          # throw away uncommitted edits to a file
```

Never `git push --force` to a branch someone else uses.
