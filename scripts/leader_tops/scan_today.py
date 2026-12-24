"""Run the flags on fresh data (Yahoo, adjusted, through the last close) for every stock that was a leader (our definition)
in the last 126 sessions of the cache. Usage: python3 -I scan_today.py <fresh.parquet> <leader_panel.parquet> <out csv>
<fresh.parquet> is a yfinance-style frame with column level 0 in (Close, High, Volume) and tickers as level 1.

Copied unchanged into the repo 2026-12-24 (FINDINGS-AUDIT) from the quant-2 channel's leader-tops/code/.
Gap (ours): the script that built fresh.parquet was not saved; any yfinance download of the leader tickers in that shape works.
Study doc: knowledge/leader-tops-2026-12.md."""
import sys, numpy as np, pandas as pd
ff, lpf, outp = sys.argv[1:4]
d = pd.read_parquet(ff)
C, H, V = d["Close"], d["High"], d["Volume"]
LP = pd.read_parquet(lpf)
last = C.index[-1]
recs = []
for t in C.columns:
    if t == "SPY" or t not in LP.columns: continue
    c, h, v = C[t].dropna(), H[t].dropna(), V[t].dropna()
    if len(c) < 260: continue
    c = c.iloc[-260:]; h = h.reindex(c.index); v = v.reindex(c.index)
    s50 = c.rolling(50).mean(); v50 = v.rolling(50).mean()
    w = c.iloc[-252:]
    pk_date = w.idxmax(); pk = w.max()
    lp = LP[t]
    win = lp[(lp.index <= pk_date) & (lp.index >= pk_date - pd.Timedelta(days=31))]
    was_leader = bool(win.any()) if len(win) else bool(lp.iloc[-1])
    if not was_leader: continue
    after = c[c.index > pk_date]
    brk = after[after <= 0.85 * pk]
    bd = brk.index[0] if len(brk) else None
    under = (c < s50)
    fr = (h >= 0.99 * s50) & (c < s50) & (under.astype(float).shift(1).rolling(5).sum() >= 5)
    fr_after = fr[(fr.index > (bd if bd is not None else pk_date))]
    fr_dates = fr_after[fr_after].index
    streak = 0
    for x in under.iloc[::-1]:
        if x: streak += 1
        else: break
    recs.append({"ticker": t, "peak_date": pk_date.date(), "peak_close": round(pk, 2), "close": round(c.iloc[-1], 2), "off_peak": c.iloc[-1] / pk - 1,
                 "sessions_since_peak": int((c.index > pk_date).sum()), "break_date": bd.date() if bd is not None else None,
                 "break_vol_x": float(v[bd] / v50[bd]) if bd is not None else np.nan,
                 "last_failed_retest": fr_dates[-1].date() if len(fr_dates) else None, "n_failed_retests": int(len(fr_dates)),
                 "closes_under_50_streak": streak, "high_vs_50": float(h.iloc[-1] / s50.iloc[-1] - 1), "close_vs_50": float(c.iloc[-1] / s50.iloc[-1] - 1),
                 "vol_x_today": float(v.iloc[-1] / v50.iloc[-1])})
R = pd.DataFrame(recs)
R["heavy_break"] = R.break_vol_x >= 2.0
R.to_csv(outp, index=False)
pd.set_option("display.width", 250)
print("as of", last.date(), "names", len(R))
rb = R[R.break_date.notna() & (pd.to_datetime(R.break_date) >= last - pd.Timedelta(days=45))]
print("== breaks in the last ~30 sessions"); print(rb.sort_values("break_date", ascending=False)[["ticker", "peak_date", "break_date", "break_vol_x", "off_peak", "last_failed_retest", "close_vs_50"]].round(3).to_string())
fr = R[R.last_failed_retest.notna() & (pd.to_datetime(R.last_failed_retest) >= last - pd.Timedelta(days=15))]
print("== failed 50-day retest in the last ~10 sessions"); print(fr[["ticker", "peak_date", "break_date", "break_vol_x", "off_peak", "last_failed_retest", "close_vs_50"]].round(3).to_string())
nb = R[R.break_date.isna() & (R.off_peak <= -0.10)]
print("== 10-15% off peak, no break yet"); print(nb.sort_values("off_peak")[["ticker", "peak_date", "off_peak", "close_vs_50", "vol_x_today"]].round(3).to_string())
nr = R[(R.closes_under_50_streak >= 5) & (R.high_vs_50 >= -0.03) & (R.close_vs_50 < 0) & R.break_date.notna()]
print("== under 50-day 5+ days, high within 3% of it (retest setting up)"); print(nr[["ticker", "peak_date", "break_date", "break_vol_x", "off_peak", "closes_under_50_streak", "high_vs_50"]].round(3).to_string())
