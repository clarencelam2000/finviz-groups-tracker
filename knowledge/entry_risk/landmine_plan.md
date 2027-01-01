# Step 2: landmine risk — the chance a breakout entry gaps through its stop (fixed before running, 2027-01-01)
Decision it changes: how big to size a candidate so a gap through the stop still costs <= his 0.5% risk. Shown as a fact on the row ("Gap through stop: 13% (list 4%)"), never a rule.
Universe: currently listed US common stocks (nasdaqtrader lists), price >= $5, 20-session median dollar volume >= $20M at date t (his preference: $-volume floors over survivorship-adjusted sets). Weekly dates (every 5th session), 2010-2026.
Primary set: "swing superset" = 126-session return in top 40% of the universe that day OR close within 15% of 252-session closing high. Secondary: whole universe.
Mechanical entry (uses his stop geometry to measure R; not his picks or exits): trigger on t+1 if High_{t+1} > High_t; E = max(Open_{t+1}, High_t); S = Low_t - 0.1*ATR14_t (Wilder); R = E - S; require R >= 0.2*ATR14_t. If Low_{t+1} <= S, record "same-day stop" separately (order unknown on daily bars).
Label y_landmine: first k in t+2..t+11 with Low_k <= S; = 1 if Open_k <= E - 1.5R, else 0 (0 also if never stopped). Companion y_overshoot = max(0,(S - Open_k)/R) on that day.
Label y_gap (trigger-free): 1 if min over k=1..10 of (Open_{t+k} - Close_{t+k-1})/ATR14_t <= -1.0.
Earnings: 8-K Item 2.02 filing dates from SEC EDGAR submissions (per CIK). earnings_soon = a 2.02 filing in sessions t+1..t+11 (as run: 15 calendar days; companies publish report dates ahead, so near point-in-time; noted as an assumption). Names without a CIK match: earnings unknown, kept, flagged.
Inputs (all known at close t): earnings_soon, sessions since last 2.02, trailing-250 overnight gap stats (share of |gap| >= 1 ATR14, mean |gap|/ATR14, worst gap/ATR14), R/ATR14, ATR14/ATR60, ATR60 as % of price, log dollar volume, (Close - SMA50)/ATR14, 5- and 20-session range contraction, SPY above 50-day flag, VIX-free. Candidate extra: TimesFM forecast of next-20 |daily move| (tested as an add-on only).
Models: B0 = earnings_soon alone (rate table); B1 = logistic on earnings_soon, trailing mean |gap|/ATR14, R/ATR14; M = LightGBM on all inputs, isotonic-calibrated on the inner validation year.
Walk-forward: test years 2017..2024, each trained on all years before with a 30-session gap; 2025-2026 locked until everything is frozen.
Metrics per test year and pooled: landmine base rate; Brier skill score vs B1; calibration error (ECE, 10 bins); top-20% predicted vs bottom-80% landmine rate ratio; mean overshoot R among stopped trades, top-20% vs rest; same on an ex-earnings slice; same for y_gap.
Success (show it in the app): M (or B1 if B1 gets >= 85% of M's lift — then ship B1) has top-20%/bottom-80% ratio >= 2.0 in >= 6 of 8 years and both halves (2017-20, 2021-24), positive Brier skill vs B1 ex-earnings, ECE < 0.02.
Drop: if even B1's ratio < 1.5 pooled, the landmine fact is not worth a row.
Cost: data on a Colab CPU runtime or locally; models on CPU; TimesFM add-on ~0.5 unit on a T4.
