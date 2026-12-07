"""
First question, on the whole market: do mega-cap days take attention away
from the other firms reporting that day?

Same sample as the main price test (src/18_fullmarket.py): every non-mega-cap
announcement, here those whose firm has an English Wikipedia page. Abnormal
views as in src/11_attention.py:
    ab = log(1 + views on the reaction day) - log(1 + median daily views over
         the 56 days ending 3 days before)

    ab = a + b MegaDay + controls + FE + e,   clustered by reaction day

Columns
  (1) no controls
  (2) controls (log baseline views, log size, log analysts, same-day count),
      industry, quarter and day-of-week FE           (as the old twin test)
  (3) week FE instead of quarter FE: a mega-cap day is compared only with
      other days of the same week, as in the main price test   <- main
  (4) as (3), comparison firms 1 trading day from a mega-cap day dropped
      (their attention may still be diverted)
Rows below: column (3) on Nvidia days only and on the other five mega-caps.

The pageview cache (data/raw/wiki_pageviews.parquet) is shared with
src/11_attention.py; pages not yet downloaded are fetched here.

Outputs: output/tables/attention.tex, output/attention_full.json,
         output/attention_full.md
Usage  : python src/21_attention_full.py
"""

import importlib.util
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import statsmodels.formula.api as smf

warnings.filterwarnings("ignore")
REPO_ROOT = Path(__file__).resolve().parent.parent
PROC = REPO_ROOT / "data" / "processed"
TEX = REPO_ROOT / "output" / "tables" / "attention.tex"
JS = REPO_ROOT / "output" / "attention_full.json"
MD = REPO_ROOT / "output" / "attention_full.md"

CTL = "lbase + logsize + log_analysts + sameday + C(ff12) + C(dow)"
SPECS = {1: "ab ~ megaday",
         2: f"ab ~ megaday + {CTL} + C(quarter)",
         3: f"ab ~ megaday + {CTL} + C(wk)",
         4: f"ab ~ megaday + {CTL} + C(wk)"}


def load_module(name, file):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / "src" / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def data():
    at = load_module("attention", "11_attention.py")
    fm = load_module("fullmarket", "18_fullmarket.py")
    d = fm.load()
    links = pd.read_parquet(PROC / "links.parquet", columns=["accession", "cik"])
    ann = pd.read_parquet(PROC / "announcements.parquet", columns=["accession", "nearest_mega"])
    d = d.merge(links, on="accession", how="left").merge(ann, on="accession", how="left")

    session = requests.Session()
    ua = at.user_agent()
    session.headers["User-Agent"] = ua
    titles = at.load_titles(session)
    d = d.merge(titles, on="cik", how="left")
    n_all = len(d)
    a = d.dropna(subset=["title"])
    views = at.load_views(session, sorted(a["title"].unique()),
                          not ua.startswith("academic-finance-research-script"))
    ab = at.abnormal_views(a[["accession", "title", "reaction_day"]], views)
    d = d.merge(ab, on="accession")
    d["lbase"] = np.log1p(d["base_median"])
    return d, n_all


def fit(d, f):
    dd = d.dropna(subset=["ab", "lbase", "logsize", "log_analysts", "sameday", "ff12", "quarter"])
    m = smf.ols(f, data=dd).fit(cov_type="cluster",
                                cov_kwds={"groups": dd["reaction_day"].astype("int64").values})
    lo, hi = m.conf_int().loc["megaday"]
    return {"b": float(m.params["megaday"]), "t": float(m.tvalues["megaday"]),
            "p": float(m.pvalues["megaday"]), "lo": float(lo), "hi": float(hi),
            "n": int(m.nobs), "n_mega": int(dd["megaday"].sum())}


def num(x, d=3):
    s = f"{abs(x):.{d}f}"
    return rf"\ensuremath{{-}}{s}" if x < 0 and float(s) != 0 else s


def stars(p):
    return "^{***}" if p < 0.01 else "^{**}" if p < 0.05 else "^{*}" if p < 0.1 else ""


def main():
    d, n_all = data()
    near1 = d["days_from_mega"].abs() == 1
    pct = lambda x: 100 * (np.exp(x) - 1)
    mega, other = d[d["megaday"] == 1], d[d["megaday"] == 0]
    raw = {"ab_mega": float(mega["ab"].mean()), "ab_other": float(other["ab"].mean()),
           "n_mega": len(mega), "n_other": len(other), "coverage": len(d) / n_all,
           "base_mega": float(mega["base_median"].median()),
           "base_other": float(other["base_median"].median())}
    cols = {k: fit(d if k != 4 else d[~near1], f) for k, f in SPECS.items()}
    nv = d["nearest_mega"].astype(str).str.contains("NVDA")
    sub = {"nvda": fit(d[(d["megaday"] == 0) | nv], SPECS[3]),
           "other5": fit(d[(d["megaday"] == 0) | ~nv], SPECS[3])}
    res = {"raw": raw, "cols": cols, "sub": sub}
    JS.write_text(json.dumps(res, indent=1), encoding="utf-8")

    write_tables(res)
    return 0


def write_tables(res):
    raw, sub = res["raw"], res["sub"]
    c = {int(k): v for k, v in res["cols"].items()}
    pct = lambda x: 100 * (np.exp(x) - 1)
    # ------------------------------ LaTeX ------------------------------
    row = lambda lab, key: (lab + " & " + " & ".join(f"${num(c[k][key] if key != 'b' else c[k]['b'])}"
                                                      f"{stars(c[k]['p']) if key == 'b' else ''}$"
                                                      for k in SPECS) + r" \\")
    L = [r"% Generated by src/21_attention_full.py. Requires \usepackage{booktabs}.",
         r"\begin{table}[htbp]", r"\centering", r"\small",
         r"\caption{Investor attention on the reaction day: Wikipedia pageviews, all announcements}",
         r"\label{tab:attention}", r"\setlength{\tabcolsep}{4pt}", r"\begin{tabular}{lcccc}", r"\toprule",
         r" & (1) & (2) & (3) & (4) \\", r"\midrule",
         row(r"MegaDay", "b"),
         " & " + " & ".join(f"$({num(c[k]['t'], 2)})$" for k in SPECS) + r" \\",
         r"95\% CI & " + " & ".join(f"$[{num(c[k]['lo'], 2)}, {num(c[k]['hi'], 2)}]$" for k in SPECS) + r" \\",
         r"Implied change in views (\%) & " + " & ".join(num(pct(c[k]['b']), 1) for k in SPECS) + r" \\",
         r"\midrule",
         r"Controls, industry, day-of-week FE & No & Yes & Yes & Yes \\",
         r"Quarter FE & No & Yes & No & No \\",
         r"Week FE & No & No & Yes & Yes \\",
         r"Days $\pm 1$ from a mega-cap day dropped & No & No & No & Yes \\",
         r"Observations & " + " & ".join(f"{c[k]['n']:,}" for k in SPECS) + r" \\",
         r"On mega-cap days & " + " & ".join(f"{c[k]['n_mega']:,}" for k in SPECS) + r" \\",
         r"\midrule",
         r"\multicolumn{5}{l}{\emph{Column (3) by mega-cap}} \\",
         rf"Nvidia days only & ${num(sub['nvda']['b'])}{stars(sub['nvda']['p'])}$ & "
         rf"$({num(sub['nvda']['t'], 2)})$ & & \\",
         rf"Other five mega-caps & ${num(sub['other5']['b'])}{stars(sub['other5']['p'])}$ & "
         rf"$({num(sub['other5']['t'], 2)})$ & & \\",
         r"\midrule",
         rf"Views above normal, mega-cap days (\%) & {pct(raw['ab_mega']):.1f} & & & \\",
         rf"Views above normal, other days (\%) & {pct(raw['ab_other']):.1f} & & & \\",
         rf"Share of announcements with a page (\%) & {100 * raw['coverage']:.0f} & & & \\",
         r"\bottomrule", r"\end{tabular}", r"\par\medskip",
         r"\parbox{0.95\linewidth}{\footnotesize Dependent variable: abnormal views "
         r"$=\log(1+v_0)-\log(1+\tilde v)$, where $v_0$ is English Wikipedia pageviews (users, all "
         r"access) on the reaction day and $\tilde v$ the median daily views over the 56 days ending 3 "
         r"days before. Sample: every non-mega-cap announcement whose firm has a Wikipedia page "
         r"(matched through the SEC CIK in Wikidata). Controls: log baseline views, log market cap, "
         r"log(1 + analysts) and the same-day announcement count. Column (3) compares a mega-cap day "
         r"only with other days of the same week, as the main price test does; column (4) also drops "
         r"comparison firms one trading day from a mega-cap day. Implied change $= e^{b}-1$. "
         r"Standard errors clustered by reaction day; $^{*}$, $^{**}$, $^{***}$: 10\%, 5\%, 1\%.}",
         r"\end{table}"]
    TEX.write_text("\n".join(L) + "\n", encoding="utf-8")

    M = ["## Attention, all announcements (Wikipedia)", "",
         f"Coverage {raw['coverage']:.1%}; mean ab mega-cap days {raw['ab_mega']:.3f} "
         f"({pct(raw['ab_mega']):.1f}%), other days {raw['ab_other']:.3f} ({pct(raw['ab_other']):.1f}%)", "",
         "| Column | MegaDay (t) | 95% CI | % views | N | on mega days |", "|---|---|---|---|---|---|"]
    lab = {1: "(1) raw", 2: "(2) controls + quarter FE", 3: "(3) controls + week FE",
           4: "(4) (3), days +-1 dropped"}
    M += [f"| {lab[k]} | {c[k]['b']:.3f} ({c[k]['t']:.2f}) | [{c[k]['lo']:.3f}, {c[k]['hi']:.3f}] | "
          f"{pct(c[k]['b']):.1f} | {c[k]['n']:,} | {c[k]['n_mega']:,} |" for k in SPECS]
    M += [f"| Nvidia days only, (3) | {sub['nvda']['b']:.3f} ({sub['nvda']['t']:.2f}) | | | {sub['nvda']['n']:,} | {sub['nvda']['n_mega']:,} |",
          f"| Other five, (3) | {sub['other5']['b']:.3f} ({sub['other5']['t']:.2f}) | | | {sub['other5']['n']:,} | {sub['other5']['n_mega']:,} |"]
    MD.write_text("\n".join(M) + "\n", encoding="utf-8")
    print("\n".join(M))


if __name__ == "__main__":
    if "--tables" in sys.argv:             # rewrite the tables from the saved results
        write_tables(json.loads(JS.read_text()))
    else:
        sys.exit(main())
