# megacap_attention

**Lost in Nvidia's Shadow: Investor Attention and Mega-Cap Earnings Days** (FIN 552)

[![Docs](https://github.com/FIN-552-Applied-Econometrics-Research/megacap_attention/actions/workflows/docs.yml/badge.svg)](https://github.com/FIN-552-Applied-Econometrics-Research/megacap_attention/actions/workflows/docs.yml)

Do mega-cap earnings announcements take investor attention away from smaller firms
that announce on the same day, and does that change how their earnings news is priced?

**Answer:** attention falls (2.6% fewer Wikipedia views than other firms reporting the
same week), but prices react the same. In a regression on all 74,858 non-mega-cap
announcements, 2018–2025, the change in the earnings response on mega-cap days is
β₃ = 0.04 (t = 0.21).

### 📄 [Read the project site →](https://fin-552-applied-econometrics-research.github.io/megacap_attention/)

Introduction, methodology, experiments, results and the data guide.

## Contents

- [Repo layout](#repo-layout)
- [Setup](#setup-once)
- [Main pipeline](#main-pipeline)
- [Reference and robustness scripts](#reference-and-robustness-scripts)
- [Bloomberg news readership](#bloomberg-news-readership-optional)
- [Working together](#working-together)
- [Editing the project site](#editing-the-project-site)

## Repo layout

```
src/              numbered scripts (see run order below)
notebooks/        exploration and checks; final logic goes in src/
data/raw/         raw WRDS pulls          (git-ignored, never pushed)
data/processed/   cleaned / merged data   (git-ignored, never pushed)
data/longrun/     2005–2025 sample        (git-ignored, never pushed)
data/bloomberg/   Bloomberg workbooks     (git-ignored, never pushed)
output/tables/    regression tables
output/figures/   charts
docs/             data guide and other documentation
paper/            LaTeX: main.tex, story.tex, proposal.tex, references.bib
bloomberg/        instructions for pulling Bloomberg news readership
slides/           presentation files
```

> **WRDS and Bloomberg data must never be pushed.** The WRDS licence does not allow
> redistribution. `.gitignore` blocks everything in `data/` except the empty
> `.gitkeep` placeholders. Each of us pulls the data on our own machine with our own
> WRDS account.

**What each dataset contains and how to use it: see [docs/data.md](docs/data.md).**

## Setup (once)

### 1. Install

```powershell
git clone <repo-url>
cd megacap_attention
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Use the `.venv` rather than Anaconda's base environment. Base can carry old packages
(e.g. `xarray`) that break `linearmodels` under NumPy 2.

### 2. Contact details (`.env`)

Copy `.env.example` to `.env` (git ignores it) and fill in your own:

```
SEC_USER_AGENT="Firstname Lastname yourname@illinois.edu"
WIKI_USER_AGENT="Firstname Lastname yourname@illinois.edu"
```

- The SEC requires a name and email in every request.
- Without `WIKI_USER_AGENT`, the Wikipedia downloads run in slow mode to respect
  Wikimedia's rate limits.

### 3. WRDS login

The first time you run step 0b, enter your WRDS password and approve the Duo push.
When asked to create a pgpass file, answer `y`. The password is saved **outside** the
repo (`%APPDATA%\postgresql\pgpass.conf` on Windows, `~/.pgpass` on Mac/Linux).

## Main pipeline

Run every script from the repo root with the `.venv` active. The tables below are in
**run order**; script numbers are not always sequential.

> **On a fresh clone, run `python src/15_delisted.py prepare` before step 1** so the
> full sample, including delisted firms, is built.

`<user>` means your WRDS username.

### Build the data

| Step | Command | What it does | WRDS |
|---|---|---|---|
| 0a | `python src/00_hello_world.py` | Checks that every package imports and every folder exists | No |
| 0b | `python src/00_check_wrds_access.py --user <user>` | Confirms access to CRSP, Compustat, I/B/E/S and Fama-French and prints the latest date in each. Saves `output/wrds_access_check.md` | Yes |
| 1 | `python src/01_edgar.py` | Downloads the SEC acceptance time of every 8-K Item 2.02 (earnings) filing, 2018–2025. Saves `data/raw/edgar_202.parquet`. Takes 20–40 min and resumes if interrupted; test first with `--limit 50` or `--check-only` | No (needs `.env`) |
| 2 | `python src/02_reaction_day.py` | Adds the reaction day (first trading day the market can react) and lists mega-cap reaction days. Saves `data/processed/announcements.parquet` and `megacap_days.csv`. `--check` runs the Nvidia 26 Aug 2026 check | No (`--check` needs `.env`) |
| 3 | `python src/03_links.py --user <user>` | Links CIK → GVKEY → PERMNO → I/B/E/S ticker and flags US common stocks. Saves `data/processed/links.parquet` and `output/match_rate.md`. WRDS tables are cached in `data/raw/wrds_*.parquet` (`--refresh` to re-pull) | Yes |
| 4 | `python src/04_sue.py --user <user>` | Earnings surprise: SUE = (actual EPS − median consensus) / price before the reaction day. Downloads the CRSP daily file (`data/raw/crsp_daily.parquet`). Saves `data/processed/sue.parquet`, `output/figures/sue_hist.png`, `output/sue_summary.md`. First run takes several minutes | Yes |
| 5 | `python src/05_match.py --user <user>` | Matches each mega-day announcement to up to 3 controls (same FF12 industry, 2–5 trading days from the mega-cap day, closest in market cap and SUE). Saves `data/processed/sample.parquet` and `output/match_summary.md` | First run only |
| 6 | `python src/06_car.py --user <user>` | Abnormal returns: market model (days −250 to −30) and market-adjusted, CAR(0,+1) and CAR(+2,+60). Adds CARs to `sample.parquet`; saves `car.parquet`, `ar_paths.parquet`, `output/car_summary.md` and the WRDS spot-check files | First run only |
| 7 | `python src/07_controls.py --user <user>` | Controls: log size, book-to-market, log analysts, past return (−12 to −2), same-day announcement count. Adds them to `sample.parquet`; saves `controls.parquet` and `output/controls_summary.md` | First run only |

### Analysis

| Step | Command | What it does | WRDS |
|---|---|---|---|
| 10a | `python src/10_placebo.py` | Event-time placebo: SUE × Day_k for k = −3..+3, both CARs. Saves `output/figures/placebo.png` (copied to `docs/assets/`) and `output/placebo_results.md` | No |
| 13 | `python src/13_robust_linked.py [--user <user>]` | News-spillover robustness: drops firms linked to the mega-caps (chips, semiconductor equipment, computer/networking hardware; with `--user`, also Compustat Segments customers) and, separately, controls for each firm's mega-cap beta and beta × the mega-cap's day-0 return. Saves `output/tables/robust_linked_matched.tex`, `output/robust_linked_matched.md`. Step 18 reuses the linked-firm list | Only with `--user` |
| 14 | `python src/14_drift_robust.py` | Drift under three return models: market, market-adjusted and size/BM-adjusted (5×5). Saves `output/tables/drift_robust_matched.tex`, `output/drift_robust_matched.md`, `data/processed/car_sizebm.parquet` (needed by step 18) | No |
| 15 | `python src/15_delisted.py <stage>` | Removes survivorship bias by adding firms missing from the SEC's current ticker list. Stages: `prepare` (writes `data/raw/extra_ciks.txt` for step 1 and snapshots the old result) → `delist --user <user>` → re-run steps 1–8 → `report` (writes `output/tables/main_with_delisted.tex`) | `delist` only |
| 18 | `python src/18_fullmarket.py` | **Main test.** All non-mega-cap announcements; SUE interacted with firm characteristics, industry, surprise shape (miss, SUE\|SUE\|) and week; week and weekday FE; SEs clustered by reaction day. Four columns (column 4 is the main result) plus extensions. Saves `output/tables/main.tex`, `main_ext.tex`, `drift_robust.tex`, `output/fullmarket.json`, `output/fullmarket_results.md`. Run after 10a, 13 and 14 | No |
| 19 | `python src/19_knn_match.py` | **Additional test.** Mahalanobis nearest-neighbour twins (k = 1 and 5), a same-weekday design and a balance table. Saves `output/tables/matched.tex`, `output/knn.json`, `output/knn_results.md`, `data/processed/knn_pairs.parquet` | No |
| 21 | `python src/21_attention_full.py` | **Attention (first question).** Abnormal Wikipedia pageviews on mega-cap days with controls and week FE, plus quarter-FE and days-±1-dropped versions. Saves `output/tables/attention.tex`, `output/attention_full.json`, `output/attention_full.md`. `--tables` rewrites the table from the saved JSON | No (needs `.env`) |
| 22 | `python src/22_descriptives.py` | Paper Tables 1–2 (mega-cap days vs other days) and the CAR-path figure. Saves `output/tables/sample_all.tex`, `descriptives_all.tex`, `output/figures/car_paths_all.pdf`, `output/descriptives_all.json` | No |
| 9 | `python src/09_portfolio.py` | Calendar-time long-short portfolios (top vs bottom SUE quintile, days +2 to +61); CAPM and FF5 + momentum alphas with Newey-West SEs; break-even trading cost. Saves `output/tables/alpha.tex`, `output/alpha_results.md` | No |
| 16 | `python src/16_longrun.py <stage>` | Long sample, 2005–2025, with mega-caps = top 6 by market value each year (`data/megacaps_by_year.csv`, shareable copy in `output/`). Stages: `prepare --user <user>` → `edgar` (30–45 min) → `data --user <user>` → `build` → `analyze`. Saves `output/tables/over_time.tex`, `output/figures/beta3_over_time.pdf` | `prepare`, `data` |

### Build the paper

| Step | Command | What it does | WRDS |
|---|---|---|---|
| 17 | `python src/17_paper_assets.py` | Copies tables and figures into `paper/`, writes `paper/numbers.tex` (every number in the text, read from `output/`) and draws the summary figures | No |

Then compile `paper/main.tex` (the paper) or `paper/story.tex` (plain-language story).
For Overleaf, run `python src/17_paper_assets.py --zip` and upload `paper/overleaf.zip`.

## Reference and robustness scripts

These are not part of the run order for the current paper.

| Step | Command | What it does | WRDS |
|---|---|---|---|
| 8 | `python src/08_regress.py` | First-version matched-twin regressions on SUE × MegaDay, including small-firm and low-coverage halves and Fama-MacBeth. Saves `output/tables/matched_main.tex`, `matched_halves.tex`, `output/matched_results.md` | No |
| 11 | `python src/11_attention.py` | Wikipedia attention on the twin sample (the paper uses step 21). Saves `output/tables/attention_matched.tex`, `output/attention_results.md` | No |
| 12 | `python src/12_robust_sameweek.py` | Re-runs the matched-twin regressions keeping only treated firms whose twin reported in the same event week. Saves `output/tables/robust_sameweek.tex`, `output/robust_sameweek.md` | No |
| Notebook 06 | `notebooks/06_car_checks.ipynb` ([what it does](https://fin-552-applied-econometrics-research.github.io/megacap_attention/notebooks/)) | Coverage, WRDS Event Study spot check, CAR-path chart and drift by SUE quintile | No |
| Notebook 10 | `notebooks/10_summary.ipynb` | Twin-sample descriptives and balance test (the paper uses step 22). Saves `output/tables/summary.tex`, `balance.tex` | No |

## Bloomberg news readership (optional)

Step 20 pulls Bloomberg News Heat readership (professional attention), starting with
mega-cap-day firms and their twins.

1. `python src/20_bloomberg.py list [--user <user>]` writes workbooks to
   `data/bloomberg/` (`--user` is needed for CUSIPs).
2. Fill them in at a Bloomberg terminal.
3. `python src/20_bloomberg.py read` brings the values back.

See [bloomberg/README.md](bloomberg/README.md). The pulled file stays on your machine.

## Working together

- `git pull` before you start, then commit and push small changes often.
- For anything bigger than a quick fix, work on a branch
  (`git checkout -b <name>/<topic>`) and open a pull request.
- Don't both edit the same script at the same time. Say who owns which card.

## Editing the project site

The site is built with [MkDocs Material](https://squidfunk.github.io/mkdocs-material/)
from the Markdown files in `docs/`. The page order is set in `mkdocs.yml`.

```powershell
pip install -r requirements-docs.txt
mkdocs serve          # preview at http://127.0.0.1:8000, reloads as you edit
```

Pushing changes in `docs/` to `main` publishes the site through GitHub Actions
(`.github/workflows/docs.yml`). Math works with `\( ... \)` inline and `\[ ... \]`
for display equations.
