"""Test classic 'leader is topping' warning signs (definitions are ours) on current-leader days,
and the 'no longer a leader' states on recent-leader days. Usage: python3 -I folklore.py <rows.parquet> <out dir>

Copied unchanged into the repo 2026-12-24 (FINDINGS-AUDIT) from the quant-2 channel's leader-tops/code/.
Study doc: knowledge/leader-tops-2026-12.md."""
import sys, os
import numpy as np, pandas as pd
rows, outd = sys.argv[1:3]
df = pd.read_parquet(rows).drop_duplicates(["ticker", "date"])
S = df[df.is_leader & df.step_row & df.avail & (df.date >= "2017-06-01")].copy()
S["train"] = S.date < "2022-01-01"
FLAGS = {
    "Climax run (11+ of 15 days up, +25%) in last 21d": S.climax_run_n21 > 0,
    "Exhaustion gap (gap >=1 ATR while 3+ ATR over 21EMA) in 21d": S.exhaustion_gaps_n21 > 0,
    "40%+ above 50-day": S.dist_sma50_pct >= 0.40,
    "100%+ above 200-day": S.dist_sma200_pct >= 1.0,
    "3+ heavy distribution days in 25d (down 1%+, vol 1.5x)": S.heavydist_25 >= 3,
    "Bearish reversal off 20d high in last 10d": S.bear_reversal_n10 >= 1,
    "Key reversal at 52w high in last 21d": S.key_reversal_52wh_n21 >= 1,
    "Year's biggest-volume day was a down day, in last 21d": (S.dsince_maxvol252 <= 21) & (S.maxvol252_was_down > 0),
    "RSI(14) bearish divergence in 10d": S.rsi_bear_div63 > 0,
    "MACD line bearish divergence in 10d": S.macd_bear_div63 > 0,
    "RS line lags price at new 63d high (divergence)": S.rs_divergence63 > 0,
    "First close under 21EMA after 20+ days above": S.first_close_below_ema21_after20 > 0,
    "First close under 50-day after 40+ days above": S.first_close_below_sma50_after40 > 0,
    "21EMA crossed under 50-day in 10d": S.ema21_cross_below_50_n10 > 0,
    "RS rank down 10+ pts in 21d": S.rs_chg21 <= -10,
    "Half of 10 closest peers under 50-day": S.peer_below_sma50 >= 0.5,
    "Half of RS>=90 names under 50-day": S.ldr_below_sma50 >= 0.5,
    "3+ bases (15% pullbacks) in a year": S.bases15_n252 >= 3,
    "Upper wicks avg 40%+ of range, 10d": S.upwick_m10 >= 0.40,
    "Event gap down (4%+ gap, 2.5x vol) in last 10d": (S.dsince_event <= 10) & (S.last_event_gap < 0),
    "Event gap up faded (closed under open) in 63d": S.event_gapup_faded_n63 > 0,
    "Weekly reversal from 52w high": S.weekly_reversal > 0,
    "Down 7%+ week on 1.3x volume in 15d": S.weekly_down_big_vol > 0,
    "Lower high and lower low (21d vs prior 21d)": (S.lower_high_21v21 > 0) & (S.lower_low_21v21 > 0),
    "RSI(14) over 80 on 3+ days in 21d": S.rsi14_over80_n21 >= 3,
    "SPY under its 50-day": S.spy_dist_sma50 < 0,
    "Run of 150%+ from 52w low": S.gain_from_low252 >= 1.5,
    "Up 300%+ from 2-yr low": S.gain_from_low504 >= 3.0,
}
res = []
for name, fl in FLAGS.items():
    fl = fl.fillna(False).astype(bool)
    r = {"flag": name, "n_on": int(fl.sum()), "pct_days_on": float(fl.mean()), "tickers_on": int(S.ticker[fl].nunique())}
    for y in ("y_dd20_first", "y_rs_lost63", "y_top126"):
        r[f"{y}_on"] = float(S[y][fl].mean()); r[f"{y}_off"] = float(S[y][~fl].mean())
        for part, P in (("train", S.train), ("test", ~S.train)):
            r[f"{y}_lift_{part}"] = float(S[y][fl & P].mean() / S[y][~fl & P].mean()) if (fl & P).sum() >= 30 else np.nan
    r["xr63_med_on"] = float(S.xr63[fl].median()); r["xr63_med_off"] = float(S.xr63[~fl].median())
    r["fmaxgain126_med_on"] = float(S.fmaxgain126[fl].median()); r["fmaxdd126_med_on"] = float(S.fmaxdd126[fl].median())
    r["fmaxgain126_med_off"] = float(S.fmaxgain126[~fl].median()); r["fmaxdd126_med_off"] = float(S.fmaxdd126[~fl].median())
    res.append(r)
R = pd.DataFrame(res).sort_values("y_dd20_first_lift_test", ascending=False)
R.to_csv(os.path.join(outd, "folklore_flags.csv"), index=False)
pd.set_option("display.width", 250)
print(R[["flag", "n_on", "tickers_on", "y_dd20_first_on", "y_dd20_first_off", "y_dd20_first_lift_train", "y_dd20_first_lift_test", "y_rs_lost63_lift_train", "y_rs_lost63_lift_test", "xr63_med_on", "xr63_med_off", "fmaxgain126_med_on", "fmaxdd126_med_on"]].to_string())
print("base", S.y_dd20_first.mean(), S.y_rs_lost63.mean(), S.xr63.median(), S.fmaxgain126.median(), S.fmaxdd126.median(), len(S))
# count of classic flags on -> outcome
on = np.column_stack([f.fillna(False).astype(bool).values for k, f in FLAGS.items() if not k.startswith(("SPY", "Half of RS"))]).sum(1)
S["n_classic"] = on
g = S.groupby(np.minimum(on, 6)).agg(n=("y_dd20_first", "size"), dd20_first=("y_dd20_first", "mean"), rs_lost63=("y_rs_lost63", "mean"),
                                     xr63_med=("xr63", "median"), maxgain126=("fmaxgain126", "median"), maxdd126=("fmaxdd126", "median"))
print(g.to_string()); g.to_csv(os.path.join(outd, "folklore_count.csv"))

# (c) no longer a leader: states among stocks that were leaders in the last 63 days
A = df[df.step_row & df.avail & (df.date >= "2017-06-01")].copy()
st = np.select([A.is_leader,
                (A.rs_pct >= 80) & (A.dist_sma50_pct >= 0),
                (A.rs_pct >= 80) & (A.dist_sma50_pct < 0),
                (A.rs_pct >= 70) & (A.rs_pct < 80),
                (A.rs_pct < 70) & (A.dist_sma200_pct >= 0),
                (A.rs_pct < 70) & (A.dist_sma200_pct < 0)],
               ["A leader now", "B RS 80+ above 50-day (resting)", "C RS 80+ under 50-day", "D RS 70-80", "E RS <70, above 200-day", "F RS <70, under 200-day"], "other")
A["state"] = st
G = A.groupby("state").agg(n=("xr63", "size"), xr63_med=("xr63", "median"), xr126_med=("xr126", "median"), xr63_mean=("xr63", "mean"),
                           maxgain126=("fmaxgain126", "median"), maxdd126=("fmaxdd126", "median"), dd20_first=("y_dd20_first", "mean"),
                           pct_beat_spy63=("xr63", lambda s: float((s > 0).mean())))
print(G.to_string()); G.to_csv(os.path.join(outd, "no_longer_leader_states.csv"))
for part, P in (("train", A.date < "2022-01-01"), ("test", A.date >= "2022-01-01")):
    print(part, A[P].groupby("state").xr63.median().round(4).to_dict())
