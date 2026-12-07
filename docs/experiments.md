# Experiments

Each experiment lists its specification, the script that runs it, where the
output goes, and its status. Update the status and add links to output tables
as experiments are completed.

| ID | Experiment | Status |
|---|---|---|
| E0 | [Data pipeline](#e0-data-pipeline) | :white_check_mark: Done |
| E7 | [Attention check](#e7-attention-check) (first question) | :white_check_mark: Done. All announcements, week FE: 2.6% fewer views (t = −4.0) |
| E1 | [Immediate reaction, all announcements](#e1-immediate-reaction) (main) | :white_check_mark: Done. Column (4): β₃ = 0.04 (t = 0.21), CI [−0.31, 0.38], within −13% / +16% of the normal response |
| E2 | [Post-announcement drift](#e2-post-announcement-drift) | :white_check_mark: Done. β₃ = −0.08 (t = −0.25) |
| E9 | [Additional test: matched twins](#e9-additional-test-matched-twins) | :white_check_mark: Done. Nearest, five nearest, same weekday: all insignificant |
| E3 | [Calendar-time portfolio](#e3-calendar-time-portfolio) | :white_check_mark: Done. Mega-cap days − other days −2.0%/yr (t = −0.61) |
| E4 | [Event-time placebo](#e4-event-time-placebo) | :white_check_mark: Done. All days positive (busy season); day 0 not special |
| E5 | [Heterogeneity](#e5-heterogeneity) | :white_check_mark: Done. Small firms, few analysts, market move: all insignificant |
| E6 | [Robustness](#e6-robustness) | :white_check_mark: Done. Linked firms, return models, delisted firms |
| E8 | [Over time, 2005–2025](#e8-over-time) | :white_check_mark: Done. Column (4) by period: no significant effect; periods equal (p = 0.23) |
| — | Attention from EDGAR logs, Google Trends, Bloomberg readership | On hold (Bloomberg pull ready: `src/20_bloomberg.py`, `bloomberg/README.md`) |

---

## E0: Data pipeline

Build the firm-quarter panel: release time → reaction day → treatment flag,
merged with returns, surprises and controls.

| Step | Script | Output | Status |
|---|---|---|---|
| WRDS access and latest dates | `src/00_check_wrds_access.py` | `output/wrds_access_check.md` | :white_check_mark: Sample ends 2025-12-31 |
| EDGAR 8-K Item 2.02 times | `src/01_edgar.py` | `data/raw/edgar_202.parquet` | :white_check_mark: 105,088 filings |
| Reaction day and `MegaDay` flag | `src/02_reaction_day.py` | `data/processed/announcements.parquet`, `megacap_days.csv` | :white_check_mark: 139 mega-cap days |
| CIK → GVKEY → PERMNO → I/B/E/S link | `src/03_links.py` | `data/processed/links.parquet`, `output/match_rate.md` | :white_check_mark: 95.6% matched |
| CRSP daily file (`dsf_v2`) | `src/04_sue.py` | `data/raw/crsp_daily.parquet` | :white_check_mark: 5.5M rows |
| SUE (I/B/E/S actuals, consensus, CRSP price) | `src/04_sue.py` | `data/processed/sue.parquet`, `output/figures/sue_hist.png` | :white_check_mark: 59,775 |
| Treated / control matching | `src/05_match.py` | `data/processed/sample.parquet`, `output/match_summary.md` | :white_check_mark: 12,568 treated, 139 events |
| Abnormal returns (CAR) | `src/06_car.py`, `notebooks/06_car_checks.ipynb` | `data/processed/car.parquet`, CAR columns in `sample.parquet` | :white_check_mark: WRDS spot check passed |
| Control variables | `src/07_controls.py` | `data/processed/controls.parquet`, columns in `sample.parquet` | :white_check_mark: All < 5% missing except bm (6.4%) |
| Summary statistics and balance (Tables 1 to 3) | `notebooks/10_summary.ipynb` | `output/tables/summary.tex`, `balance.tex` | :white_check_mark: Balanced (SUE std. diff 0.007) |
| Add delisted firms (2,146 CIKs missing from the SEC list) | `src/15_delisted.py` | `output/tables/main_with_delisted.tex` | :white_check_mark: +27,292 announcements; β₃ unchanged |
| Main test on all announcements | `src/18_fullmarket.py` | `output/tables/main.tex`, `main_ext.tex`, `drift_robust.tex` | :white_check_mark: 74,858 announcements |
| Mahalanobis k-NN twins | `src/19_knn_match.py` | `output/tables/matched.tex` | :white_check_mark: 98.1% matched |
| Paper numbers, figures, table copies | `src/17_paper_assets.py` | `paper/numbers.tex`, `paper/figures/`, `paper/tables/` | :white_check_mark: |
| Earliest release time (EDGAR vs I/B/E/S `anntims`) | _follow-up_ | | Not started |
| Negative book equity dummy (`negbe`) | `src/08_regress.py`, `src/10_placebo.py` | | :white_check_mark: |

## E1: Immediate reaction

- **Outcome:** \(\CAR_i(0,+1)\), market model
- **Sample:** every non-mega-cap announcement with SUE (74,858; 15,284 on mega-cap days)
- **Spec:** [main test](methodology.md#main-test-all-announcements): SUE × firm characteristics, SUE × industry, surprise shape, week FE + SUE × week + weekday FE
- **Key coefficient:** \(eta_3\) on \(\SUE 	imes \MegaDay\); SEs clustered by reaction day
- **Script:** `src/18_fullmarket.py` → `output/tables/main.tex`, `main_ext.tex`
- **Result:** column (1) 0.40 (t = 2.14), a busy-season and surprise-shape artefact; column (4) 0.04 (t = 0.21), CI [−0.31, 0.38]. See [Results](results.md#main-result-all-announcements-table-4)

## E2: Post-announcement drift

- **Outcome:** \(\CAR_i(+2,+60)\)
- **Spec:** same as E1
- **H1 predicts:** \(eta_3 > 0\) for drift (the missing reaction arrives later)
- **Result:** column (4) β₃ = −0.08 (t = −0.25); market-adjusted 0.04, size/BM 0.14 (`output/tables/drift_robust.tex`)

## E9: Additional test: matched twins

- **Twins:** same industry, 2 to 5 trading days away, nearest by Mahalanobis distance on percentile ranks of size, SUE, book-to-market and analysts; k = 1 and k = 5 with replacement
- **Also:** same-weekday twins (exactly ±5 days)
- **Script:** `src/19_knn_match.py` → `output/tables/matched.tex`, `data/processed/knn_pairs.parquet`
- **Result:** β₃ for CAR(0,+1) −0.08, −0.20, −0.16, +0.19; none significant. Standardized differences all below 0.1 (BM about 0.06)
- Older matched-sample tables: `src/08_regress.py` (`matched_main.tex`, `matched_halves.tex`), `src/12`, `src/13`, `src/14` (`*_matched.tex`)

## E3: Calendar-time portfolio

- Long top-quintile SUE treated firms, short bottom-quintile, 60-day hold
- Alphas against CAPM, FF5 and FF5 + momentum
- Same portfolio from matched controls, as a benchmark
- Break-even trading cost (Novy-Marx and Velikov, 2016)
- **Script:** `src/09_portfolio.py` → `output/tables/alpha.tex`
- **Benchmark:** the same portfolio from every firm reporting on other days
- **Result:** FF5 + UMD alpha 5.1%/yr on mega-cap days (t = 1.47), 7.0%/yr on other days (t = 3.05), difference −2.0%/yr (t = −0.61). See [Results](results.md)

## E4: Event-time placebo

- Replace \(\MegaDay\) with dummies for days −3 … +3 around each mega-cap reaction day (controls of column 1)
- **Expect:** effect peaks at day 0 and is zero before
- **Script:** `src/10_placebo.py` → `output/figures/placebo.png`
- **Result:** no peak at day 0; every day is positive (0.5 to 0.9), the busy-season effect that column (4)'s week effects remove

## E5: Heterogeneity

On column (4) of the main test (`src/18_fullmarket.py` → `output/tables/main_ext.tex`):

- small firms (below quarter median size): β₃ −0.04 (CAR(0,+1)), −0.50 (drift)
- few analysts (below quarter median): −0.15, −0.55
- + |market return| and × SUE: 0.02, −0.02
- None significant

## E6: Robustness

- **Linked firms dropped** (chips, hardware, Compustat customers of the mega-caps; 7.7%): β₃ 0.06 (t = 0.30)
- **Drift return models:** market model, market-adjusted, size/BM; all insignificant
- **Delisted firms:** included throughout (`src/15_delisted.py`); the before/after comparison is no longer in the paper
- **Same-week twins:** replaced by the same-weekday twin design in E9
- Open: compare EDGAR release times with I/B/E/S `anntims`

## E7: Attention check

Wikipedia pageviews for firms on mega-cap days versus their twins. If H1 holds, treated firms should get less attention on their
announcement day.

- **Script:** `src/21_attention_full.py` → `output/tables/attention.tex` (all announcements); `src/11_attention.py` → `attention_matched.tex` (twins, reference)
- **Result:** with week FE, −0.027 (t = −4.03), 2.6% fewer views; days ±1 dropped −0.022 (t = −2.00); Nvidia days −0.015 (t = −0.93). See [Results](results.md)

## E8: Over time

- **Question:** did mega-cap days slow price reactions in earlier years and stop?
- **Script:** `src/16_longrun.py` (separate 2005–2025 sample in `data/longrun/`)
- **Mega-caps:** top 6 by market value at the start of each year (`output/megacaps_by_year.csv`)
- **Spec:** column (4) of the main test, estimated separately for 2005–10, 2011–17, 2018–25 on all non-mega-cap announcements
- **Tests:** χ²(2) equality of the three independent estimates; inverse-variance weighted trend; busy-day benchmark
- **Result:** β₃ = −0.20, −0.02, +0.23 (none significant); periods equal (p = 0.23); trend 0.31 per decade (t = 1.71). The busy-day effect is positive in 2005–17 and zero after. See [Results](results.md#over-time-was-the-effect-ever-there-table-9)
