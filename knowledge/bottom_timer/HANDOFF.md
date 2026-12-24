# Handoff for another Claude: market bottom timer (as of 2026-12-19)

Start here, then read METHODOLOGY.md (the full write-up) and README.md (short summary).

- Goal: Clarence (swing trader, US stocks; trades entries, does not DCA) asked us to build our own version of TradeBeacon's "Omega Bottom Timer" (credit spreads + VIX derivatives), tune it autonomously by hillclimbing, and compare with the marker dates in his 3 X-post screenshots (screenshots/ folder).
- Status: round 1 done (timing edge real, return edge weak). Round 2 in progress: trade-outcome KPIs (drawdown after entry, opportunity cost, gain/loss distribution), independent reviews, walk-forward retuning. See code/kpis.py.
- Data: data/yahoo_adj.pkl (37 Yahoo series 1990-2026-12-18, pandas MultiIndex columns: field x ticker). FRED was blocked in our environment; if you can reach FRED, add BAMLH0A0HYM2.
- His marker dates: data/his_markers.csv (Omega ±2 trading days; Alpha Predict ±3).
- Run: pip install yfinance pandas numpy scipy matplotlib; cd code; python3 eval2.py etc. Paths in code are absolute (/mnt/project-files/bottom-timer/...): change DATA in features.py and the results paths if you unzip elsewhere.
- Every threshold is our choice, not Clarence's rule. Do not present our choices as his rules.
- Research only; nothing here is investment advice.

## Independent reviews (Dec 19, reviews/ folder) — read these before building on round 1
- review_methods.md: no look-ahead, but random feature weights with the tuned trigger parameters score the same test F1 (median 0.66, verified by us), and a price-only rule (S&P >=5% below its 252d high and close >=3.4% above its 5-day low) scores 0.74 and matches 10 of 11 Omega markers. Uniform-random null is wrong; use regime-matched nulls, episode bootstraps, a frozen 2023-2026 holdout and nested walk-forward.
- review_trader.md: stop optimizing F1; reframe as a regime switch for his own undercut-and-rally setups; 18 KPIs; objective A = switch lift in R vs drawdown days with the switch off.
- review_data.md: HYG/IEF is partly a Treasury trade; use HYG - 0.34 IEF - 0.66 SHY; renormalize missing features instead of zero-fill; avoid double z-scoring; SKEW sign flipped after 2016.

## Round 2 result (results/ROUND2_SUMMARY.md)
No reliable out-of-sample edge from credit/VIX/breadth, as a bottom timer or as a switch for undercut-and-rally setups; placebo fits training equally well. 2023-2026 holdout untouched.
