# Our bottom timer (research, Dec 19 2026)

Built to replicate TradeBeacon's "Omega Bottom Timer" idea (credit spreads + VIX derivatives) from Clarence's 3 X screenshots.

## Files
- `data/his_markers.csv` – his Omega / Alpha Predict / blue "LT bottom" markers read off the charts by pixel calibration against SPY (Omega ±2 trading days, Alpha arrows ±3).
- `code/features.py` – 28 daily features (credit, VIX term structure, VVIX, VXN, MOVE, SKEW, breadth via sector SPDRs, RSP/IWM/KRE vs SPY, price/momentum, dollar, copper/gold).
- `code/model.py` – signal = composite stress peaked ≥ theta within L days, has since eased by delta, S&P is ≥ rho above its 5-day low close; cooldown C. Hindsight labels + scoring.
- `code/tune.py` – hillclimb (simulated-annealing style, 48 restarts × 4000 steps per run). Objectives: truth, omega, robust, hybrid, major, majorhyb.
- `code/evaluate.py`, `eval2.py`, `final.py`, `current.py` – ensembles, baselines, signal tables, current reading, chart.
- `code/tops.py` – tops version.
- `results/` – every run's JSON, `eval_all.csv`, `signals_main.csv`, `signals_omegastyle.csv`, `signals_chart.png`.

Re-run: `cd code && python3 fetch.py && python3 final.py && python3 current.py`.

## Results (out of sample = 2017-01-01 → Nov 2026; tuned only on 1991–2016)
| Model | test F1 vs hindsight bottoms | signals | fwd5 | fwd20 (win) | fwd60 (win) |
|---|---|---|---|---|---|
| Main: major-bottom ensemble (top 10, 30% vote) | 0.64 | 25 | +0.4% | +2.3% (84%) | +2.6% (64%) |
| Omega-style ensemble (tuned to his 2015–21 dates) | 0.56 | 10 | −0.1% | +3.1% (80%) | +6.9% (80%) |
| Simple rule: VIX/VIX3M back into contango | 0.54 | 31 | +0.1% | +1.2% | +3.1% |
| Simple rule: RSI14<30 then >35 in a 7% drawdown | 0.49 | 12 | +0.4% | +1.9% | +7.5% |
| Random dates, 2/yr | 0.21 (95th pct 0.38) | | | +1.0% | |
| Every day (unconditional) | | | +0.3% | +1.1% (68%) | +3.2% (76%) |
| His Omega markers (as drawn) | 0.67 | 9 | +2.9% | +8.4% (89%) | +13.7% (100%) |

Across all 48 restarts of each run, test F1 medians: truth 0.60, robust 0.63, major 0.64, omega 0.49, hybrid 0.50. Tops: test F1 0.21 vs 0.27 random → no edge.

## Decisions I made (ours, not his rules), with confidence
1. Credit = HYG total-return ratio vs IEF (JNK fills gaps), plus LQD/IEF and EMB/IEF, because FRED's HY OAS was blocked from here. Medium: the ETF ratio tracks OAS changes but adds rate/duration noise.
2. Hindsight "true bottom" = lowest S&P close within ±30 trading days and ≥8% below the 252-day high (major track: ≥10%). Medium: thresholds are a judgement call.
3. A signal counts as a hit within 5 days before to 12 (15) days after a bottom; a non-bottom signal counts as good if the next 20d return > 2% with < 3% drawdown (major: 60d > 4% with < 4% 20d drawdown). Medium.
4. Train 1991–2016 (credit features zero before they exist), test 2017–2026; last 30 bars excluded from scoring. High.
5. Penalties: 0.003 per active feature; major objective penalises > 2.5 signals/yr; robustness = mean − 0.5·sd of F1 over 1991–2001, 2002–08, 2009–16. Medium.
6. Ensembles of the top 10 restarts instead of the single best, to cut overfit. High.
7. Omega-style model's test numbers are not clean: it was tuned on his dates 2015–2021, which overlap the 2017–2021 test years. Low confidence it generalises.
8. Chart reading: low confidence on the Dec 1 2026 Omega marker (chart ends that day) and all Alpha arrows (±3 bars, overlapping markers).

## Caveats
- His chart is a promotional post. TradingView indicators can repaint; his markers may be selected or drawn with hindsight, so his +8.4%/+13.7% is not a fair benchmark.
- Our main model has a 20-day edge (about +1.2 pts over average) but no 60-day edge. Treat it as a bounce timer, not a regime call.
- Yahoo ETF bars lag indices by a day; latest credit/sector features are from the prior session.

## Reviewer checks (added Dec 19)
- Significance (results/stats.txt): timing F1 0.64 vs 0.23 random, p<0.001. Returns: 20d +2.3% vs +1.06% any day (p=0.08), vs +1.56% any day 5%+ below high (p=0.27); 60d +2.6% vs +5.13% (no edge).
- Feature groups (results/ablation.txt, GROUP=... tune.py major 24 2500 9): credit only 0.62, price/breadth 0.51, credit+vol 0.41, vol only 0.35, macro 0.33, all 0.64.
- Full methodology: Claude Doc "Building our own market bottom timer: methodology and results". Deck sources: deck/.
