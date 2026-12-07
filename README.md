# megacap_attention

**Lost in Nvidia's Shadow: Investor Attention and Mega-Cap Earnings Days** (FIN 552)

Do mega-cap earnings announcements take investor attention away from smaller firms
that announce on the same day, and does that change how their earnings news is priced?

**Answer:** attention falls (2.6% fewer Wikipedia views than other firms reporting the same week), but prices react the same.
In a regression on all 74,858 non-mega-cap announcements, 2018–2025, the change in the
earnings response on mega-cap days is β₃ = 0.04 (t = 0.21).

[![Docs](https://github.com/FIN-552-Applied-Econometrics-Research/megacap_attention/actions/workflows/docs.yml/badge.svg)](https://github.com/FIN-552-Applied-Econometrics-Research/megacap_attention/actions/workflows/docs.yml)

### 📄 [Read the project site →](https://fin-552-applied-econometrics-research.github.io/megacap_attention/)

Introduction, methodology, experiments, results and the data guide. The site
rebuilds automatically whenever something in `docs/` is pushed to `main`.

## Repo layout

```
src/              numbered scripts, run in order (00_, 01_, ...)
notebooks/        exploration only; final logic goes in src/
data/raw/         raw WRDS pulls          (git-ignored, never pushed)
data/processed/   cleaned / merged data   (git-ignored, never pushed)
output/tables/    regression tables
output/figures/   charts
docs/             data guide and other documentation
paper/            LaTeX for the paper (main.tex), story.tex, proposal.tex, references.bib
bloomberg/        instructions for pulling Bloomberg news readership (src/20_bloomberg.py)
slides/           presentation files
```

> **WRDS data must never be pushed.** The licence does not allow redistribution.
> `.gitignore` blocks everything in `data/` except the empty `.gitkeep` placeholders.
> Each of us pulls the data on our own machine with our own WRDS account.

## Setup (once)

```powershell
git clone <repo-url>
cd megacap_attention
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Use the `.venv` rather than Anaconda's base environment. Base can carry old packages
(e.g. `xarray`) that break `linearmodels` under NumPy 2.

## Run the steps in order

Run every script from the repo root with the `.venv` active.

| Step | Command | What it does | Needs WRDS |
|---|---|---|---|
| 0a | `python src/00_hello_world.py` | Checks that every package imports and every folder exists | No |
| 0b | `python src/00_check_wrds_access.py --user <wrds_username>` | Confirms access to CRSP, Compustat, I/B/E/S and Fama-French, and prints the latest date in each. Saves `output/wrds_access_check.md` | Yes |
| 1 | `python src/01_edgar.py` | Downloads the exact SEC acceptance time of every 8-K Item 2.02 (earnings) filing, 2018–2025. Saves `data/raw/edgar_202.parquet`. About 20–40 min, and it resumes if interrupted. Test first with `--limit 50` or `--check-only` | No (needs `.env`) |
| 2 | `python src/02_reaction_day.py` | Adds the reaction day (first trading day the market can react) to every release and lists the mega-cap reaction days. Saves `data/processed/announcements.parquet` and `megacap_days.csv`. `--check` runs the Nvidia 26 Aug 2026 check | No (`--check` needs `.env`) |
| 3 | `python src/03_links.py --user <wrds_username>` | Links every announcement CIK → GVKEY → PERMNO → I/B/E/S ticker and flags US common stocks. Saves `data/processed/links.parquet` and `output/match_rate.md`. WRDS tables are cached in `data/raw/wrds_*.parquet` (`--refresh` to re-pull) | Yes |
| 4 | `python src/04_sue.py --user <wrds_username>` | Earnings surprise: SUE = (actual EPS − median consensus) / price before the reaction day. Also downloads the CRSP daily file (`data/raw/crsp_daily.parquet`, reused later). Saves `data/processed/sue.parquet`, `output/figures/sue_hist.png`, `output/sue_summary.md`. First run takes several minutes | Yes |
| 5 | `python src/05_match.py --user <wrds_username>` | Matches each treated (mega-day) announcement to up to 3 controls reporting 2–5 trading days from the same mega-cap day, in the same FF12 industry, closest in market cap and SUE. Saves `data/processed/sample.parquet` and `output/match_summary.md`. WRDS is only needed once, for SIC codes | First run only |
| 6 | `python src/06_car.py --user <wrds_username>` | Abnormal returns: market model (days −250 to −30) and market-adjusted, CAR(0,+1) and CAR(+2,+60). Adds CAR columns to `sample.parquet`; also saves `car.parquet`, `ar_paths.parquet`, `output/car_summary.md` and the WRDS spot-check files | First run only |
| 7 | `python src/07_controls.py --user <wrds_username>` | Regression controls: log size, book-to-market, log analysts, past return (−12 to −2), same-day announcement count. Adds them to `sample.parquet`; saves `controls.parquet` and `output/controls_summary.md` (missing rates) | First run only |
| 8 | `python src/08_regress.py` | Matched-twin regressions (β₃, first-version size-and-SUE twins; kept for reference): CAR(0,+1) and CAR(+2,+60) on SUE × MegaDay with controls, industry and quarter FE, SEs clustered by reaction day; all firms, small-firm and low-coverage halves, plus Fama-MacBeth; each with and without the market-move control (\|market return\| and its interaction with SUE). Saves `output/tables/matched_main.tex`, `output/tables/matched_halves.tex` and `output/matched_results.md` | No |
| 9 | `python src/09_portfolio.py` | Calendar-time long-short portfolios (top vs bottom SUE quintile, days +2 to +61), firms on mega-cap days vs all firms reporting on other days; CAPM and FF5 + momentum alphas with Newey-West SEs; break-even trading cost. Downloads daily factors from Ken French's site. Saves `output/tables/alpha.tex`, `output/alpha_results.md` | No |
| 10a | `python src/10_placebo.py` | Event-time placebo: SUE × Day_k for k = −3..+3 around mega-cap days, full sample, both CARs. Saves `output/figures/placebo.png` (copied to `docs/assets/`) and `output/placebo_results.md` | No |
| 11 | `python src/11_attention.py` | Attention on the twin sample (reference; the paper uses step 21): Wikipedia pageviews (pages matched by SEC CIK through Wikidata), treated vs twins. Saves `output/tables/attention_matched.tex`, `output/attention_results.md`. Set `WIKI_USER_AGENT` in `.env` (name + contact) or it runs in slow mode to respect Wikimedia's rate limits | No |
| 12 | `python src/12_robust_sameweek.py` | Robustness: re-runs the task 11/12 regressions keeping only treated firms whose twin reported in the same event week (no same-quarter fallback). Saves `output/tables/robust_sameweek.tex`, `output/robust_sameweek.md` | No |
| 13 | `python src/13_robust_linked.py [--user <wrds_username>]` | Robustness for news spillover: drops firms linked to the mega-caps (chips, semiconductor equipment, computer/networking hardware; with `--user`, also Compustat Segments customers) and, separately, adds each firm's beta on the mega-cap and beta × the mega-cap's day-0 return. Saves `output/tables/robust_linked_matched.tex`, `output/robust_linked_matched.md`. Its linked-firm list is reused by step 18 | Only with `--user` |
| 14 | `python src/14_drift_robust.py` | Drift regression under three return models: market model, market-adjusted, and size/BM-adjusted (5×5 size × book-to-market cells). Matched sample. Saves `output/tables/drift_robust_matched.tex`, `output/drift_robust_matched.md`, and `data/processed/car_sizebm.parquet` (needed by step 18) | No |
| 15 | `python src/15_delisted.py prepare` → `delist --user <wrds>` → re-run steps 1–8 → `report` | Adds firms missing from the SEC's current ticker list (mostly delisted) to remove survivorship bias. `prepare` writes `data/raw/extra_ciks.txt` (read by step 1) and snapshots the old result; `report` writes `output/tables/main_with_delisted.tex`. **On a fresh clone, run `prepare` before step 1** so the full sample is built | `delist` only |
| 16 | `python src/16_longrun.py prepare --user <wrds>` → `edgar` → `data --user <wrds>` → `build` → `analyze` | Long sample 2005–2025 in `data/longrun/` (main analysis untouched): mega-caps = top 6 by market value at the start of each year (`data/megacaps_by_year.csv`, shareable copy in `output/`), same pipeline; `analyze` estimates the main specification (step 18, column 4) by period with an equality test and trend, plus the busy-day benchmark. Saves `output/tables/over_time.tex`, `output/figures/beta3_over_time.pdf`. EDGAR step ~30–45 min | `prepare`, `data` |
| 18 | `python src/18_fullmarket.py` | **Main test.** Every non-mega-cap announcement; SUE interacted with firm characteristics, industry, surprise shape (miss, SUE\|SUE\|) and week; week and weekday FE; SEs clustered by reaction day. Builds up in four columns (column 4 is the main result) and runs extensions (market move, small firms, few analysts, linked firms dropped, three drift return models). Saves `output/tables/main.tex`, `main_ext.tex`, `drift_robust.tex`, `output/fullmarket.json`, `output/fullmarket_results.md`. Run after steps 10a, 13 and 14 | No |
| 19 | `python src/19_knn_match.py` | **Additional test.** Twins by Mahalanobis nearest neighbours (same industry, 2–5 trading days away, percentile ranks of size, SUE, book-to-market, analysts; k = 1 and 5), plus the same-weekday design; balance table (first-version twins kept in the JSON for reference). Saves `output/tables/matched.tex`, `output/knn.json`, `output/knn_results.md`, `data/processed/knn_pairs.parquet` | No |
| 21 | `python src/21_attention_full.py` | **Attention (first question).** Wikipedia pageviews for every non-mega-cap announcement with a page (downloads pages not yet cached); abnormal views on MegaDay with controls and week FE, plus quarter-FE and days-±1-dropped versions. Saves `output/tables/attention.tex`, `output/attention_full.json`, `output/attention_full.md`. `--tables` rewrites the table from the saved JSON | No (needs `.env`) |
| 22 | `python src/22_descriptives.py` | Tables 1–2 for the paper on all announcements (mega-cap days vs other days, with standardized differences) and the CAR-path figure. Saves `output/tables/sample_all.tex`, `descriptives_all.tex`, `output/figures/car_paths_all.pdf`, `output/descriptives_all.json` | No |
| 20 | `python src/20_bloomberg.py list [--user <wrds>]` → fill at a terminal → `read` | Bloomberg News Heat readership (professional attention) for every announcement; mega-cap-day firms and their twins first. Writes to `data/bloomberg/` (git-ignored) | `--user` for CUSIPs |
| 17 | `python src/17_paper_assets.py` | Copies tables and figures into `paper/`, writes `paper/numbers.tex` (every number in the text, read from `output/`), draws the summary figures. Then compile `paper/main.tex` (the paper) or `paper/story.tex` (plain-language story). For Overleaf, upload `paper/overleaf.zip` (rebuilt by `python src/17_paper_assets.py --zip`) | No |
| 10 | Open `notebooks/10_summary.ipynb` and run all | Twin-sample tables kept for reference (the paper uses step 22): sample and descriptives → `output/tables/summary.tex`; balance test → `output/tables/balance.tex` | No |
| 6b | Open `notebooks/06_car_checks.ipynb` and run all ([what it does](https://fin-552-applied-econometrics-research.github.io/megacap_attention/notebooks/)) | Coverage, WRDS Event Study spot check, CAR-path chart (treated vs control) and drift by SUE quintile | No |

Run order for the current paper: 0–7, 10a, 13, 14, 15 (on a fresh clone, `prepare` before step 1), 18, 19, 21, 22, 9, 16, then 17.

### Bloomberg news readership (optional, at a terminal)

`python src/20_bloomberg.py list` writes the workbooks to fill at the terminal into
`data/bloomberg/`; `read` brings the values back. See [bloomberg/README.md](bloomberg/README.md). The pulled file stays on your machine
(Bloomberg data, like WRDS data, is not to be pushed).

**What each dataset contains and how to use it: see [docs/data.md](docs/data.md).**

### SEC contact details (step 1)

The SEC requires a name and email in every request. Copy `.env.example` to `.env`
(git ignores it) and fill in your own:

```
SEC_USER_AGENT="Firstname Lastname yourname@illinois.edu"
```

### WRDS login (step 0b)

On the first run, enter your WRDS password and approve the Duo push. When asked
to create a pgpass file, answer `y`. The password is saved **outside** the repo
(`%APPDATA%\postgresql\pgpass.conf` on Windows, `~/.pgpass` on Mac/Linux).

## Working together without overwriting each other

- `git pull` before you start, then commit and push small changes often.
- For anything bigger than a quick fix, work on a branch (`git checkout -b <name>/<topic>`)
  and open a pull request.
- Don't both edit the same script at the same time. Say who owns which card.

## Editing the project site

The site is built with [MkDocs Material](https://squidfunk.github.io/mkdocs-material/)
from the Markdown files in `docs/`. The page order is set in `mkdocs.yml`.

```powershell
pip install -r requirements-docs.txt
mkdocs serve          # preview at http://127.0.0.1:8000, reloads as you edit
```

Push to `main` and GitHub Actions (`.github/workflows/docs.yml`) publishes it.
Math works with `\( ... \)` inline and `\[ ... \]` for display equations.
