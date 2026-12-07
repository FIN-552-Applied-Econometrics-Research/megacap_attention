# Methodology

The paper asks two questions in order:

1. **Do mega-cap earnings days take attention away from other firms?**
   (Wikipedia pageviews, [attention](#measuring-attention))
2. **If so, does that change how those firms' earnings news is priced?**
   ([main test](#main-test-all-announcements) on all announcements, then a
   [second test](#second-test-matched-twins) with matched twins)

## The treatment signal

For each earnings release we find its **reaction day**, the first trading day
the market can respond:

| Release time (ET) | Reaction day |
|---|---|
| Before the 09:30 open | Same trading day |
| During market hours (09:30 to 16:00) | Same trading day |
| After the 16:00 close | Next trading day |

Release times come from the SEC acceptance time of each 8-K Item 2.02 filing
(see the [Data guide](data.md)). Weekends and exchange holidays are handled
with the NYSE calendar.

An announcement is on a **mega-cap day** (\(\MegaDay_i = 1\)) when its
reaction day equals the reaction day of any of the six mega-caps: **Nvidia,
Apple, Microsoft, Alphabet, Amazon or Meta**. The mega-caps themselves are
left out of every test.

!!! warning "Why exact times matter"
    In our Nvidia example, four firms reported on Nvidia's *calendar date* but
    before the open. A simple date match would have wrongly treated them.

## Surprise and returns

| Term | Definition (as implemented) |
|---|---|
| \(\SUE_i\) | (Actual EPS − median I/B/E/S consensus) / price, winsorized 1/99 by quarter, in % |
| \(\CAR_i(0,+1)\) | Market-model CAR over the reaction day and the next, in %. Market model \(r_t = a + b\,m_t\) estimated over days −250 to −30 (at least 100 days) |
| \(\CAR_i(+2,+60)\) | Drift: the same, days +2 to +60 |
| Market-adjusted | \(r_t - m_t\) (nothing estimated) |
| Size/BM-adjusted | \(r_t\) minus the equal-weighted return of the firm's 5×5 size × book-to-market cell, formed each quarter |

## Measuring attention

English Wikipedia pageviews for each firm's page (found through the SEC CIK in
Wikidata). Abnormal views = log(1 + views on the reaction day) − log(1 +
median daily views over the 56 days ending 3 days before). Every non-mega-cap
announcement with a page is regressed on MegaDay with baseline views, size,
analysts, same-day count, industry, weekday and **week** fixed effects, so a
mega-cap day is compared with other days of the same week, as in the price
test. Script: `src/21_attention_full.py`.

## Main test: all announcements

The professor asked why we search for a twin when a regression on the whole
market can do the matching. The main test therefore uses **every non-mega-cap
announcement** and enters everything the twins were matched on as an
interaction with SUE. Script: `src/18_fullmarket.py`.

\[
\begin{aligned}
\CAR_i = {} & \alpha + \beta_1 \SUE_i + \beta_2 \MegaDay_i + \beta_3 \left(\SUE_i \times \MegaDay_i\right) \\
 & + \gamma' X_i + \SUE_i \times \left(\delta' X_i + \theta_{j(i)} + \lambda_{w(i)}\right) \\
 & + \kappa_1 \text{Miss}_i + \kappa_2 \SUE_i \times \text{Miss}_i + \kappa_3 \SUE_i |\SUE_i|
   + \mu_{j(i)} + \eta_{w(i)} + \text{weekday}_i + \varepsilon_i
\end{aligned}
\]

| Group | Terms | Why |
|---|---|---|
| Firm characteristics | \(X_i\): log market cap, book-to-market (0 if book equity ≤ 0, with a dummy), log(1 + analysts), past return (months −12 to −2), same-day announcement count; each in levels and × SUE | Bigger or better-covered firms may react differently to the same surprise; this replaces matching on size |
| Industry | Fama-French 12 fixed effects \(\mu_j\) and SUE × industry \(\theta_j\) | Replaces matching within industry |
| Surprise shape | Miss dummy, SUE × Miss, SUE\|SUE\| | Reactions flatten for big surprises and differ for misses; replaces matching on surprise size |
| Timing | Week fixed effects \(\eta_w\), SUE × week \(\lambda_w\), day of week | Compares a mega-cap day only with other days of the same week; replaces taking twins from nearby days |

\(\beta_3\) is the change in the reaction per unit of surprise on a mega-cap
day. Because SUE is interacted with many variables, its coefficient alone is
the response of one reference group; the **normal response** we report is the
average effect of SUE on ordinary days (numerical derivative of the fitted
model), and we scale \(\beta_3\)'s interval by it.

- **H1 (crowding out):** \(\beta_3 < 0\) for CAR(0,+1), \(\beta_3 > 0\) for CAR(+2,+60)
- **H2 (crowding in):** the reverse
- **Standard errors:** clustered by reaction day (Petersen, 2009)

The table adds one group at a time: (1) controls in levels + industry and
quarter effects; (2) + SUE × firm characteristics and industry; (3) + surprise
shape; (4) + timing. **Column (4) is the main result.**

### Extensions (on column 4)

- **Market move vs distraction:** add \(|r_{m,t}|\) (absolute market return on
  the reaction day) and \(|r_{m,t}| \times \SUE_i\).
- **Where crowding out should be strongest:** firms below the within-quarter
  median size; firms below the median analyst count.
- **News spillover:** drop firms linked to the mega-caps (Fama-French 48 chips,
  SIC 3559 and 3570–3579, and Compustat Segments customers of a mega-cap).
- **Drift under three return models:** market model, market-adjusted, size/BM.

## Additional test: matched twins

The twin design answers the same question by direct comparison: each firm on a
mega-cap day is paired with similar firms that reported a few days away.
Script: `src/19_knn_match.py`.

1. **Exact group.** Candidates are in the same Fama-French 12 industry, report
   2 to 5 trading days before or after the treated firm, and are not
   themselves within one day of a mega-cap day. (±1 is skipped because
   attention may still be diverted.)
2. **Distance.** Each firm is described by its percentile rank within the
   quarter on size, SUE, book-to-market and analyst coverage, \(r_i\). The
   **Mahalanobis distance**
   \(D_{ij} = \sqrt{(r_i - r_j)' S^{-1} (r_i - r_j)}\),
   with \(S\) the covariance of the ranks, scales each variable by its spread
   and allows for correlation between them.
3. **Nearest neighbours.** Take the closest candidate (\(k = 1\)) or the five
   closest (\(k = 5\), weight 1/5 each), with replacement.

A third version, the **same-weekday** twins, takes the twin only from exactly 5 trading days
before or after, in case firms that report on a given weekday differ. On each
matched sample we estimate the regression with controls in levels, SUE ×
same-day count and industry and quarter effects, and check balance with
standardized differences.

## Return prediction

Calendar-time portfolios: each quarter, long the top SUE quintile and short the
bottom, held days +2 to +61, equal-weighted, separately for firms on mega-cap
days and for all firms reporting on other days. Alphas against CAPM and FF5 + momentum with Newey-West
standard errors, and the break-even trading cost (Novy-Marx and Velikov, 2016).
Script: `src/09_portfolio.py`.

## Placebo and timing

- **Event-time placebo.** Replace \(\MegaDay_i\) with dummies for each day
  from −3 to +3 around the nearest mega-cap reaction day (reference: 4 or more
  days away), using the controls of column (1). An attention effect should
  peak on day 0; every day being positive points to a busy-season effect
  instead, which is what column (4)'s week effects remove.
  Script: `src/10_placebo.py`.
- **Over time.** Rebuild the sample from 2005 with each year's six largest
  companies and estimate column (4) separately for 2005–2010, 2011–2017 and
  2018–2025. Script: `src/16_longrun.py`.

## Threats to a discovery

| Alternative explanation | How we address it |
|---|---|
| Busy season (peak earnings weeks) | Week fixed effects and SUE × week (column 4) |
| Busy-day effect | Same-day count and its interaction with SUE |
| Size, industry, surprise size | SUE interactions (main test); matching (second test) |
| Strategic timing | Surprises look the same on mega-cap days and twins' days (balance) |
| **Information spillover** (AI exposure) | Drop linked firms. **Cannot be fully removed. This is our main limitation.** |

## Sample

US common stocks priced above $5, **2018 to 2025**, including firms that later
delisted. CRSP daily returns end at 2025-12-31 (see
[Results](results.md#data-availability)).
