# Round 2 summary (Dec 19 2026)

1. Reviews (reviews/): no look-ahead; but random weights with tuned trigger params score the same (verified: median test F1 0.66 over 60 draws); price-only rule (dd>=5% & close>=3.4% above 5d low, cd 20) scores 0.74 and hits 10/11 Omega; regime-matched null p~0.14.
2. Trade-outcome KPIs, S&P entries at signal close, 2017-2026 (results/kpi_round2_baseline.csv/.txt).
3. Switch framing (code/switch*.py): 30,248 U&R setup trades on 13 ETFs (PDL and 21EMA undercut-and-rally, stop 0.1 ATR under day low, gap fills at open, 10-day exit, R clipped [-3,10]).
   Untuned signal sets (results/switch_lift_baselines.csv): no set has positive lift in all periods; VIX/VIX3M re-normalization is the only one positive in 2009-16 and 2017-22 (+0.10/+0.11R), all-period CI 0.00 to 0.39.
   Hillclimb (train 2003-09 & 2010-16, validate 2017-22): price / stress / all families, 48 restarts x 3000 steps each. Train lifts +0.4..+0.9R; validation median -0.13 / -0.13 / -0.10R, ~1/3 of restarts positive; Spearman(train J, val) 0.32 / -0.38 / -0.16.
   Placebo (outcomes circularly shifted): training objective 0.63-0.88, same as real -> training fits are noise.
4. Holdout 2023-2026: deliberately NOT used. Keep it locked for a pre-registered next idea.
Conclusion: with these 37 daily series, neither the bottom-timer nor a regime switch built from credit/VIX/breadth shows a reliable, out-of-sample edge beyond a simple price rule.
