"""
Card 21: assets for the paper and the story (paper/main.tex, paper/story.tex).

Run after the analysis scripts. It
  1. copies output/tables/*.tex  -> paper/tables/
     and output/figures/*        -> paper/figures/
     so the paper/ folder is self-contained (zip it and upload to Overleaf);
  2. writes paper/numbers.tex: LaTeX macros (\BthreeMain, \AttTreated, ...)
     read from the result files in output/, so no number in the text is typed
     by hand;
  3. draws two summary figures:
       paper/figures/beta3_forest.pdf     beta_3 and its 95% CI across every test
       paper/figures/attention_bars.pdf   Wikipedia attention, treated vs control

  4. with --zip, writes paper/overleaf.zip: main.tex and everything it needs
     (preamble, numbers, references, the tables and figures it uses). Upload
     it to Overleaf as a new project; the main document is main.tex.

Usage: python src/17_paper_assets.py [--zip]
"""

import json
import re
import shutil
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
PAPER = ROOT / "paper"
NUM = r"-?\d[\d,]*\.?\d*"


# --------------------------------------------------------------------------
# parsing helpers for the Markdown result files
# --------------------------------------------------------------------------
def read(name):
    return (OUT / name).read_text(encoding="utf-8")


def section(text, heading):
    """Text from a '### heading' line to the next '### ' line."""
    i = text.index(heading)
    j = text.find("\n### ", i + len(heading))
    return text[i: j if j != -1 else None]


def row(text, label):
    """Cells (stripped) of the first table row whose first cell starts with label."""
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0].startswith(label):
            return cells[1:]
    raise KeyError(f"row '{label}' not found")


def nums(cell):
    return [float(x.replace(",", "")) for x in re.findall(NUM, cell)]


def b_t(cell):          # "-0.081 (-0.33)" or "0.0201 (t = 1.47)"
    v = nums(cell)
    return v[0], v[1]


def ci(cell):           # "[-0.56, 0.39]"
    v = nums(cell)
    return v[0], v[1]


# --------------------------------------------------------------------------
def collect():
    n = {}
    # ---- main result: full-market regression (src/18_fullmarket.py) ----
    fm = json.loads((OUT / "fullmarket.json").read_text())
    def put(key, r, normal=False):
        n[f"Bthree{key}"], n[f"Tthree{key}"] = r["b"], r["t"]
        n[f"CIlo{key}"], n[f"CIhi{key}"] = r["lo"], r["hi"]
        n[f"N{key}"] = r["n"]
        if normal:
            n[f"Normal{key}"] = r["normal"]
    for y, pre in (("car01", ""), ("car2_60", "Drift")):
        for col, letter in ((1, "A"), (2, "B"), (3, "C")):
            put(f"{pre}{letter}" if pre else letter, fm["ladder"][f"{y}|{col}"], normal=True)
        put(pre or "Main", fm["ladder"][f"{y}|4"], normal=True)
        for k, name in (("mkt", "Mkt"), ("small", "Small"), ("lowcov", "Lowcov"), ("linked", "Linked"),
                        ("near1", "Near")):
            key = {"Mkt": "DriftMkt"}.get(name, name + "Drift") if pre else name
            put(key, fm["ext"][f"{y}|{k}"])
    put("DriftMA", fm["drift"]["car2_60_mkt"])
    put("DriftSBM", fm["drift"]["car2_60_sbm"])
    n["MeanDriftMM"] = fm["drift"]["car2_60"]["mean"]
    n["MeanDriftMA"] = fm["drift"]["car2_60_mkt"]["mean"]
    r3 = fm["ladder"]["car01|3"]
    n["ShapeNegT"], n["ShapeSqT"] = r3["neg_t"], r3["sq_t"]
    n["CIloPct"] = 100 * n["CIloMain"] / n["NormalMain"]
    n["CIhiPct"] = 100 * n["CIhiMain"] / n["NormalMain"]
    n["CIloAbsPct"] = abs(n["CIloPct"])
    n["NAll"], n["NMegaday"] = fm["n_all"], fm["n_megaday"]
    n["AbsSueMega"], n["AbsSueOther"] = fm["abs_sue_mega"], fm["abs_sue_other"]
    n["LinkedShare"] = fm["linked_share"]

    # ---- second test: matched twins (src/19_knn_match.py) ----
    kn = json.loads((OUT / "knn.json").read_text())
    for key, name in (("orig", "Twin"), ("nn1", "NNOne"), ("nn5", "NNFive"), ("wkday", "Wkday")):
        put(name, kn[key]["car01"])
        put(name + "Drift", kn[key]["car2_60"])
        n[f"MatchRate{name}"] = kn[key]["rate"]
        n[f"BalBM{name}"] = kn[key]["bal"]["bm0"]

    # ---- sample (Table 11 / delisted report) ----
    dl = read("main_with_delisted.md")
    for k, lab in (("Ann", "EDGAR 8-K"), ("Firms", "Firms (CIK)"), ("Linked", "Linked US"),
                   ("Sue", "With SUE"), ("Treated", "Treated announcements"),
                   ("Controls", "Control announcements"), ("Events", "Mega-cap events")):
        c = row(dl, lab)
        n[f"Nold{k}"], n[f"N{k}"] = nums(c[0])[0], nums(c[1])[0]
    n["MatchRate"] = nums(re.search(r"Match rate among US common stocks: ([\d.]+)%", read("match_rate.md")).group(1))[0]

    # ---- attention, all announcements (src/21_attention_full.py) ----
    af = json.loads((OUT / "attention_full.json").read_text())
    pct = lambda x: 100 * (np.exp(x) - 1)
    n["AttTreated"], n["AttControl"] = pct(af["raw"]["ab_mega"]), pct(af["raw"]["ab_other"])
    for col, name in ((1, "AttRaw"), (2, "AttQ"), (3, "AttCoef"), (4, "AttNear")):
        r = af["cols"][str(col)]
        n[name], n[name + "T"] = r["b"], r["t"]
        n[name + "Views"] = pct(r["b"])
    n["AttT"] = n.pop("AttCoefT")
    n["AttDropViews"] = abs(n["AttCoefViews"])
    n["AttN"], n["AttNMega"] = af["cols"]["3"]["n"], af["cols"]["3"]["n_mega"]
    n["AttNvda"], n["AttNvdaT"] = af["sub"]["nvda"]["b"], af["sub"]["nvda"]["t"]
    n["AttOther"], n["AttOtherT"] = af["sub"]["other5"]["b"], af["sub"]["other5"]["t"]
    n["AttCoverage"] = 100 * af["raw"]["coverage"]

    # ---- descriptives, all announcements (src/22_descriptives.py) ----
    ds = json.loads((OUT / "descriptives_all.json").read_text())
    n["NFirmsAll"], n["NFirmsMega"] = ds["firms_all"], ds["firms_mega"]
    for v, name in (("logsize", "Size"), ("abssue", "AbsSue"), ("neg", "Neg"), ("samedaycount", "Sameday"),
                    ("log_analysts", "Analysts"), ("bm0", "BM")):
        n[f"Std{name}"] = ds["stats"][v]["std"]
    n["MissMega"], n["MissOther"] = 100 * ds["stats"]["neg"]["mega"], 100 * ds["stats"]["neg"]["other"]

    # ---- portfolio (Table 6) ----
    al = read("alpha_results.md")
    c = row(al, "FF5 + UMD alpha, % per year")
    n["AlphaT"], n["AlphaC"], n["AlphaDiff"] = (nums(x)[0] for x in c[:3])
    c = row(al, "FF5 + UMD alpha |") if False else row(al, "FF5 + UMD alpha")
    n["AlphaTt"], n["AlphaCt"], n["AlphaDifft"] = (b_t(x)[1] for x in c[:3])
    c = row(al, "Break-even cost")
    n["BreakevenT"], n["BreakevenC"] = nums(c[0])[0], nums(c[1])[0]

    # ---- placebo ----
    pl = section(read("placebo_results.md"), "### car01")
    days = {k: nums(row(pl, k)[0])[0] for k in ("-3", "-2", "-1", "+0", "+1", "+2", "+3")}
    n["PlaceboZero"] = days["+0"]
    n["PlaceboOthers"] = np.mean([v for k, v in days.items() if k != "+0"])

    # ---- over time (Table 12) ----
    ot = read("over_time.md")
    o1, o2 = section(ot, "### car01"), section(ot, "### car2_60")
    busy = section(ot, "### Busy-day")
    for k, lab in (("Early", "2005-10"), ("Mid", "2011-17"), ("Late", "2018-25")):
        c = row(o1, lab)
        n[f"Bthree{k}"], n[f"Tthree{k}"] = b_t(c[0])
        n[f"CIlo{k}"], n[f"CIhi{k}"] = ci(c[1])
        n[f"Bone{k}"] = nums(c[3])[0]
        n[f"Events{k}"] = nums(c[4])[1]
        c = row(busy, lab)
        n[f"Busy{k}"], n[f"BusyT{k}"] = b_t(c[0])
    n["OverTimeP"] = float(re.search(r"chi2\(2\) = [\d.]+, p = (\d+\.\d+)", o1).group(1))
    n["TrendB"], n["TrendT"] = (float(x) for x in re.search(
        r"Trend per decade: (-?[\d.]+) \(t = (-?[\d.]+)\)", o1).groups())

    # ---- balance (computed from the sample: cheap and exact) ----
    s = pd.read_parquet(ROOT / "data" / "processed" / "sample.parquet",
                        columns=["role", "match_rank", "sue", "surprise"])
    s = s[s["match_rank"] <= 1]
    t, cc = s[s["role"] == "treated"], s[s["role"] == "control"]
    n["SueT"], n["SueC"] = 100 * t["sue"].mean(), 100 * cc["sue"].mean()
    n["MissT"], n["MissC"] = 100 * (t["surprise"] < 0).mean(), 100 * (cc["surprise"] < 0).mean()
    return n


def fmt(k, v):
    if k.startswith(("N", "Events")) and float(v).is_integer():
        return f"{int(v):,}"
    if k in ("AttN", "AttNMega"):
        return f"{int(v):,}"
    if k.startswith("Att"):
        d = 2 if k.endswith("T") else 1 if (k.endswith("Views") or k in
                                             ("AttTreated", "AttControl", "AttCoverage")) else 3
        return f"{v:.{d}f}".replace("-", "\ensuremath{-}")
    if k.endswith(("Pct",)) or k.startswith(("Att", "Alpha", "Sue", "Miss", "MatchRate", "SameKept",
                                              "LinkedShare", "Breakeven")):
        d = 1 if not k.startswith(("AttCoef", "AttNvda", "Sue")) else 3
        if k in ("AttT", "AttNvdaT", "AlphaTt", "AlphaCt", "AlphaDifft"):
            d = 2
        if k.endswith("Pct"):
            d = 0
        return f"{v:.{d}f}".replace("-", "\ensuremath{-}")
    if k.startswith("T") or k.startswith("BusyT"):
        return f"{v:.2f}".replace("-", "\ensuremath{-}")
    if k.startswith("CI"):
        return f"{v:.2f}".replace("-", "\ensuremath{-}")
    if k == "OverTimeP":
        return f"{v:.2f}"
    if k.startswith(("MeanDrift", "Shape")):
        return f"{v:.2f}".replace("-", "\ensuremath{-}")
    return f"{v:.3f}".replace("-", "\ensuremath{-}")


def write_numbers(n):
    lines = ["% Generated by src/17_paper_assets.py from the files in output/. Do not edit by hand.",
             "% Every number in the paper text comes from here."]
    for k in sorted(n):
        if not re.fullmatch(r"[A-Za-z]+", k):
            raise ValueError(f"macro name must be letters only: {k}")
        lines.append(f"\\newcommand{{\\{k}}}{{{fmt(k, n[k])}}}")
    (PAPER / "numbers.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------
# figures
# --------------------------------------------------------------------------
INK, INK2, GRID, SURFACE, BLUE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb", "#2a78d6"


def style(ax):
    ax.set_facecolor(SURFACE)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=INK2, length=0)


def forest(n):
    rows1 = [("Main result (all announcements)", "Main"), ("+ market-move control", "Mkt"),
             ("Small firms only", "Small"), ("Few analysts only", "Lowcov"),
             ("Linked firms dropped", "Linked"), ("Days ±1 from a mega-cap day dropped", "Near"),
             ("Twins: nearest twin", "NNOne"), ("Twins: five nearest", "NNFive"),
             ("Twins: same weekday", "Wkday"), ("2005-2010 (long sample)", "Early"),
             ("2011-2017 (long sample)", "Mid"), ("2018-2025 (long sample)", "Late")]
    rows2 = [("Main result (market model)", "Drift"), ("+ market-move control", "DriftMkt"),
             ("Market-adjusted returns", "DriftMA"), ("Size/BM-adjusted returns", "DriftSBM"),
             ("Small firms only", "SmallDrift"), ("Few analysts only", "LowcovDrift"),
             ("Linked firms dropped", "LinkedDrift"), ("Days ±1 from a mega-cap day dropped", "NearDrift"),
             ("Twins: nearest twin", "NNOneDrift"),
             ("Twins: five nearest", "NNFiveDrift"), ("Twins: same weekday", "WkdayDrift")]
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.6), dpi=200,
                             gridspec_kw={"width_ratios": [1, 1]})
    fig.patch.set_facecolor(SURFACE)
    for ax, rows, title in ((axes[0], rows1, "Immediate reaction, CAR(0,+1)"),
                            (axes[1], rows2, "Drift, CAR(+2,+60)")):
        style(ax)
        y = np.arange(len(rows))[::-1]
        b = np.array([n[f"Bthree{k}"] for _, k in rows])
        lo = np.array([n[f"CIlo{k}"] for _, k in rows])
        hi = np.array([n[f"CIhi{k}"] for _, k in rows])
        ax.axvline(0, color=INK2, linewidth=0.9)
        ax.errorbar(b, y, xerr=[b - lo, hi - b], fmt="o", color=BLUE, ecolor=BLUE,
                    elinewidth=2, capsize=0, markersize=7, markeredgecolor=SURFACE, markeredgewidth=1.2)
        ax.plot([b[0]], [y[0]], "o", color=BLUE, markersize=10, markeredgecolor=SURFACE)
        ax.set_yticks(y)
        ax.set_yticklabels([lab for lab, _ in rows], color=INK, fontsize=9)
        ax.set_title(title, loc="left", color=INK, fontsize=11)
        ax.set_xlabel("β₃ and 95% CI   (0 = no effect)", color=INK2, fontsize=9)
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(5))
    axes[0].text(0.01, -0.13, "← weaker reaction on mega-cap days (crowding out)", transform=axes[0].transAxes,
                 color=INK2, fontsize=8)
    axes[1].text(0.99, -0.13, "more drift on mega-cap days (crowding out) →", transform=axes[1].transAxes,
                 color=INK2, fontsize=8, ha="right")
    fig.suptitle("Every test: the mega-cap-day effect β₃ is close to zero", x=0.01, ha="left",
                 color=INK, fontsize=13)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(PAPER / "figures" / f"beta3_forest.{ext}", facecolor=SURFACE)
    shutil.copy(PAPER / "figures" / "beta3_forest.png", ROOT / "docs" / "assets" / "beta3_forest.png")
    plt.close(fig)


def attention_bars(n):
    fig, ax = plt.subplots(figsize=(6, 3.2), dpi=200)
    fig.patch.set_facecolor(SURFACE)
    style(ax)
    vals = [n["AttControl"], n["AttTreated"]]
    labels = ["Other days", "Mega-cap days"]
    ax.barh([1, 0], vals, color=["#eb6834", BLUE], height=0.55)
    for yv, v in zip([1, 0], vals):
        ax.text(v + 0.6, yv, f"+{v:.1f}%", va="center", color=INK, fontsize=11)
    ax.set_yticks([1, 0])
    ax.set_yticklabels(labels, color=INK, fontsize=10)
    ax.set_xlim(0, max(vals) * 1.25)
    ax.set_xlabel("Extra Wikipedia views on earnings day vs normal (%)", color=INK2, fontsize=9)
    ax.set_title("Mega-cap days steal some attention", loc="left", color=INK, fontsize=12)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(PAPER / "figures" / f"attention_bars.{ext}", facecolor=SURFACE)
    plt.close(fig)


def main():
    (PAPER / "tables").mkdir(parents=True, exist_ok=True)
    (PAPER / "figures").mkdir(parents=True, exist_ok=True)
    for f in (OUT / "tables").glob("*.tex"):
        shutil.copy(f, PAPER / "tables" / f.name)
    # summary.tex holds two tables (sample by year, descriptives): split them so the
    # paper can place each in its own section
    s = (PAPER / "tables" / "summary.tex").read_text(encoding="utf-8")
    k = s.index("\\begin{table}", s.index("\\end{table}"))
    (PAPER / "tables" / "sample.tex").write_text(s[:k], encoding="utf-8")
    (PAPER / "tables" / "descriptives.tex").write_text(s[k:], encoding="utf-8")
    for f in (OUT / "figures").glob("*"):
        if f.suffix in (".pdf", ".png"):
            shutil.copy(f, PAPER / "figures" / f.name)
    n = collect()
    write_numbers(n)
    forest(n)
    attention_bars(n)
    print(f"Copied tables and figures into paper/; wrote {len(n)} macros to paper/numbers.tex; "
          "drew beta3_forest and attention_bars")
    if "--zip" in sys.argv:
        overleaf_zip()
    return 0


def overleaf_zip():
    """paper/overleaf.zip with main.tex, story.tex and only the files they input."""
    import zipfile
    tex = "\n".join((PAPER / f).read_text(encoding="utf-8") for f in ("main.tex", "story.tex"))
    tex = re.sub(r"(?<!\\)%.*", "", tex)                  # drop comments, keep \%
    need = {"main.tex", "story.tex", "preamble.tex", "numbers.tex", "references.bib"}
    need |= {f"tables/{t}.tex" for t in re.findall(r"\\input\{tables/([^}]+)\}", tex)}
    for f in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{(figures/[^}]+)\}", tex):
        need.add(f)
    missing = [f for f in sorted(need) if not (PAPER / f).exists()]
    if missing:
        raise FileNotFoundError(f"main.tex needs files that are not in paper/: {missing}")
    out = PAPER / "overleaf.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(need):
            z.write(PAPER / f, f)
    print(f"Wrote {out.relative_to(ROOT)} ({len(need)} files)")


if __name__ == "__main__":
    sys.exit(main())
