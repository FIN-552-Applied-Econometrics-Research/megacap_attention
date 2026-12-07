# Results

!!! info "Status"
    **Revised after the professor's review (task 21).** The main test is now a
    regression on **every** non-mega-cap announcement (74,858, of which 15,284
    fall on 139 mega-cap days) with SUE interacted with everything the twins
    were matched on. Matched twins, now also chosen by Mahalanobis nearest
    neighbours, are the second test. **Headline: mega-cap days take attention
    away from other firms, but β₃ ≈ 0: prices react the same.** All results
    include firms that later delisted.

## Tables for the paper

The paper (`paper/main.tex`) takes copies of these files from `paper/tables/`
(copied by `src/17_paper_assets.py`). Each is a self-contained LaTeX `table`
float (needs `\usepackage{booktabs}`).

| Paper table | File | Made by |
|---|---|---|
| 1. Sample by year (all announcements) | `output/tables/sample_all.tex` | `src/22_descriptives.py` |
| 2. Descriptives: mega-cap days vs other days | `output/tables/descriptives_all.tex` | `src/22_descriptives.py` |
| 3. Attention, all announcements (Wikipedia) | `output/tables/attention.tex` | `src/21_attention_full.py` |
| **4. Main result: all announcements, column by column** | `output/tables/main.tex` | `src/18_fullmarket.py` |
| 5. Main result: extensions | `output/tables/main_ext.tex` | `src/18_fullmarket.py` |
| 6. Drift under three return models | `output/tables/drift_robust.tex` | `src/18_fullmarket.py` |
| 7. Additional test: matched twins (nearest, five nearest, same weekday) | `output/tables/matched.tex` | `src/19_knn_match.py` |
| 8. Calendar-time portfolios: mega-cap days vs other days | `output/tables/alpha.tex` | `src/09_portfolio.py` |
| 9. Over time, 2005–2025 | `output/tables/over_time.tex` | `src/16_longrun.py analyze` |

Older matched-sample tables are still produced for reference but are no longer
in the paper: `matched_main.tex`, `matched_halves.tex` (`src/08_regress.py`),
`robust_sameweek.tex` (`src/12`), `robust_linked_matched.tex` (`src/13`),
`drift_robust_matched.tex` (`src/14`), `main_with_delisted.tex` (`src/15`),
`attention_matched.tex` (`src/11`), `summary.tex` and `balance.tex` (`notebooks/10_summary.ipynb`).

| Figure | File | Made by |
|---|---|---|
| CAR paths, mega-cap days vs other days | `output/figures/car_paths_all.pdf` | `src/22_descriptives.py` |
| Wikipedia views | `paper/figures/attention_bars.pdf` | `src/17_paper_assets.py` |
| β₃ in every specification | `paper/figures/beta3_forest.pdf` | `src/17_paper_assets.py` |
| Event-time placebo | `output/figures/placebo.png` | `src/10_placebo.py` |
| β₃ by period, 2005–2025 | `output/figures/beta3_over_time.pdf` | `src/16_longrun.py analyze` |

## First question: does attention fall? (Table 3)

From `src/21_attention_full.py`. Every non-mega-cap announcement whose firm has
an English Wikipedia page (found through the SEC CIK in Wikidata): 31,812
announcements (42.5%), 7,439 on mega-cap days. Abnormal views = log(1 + views
on the reaction day) − log(1 + median daily views over the 56 days ending 3
days before). Regression of abnormal views on MegaDay, clustered by reaction day.

| | (1) | (2) | **(3) main** | (4) |
|---|---|---|---|---|
| **MegaDay** | −0.070 (t = −6.70) | −0.040 (−6.55) | **−0.027 (−4.03)** | −0.022 (−2.00) |
| Change in views | −6.8% | −3.9% | **−2.6%** | −2.2% |
| Controls (baseline views, size, analysts, same-day), industry, weekday FE | No | Yes | Yes | Yes |
| Quarter FE | No | Yes | No | No |
| Week FE | No | No | Yes | Yes |
| Days ±1 from a mega-cap day dropped | No | No | No | Yes |
| N | 31,812 | 31,812 | 31,812 | 26,570 |

Column (3) by mega-cap: Nvidia days −0.015 (t = −0.93); other five −0.028
(t = −3.86). Raw: views rise 23.8% above normal on mega-cap days vs 32.8% on
other days.

!!! success "Attention moves, prices do not"
    **The attention drop survives the same-week comparison** used in the price
    test: firms on mega-cap days get about 2.6% fewer views than firms
    reporting on other days of the same week (t = −4.0). So it is not just
    lower attention in busy weeks; it is lower on the mega-cap day itself.
    Dropping the days right next to mega-cap days barely changes it. With
    β₃ ≈ 0 (Table 4), mega-cap days **crowd out attention but not price
    discovery**.

The earlier twin-based version (`src/11_attention.py`, `attention_matched.tex`)
gave −0.032 (t = −4.02) and is kept for reference.

## Main result: all announcements (Table 4)

From `src/18_fullmarket.py`. Why not only twins? The professor asked why we
compare against a matched twin when a regression on the whole market can do the
matching for us. So the main test uses every non-mega-cap announcement and puts
**everything the twins were matched on into the regression as an interaction
with SUE**:

```
CAR = a + b1 SUE + b2 MegaDay + b3 SUE × MegaDay
      + controls + SUE × controls          size, BM, analysts, past return, same-day count
      + industry FE + SUE × industry       (Fama-French 12)
      + Miss + SUE × Miss + SUE|SUE|       shape of the surprise
      + week FE + SUE × week + weekday FE  timing
      + e
```

MegaDay = 1 if the reaction day is a mega-cap reaction day. The six mega-caps
are excluded. Standard errors clustered by reaction day (1,887 days). Because
SUE is interacted with many variables, the "normal response" is the average
effect of SUE on ordinary days (a numerical derivative of the fitted model).

The table builds up one group of terms at a time:

| | (1) | (2) | (3) | **(4) main** |
|---|---|---|---|---|
| Adds | controls, industry + quarter FE | SUE × firm traits, SUE × industry | surprise shape | week FE, SUE × week, weekday FE |
| **β₃, CAR(0,+1)** | **0.404 (t = 2.14)** | 0.276 (1.43) | 0.163 (0.88) | **0.038 (0.21)** |
| 95% CI | [0.03, 0.77] | [−0.10, 0.65] | [−0.20, 0.52] | **[−0.31, 0.38]** |
| Normal response | 1.465 | 2.063 | 2.004 | 2.380 |
| β₂ (MegaDay) | −0.060 (−0.48) | −0.062 (−0.50) | −0.131 (−1.06) | −0.102 (−0.72) |
| R² | 0.038 | 0.044 | 0.068 | 0.094 |
| **β₃, CAR(+2,+60)** | −0.255 (−0.83) | −0.231 (−0.74) | −0.271 (−0.86) | **−0.084 (−0.25)** |
| 95% CI | [−0.86, 0.35] | [−0.84, 0.38] | [−0.89, 0.35] | [−0.75, 0.58] |
| N (CAR(0,+1) / drift) | 72,478 / 70,241 | | | 72,478 / 70,241 |

!!! abstract "What the build-up shows"
    **Column (1) would have told the wrong story.** It finds a significant
    *stronger* reaction on mega-cap days (0.40, t = 2.14). Two things explain
    it, and the later columns remove both:

    - **Surprise shape (column 3).** Firms reporting on mega-cap days have
      smaller surprises (mean |SUE| 0.43 vs 0.65), and the price response
      flattens for big surprises (SUE|SUE| t = −8.7; misses get a different
      slope, t = −4.7). A straight line therefore makes small-surprise firms
      look more responsive per unit.
    - **Busy season (column 4).** Mega-cap days fall in the peak weeks of
      earnings season, when every firm's reaction is a bit stronger (the
      placebo below shows the same thing). Week fixed effects × SUE compare a
      mega-cap day only with other days of the same week.

    **Column (4) is the main result: β₃ = 0.04 (t = 0.21).** The interval
    rules out a mega-cap day weakening the normal reaction by more than 13%
    or strengthening it by more than 16%, a tighter bound than the twin
    design gave (−30% to +21%).

## Extensions of the main result (Tables 5 and 6)

All on column (4).

| | β₃, CAR(0,+1) | β₃, CAR(+2,+60) | N (CAR(0,+1)) |
|---|---|---|---|
| Main | 0.038 (0.21) | −0.084 (−0.25) | 72,478 |
| + market move (\|market return\| and × SUE) | 0.018 (0.10) | −0.015 (−0.04) | 72,478 |
| Small firms (below quarter median size) | −0.043 (−0.23) | −0.504 (−1.17) | 35,720 |
| Few analysts (below quarter median) | −0.147 (−0.71) | −0.549 (−1.42) | 35,163 |
| Linked firms dropped (chips, hardware, mega-cap customers; 7.7%) | 0.055 (0.30) | −0.074 (−0.20) | 66,809 |

| Drift return model | β₃ (t) | 95% CI | Mean drift (%) | N |
|---|---|---|---|---|
| Market model | −0.084 (−0.25) | [−0.75, 0.58] | −1.99 | 70,241 |
| Market-adjusted | 0.037 (0.11) | [−0.62, 0.69] | −0.61 | 70,241 |
| Size/BM-adjusted | 0.139 (0.41) | [−0.52, 0.80] | −0.75 | 66,554 |

Nothing is significant. Crowding out predicts β₃ < 0 for CAR(0,+1) and β₃ > 0
for drift; the small-firm and few-analyst drift estimates point the other way.
The market model's negative mean drift is the alpha drag (59 × the estimated
pre-announcement alpha); the other two models carry no such trend.

## Additional test: matched twins (Table 7)

From `src/19_knn_match.py`. The twin design answers the same question by
direct comparison. How a twin is found (professor's question 2):

1. **Exact group.** Same Fama-French 12 industry, reaction day 2 to 5 trading
   days before or after the treated firm's, not itself near a mega-cap day.
2. **Distance.** Percentile ranks within the quarter of size, SUE,
   book-to-market and analyst coverage; Mahalanobis distance
   D = √((rᵢ − rⱼ)′ S⁻¹ (rᵢ − rⱼ)), which scales each variable by its
   spread and allows for correlation between them.
3. **Nearest neighbours.** The closest candidate (k = 1) or the five closest
   (k = 5, weight 1/5 each), with replacement.

| Design | Matched | β₃, CAR(0,+1) | β₃, CAR(+2,+60) | Std. diff.: size, SUE, BM, analysts |
|---|---|---|---|---|
| Nearest twin (k = 1) | 98.1% | −0.196 (−0.79) [−0.68, 0.29] | −0.605 (−1.49) | −0.03, 0.02, 0.06, −0.03 |
| Five nearest (k = 5) | 98.1% | −0.159 (−0.71) [−0.60, 0.28] | −0.413 (−1.18) | −0.02, 0.01, 0.06, −0.03 |
| Same weekday (exactly ±5 days) | 92.9% | 0.193 (0.71) [−0.34, 0.72] | −0.137 (−0.26) | 0.00, 0.03, 0.06, 0.01 |

!!! info "Professor's questions on the twins"
    - **Same weekday.** Firms that always report on, say, Wednesday might
      differ. Taking the twin from exactly one week before or after (same
      weekday) gives 0.19, insignificant.
    - **Book-to-market gap.** All designs leave a small BM gap (standardized
      difference about 0.06, well under the usual 0.1 threshold). On the
      percentile-rank scale we match on it is 0.03, and trimming outliers does
      not change it: it is a leftover from matching four variables at once,
      not a failure to match on BM. The regressions control for BM anyway.

The first-version twins (rank distance on size and SUE, `src/05_match.py`) are
still estimated in `output/knn_results.md` for reference but are not in the paper.

## Over time: was the effect ever there? (Table 9)

From `src/16_longrun.py analyze`. A separate 2005–2025 sample built with the
same pipeline (8-K Item 2.02 exists from August 2004). Mega-caps are the 6
largest companies by CRSP market value on the last trading day of the previous
year (`output/megacaps_by_year.csv`): early years GE, Exxon, Microsoft,
Citigroup, Walmart and P&G; Apple from 2010, Alphabet from 2014, Amazon from
2016, Nvidia from 2024. **Each period is estimated with the main specification,
column (4)**, on all non-mega-cap announcements (194,907; 32,906 on 349
mega-cap days).

![β₃ by period](assets/beta3_over_time.png)

| | 2005–2010 | 2011–2017 | 2018–2025 |
|---|---|---|---|
| **β₃, CAR(0,+1)** | **−0.203 (t = −1.09)** | **−0.021 (t = −0.08)** | **0.232 (t = 1.33)** |
| 95% CI | [−0.57, 0.16] | [−0.53, 0.49] | [−0.11, 0.57] |
| Normal response | 2.294 | 4.327 | 2.375 |
| CI as % of normal response | −25% to +7% | −12% to +11% | −5% to +24% |
| β₃, CAR(+2,+60) | 0.542 (1.49) | −0.835 (−1.33) | −0.156 (−0.44) |
| Mega-day firms / days | 8,952 / 110 | 7,897 / 96 | 15,619 / 143 |
| **Busy-day benchmark:** SUE × same-day count (per 100) | **0.205 (t = 2.28)** | **0.356 (t = 3.91)** | 0.014 (t = 0.30) |

Periods equal? CAR(0,+1): χ²(2) = 2.93, p = 0.23; drift: p = 0.12. The
periods share no reaction days, so the three estimates are independent; the
trend is their inverse-variance weighted slope on period midpoints: 0.31 per
decade (t = 1.71) for CAR(0,+1), −0.48 (t = −1.32) for drift.

!!! abstract "Did the effect exist before 2018?"
    **No period shows a significant effect.** The estimate leans toward
    crowding out in 2005–2010 (−0.20) and turns slightly positive by
    2018–2025 (+0.23), but the periods cannot be told apart (p = 0.23).
    Even in 2005–2010 the interval rules out a mega-cap day cutting the
    normal reaction by more than about a quarter. Busy days, the classic
    Hirshleifer, Lim and Teoh (2009) test, never slowed reactions in our
    period: they were *stronger* in 2005–2017 and no different since 2018.

Note: 2018–2025 here uses the year-by-year rule (it includes Berkshire, Tesla,
J&J and UnitedHealth in some years and Nvidia only from 2024), so it differs
from the main analysis, which fixes the six AI-era mega-caps. Both find
β₃ ≈ 0.

## Calendar-time portfolio alphas (Table 8)

From `src/09_portfolio.py`. Each quarter, all announcements are sorted into
SUE quintiles; buy the top quintile, sell the bottom, hold days +2 to +61,
equal-weighted. Built separately from firms on mega-cap days and from **every
firm reporting on other days** (the market benchmark). Newey-West (10 lags)
*t*-statistics; factors from Ken French's data library.

| | Mega-cap days | Other days | Difference |
|---|---|---|---|
| CAPM alpha (% per year) | 6.32 (t = 1.76) | 8.21 (t = 3.14) | −1.92 (t = −0.56) |
| **FF5 + UMD alpha (% per year)** | **5.08 (t = 1.47)** | **7.04 (t = 3.05)** | **−2.02 (t = −0.61)** |
| Avg. stocks long / short | 84 / 68 | 361 / 375 | |
| Break-even cost (bp per one-way trade) | 23.3 | 35.9 | |

The market-wide strategy earns significant post-earnings drift, but the
mega-cap-day strategy earns slightly **less**, the opposite of crowding out
(insignificant).

## Event-time placebo

From `src/10_placebo.py`. The main model with SUE × Day\(_k\) for
\(k = -3, \dots, +3\) trading days from the nearest mega-cap day. Full sample of
72,478 non-mega-cap announcements; reference group: 4 or more trading days
from any mega-cap day.

![Event-time placebo](assets/placebo.png)

| k | −3 | −2 | −1 | **0** | +1 | +2 | +3 |
|---|---|---|---|---|---|---|---|
| CAR(0,+1) | 0.52 (1.22) | 0.82 (2.88) | 0.94 (3.16) | **0.61 (3.21)** | 0.51 (1.88) | 0.60 (3.10) | 0.68 (3.08) |
| CAR(+2,+60) | −0.38 (−0.49) | −0.19 (−0.33) | −0.52 (−1.12) | **−0.29 (−0.88)** | 0.10 (0.24) | −0.58 (−0.77) | 0.46 (1.35) |

*t*-statistics in parentheses; β₁ = 1.27 (CAR(0,+1)), 0.24 (CAR(+2,+60)).

- **No peak at the mega-cap day.** Day 0 (0.61) is slightly *below* the
  average of the six surrounding days (0.68).
- The whole window around mega-cap days reacts more strongly than off-peak
  reporters: a peak-earnings-season effect, not anticipation of the
  mega-cap. This is the same busy-season effect that makes column (1) of
  Table 4 positive; the week fixed effects in column (4) remove it.

The placebo uses the controls of column (1); it is a diagnostic of timing,
not a second estimate of β₃.

## Earlier matched-sample tables (reference)

From `notebooks/10_summary.ipynb` (`output/tables/summary.tex`,
`output/tables/balance.tex`), 1:1 matched sample.

### Table 1: sample by year

| Year | Events | Treated ann. | Treated firms | Control ann. (1:1) | Control firms (1:1) | Control ann. (1:3) |
|---|---|---|---|---|---|---|
| 2018 | 19 | 2,143 | 1,177 | 1,258 | 963 | 2,205 |
| 2019 | 20 | 2,022 | 1,086 | 1,304 | 944 | 2,349 |
| 2020 | 15 | 1,437 | 888 | 1,056 | 841 | 2,206 |
| 2021 | 16 | 1,855 | 1,022 | 1,315 | 998 | 2,677 |
| 2022 | 18 | 1,973 | 937 | 1,334 | 942 | 2,677 |
| 2023 | 18 | 2,162 | 1,099 | 1,382 | 971 | 2,622 |
| 2024 | 17 | 1,936 | 1,125 | 1,324 | 1,013 | 2,664 |
| 2025 | 16 | 1,756 | 1,051 | 1,189 | 921 | 2,397 |
| **Total** | **139** | **15,284** | **2,442** | **10,162** | **2,804** | **19,797** |

Firm totals count each firm once.

### Table 2: descriptive statistics (1:1 sample)

| | Treated mean | Treated median | Treated SD | Control mean | Control median | Control SD |
|---|---|---|---|---|---|---|
| SUE (% of price) | 0.120 | 0.082 | 0.971 | 0.123 | 0.082 | 0.869 |
| Negative surprise (share) | 0.248 | 0 | 0.432 | 0.241 | 0 | 0.428 |
| Log market cap ($M) | 8.085 | 8.014 | 1.744 | 8.108 | 8.041 | 1.715 |
| Book-to-market | 0.519 | 0.411 | 0.430 | 0.495 | 0.385 | 0.421 |
| Log(1 + analysts) | 2.110 | 2.079 | 0.691 | 2.133 | 2.197 | 0.681 |
| Past return, −12 to −2 (%) | 16.94 | 8.21 | 49.54 | 16.22 | 7.20 | 51.09 |
| Same-day announcements | 201.4 | 207 | 70.6 | 184.2 | 151 | 122.6 |
| CAR(0,+1) (%) | 0.088 | 0.096 | 8.675 | 0.268 | 0.305 | 9.085 |
| CAR(+2,+60) (%) | −1.207 | −1.076 | 18.383 | −1.587 | −0.854 | 20.780 |

N = 15,284 per group (fewer where a variable is missing; see `summary.tex`).

### Balance test (first-version twins; no longer a paper table)

| Variable | Treated | Control | Difference | *t* | Std. diff. |
|---|---|---|---|---|---|
| SUE (% of price) | 0.120 | 0.123 | −0.003 | −0.25 | −0.003 |
| Negative surprise (share) | 0.248 | 0.241 | 0.007 | 1.33 | 0.015 |
| Log market cap | 8.085 | 8.108 | −0.022 | −1.13 | −0.013 |
| Book-to-market | 0.519 | 0.495 | 0.023*** | 4.68 | 0.055 |
| Log(1 + analysts) | 2.110 | 2.133 | −0.023*** | −2.92 | −0.033 |
| Past return (%) | 16.94 | 16.22 | 0.72 | 1.25 | 0.014 |
| Same-day announcements | 201.4 | 184.2 | 17.2*** | 15.02 | **0.172** |

!!! success "Balance verdict"
    **The groups are balanced on everything a firm could choose or that
    matching targeted.** SUE is almost identical (0.120% vs 0.123% of price,
    *t* = −0.25, std. diff. −0.003), and so is the share of negative
    surprises (24.8% vs 24.1%), so there is no sign that firms pick mega-cap
    days to hide bad news; every other pre-announcement variable has a
    standardized difference below 0.06, and the two significant ones
    (book-to-market and analyst coverage) are significant only because of the
    large sample. The one real difference is the same-day announcement count
    (std. diff. 0.17), higher by construction because mega-cap days fall in
    peak earnings weeks; it enters every regression as a control.

## Treated / control matching

From `src/05_match.py` (`output/match_summary.md`):

- **15,284 treated announcements** from 2,442 firms on **139 mega-cap
  events**, every one matched.
- **Controls (1:1, with replacement):** 10,162 announcements from 2,804
  firms. The 1:3 robustness match uses 19,797.
- 64% matched within the same event and FF12 industry; 36% used the
  same-quarter fallback (see the same-week robustness above).

| Mega-cap | Treated | Same-week twin available |
|---|---|---|
| NVDA | 1,396 | 99% |
| AAPL | 4,289 | 90% |
| AMZN | 3,949 | 71% |
| GOOGL | 3,482 | 72% |
| MSFT | 3,884 | 68% |
| META | 5,360 | 37% |

| Balance (1:1, medians) | Treated | Control |
|---|---|---|
| Market cap ($M) | 3,052 | 3,134 |
| SUE (% of price) | 0.082 | 0.082 |
| % miss | 24.8% | 24.1% |
| Analysts | 7 | 8 |

## Abnormal returns (CAR)

From `src/06_car.py` (`output/car_summary.md`). Market = CRSP value-weighted
index (CIZ indno 1000200, identical to legacy `vwretd`). Delisting returns
are included in the CRSP daily returns.

| | Coverage |
|---|---|
| CAR(0,+1), market model | 98.2% |
| CAR(0,+1), market-adjusted | 100% |
| CAR(+2,+60), market model | 95.2% (missing after 2 Oct 2025: not enough data yet) |
| Windows cut short by delisting | 603 |

**WRDS spot check (10 random events, survivor-only run):** daily returns
identical to the WRDS Event Study tool; CAR(0,+1) within 0.09 percentage
points; CAR(+2,+60) within 1.55 pp (mean about 0.4 pp), because the tool's
market benchmark differs slightly from `vwretd`. The CAR method did not
change with the full sample; the 10 events in `output/car_spotcheck_input.txt`
are a new random draw if the check is repeated.

### First look: CAR path, treated vs control

![CAR paths](assets/car_paths.png)

1:1 matched sample with a complete +60 window; descriptive only.

| | Day +1 | Day +60 |
|---|---|---|
| Beat, treated / control | 1.77% / 1.90% | 0.44% / 0.29% |
| Miss, treated / control | −3.25% / −3.04% | −4.23% / −4.21% |

Treated and control paths are nearly identical on day 0 and over the
following 60 days.

### Drift by surprise quintile (mean CAR, %)

| SUE quintile | CAR(0,+1) control | CAR(0,+1) treated | CAR(+2,+60) control | CAR(+2,+60) treated |
|---|---|---|---|---|
| Q1 (worst) | −4.05 | −3.84 | −0.77 | −0.35 |
| Q2 | −1.34 | −2.06 | −2.28 | −1.78 |
| Q3 | 0.43 | 0.02 | −2.27 | −1.75 |
| Q4 | 1.66 | 1.72 | −1.08 | −1.28 |
| Q5 (best) | 3.81 | 3.91 | −1.08 | −0.43 |
| **Q5 − Q1** | **7.85** | **7.75** | **−0.31** | **−0.08** |

The immediate long-short spread is the same for treated and control firms,
and there is no long-short drift in either group (market-model CARs; see
Table 10 for other return models).

## Earnings surprise (SUE)

From `src/04_sue.py` (`output/sue_summary.md`):

| Step | Announcements | % of linked sample |
|---|---|---|
| Linked US common stocks | 107,539 | 100.0% |
| Matched to an I/B/E/S actual (within 3 days) | 91,760 | 85.3% |
| With a consensus before the release | 90,991 | 84.6% |
| Price ≥ $5 | **75,050** | 69.8% |

![SUE distribution](assets/sue_hist.png)

| Year | N | Miss | Meet | Beat | % miss | Median SUE (% of price) | Median analysts |
|---|---|---|---|---|---|---|---|
| 2018 | 9,161 | 2,642 | 624 | 5,895 | 28.8% | 0.060 | 7 |
| 2019 | 9,034 | 2,885 | 560 | 5,589 | 31.9% | 0.051 | 7 |
| 2020 | 8,915 | 2,556 | 346 | 6,013 | 28.7% | 0.117 | 7 |
| 2021 | 10,481 | 2,861 | 353 | 7,267 | 27.3% | 0.112 | 6 |
| 2022 | 9,866 | 3,086 | 446 | 6,334 | 31.3% | 0.080 | 7 |
| 2023 | 9,309 | 2,898 | 410 | 6,001 | 31.1% | 0.077 | 7 |
| 2024 | 9,260 | 2,848 | 434 | 5,978 | 30.8% | 0.068 | 7 |
| 2025 | 9,024 | 2,424 | 420 | 6,180 | 26.9% | 0.080 | 7 |

- 2,400 to 3,100 misses every year (27% to 32%).
- EDGAR and I/B/E/S dates agree on the same day for 94.7%; for 4.1% I/B/E/S
  is earlier (the press release came out before the 8-K). 21 observations
  needed a split adjustment.


## Control variables

From `src/07_controls.py` (`output/controls_summary.md`):

| Control | Missing (all) | Missing (1:1 sample) | Median |
|---|---|---|---|
| logsize | 0.0% | 0.0% | 7.67 (≈ $2.1B) |
| bm | **6.9%** | **5.0%** | 0.39 |
| log_analysts | 0.0% | 0.0% | 2.08 (7 analysts) |
| pastret | 2.7% | 1.3% | 6.5% |
| samedaycount | 0.0% | 0.0% | 169 |

`bm` is above 5% because 4,788 announcements come from firms with negative or
zero book equity (book-to-market undefined; set to 0 with a dummy in the
regressions); only 372 lack Compustat data.

## Data availability

WRDS access check, run 2026-11-22 (`src/00_check_wrds_access.py`):

| Table | Latest date | Notes |
|---|---|---|
| `crsp.dsf` | 2024-12-31 | Legacy format, no longer updated |
| `crsp.dsf_v2` | **2025-12-31** | New CIZ format. **This is what sets the sample end** |
| `crsp.inddlyseriesdata` | 2025-12-31 | CRSP daily index series |
| `ibes.actu_epsus` | 2026-08-20 | I/B/E/S actual EPS |
| `ibes.statsum_epsus` | 2026-08-20 | I/B/E/S consensus |
| `comp.fundq` (`rdq`) | 2026-11-20 | Compustat report dates |
| `ff.fivefactors_daily` | 2026-09-30 | Fama-French factors |

**Decision:** the sample ends **2025-12-31**. Announcements up to mid-December
2025 keep a full post-announcement window.

## EDGAR release times

132,380 8-K Item 2.02 filings from 2018 to 2025 (`src/01_edgar.py`), from the
SEC's current ticker list plus 2,146 CIKs of firms missing from it (mostly
delisted; task 19).

| Year | Filings | Firms |
|---|---|---|
| 2018 | 15,548 | 3,825 |
| 2019 | 15,439 | 3,833 |
| 2020 | 16,110 | 3,877 |
| 2021 | 17,042 | 4,276 |
| 2022 | 17,714 | 4,333 |
| 2023 | 17,334 | 4,250 |
| 2024 | 16,831 | 4,144 |
| 2025 | 16,362 | 4,071 |

With delisted firms included, the firm count is roughly flat over time; the
survivor-only list had climbed from 2,555 firms in 2018 to 3,736 in 2025.

**Release timing:**

| Window (ET) | Filings | Share |
|---|---|---|
| Before open (before 09:30) | 47,497 | 36% |
| During market hours | 8,863 | 7% |
| After close (16:00 or later) | 76,020 | 57% |

### Finding: SEC timestamps are UTC, not Eastern

Older advice says the `acceptanceDateTime` field's "Z" really means Eastern
time. **For the SEC submissions API this is wrong.** Nvidia's releases show
21:2x in winter and 20:2x in summer, which is 16:2x ET all year. Only true UTC
shifts with daylight saving like that. After conversion, every filing falls
inside EDGAR's 06:00 to 22:00 ET operating hours.

| Nvidia release | Accepted (ET) |
|---|---|
| 2025-02-26 | 16:21:32 |
| 2025-05-28 | 16:21:30 |
| 2025-08-27 | 16:22:14 |
| 2025-11-19 | 16:20:44 |
| 2026-08-26 | 16:21:19 (validation case) |

## Reaction days and mega-cap days

From `src/02_reaction_day.py`:

- **139 distinct mega-cap reaction days** from 2018 to 2025 (6 firms × 32
  scheduled releases = 192, with some days shared by two firms).
- **21,723 treated releases** (other firms whose reaction day is a mega-cap
  day), about 16% of all releases.
- 8,843 releases (6.7%) are intraday.
- Four mega-cap 2.02 filings are unscheduled revenue warnings or previews and
  are excluded from treatment (see the [Data guide](data.md)).

| Trading days from nearest mega day | −5 | −4 | −3 | −2 | −1 | **0** | +1 | +2 | +3 | +4 | +5 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Releases | 5,216 | 4,774 | 3,807 | 5,156 | 8,907 | **21,723** | 7,838 | 7,774 | 8,198 | 11,125 | 8,929 |

### Validation: Nvidia, 26 August 2026

`python src/02_reaction_day.py --check` applies the rule to every 8-K Item
2.02 filed on 26 and 27 August 2026:

- **Nvidia** (16:21 Wed) and **Veeva** (16:06 Wed) both get reaction day
  **27 Aug**. Pass.
- **29 filers** have reaction day 27 Aug (Wed after close or Thu before open),
  against 15 major firms on Bloomberg's list. These include Salesforce,
  CrowdStrike, Okta, Nutanix, HP, Synopsys, Agilent, Dollar Tree, Dollar
  General, Best Buy and Burlington.
- **13 filers** reported Wed morning and are **not treated** (Kohl's,
  Smucker, Abercrombie & Fitch, Williams-Sonoma and others), even though they
  share Nvidia's calendar date.
- Some filers are funds or crypto-treasury shells (e.g. Fidelity Private
  Credit Fund, Hyperliquid Strategies). The US common-stock filter in
  `03_links.py` removes them.
- Three intraday releases are flagged with `intraday = 1`.

## Identifier links

From `src/03_links.py` (`output/match_rate.md`), checked at each announcement date:

| Step | Announcements | % of all |
|---|---|---|
| All EDGAR 8-K 2.02 announcements | 132,380 | 100.0% |
| with GVKEY | 132,267 | 99.9% |
| with PERMNO (CCM link in range) | 127,689 | 96.5% |
| with I/B/E/S ticker | 120,789 | 91.2% |
| US common stock | 113,117 | 85.4% |
| **US common stock with all three IDs (sample)** | **107,539** | 81.2% |

**Match rate among US common stocks: 95.1%** (target 90%), every year between
93.8% and 96.0%.

| Year | US common | All three IDs | Rate |
|---|---|---|---|
| 2018 | 13,216 | 12,690 | 96.0% |
| 2019 | 13,118 | 12,549 | 95.7% |
| 2020 | 13,696 | 13,086 | 95.5% |
| 2021 | 14,637 | 13,735 | 93.8% |
| 2022 | 15,347 | 14,581 | 95.0% |
| 2023 | 14,941 | 14,190 | 95.0% |
| 2024 | 14,341 | 13,597 | 94.8% |
| 2025 | 13,821 | 13,111 | 94.9% |

## Early analysis: Nvidia, 26 August 2026

From the proposal, using Bloomberg's calendar of major US firms:

| Group | Firms | Median surprise | Mean surprise |
|---|---|---|---|
| Wed before open (not treated) | 4 | 30.6% | 56.9% |
| Wed after close and Thu before open (**treated**) | 15 | 15.5% | 30.3% |
| Thu after close (day +1, skipped) | 9 | 7.4% | 180.3% |

- The reaction-day rule matters: four firms on Nvidia's calendar date reported
  before the open and are not treated.
- Every firm with an estimate beat it, so the full sample is needed to get
  enough negative surprises.
- Percentage surprises are badly skewed, which is why SUE is scaled by price
  and winsorized.
