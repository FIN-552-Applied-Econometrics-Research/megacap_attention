"""
Main test (revised after the professor's review): full-market regression.

Instead of comparing treated firms with matched twins only, use EVERY
non-mega-cap earnings announcement and let the regression do the matching:
everything the twins were matched on enters as an interaction with SUE.

    CAR = a + b1 SUE + b2 MegaDay + b3 SUE x MegaDay
          + controls + SUE x controls                       size, BM, analysts,
                                                            past return, same-day
          + industry FE + SUE x industry                    (FF12)
          + neg + SUE x neg + SUE|SUE|                      surprise shape
          + week FE + SUE x week + day-of-week FE           timing
          + e

MegaDay = 1 if the reaction day is a mega-cap reaction day (days_from_mega = 0).
Mega-caps themselves are excluded. Errors clustered by reaction day.

The table builds up column by column so the reader sees what each group does:
  (1) base: controls in levels, industry + quarter FE (as the old Table 4)
  (2) + SUE x firm characteristics and SUE x industry
  (3) + surprise shape (separate slope for misses, signed square of SUE)
  (4) + week FE, SUE x week, day-of-week FE                <- main result

Column (4) compares a mega-cap day only with other days in the same calendar
week, so the busy-season effect (stronger reactions in peak earnings weeks)
cannot load on b3.

Normal response. With SUE interacted with many variables, the coefficient on
SUE alone is the response for one reference group, not the average. We report
the average marginal effect of SUE for non-mega-cap announcements (numerical
derivative of the fitted model), and b3 as a share of it.

Extensions on column (4): market-move control (|market return| and x SUE),
small-firm and low-coverage halves (within-quarter medians), firms linked to
the mega-caps dropped (SIC rule + Compustat customers from 13_robust_linked),
and drift under three return models (market model, market-adjusted, size/BM
from 14_drift_robust).

Inputs : as src/10_placebo.py, plus car.parquet (car2_60_mkt),
         car_sizebm.parquet, wrds_market.parquet, wrds_seg_customers.parquet
Outputs: output/tables/main.tex           Table: the column-by-column build-up
         output/tables/main_ext.tex       Table: extensions of column (4)
         output/tables/drift_robust.tex   Table: drift under three return models
         output/fullmarket.json           numbers for paper/numbers.tex
         output/fullmarket_results.md
Usage  : python src/18_fullmarket.py
"""

import importlib.util
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import patsy
import statsmodels.formula.api as smf

warnings.filterwarnings("ignore")
REPO_ROOT = Path(__file__).resolve().parent.parent
PROC = REPO_ROOT / "data" / "processed"
RAW = REPO_ROOT / "data" / "raw"
TAB = REPO_ROOT / "output" / "tables"
JS = REPO_ROOT / "output" / "fullmarket.json"
MD = REPO_ROOT / "output" / "fullmarket_results.md"

CTL = ["logsize", "bm0", "negbe", "log_analysts", "pastret", "sameday"]
LEVELS = " + ".join(CTL)
SUE_X = " + ".join(f"sue:{c}" for c in CTL)
SPECS = {
    1: f"sue*megaday + {LEVELS} + sue:sameday + C(ff12) + C(quarter)",
    2: f"sue*megaday + {LEVELS} + {SUE_X} + C(ff12) + sue:C(ff12) + C(quarter)",
    3: f"sue*megaday + {LEVELS} + {SUE_X} + C(ff12) + sue:C(ff12) + C(quarter)"
       f" + neg + sue:neg + sue2",
    4: f"sue*megaday + {LEVELS} + {SUE_X} + C(ff12) + sue:C(ff12)"
       f" + neg + sue:neg + sue2 + C(wk) + sue:C(wk) + C(dow)",
}
MAIN = SPECS[4]
MKT = " + absmkt + absmkt:sue"
NEED = ["sue", "logsize", "bm0", "negbe", "log_analysts", "pastret", "sameday", "ff12", "quarter"]
YLAB = {"car01": r"CAR$(0,+1)$", "car2_60": r"CAR$(+2,+60)$"}


def load_module(name, file):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / "src" / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load():
    d = load_module("placebo", "10_placebo.py").load()      # all non-mega SUE announcements
    d["megaday"] = (d["days_from_mega"] == 0).astype(int)
    d["wk"] = d["reaction_day"].dt.strftime("%G-%V")
    d["dow"] = d["reaction_day"].dt.dayofweek
    d["neg"] = (d["sue"] < 0).astype(int)
    d["sue2"] = d["sue"] * d["sue"].abs()
    d["ff12"] = d["ff12"].astype(int)

    mkt = pd.read_parquet(RAW / "wrds_market.parquet")
    mkt["date"] = pd.to_datetime(mkt["date"]).astype("datetime64[ns]")
    d["absmkt"] = 100 * d["reaction_day"].map(mkt.drop_duplicates("date").set_index("date")["mkt"]).abs()

    car = pd.read_parquet(PROC / "car.parquet", columns=["accession", "car2_60_mkt"])
    sbm = pd.read_parquet(PROC / "car_sizebm.parquet", columns=["accession", "car2_60_sbm"])
    d = d.merge(car, on="accession", how="left").merge(sbm, on="accession", how="left")
    d["car2_60_mkt"] = 100 * d["car2_60_mkt"].astype("float64")
    d["car2_60_sbm"] = 100 * d["car2_60_sbm"].astype("float64")

    d["small"] = (d.groupby("quarter")["logsize"].rank(pct=True) <= 0.5).astype(int)
    d["lowcov"] = (d.groupby("quarter")["log_analysts"].rank(pct=True) <= 0.5).astype(int)

    lk = load_module("linked", "13_robust_linked.py")
    cust, _ = lk.customer_gvkeys(None)                       # cached file, no WRDS
    d["linked"] = ((lk.sic_linked(d["sic"]) == 1)
                   | d["gvkey"].astype(str).isin(cust)).astype(int)
    return d


def fit(d, y, rhs):
    dd = d.dropna(subset=NEED + [y]).copy()
    m = smf.ols(f"{y} ~ {rhs}", data=dd).fit(
        cov_type="cluster", cov_kwds={"groups": dd["reaction_day"].astype("int64").values})
    return m, dd


def normal_response(m, dd, h=0.01):
    """Average d CAR / d SUE for non-mega-cap announcements (MegaDay set to 0)."""
    base = dd[dd["megaday"] == 0].copy()
    info = m.model.data.design_info
    out = []
    for s in (h, -h):
        x = base.copy()
        x["sue"] = x["sue"] + s
        x["sue2"] = x["sue"] * x["sue"].abs()
        X = patsy.build_design_matrices([info], x, return_type="matrix")[0]
        out.append(np.asarray(X) @ m.params.values)
    return float(np.mean((out[0] - out[1]) / (2 * h)))


def result(m, dd, y, label, normal=True):
    lo, hi = m.conf_int().loc["sue:megaday"]
    r = {"label": label, "y": y, "b": m.params["sue:megaday"], "t": m.tvalues["sue:megaday"],
         "lo": lo, "hi": hi, "b2": m.params["megaday"], "t2": m.tvalues["megaday"],
         "n": int(m.nobs), "clusters": int(dd["reaction_day"].nunique()), "r2": m.rsquared,
         "mean": float(dd[y].mean())}
    if normal:
        r["normal"] = normal_response(m, dd)
    if "sue:neg" in m.params:
        r["neg"], r["neg_t"] = m.params["sue:neg"], m.tvalues["sue:neg"]
        r["sq"], r["sq_t"] = m.params["sue2"], m.tvalues["sue2"]
    print(f"  {y:12} {label:24} b3 = {r['b']:+.3f} (t = {r['t']:+.2f}) "
          f"[{lo:+.2f}, {hi:+.2f}] N = {r['n']:,}"
          + (f"  normal = {r['normal']:.3f}" if normal else ""), flush=True)
    return r


# --------------------------------------------------------------------------
# LaTeX
# --------------------------------------------------------------------------
def stars(t):
    a = abs(t)
    return "^{***}" if a > 2.576 else "^{**}" if a > 1.960 else "^{*}" if a > 1.645 else ""


def num(x, d=3):
    s = f"{abs(x):.{d}f}"
    return rf"\ensuremath{{-}}{s}" if x < 0 and float(s) != 0 else s


def coef(r, k="b", t="t"):
    return f"${num(r[k])}{stars(r[t])}$", f"$({num(r[t], 2)})$"


def panel(rows, title, ncol, extra=True):
    L = [rf"\multicolumn{{{ncol + 1}}}{{l}}{{\emph{{{title}}}}} \\"]
    if extra:
        L += [r"MegaDay ($\beta_2$) & " + " & ".join(coef(r, "b2", "t2")[0] for r in rows) + r" \\",
              r" & " + " & ".join(coef(r, "b2", "t2")[1] for r in rows) + r" \\[2pt]"]
    L += [r"SUE $\times$ MegaDay ($\beta_3$) & " + " & ".join(coef(r)[0] for r in rows) + r" \\",
          r" & " + " & ".join(coef(r)[1] for r in rows) + r" \\[2pt]",
          r"95\% CI for $\beta_3$ & " + " & ".join(
              f"$[{num(r['lo'], 2)}, {num(r['hi'], 2)}]$" for r in rows) + r" \\"]
    if extra:
        L += [r"Normal response to SUE & " + " & ".join(f"${num(r['normal'])}$" for r in rows) + r" \\",
              r"$R^2$ & " + " & ".join(f"{r['r2']:.3f}" for r in rows) + r" \\"]
    L += [r"Observations & " + " & ".join(f"{r['n']:,}" for r in rows) + r" \\"]
    return L


def write(name, L):
    (TAB / name).write_text("\n".join(L) + "\n", encoding="utf-8")


def table_main(ladder):
    a = [ladder[("car01", k)] for k in range(1, 5)]
    b = [ladder[("car2_60", k)] for k in range(1, 5)]
    yn = lambda ks: " & ".join("Yes" if k in ks else "No" for k in range(1, 5))
    L = [r"% Generated by src/18_fullmarket.py. Requires \usepackage{booktabs}.",
         r"\begin{table}[htbp]", r"\centering", r"\small",
         r"\caption{Main result: earnings response on mega-cap days, all announcements}",
         r"\label{tab:main}", r"\begin{tabular}{lcccc}", r"\toprule",
         r" & (1) & (2) & (3) & (4) \\", r"\midrule"]
    L += panel(a, "Panel A: Immediate reaction, CAR$(0,+1)$", 4)
    L += [r"\midrule"] + panel(b, "Panel B: Drift, CAR$(+2,+60)$", 4)
    L += [r"\midrule",
          r"Controls, industry FE & " + yn({1, 2, 3, 4}) + r" \\",
          r"SUE $\times$ firm characteristics & " + yn({2, 3, 4}) + r" \\",
          r"SUE $\times$ industry & " + yn({2, 3, 4}) + r" \\",
          r"Surprise shape (SUE$|$SUE$|$, SUE $\times$ miss) & " + yn({3, 4}) + r" \\",
          r"Quarter FE & " + yn({1, 2, 3}) + r" \\",
          r"Week FE, SUE $\times$ week, day-of-week FE & " + yn({4}) + r" \\",
          r"Reaction-day clusters & " + " & ".join(f"{r['clusters']:,}" for r in a) + r" \\",
          r"\bottomrule", r"\end{tabular}", r"\par\medskip",
          r"\parbox{0.97\linewidth}{\footnotesize All non-mega-cap earnings announcements, 2018--2025. "
          r"MegaDay $=1$ if the announcement's reaction day is a mega-cap reaction day. The outcome is "
          r"the abnormal return (\%, market model) over the window in the panel title; SUE is the "
          r"earnings surprise (\% of price). $\beta_3$ is the change in the reaction to SUE on mega-cap "
          r"days. Each column adds one group of terms. Column (2) lets the reaction to SUE differ with "
          r"firm size, book-to-market, analyst coverage, past return, the number of same-day "
          r"announcements and industry. Column (3) lets it bend for large surprises (SUE$|$SUE$|$) and "
          r"differ for misses. Column (4) replaces quarter effects with calendar-week effects and "
          r"SUE $\times$ week, so a mega-cap day is compared only with other days in the same week; "
          r"this is our main specification. ``Normal response'' is the average effect of one "
          r"percentage point of SUE on non-mega-cap days, from the same model. $t$-statistics in "
          r"parentheses, clustered by reaction day; $^{*}$, $^{**}$, $^{***}$: 10\%, 5\%, 1\%.}",
          r"\end{table}"]
    write("main.tex", L)


def table_ext(ext):
    names = ["Main", "Market", "Small", "Few", "Linked", r"Days $\pm 1$"]
    names2 = ["", "move", "firms", "analysts", "dropped", "dropped"]
    keys = ["main", "mkt", "small", "lowcov", "linked", "near1"]
    a = [ext[("car01", k)] for k in keys]
    b = [ext[("car2_60", k)] for k in keys]
    L = [r"% Generated by src/18_fullmarket.py. Requires \usepackage{booktabs}.",
         r"\begin{table}[htbp]", r"\centering", r"\small", r"\setlength{\tabcolsep}{4pt}",
         r"\caption{Main result: extensions}", r"\label{tab:main_ext}",
         r"\resizebox{\linewidth}{!}{%", r"\begin{tabular}{lcccccc}", r"\toprule",
         r" & " + " & ".join(names) + r" \\",
         r" & " + " & ".join(names2) + r" \\",
         r" & (1) & (2) & (3) & (4) & (5) & (6) \\", r"\midrule"]
    L += panel(a, "Panel A: Immediate reaction, CAR$(0,+1)$", 6, extra=False)
    L += [r"\midrule"] + panel(b, "Panel B: Drift, CAR$(+2,+60)$", 6, extra=False)
    L += [r"\bottomrule", r"\end{tabular}}", r"\par\medskip",
          r"\parbox{0.97\linewidth}{\footnotesize Every column is the main specification, "
          r"Table~\ref{tab:main} column (4). (1) repeats it. (2) adds the absolute market return on "
          r"the reaction day and its interaction with SUE, to separate ``the mega-cap moved the market'' "
          r"from ``the mega-cap distracted investors''. (3) and (4) keep firms at or below the "
          r"within-quarter median of market cap and of analyst coverage, where distraction should "
          r"matter most. (5) drops firms linked to the mega-caps: chip makers, semiconductor equipment, "
          r"computer and networking hardware, and firms that name a mega-cap as a major customer. "
          r"(6) drops announcements one trading day before or after a mega-cap day, whose attention "
          r"may still be diverted, so mega-cap days are compared only with days further away. "
          r"$t$-statistics in parentheses, clustered by reaction day; $^{*}$, $^{**}$, $^{***}$: "
          r"10\%, 5\%, 1\%.}", r"\end{table}"]
    write("main_ext.tex", L)


def table_drift(dr):
    cols = [dr[k] for k in ("car2_60", "car2_60_mkt", "car2_60_sbm")]
    L = [r"% Generated by src/18_fullmarket.py. Requires \usepackage{booktabs}.",
         r"\begin{table}[htbp]", r"\centering", r"\small",
         r"\caption{Drift, CAR$(+2,+60)$, under three return models}", r"\label{tab:drift_robust}",
         r"\begin{tabular}{lccc}", r"\toprule",
         r" & Market model & Market-adjusted & Size/BM-adjusted \\",
         r" & (1) & (2) & (3) \\", r"\midrule",
         r"SUE $\times$ MegaDay ($\beta_3$) & " + " & ".join(coef(r)[0] for r in cols) + r" \\",
         r" & " + " & ".join(coef(r)[1] for r in cols) + r" \\[2pt]",
         r"95\% CI for $\beta_3$ & " + " & ".join(
             f"$[{num(r['lo'], 2)}, {num(r['hi'], 2)}]$" for r in cols) + r" \\",
         r"Normal response to SUE & " + " & ".join(f"${num(r['normal'])}$" for r in cols) + r" \\",
         r"Mean CAR$(+2,+60)$ (\%) & " + " & ".join(f"${num(r['mean'], 2)}$" for r in cols) + r" \\",
         r"Observations & " + " & ".join(f"{r['n']:,}" for r in cols) + r" \\",
         r"$R^2$ & " + " & ".join(f"{r['r2']:.3f}" for r in cols) + r" \\",
         r"\bottomrule", r"\end{tabular}", r"\par\medskip",
         r"\parbox{0.95\linewidth}{\footnotesize Main specification (Table~\ref{tab:main}, column 4); "
         r"only the way abnormal returns are measured changes. (1) Market model: return minus "
         r"$\hat a + \hat b\,m_t$, estimated over days $-250$ to $-30$. (2) Market-adjusted: return "
         r"minus the CRSP value-weighted market return. (3) Size/BM-adjusted: return minus the "
         r"equal-weighted return of the firm's $5\times5$ size $\times$ book-to-market group (a "
         r"simplified DGTW benchmark; firms with negative book equity have no group). All in percent; "
         r"$t$-statistics in parentheses, clustered by reaction day. Crowding out predicts "
         r"$\beta_3>0$.}", r"\end{table}"]
    write("drift_robust.tex", L)


def main():
    d = load()
    print(f"{len(d):,} non-mega-cap announcements, {d['megaday'].sum():,} on mega-cap days, "
          f"{d['wk'].nunique()} weeks; linked {d['linked'].mean():.1%}")
    print(f"|SUE| mean: mega-cap days {d.loc[d.megaday == 1, 'sue'].abs().mean():.3f}, "
          f"other days {d.loc[d.megaday == 0, 'sue'].abs().mean():.3f}")

    print("Build-up (Table main):")
    ladder = {}
    for y in ("car01", "car2_60"):
        for k, rhs in SPECS.items():
            m, dd = fit(d, y, rhs)
            ladder[(y, k)] = result(m, dd, y, f"({k})")

    print("Extensions on column (4):")
    ext = {}
    for y in ("car01", "car2_60"):
        ext[(y, "main")] = ladder[(y, 4)]
        for key, df, rhs, lab in (("mkt", d, MAIN + MKT, "+ market move"),
                                  ("small", d[d["small"] == 1], MAIN, "small firms"),
                                  ("lowcov", d[d["lowcov"] == 1], MAIN, "low coverage"),
                                  ("linked", d[d["linked"] == 0], MAIN, "linked dropped"),
                                  ("near1", d[d["days_from_mega"].abs() != 1], MAIN, "days +-1 dropped")):
            m, dd = fit(df, y, rhs)
            ext[(y, key)] = result(m, dd, y, lab, normal=False)

    print("Drift under three return models:")
    dr = {"car2_60": ladder[("car2_60", 4)]}
    for y, lab in (("car2_60_mkt", "market-adjusted"), ("car2_60_sbm", "size/BM-adjusted")):
        m, dd = fit(d, y, MAIN)
        dr[y] = result(m, dd, y, lab)

    TAB.mkdir(parents=True, exist_ok=True)
    table_main(ladder)
    table_ext(ext)
    table_drift(dr)

    clean = lambda r: {k: (float(v) if isinstance(v, (int, float, np.floating, np.integer)) else v)
                       for k, v in r.items()}
    out = {"ladder": {f"{y}|{k}": clean(r) for (y, k), r in ladder.items()},
           "ext": {f"{y}|{k}": clean(r) for (y, k), r in ext.items()},
           "drift": {k: clean(r) for k, r in dr.items()},
           "n_megaday": int(d["megaday"].sum()), "n_all": int(len(d)),
           "abs_sue_mega": float(d.loc[d.megaday == 1, "sue"].abs().mean()),
           "abs_sue_other": float(d.loc[d.megaday == 0, "sue"].abs().mean()),
           "linked_share": float(100 * d["linked"].mean())}
    JS.write_text(json.dumps(out, indent=1), encoding="utf-8")

    M = ["## Main test: full-market regression", "",
         f"{len(d):,} non-mega-cap announcements, {d['megaday'].sum():,} on mega-cap days.", "",
         "| Outcome | Column | beta_3 (t) | 95% CI | normal response | N |", "|---|---|---|---|---|---|"]
    for (y, k), r in ladder.items():
        M.append(f"| {y} | ({k}) | {r['b']:.3f} ({r['t']:.2f}) | [{r['lo']:.2f}, {r['hi']:.2f}] | "
                 f"{r['normal']:.3f} | {r['n']:,} |")
    M += ["", "### Extensions (column 4)", "", "| Outcome | Test | beta_3 (t) | 95% CI | N |",
          "|---|---|---|---|---|"]
    for (y, k), r in ext.items():
        M.append(f"| {y} | {r['label']} | {r['b']:.3f} ({r['t']:.2f}) | [{r['lo']:.2f}, {r['hi']:.2f}] | {r['n']:,} |")
    M += ["", "### Drift under three return models (column 4)", "",
          "| Outcome | beta_3 (t) | 95% CI | mean | N |", "|---|---|---|---|---|"]
    for y, r in dr.items():
        M.append(f"| {y} | {r['b']:.3f} ({r['t']:.2f}) | [{r['lo']:.2f}, {r['hi']:.2f}] | {r['mean']:.2f} | {r['n']:,} |")
    MD.write_text("\n".join(M) + "\n", encoding="utf-8")
    print("\n".join(M))
    print(f"\nSaved output/tables/main.tex, main_ext.tex, drift_robust.tex, {JS.name}, {MD.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
