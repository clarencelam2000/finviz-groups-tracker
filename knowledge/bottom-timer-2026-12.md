# Market bottom timer from credit, volatility and breadth (BOTTOM-TIMER, 2026-12-19)

Research only. Nothing here changes the app. The study ran in the owner's main chat on 2026-12-19 (owner ask: build our own
version of TradeBeacon's "Omega Bottom Timer", which "studies credit spreads as well as VIX derivatives", from three X-post
screenshots he shared; tune it autonomously by hill climbing; compare with the marker dates on his charts; then rethink
the metrics for a discretionary trader: drawdown, opportunity cost, min / median / mean / max outcomes, outside reviewers).
Its files lived only in the main chat's folder (`bottom-timer/`, plus `bottom-timer-handoff.zip`). The FINDINGS-AUDIT
(2026-12-24) copied them into the repo. Every threshold and definition is **ours**, not the owner's.

Full write-ups, unchanged: `knowledge/bottom_timer/METHODOLOGY.md` (round 1, every definition and table),
`HANDOFF.md`, `README.md`, `WORKING_NOTES.md`, `results/ROUND2_SUMMARY.md`, and the three outside reviews in
`knowledge/bottom_timer/reviews/`. Also published 2026-12-19 as the claude.ai pages "Building our own market bottom timer:
methodology and results" and "Market bottom timer: research findings".

## Headline

1. **Round 1: it times bottoms better than chance, but as a trade it doesn't beat buying a 5% dip.** Tuned on 1991–2016,
   tested on 2017–Nov 2026: F1 0.64 vs 0.23 for random dates (p < 0.001), 9 of 14 hindsight bottoms, 8 of his 11 Omega
   markers within 10 sessions. After its 25 out-of-sample signals the S&P made +2.3% in 20 days vs +1.1% any day (p 0.08)
   and +1.6% any day 5%+ off the high (p 0.27); +2.6% in 60 days, below both baselines. Credit inputs carried most of it
   (credit only F1 0.62; vol only 0.35).
2. **Round 2 (outside reviews, same day) took most of round 1 back.** Random feature weights with the tuned trigger
   settings score the same test F1 (median 0.66 over 60 draws), and a price-only rule (S&P 5%+ under its 252-day high and
   closing 3.4%+ above its 5-day low, 20-day cool-off) scores 0.74 and hits 10 of 11 Omega markers. So the "timing edge"
   is the trigger shape, not credit or VIX. With a regime-matched null, p ≈ 0.14.
3. **As a switch for undercut-and-rally setups, no reliable out-of-sample edge.** 30,248 U&R trades on 13 ETFs: no
   untuned signal set lifts R in every period (VIX / VIX3M back into contango +0.10 / +0.11R in 2009–16 and 2017–22, CI
   0.00 to 0.39); hill-climbed switches lift training R +0.4 to +0.9 but validation median −0.13 / −0.13 / −0.10R, and a
   placebo with shifted outcomes fits training as well as the real data.
4. **Tops: no edge** (test F1 0.21 vs 0.27 random).
5. **His markers as drawn** (+8.4% / +13.7% over 20 / 60 days, 9 signals) beat anything we or any simple rule built. The
   chart is a promotional post and TradingView indicators can repaint, so that is a reason for doubt, not a target.
6. **A 2023–26 holdout was kept locked**, unused, for a pre-registered next idea.

**Correction for other docs (ours, FINDINGS-AUDIT):** the main chat's note of 2026-12-19 ("8/11 of his dates, 20-day
edge only, credit inputs carry the signal") is round 1. Round 2 supersedes it: the credit/VIX inputs add nothing over a
price rule. SPRINT MARKET-BOTTOM-PACKAGE (#637) and TOP-DETECTOR (#646) should read the bottom timer as "no edge beyond
a price rule" until a new test on the locked 2023–26 holdout says otherwise.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Credit / VIX / breadth bottom timer (main model) | 20-day +2.3% vs +1.6% on any 5%+ dip day (p 0.27); F1 0.64 vs 0.23 random | Failed: random weights score the same; price rule scores higher; regime-matched null p 0.14 | Nowhere; MARKET-BOTTOM-PACKAGE uses it only as a tested-and-failed input | 2026-12-19, main chat |
| Price-only dip-and-bounce rule (5% off high, 3.4% off the 5-day low) | F1 0.74, 10 of 11 Omega markers | Found by a reviewer after the fact; not run on R or the locked holdout | Sprint row BOTTOM-PRICE-RULE (holdout test first) | 2026-12-19, main chat |
| VIX / VIX3M back into contango as a U&R switch | +0.10 / +0.11R lift in two periods, CI 0.00 to 0.39 | Failed: not positive in every period | Lab only | 2026-12-19 |
| Hill-climbed regime switch | validation −0.10 to −0.13R | Failed: placebo fits as well | Nowhere | 2026-12-19 |
| Tops model | F1 0.21 vs 0.27 random | Failed | Nowhere (TOP-DETECTOR lists it as failed) | 2026-12-19 |

## Rerun

The scripts keep the absolute paths they were written with (`/mnt/project-files/bottom-timer/...`). Copy them to a
work folder and point the paths there (the audit used `/tmp/btrun`):

```bash
W=/tmp/btrun; mkdir -p $W/data && cd $W
cp -r <repo>/scripts/bottom_timer code && cp -r <repo>/knowledge/bottom_timer/results results
cp <repo>/knowledge/bottom_timer/data/his_markers.csv data/
cp /mnt/project-files/frozen-research-data/bottom_timer/data/*.pkl data/   # frozen copy (claude-is-my-quant-3 channel folder; check with sha256sum -c bottom_timer/SHA256SUMS from frozen-research-data/); also in the main channel's bottom-timer-handoff.zip
sed -i "s#/mnt/project-files/bottom-timer#$W#g" code/*.py
cd code && python3 final.py && python3 eval2.py && python3 current.py   # round 1 tables from the saved tune_*.json
python3 tune.py major 48 4000 6                             # one hill-climb run (objective, restarts, steps, seed)
python3 kpi_eval.py; python3 switch_eval.py                 # round 2 KPIs and the U&R switch
```

`read_markers_chart2.py` (reading the Omega markers off the chart image) opens an upload path the sed above doesn't touch.
The image is `bottom_timer/screenshots/omega_chart_fullres.jpeg` in the same frozen copy; its output, `knowledge/bottom_timer/data/his_markers.csv`,
is committed, so only that one step needs the path changed by hand.

`fetch.py` refetches the 37 Yahoo series (yfinance); a refetch won't match the frozen `yahoo_adj.pkl` exactly, so use
the frozen copy to reproduce. Every tune run's settings and seed are in its `results/tune_*.json` / `switch_*.json` file
name and contents. **Check figures:** `results/eval_all.csv` main ensemble test F1 0.64 on 25 signals;
`results/ROUND2_SUMMARY.md` placebo training objective 0.63–0.88.

## Gaps (ours, FINDINGS-AUDIT)

- The audit reran `final.py` and `eval2.py` on the frozen inputs (2026-12-24): main ensemble test F1 0.641 on 25 signals,
  20-day +2.30%, win 84%, the same as the original. The hill climbs (hours each) were not rerun; their saved result files
  are the record.
- The deck (`bottom-timer/deck/`) and its chart scripts stay in the main chat folder; they only present the results.
- FRED's high-yield spread was blocked from the environment; bond-ETF ratios stand in for it (METHODOLOGY § Data).

**Who ran what.** The main chat's thread session (Claude, default effort) built and tuned the model; three reviewer
subagents (methods, trader, data) wrote `reviews/`, and the thread verified the random-weights result itself before
writing round 2.
