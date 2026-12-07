# Bloomberg news readership

Professional attention for the announcements in the main test, from
Bloomberg's **News Heat readership** score (0 to 4). Ben-Rephael, Da and
Israelsen (2017) define *abnormal institutional attention* (AIA) as a score of
3 or 4. It adds a professional-investor measure next to Wikipedia, which
mostly captures retail attention.

The workbooks and pulled values go in `data/bloomberg/`, which git ignores.
They hold CRSP identifiers and Bloomberg data, and neither may be pushed. This
folder holds only these instructions.

## 1. Make the workbooks (any computer)

```powershell
python src/20_bloomberg.py list --user <wrds_username>   # pulls CUSIPs once (recommended)
python src/20_bloomberg.py list                          # tickers only, no WRDS
```

This writes `data/bloomberg/pull_tier1_01.xlsx` and the rest, plus
`pull_list.csv`.
- **Tier 1** covers the mega-cap-day firms and their nearest-neighbour twins:
  about 25,000 rows in 13 files.
- **Tier 2** is every other announcement: about 50,000 rows in 25 files.
  Pull tier 1 first; it is enough for the twin comparison.

Each row has one formula that fills the weekdays from 5 trading days before
the reaction day to 1 after:

```
=BDH(B2,"NEWS_HEAT_READ_DMAX",C2,D2,"Dir=H","Days=W","Fill=B","Dts=H")
```

Column B holds either `/cusip/<9 digits>` or `<TICKER> US Equity`. Use CUSIPs
if you can: a ticker can point to the wrong security in Bloomberg when the
firm has since delisted or changed its name.

## 2. At the terminal

1. **Check the field.** Type `FLDS NEWS HEAT` <GO> and confirm that
   `NEWS_HEAT_READ_DMAX` is daily max readership. If the name differs, change
   `FIELD` in `src/20_bloomberg.py` and run `list` again.
2. **Test a small file first.** Open `pull_tier1_01.xlsx` in Excel with the
   Bloomberg add-in logged in. If cells show `#N/A Requesting Data...`, wait.
   If one security shows `#N/A Invalid Security`, look it up with `<TICKER> US
   Equity` <GO>.
3. **Save the file once it has filled.** Excel keeps the values. Do one file at
   a time: university terminals have daily and monthly data limits. Tier 1 is
   about 225,000 data points.
4. **Copy the saved files back** into `data/bloomberg/` on your own computer.

## 3. Read the values back

```powershell
python src/20_bloomberg.py read
```

This writes `data/bloomberg/readership.parquet`, with one row per
announcement:
- the heat score on each day of the window (`w1`, `w2`, ...);
- the reaction-day score (`heat_rd`) and the average of the days before it
  (`heat_before`);
- `aia`, which is 1 if the reaction-day score is 3 or more.

Next step: the same tests as the Wikipedia attention table, with AIA and
`heat_rd` as the outcomes.
