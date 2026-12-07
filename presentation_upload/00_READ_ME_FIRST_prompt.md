# Presentation pack: Lost in Nvidia's Shadow (FIN 552)

Upload every file in this folder. This file contains the instructions, a
suggested slide outline and the key numbers.

## What is in this folder

| File | Use it for |
|---|---|
| `01_paper.pdf` | The full paper: the argument, the tables and the exact numbers |
| `02_story_plain_language.pdf` | The same study in plain language; use its wording on slides |
| `diagrams/diagram_hypotheses.png` | Slide 2: the two possible answers and what we found |
| `diagrams/diagram_reaction_day.png` | Slide 3: how a release time becomes a reaction day (Nvidia example) |
| `diagrams/diagram_pipeline.png` | Slide 4: how the data were built |
| `diagrams/diagram_twins.png` | Twin test slide: where twins come from |
| `figures/fig_attention_drop.png` | Attention slide |
| `figures/fig_price_paths.png` | First-look slide: price paths on mega-cap days vs other days |
| `figures/fig_every_test_summary.png` | Summary slide: every test on one chart |
| `figures/fig_placebo_day_by_day.png` | Placebo slide |
| `figures/fig_2005_2025.png` | 2005–2025 slide |
| `figures/fig_surprise_distribution.png` | Optional: what an earnings surprise looks like |
| `results/*.md` | Exact numbers for each test. If anything conflicts, these files and the paper are correct |

## Prompt to paste

> I've uploaded our FIN 552 empirical finance paper (`01_paper.pdf`), a
> plain-language version (`02_story_plain_language.pdf`), diagrams and figures
> (PNG) and the result summaries (`results/*.md`). Read
> `00_READ_ME_FIRST_prompt.md` first.
>
> Make a **[12–15]-slide** deck for a **[15]-minute** presentation to
> **[our class and professor]**. Follow the outline in the read-me file.
> - Put our PNG diagrams and figures on the slides indicated; don't redraw them.
> - Use at most 3 short bullets per slide and plain language.
> - Take every number exactly from the files; don't round differently or invent any.
> - Add speaker notes for each slide (what to say, about 1 minute per slide).
> - End with a backup/appendix section holding the main regression table.

## Suggested outline

1. **Title.** "Lost in Nvidia's Shadow: Investor Attention and Mega-Cap Earnings
   Days". Devminda Abeynayake and Arnav Aggarwal, FIN 552, UIUC.
2. **The question** (`diagram_hypotheses.png`). When Nvidia, Apple, Microsoft,
   Alphabet, Amazon or Meta reports, do other firms reporting that day lose
   attention, and is their news priced differently? There are two answers:
   crowding out (a weaker reaction, then drift) and crowding in (a stronger,
   faster reaction).
3. **The reaction day** (`diagram_reaction_day.png`). Exact SEC filing times
   tell us which day the market could react. Nvidia, 26 Aug 2026, 4:21 pm:
   priced Thursday.
4. **Data** (`diagram_pipeline.png`). 2018–2025: 74,858 non-mega-cap earnings
   announcements by 4,053 firms. 15,284 fall on 139 mega-cap days (about 1 in
   5). Firms that later delisted are included.
5. **Who reports on mega-cap days?** Those firms are bigger (std. diff. 0.22),
   have smaller surprises (|SUE| 0.43 vs 0.65) and report in busier weeks, so
   the test must adjust for all of this.
6. **Q1: Does attention fall?** (`fig_attention_drop.png`). Wikipedia views,
   with firms compared within the same week: **2.6% fewer views (t = −4.03)**.
   The result holds when days ±1 are dropped (−2.2%, t = −2.00). It comes from
   the five crowded mega-caps; Nvidia days alone show no significant drop.
7. **Q2: The main test, method.** A regression on all announcements. The
   reaction to a surprise is allowed to vary with firm characteristics,
   industry, surprise shape and **calendar week** (compare only within the same
   week). β₃ is the change in the reaction on mega-cap days.
8. **Main result, column by column.** Column 1 shows a *stronger* reaction on
   mega-cap days (β₃ = 0.404, t = 2.14), which looks like crowding in. The
   estimate shrinks as terms are added. Column 4 (same week): **β₃ = 0.038
   (t = 0.21)**. Normal response 2.380% per 1-point surprise; the 95% CI rules
   out effects beyond **−13% / +16%** of the normal reaction. Drift: β₃ = −0.084
   (t = −0.25).
9. **Lesson: the busy-season trap.** Mega-cap days sit in peak earnings weeks,
   when every reaction is a bit stronger. Comparing like with like (the same
   week) removes the false effect.
10. **Robustness.**
    - Small firms, few analysts, market-move control, linked firms dropped,
      days ±1 dropped, three drift measures: all insignificant.
    - **Twins** (`diagram_twins.png`). Mahalanobis nearest neighbours: −0.196,
      five nearest −0.159, same weekday 0.193. None significant.
11. **Trading strategy.** Long the best surprises, short the worst, held 3
    months. Mega-cap days earn 5.1%/yr (t = 1.47); all other days earn 7.0%/yr
    (t = 3.05), the usual drift. The difference is −2.0%/yr (t = −0.61), the
    opposite of crowding out.
12. **Placebo** (`fig_placebo_day_by_day.png`). There is no spike on the
    mega-cap day: day 0 is 0.612 against 0.676 for the other days. Every day is
    positive, which is the busy-season effect again.
13. **Over time, 2005–2025** (`fig_2005_2025.png`). The main test by period:
    −0.203, −0.021, 0.232. None is significant, and the periods are equal
    (p = 0.23).
14. **Summary** (`fig_every_test_summary.png`). Every confidence interval
    crosses zero.
15. **Conclusion.** Mega-cap days crowd out attention, not price discovery.
    Prices are likely set by professionals and algorithms, not by casual
    attention.
    - Next: Bloomberg readership (professional attention), SEC download logs,
      intraday prices.
16. **Backup.** The main regression table (paper Table 4) and the attention
    table (Table 3).

## Definitions the slides may need

- **SUE (earnings surprise):** actual EPS minus the median analyst forecast,
  divided by the share price, in %.
- **CAR(0,+1):** the abnormal return over the reaction day and the next day.
- **CAR(+2,+60):** the drift over the next three months. Abnormal return
  means relative to a market model.
- **β₃:** the change in the price reaction per unit of surprise on mega-cap
  days. 0 means no effect.
- **Standard errors:** clustered by reaction day.
