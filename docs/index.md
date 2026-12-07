# Lost in Nvidia's Shadow

**Investor attention and mega-cap earnings days**
FIN 552 Applied Econometrics, University of Illinois Urbana-Champaign

!!! question "Research question"
    Do mega-cap earnings days take investor attention away from other firms
    reporting the same day? And if they do, does the market price those
    firms' earnings news any differently?

On Wednesday 26 August 2026, Nvidia released its results at 16:20 ET, after
the close. Fifteen major US firms had their results priced on Thursday morning
alongside Nvidia's. We use the exact SEC filing time of every US earnings
release to find these firms and test whether their news is priced more slowly
(crowding out) or faster (crowding in).

**Answer so far:** attention to those firms falls (2.6% fewer Wikipedia
views than other firms reporting the same week), but prices react the same: β₃ = 0.04 (t = 0.21) in a regression on all
74,858 announcements.

## Where to read

| Page | What it covers |
|---|---|
| [Introduction](introduction.md) | Motivation, hypotheses, related literature |
| [Methodology](methodology.md) | The treatment signal, regressions, identification |
| [Experiments](experiments.md) | Each test we run, its spec and status |
| [Results](results.md) | What we have found so far |
| [Data guide](data.md) | Every dataset, its columns and how to use it |
| [Notebooks](notebooks.md) | What each notebook checks and how to run it |

## Project status

| Phase | Task | Status |
|---|---|---|
| 1 | WRDS access check | :white_check_mark: Done. Sample ends 2025-12-31 (CRSP) |
| 1 | Shared repo structure | :white_check_mark: Done |
| 1 | EDGAR 8-K Item 2.02 release times | :white_check_mark: Done. 132,380 filings (incl. delisted firms) |
| 1 | Reaction days and mega-cap days | :white_check_mark: Done. 139 mega-cap days |
| 2 | CIK → GVKEY → PERMNO → I/B/E/S links | :white_check_mark: Done. 95.1% of US common stocks |
| 2 | Earnings surprise (SUE) | :white_check_mark: Done. 75,050 announcements |
| 2 | Treated / control matching | :white_check_mark: Done. 15,284 treated on 139 events |
| 2 | Abnormal returns (CAR) | :white_check_mark: Done. WRDS spot check passed |
| 2 | Control variables | :white_check_mark: Done |
| 2 | Summary statistics and balance | :white_check_mark: Done. Groups balanced |
| 3 | Attention check (Wikipedia) | :white_check_mark: Done. Firms on mega-cap days get 2.6% fewer views than firms on other days of the same week (t = −4.0) |
| 3 | Main test on all announcements (β₃) | :white_check_mark: Done. β₃ = 0.04 (t = 0.21); CI rules out effects beyond −13% / +16% of the normal response |
| 3 | Additional test: matched twins (nearest, five nearest, same weekday) | :white_check_mark: Done. All insignificant |
| 3 | Portfolio alphas, placebo | :white_check_mark: Done. No significant alpha; no peak at the mega-cap day |
| 3 | Extensions: small firms, few analysts, market move, linked firms, return models | :white_check_mark: Done. Null holds in all |
| 3 | Over time, 2005–2025 (main specification by period) | :white_check_mark: Done. No significant effect in any period |
| 4 | Professional attention (Bloomberg readership) | On hold. Pull workbooks from `src/20_bloomberg.py`; see `bloomberg/README.md` |

## Quick start

```bash
git clone https://github.com/FIN-552-Applied-Econometrics-Research/megacap_attention.git
cd megacap_attention
python -m venv .venv
.venv\Scripts\activate            # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
python src/00_hello_world.py
```

The full step-by-step run order is in the
[README](https://github.com/FIN-552-Applied-Econometrics-Research/megacap_attention#run-the-steps-in-order).

## Team

| Name | Role |
|---|---|
| Devminda Abeynayake | Student |
| Arnav Aggarwal | Student |

Course instructor: Prof. Mathias Kronlund.
