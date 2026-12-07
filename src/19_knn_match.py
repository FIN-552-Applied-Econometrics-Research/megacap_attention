"""
Second test: matched twins, rebuilt as k-nearest-neighbour Mahalanobis matching.

How a twin is found (for each treated announcement = a non-mega-cap firm whose
reaction day is a mega-cap reaction day):

1. Exact requirements (the "bucket"). A candidate must
   - be in the same Fama-French 12 industry,
   - have its reaction day 2 to 5 trading days before or after the treated
     firm's reaction day (same event, same busy season), and
   - not be within 1 trading day of ANY mega-cap reaction day
     (|days_from_mega| between 2 and 5), so twins are clean normal days.
2. Distance (the "nearest"). Inside the bucket, firms are compared on four
   characteristics: market cap, SUE, book-to-market and analyst coverage.
   Each is turned into a percentile rank within its calendar quarter (so
   skewed variables like market cap are on the same 0-1 scale), and the
   distance is the Mahalanobis distance between the rank vectors:
       D(i, j) = sqrt( (x_i - x_j)' S^{-1} (x_i - x_j) )
   with S the covariance of the ranks across all announcements. Unlike a plain
   sum of differences, it does not double count characteristics that move
   together (big firms have more analysts).
3. k nearest neighbours, with replacement: k = 1 (one twin) and k = 5 (five
   twins, each weighted 1/5 in the regression).

Designs compared in the table:
  (1) Mahalanobis, 1 nearest neighbour (headline).
  (2) Mahalanobis, 5 nearest neighbours.
  (3) Same weekday: 1 nearest neighbour taken only from exactly 5 trading days
      before or after (the same weekday one week earlier or later), so firms
      that like to report on, say, Wednesdays are compared with Wednesdays.
The first-version twins of 05_match.py (rank distance on size and SUE) are
still estimated and saved in knn.json / knn_results.md for reference, but are
not in the paper table.

Regression on each matched sample: the matched model of src/08_regress.py
(controls, industry and quarter FE, SUE x same-day), weighted (treated 1,
each of k twins 1/k), errors clustered by reaction day.

Outputs: output/tables/matched.tex, output/knn_results.md, output/knn.json,
         data/processed/knn_pairs.parquet
Usage  : python src/19_knn_match.py
"""

import importlib.util
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

warnings.filterwarnings("ignore")
REPO_ROOT = Path(__file__).resolve().parent.parent
PROC = REPO_ROOT / "data" / "processed"
RAW = REPO_ROOT / "data" / "raw"
TEX = REPO_ROOT / "output" / "tables" / "matched.tex"
MD = REPO_ROOT / "output" / "knn_results.md"
JS = REPO_ROOT / "output" / "knn.json"
PAIRS = PROC / "knn_pairs.parquet"

COVS = ["logsize", "sue", "bm0", "log_analysts"]
BAL = [("logsize", "Log market cap"), ("sue", "SUE"), ("bm0", "Book-to-market"),
       ("log_analysts", "Log(1 + analysts)"), ("pastret", "Past return"),
       ("sameday", "Same-day announcements")]


def load_module(name, file):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / "src" / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def universe():
    d = load_module("placebo", "10_placebo.py").load()
    d["megaday"] = (d["days_from_mega"] == 0).astype(int)
    d["ff12"] = d["ff12"].astype(int)
    d = d.dropna(subset=COVS + ["ff12"]).reset_index(drop=True)
    mkt = pd.read_parquet(RAW / "wrds_market.parquet")
    days = np.sort(pd.to_datetime(mkt["date"]).astype("datetime64[ns]").unique())
    d["pos"] = np.searchsorted(days, d["reaction_day"].values.astype("datetime64[ns]"))
    m = pd.to_datetime(mkt["date"]).astype("datetime64[ns]")
    d["absmkt"] = 100 * d["reaction_day"].map(pd.Series(mkt["mkt"].values, index=m).groupby(level=0).first()).abs()
    # percentile ranks within quarter, then whitening for Mahalanobis distance
    R = np.column_stack([d.groupby("quarter")[c].rank(pct=True).values for c in COVS])
    S = np.cov(R, rowvar=False)
    W = np.linalg.cholesky(np.linalg.inv(S))      # D = || (x_i - x_j) W ||
    d[[f"z{i}" for i in range(len(COVS))]] = R @ W
    return d


def knn(d, k, offsets):
    """Nearest k candidates for every treated row; returns pairs (treated idx, control idx, rank, dist)."""
    Z = d[[f"z{i}" for i in range(len(COVS))]].to_numpy()
    cand_ok = (d["megaday"] == 0) & d["days_from_mega"].abs().between(2, 5)
    by = {key: g.index.to_numpy() for key, g in d[cand_ok].groupby(["ff12", "pos"])}
    treated = d[d["megaday"] == 1]
    out = []
    for (ff, p0), g in treated.groupby(["ff12", "pos"]):
        cand = [by[(ff, p0 + o)] for o in offsets if (ff, p0 + o) in by]
        if not cand:
            continue
        cand = np.concatenate(cand)
        dist = np.sqrt(((Z[g.index][:, None, :] - Z[cand][None, :, :]) ** 2).sum(-1))
        kk = min(k, len(cand))
        idx = np.argsort(dist, axis=1)[:, :kk]
        for row, ti in enumerate(g.index):
            for r in range(kk):
                out.append((ti, cand[idx[row, r]], r + 1, dist[row, idx[row, r]]))
    return pd.DataFrame(out, columns=["t", "c", "rank", "dist"])


def stack(d, pairs, k):
    """Matched sample: treated rows (weight 1) + their controls (weight 1/k each)."""
    t = d.loc[pairs["t"].unique()].assign(w=1.0, match_id=lambda x: x.index)
    c = d.loc[pairs["c"]].assign(w=(1.0 / pairs.groupby("t")["c"].transform("size")).values,
                                 match_id=pairs["t"].values)
    return pd.concat([t, c], ignore_index=True)


def regress(s, y, rg):
    dd = s.dropna(subset=rg.BASE_NEEDED + [y])
    m = smf.wls(f"{y} ~ {rg.RHS}{rg.FE}", data=dd, weights=dd["w"]).fit(
        cov_type="cluster", cov_kwds={"groups": dd["reaction_day"].astype("int64").values})
    lo, hi = m.conf_int().loc["sue:megaday"]
    return {"b": m.params["sue:megaday"], "t": m.tvalues["sue:megaday"], "lo": lo, "hi": hi,
            "b1": m.params["sue"], "n": int(m.nobs), "nt": int((dd["megaday"] == 1).sum())}


def balance(s):
    t, c = s[s["megaday"] == 1], s[s["megaday"] == 0]
    out = {}
    for v, _ in BAL:
        mt, mc = t[v].mean(), np.average(c[v].dropna(), weights=c.loc[c[v].notna(), "w"])
        sd = np.sqrt((t[v].var() + c[v].var()) / 2)
        out[v] = (mt - mc) / sd
    return out


def num(x, d=3):
    s = f"{abs(x):.{d}f}"
    return rf"\ensuremath{{-}}{s}" if x < 0 and float(s) != 0 else s


def stars(t):
    a = abs(t)
    return "^{***}" if a > 2.576 else "^{**}" if a > 1.960 else "^{*}" if a > 1.645 else ""


def main():
    rg = load_module("regress", "08_regress.py")
    d = universe()
    d["sameday"] = d["samedaycount"] / 100
    n_treated = int(d["megaday"].sum())
    print(f"{len(d):,} announcements with all matching variables; {n_treated:,} treated")

    # original twins from 05_match.py, for comparison
    orig = rg.load().assign(w=1.0)
    orig = orig.merge(d[["accession"]], on="accession")   # same rows as the k-NN universe

    near = [o for o in range(-5, 6) if 2 <= abs(o) <= 5]
    designs = {
        "orig": ("Size-and-SUE twins (05_match.py, reference)", orig, None),
        "nn1": ("Mahalanobis, 1 neighbour", None, knn(d, 1, near)),
        "nn5": ("Mahalanobis, 5 neighbours", None, knn(d, 5, near)),
        "wkday": ("Same weekday, 1 neighbour", None, knn(d, 1, [-5, 5])),
    }
    res, pairs_out = {}, []
    for key, (lab, s, pairs) in designs.items():
        if pairs is not None:
            k = int(pairs["rank"].max())
            s = stack(d, pairs, k)
            pairs_out.append(pairs.assign(design=key))
            rate = pairs["t"].nunique() / n_treated
        else:
            rate = s.loc[s["megaday"] == 1, "accession"].nunique() / n_treated
        r = {"label": lab, "rate": 100 * rate, "bal": balance(s)}
        for y in ("car01", "car2_60"):
            r[y] = regress(s, y, rg)
        if pairs is not None:
            r["med_dist"] = float(pairs.loc[pairs["rank"] == 1, "dist"].median())
        res[key] = r
        print(f"{lab:28} matched {r['rate']:.1f}% | car01 b3 {r['car01']['b']:+.3f} "
              f"(t {r['car01']['t']:+.2f}) | car2_60 b3 {r['car2_60']['b']:+.3f} "
              f"(t {r['car2_60']['t']:+.2f}) | std diff BM {r['bal']['bm0']:+.3f}", flush=True)

    pd.concat(pairs_out).assign(t_acc=lambda x: d.loc[x["t"], "accession"].values,
                                c_acc=lambda x: d.loc[x["c"], "accession"].values)[
        ["design", "t_acc", "c_acc", "rank", "dist"]].to_parquet(PAIRS, index=False)

    # ------------------------------ LaTeX ------------------------------
    keys = ["nn1", "nn5", "wkday"]
    cols = [res[k] for k in keys]
    L = [r"% Generated by src/19_knn_match.py. Requires \usepackage{booktabs}.",
         r"\begin{table}[htbp]", r"\centering", r"\small", r"\setlength{\tabcolsep}{4pt}",
         r"\caption{Additional test: firms on mega-cap days and their matched twins}", r"\label{tab:matched}",
         r"\begin{tabular}{lccc}", r"\toprule",
         r" & Nearest & Five nearest & Same \\",
         r" & twin & twins & weekday \\",
         r" & (1) & (2) & (3) \\", r"\midrule"]
    for y, title in (("car01", "Panel A: Immediate reaction, CAR$(0,+1)$"),
                     ("car2_60", "Panel B: Drift, CAR$(+2,+60)$")):
        L += [rf"\multicolumn{{4}}{{l}}{{\emph{{{title}}}}} \\",
              r"SUE $\times$ MegaDay ($\beta_3$) & " + " & ".join(
                  f"${num(c[y]['b'])}{stars(c[y]['t'])}$" for c in cols) + r" \\",
              r" & " + " & ".join(f"$({num(c[y]['t'], 2)})$" for c in cols) + r" \\[2pt]",
              r"95\% CI for $\beta_3$ & " + " & ".join(
                  f"$[{num(c[y]['lo'], 2)}, {num(c[y]['hi'], 2)}]$" for c in cols) + r" \\",
              r"Observations & " + " & ".join(f"{c[y]['n']:,}" for c in cols) + r" \\", r"\midrule"]
    L += [r"\multicolumn{4}{l}{\emph{Panel C: Balance, standardized difference (mega-cap-day firms $-$ twins)}} \\"]
    for v, lab in BAL:
        L.append(lab + " & " + " & ".join(f"${num(c['bal'][v])}$" for c in cols) + r" \\")
    L += [r"\midrule",
          r"Mega-cap-day firms matched (\%) & " + " & ".join(f"{c['rate']:.1f}" for c in cols) + r" \\",
          r"\bottomrule", r"\end{tabular}", r"\par\medskip",
          r"\parbox{0.97\linewidth}{\footnotesize Each column compares announcements on mega-cap "
          r"days with twins chosen in a different way. All twins are in the same industry, report "
          r"2--5 trading days from the firm on the mega-cap day (on a day not next to any mega-cap "
          r"day), and are nearest neighbours on the Mahalanobis distance between within-quarter "
          r"percentile ranks of size, SUE, book-to-market and analyst coverage. (1) The nearest "
          r"twin. (2) The five nearest, each with weight 1/5. "
          r"(3) As (1), but twins come only from exactly 5 trading days before or after, the same "
          r"weekday. Regressions include the controls, SUE $\times$ same-day count, industry and quarter "
          r"fixed effects; $t$-statistics in parentheses, clustered by reaction day. Standardized "
          r"difference = difference in means over the pooled standard deviation; below 0.1 in "
          r"absolute value is conventionally balanced.}", r"\end{table}"]
    TEX.write_text("\n".join(L) + "\n", encoding="utf-8")

    JS.write_text(json.dumps({k: {kk: vv for kk, vv in v.items()} for k, v in res.items()},
                             indent=1, default=float), encoding="utf-8")
    M = ["## Second test: matched twins (k-NN Mahalanobis)", "",
         "| Design | matched % | car01 beta_3 (t) [CI] | car2_60 beta_3 (t) [CI] | std diff: size, SUE, BM, analysts |",
         "|---|---|---|---|---|"]
    for c in cols:
        M.append(f"| {c['label']} | {c['rate']:.1f} | {c['car01']['b']:.3f} ({c['car01']['t']:.2f}) "
                 f"[{c['car01']['lo']:.2f}, {c['car01']['hi']:.2f}] | {c['car2_60']['b']:.3f} "
                 f"({c['car2_60']['t']:.2f}) [{c['car2_60']['lo']:.2f}, {c['car2_60']['hi']:.2f}] | "
                 + ", ".join(f"{c['bal'][v]:+.3f}" for v in COVS) + " |")
    MD.write_text("\n".join(M) + "\n", encoding="utf-8")
    print("\n".join(M))
    print(f"\nSaved {TEX.relative_to(REPO_ROOT)}, {MD.name}, {JS.name}, {PAIRS.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
