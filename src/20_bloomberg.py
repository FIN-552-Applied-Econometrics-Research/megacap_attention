"""
Bloomberg news readership (professional attention) for the announcements in
the main test. Prepares the pull at a Bloomberg terminal and reads it back.

Measure: Bloomberg's News Heat readership score (0-4), the basis of the
"abnormal institutional attention" (AIA) measure of Ben-Rephael, Da and
Israelsen (2017, RFS). AIA = 1 when the daily max readership score is 3 or 4.
  NEWS_HEAT_READ_DMAX   daily max readership heat (default; verify with FLDS)
  NEWS_HEAT_PUB_DMAX    daily max publication heat (optional second field)

Steps
  1. list   [--user <wrds>]  writes the workbooks to fill at the terminal:
             data/bloomberg/pull_tier1_01.xlsx, ...  (mega-cap-day firms and
             their nearest-neighbour twins first), then tier 2 (all other
             announcements). One row per announcement, one BDH formula that
             fills the weekdays from 5 trading days before to 1 after the
             reaction day.
             Security: "/cusip/<9 digits>" when CUSIPs are available (with
             --user they are pulled once from CRSP and cached in
             data/raw/wrds_cusip.parquet), else "<CRSP ticker> US Equity".
             Tickers of delisted or renamed firms may point to the wrong
             security in Bloomberg, so CUSIPs are better.
  2. (at the terminal) open each workbook with the Bloomberg Excel add-in,
             let it fill, then Save. Excel keeps the values; nothing else to do.
  3. read    reads every filled workbook in data/bloomberg/ into
             data/bloomberg/readership.parquet (one row per announcement:
             heat on days -5..+1, reaction-day heat, AIA dummy, baseline).

Everything is written under data/ (git-ignored): the identifiers come from
CRSP and the values from Bloomberg, and neither may be pushed.

Usage: python src/20_bloomberg.py list [--user <wrds>] [--rows 2000]
       python src/20_bloomberg.py read
"""

import argparse
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
PROC = REPO_ROOT / "data" / "processed"
RAW = REPO_ROOT / "data" / "raw"
OUT = REPO_ROOT / "data" / "bloomberg"
FIELD = "NEWS_HEAT_READ_DMAX"
BEFORE, AFTER = 5, 1            # trading days around the reaction day


def load_module(name, file):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / "src" / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def cusip_check_digit(c8):
    total = 0
    for i, ch in enumerate(c8):
        v = int(ch) if ch.isdigit() else (ord(ch.upper()) - 55 if ch.isalpha() else
                                          {"*": 36, "@": 37, "#": 38}.get(ch, 0))
        if i % 2 == 1:
            v *= 2
        total += v // 10 + v % 10
    return str((10 - total % 10) % 10)


def cusips(user):
    """permno -> 8-character CUSIP history from CRSP (cached)."""
    f = RAW / "wrds_cusip.parquet"
    if f.exists():
        return pd.read_parquet(f)
    if not user:
        return None
    import wrds
    print("Connecting to WRDS (approve the Duo push if prompted)...")
    db = wrds.Connection(wrds_username=user)
    cols = set(db.raw_sql("select column_name from information_schema.columns where "
                          "table_schema = 'crsp' and table_name = 'stksecurityinfohist'")
               ["column_name"].str.lower())
    col = "cusip" if "cusip" in cols else "hdrcusip"
    c = db.raw_sql(f"""select permno, secinfostartdt as startdt, secinfoenddt as enddt, {col} as cusip
                       from crsp.stksecurityinfohist where secinfoenddt >= '2017-01-01'""")
    c.to_parquet(f, index=False)
    return c


def as_of(d, hist, col):
    """Value of hist[col] valid on each row's reaction day (by permno)."""
    h = hist[["permno", "startdt", "enddt", col]].dropna(subset=[col]).copy()
    h["startdt"], h["enddt"] = pd.to_datetime(h["startdt"]), pd.to_datetime(h["enddt"])
    m = d[["accession", "permno", "reaction_day"]].merge(h, on="permno", how="left")
    m = m[(m["reaction_day"] >= m["startdt"]) & (m["reaction_day"] <= m["enddt"])]
    return d["accession"].map(m.drop_duplicates("accession").set_index("accession")[col])


def build_list(user, rows):
    from openpyxl import Workbook
    d = load_module("placebo", "10_placebo.py").load()
    d["megaday"] = (d["days_from_mega"] == 0).astype(int)
    d = d.dropna(subset=["permno"])
    d["permno"] = d["permno"].astype(int)

    # identifiers as of the reaction day
    tick = pd.read_parquet(REPO_ROOT / "data" / "longrun" / "raw" / "wrds_sec_info.parquet")
    d["ticker"] = as_of(d, tick, "ticker")
    cu = cusips(user)
    d["cusip9"] = None
    if cu is not None:
        c8 = as_of(d, cu, "cusip").astype("string").str.strip().str[:8]
        ok = c8.str.len() == 8
        d.loc[ok, "cusip9"] = c8[ok] + c8[ok].map(cusip_check_digit)
    d["security"] = np.where(d["cusip9"].notna(), "/cusip/" + d["cusip9"].astype(str),
                             np.where(d["ticker"].notna(), d["ticker"].astype(str) + " US Equity", None))
    d["id_type"] = np.where(d["cusip9"].notna(), "cusip", np.where(d["ticker"].notna(), "ticker", "none"))

    # tier 1: mega-cap-day firms and their nearest-neighbour twins; tier 2: the rest
    pairs = pd.read_parquet(PROC / "knn_pairs.parquet")
    twins = set(pairs.loc[pairs["design"] == "nn1", "c_acc"])
    d["tier"] = np.where((d["megaday"] == 1) | d["accession"].isin(twins), 1, 2)

    # window: 5 trading days before to 1 after, written as weekdays so every row has
    # the same number of columns (Days=W, Fill=B leaves holidays blank)
    days = np.sort(pd.read_parquet(RAW / "crsp_daily.parquet", columns=["date"])["date"].unique())
    days = pd.DatetimeIndex(days)
    pos = days.searchsorted(d["reaction_day"])
    pos = np.clip(pos, BEFORE, len(days) - 1 - AFTER)
    d["start"] = days[pos - BEFORE]
    d["end"] = days[pos + AFTER]
    d["n_weekdays"] = [len(pd.bdate_range(s, e)) for s, e in zip(d["start"], d["end"])]
    d["rd_col"] = [len(pd.bdate_range(s, r)) for s, r in zip(d["start"], d["reaction_day"])]
    width = int(d["n_weekdays"].max())

    keep = d[d["id_type"] != "none"].sort_values(["tier", "reaction_day", "accession"])
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("pull_tier*.xlsx"):
        f.unlink()
    head = ["accession", "security", "start", "end", "rd_col", "tier"] + [f"w{i + 1}" for i in range(width)]
    files = []
    for tier, g in keep.groupby("tier"):
        for k, i in enumerate(range(0, len(g), rows), start=1):
            chunk = g.iloc[i:i + rows]
            wb = Workbook()
            ws = wb.active
            ws.title = "pull"
            ws.append(head)
            for r, row in enumerate(chunk.itertuples(), start=2):
                ws.append([row.accession, row.security, row.start.to_pydatetime(), row.end.to_pydatetime(),
                           int(row.rd_col), int(row.tier)])
                ws.cell(r, 3).number_format = ws.cell(r, 4).number_format = "yyyy-mm-dd"
                ws.cell(r, 7).value = (f'=BDH(B{r},"{FIELD}",C{r},D{r},"Dir=H","Days=W",'
                                       f'"Fill=B","Dts=H")')
            name = OUT / f"pull_tier{tier}_{k:02d}.xlsx"
            wb.save(name)
            files.append((name.name, len(chunk)))
    keep[["accession", "permno", "reaction_day", "megaday", "tier", "ticker", "cusip9", "security",
          "start", "end", "rd_col", "n_weekdays"]].to_csv(OUT / "pull_list.csv", index=False)

    n1 = int((keep["tier"] == 1).sum())
    print(f"{len(d):,} announcements; {len(keep):,} with an identifier "
          f"({(keep['id_type'] == 'cusip').mean():.0%} CUSIP, {(keep['id_type'] == 'ticker').mean():.0%} ticker)")
    print(f"Tier 1 (mega-cap-day firms + nearest twins): {n1:,} rows; tier 2: {len(keep) - n1:,} rows")
    print(f"About {n1 * width:,} data points for tier 1, {len(keep) * width:,} for everything")
    print(f"Wrote {len(files)} workbooks of up to {rows:,} rows to data/bloomberg/ and pull_list.csv")
    if cu is None:
        print("No CUSIPs: run again with --user <wrds> to use CUSIPs instead of tickers (recommended).")


def read():
    from openpyxl import load_workbook
    files = sorted(OUT.glob("pull_tier*.xlsx"))
    if not files:
        print("No workbooks in data/bloomberg/. Run `list` first.")
        return
    rows = []
    for f in files:
        ws = load_workbook(f, data_only=True, read_only=True)["pull"]
        it = ws.iter_rows(values_only=True)
        head = next(it)
        w = [i for i, h in enumerate(head) if str(h).startswith("w")]
        for r in it:
            vals = [r[i] if isinstance(r[i], (int, float)) else np.nan for i in w]
            rows.append({"accession": r[0], "rd_col": r[4], "tier": r[5], "file": f.name,
                         **{f"w{i + 1}": v for i, v in enumerate(vals)}})
    b = pd.DataFrame(rows)
    wcols = [c for c in b.columns if c.startswith("w") and c[1:].isdigit()]
    filled = b[wcols].notna().any(axis=1)
    print(f"{len(b):,} rows read from {len(files)} workbooks; {filled.mean():.0%} have values")
    if not filled.any():
        print("No values yet: open the workbooks at a Bloomberg terminal, let them fill, then Save.")
    W = b[wcols].to_numpy(dtype=float)
    idx = b["rd_col"].astype(int).to_numpy() - 1
    b["heat_rd"] = W[np.arange(len(b)), idx]
    before = np.where(np.arange(W.shape[1])[None, :] < idx[:, None], W, np.nan)
    with np.errstate(all="ignore"):
        import warnings
        warnings.simplefilter("ignore", RuntimeWarning)
        b["heat_before"] = np.nanmean(before, axis=1)
    b["aia"] = np.where(b["heat_rd"].notna(), (b["heat_rd"] >= 3).astype(float), np.nan)
    b.to_parquet(OUT / "readership.parquet", index=False)
    if filled.any():
        print(f"Saved data/bloomberg/readership.parquet; AIA on the reaction day: "
              f"{b['aia'].mean():.1%} of filled rows")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["list", "read"])
    ap.add_argument("--user", help="WRDS username (pull CUSIPs once)")
    ap.add_argument("--rows", type=int, default=2000, help="rows per workbook")
    a = ap.parse_args()
    if a.step == "list":
        build_list(a.user, a.rows)
    else:
        read()
    return 0


if __name__ == "__main__":
    sys.exit(main())
