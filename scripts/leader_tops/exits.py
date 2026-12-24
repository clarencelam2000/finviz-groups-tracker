"""Exit backtest for someone holding a leader when it first closes 15% under its peak (the break).
Rules (ours): hold 252 trading days; sell every break at the break close; sell at the break only if it came on 2x+ the 50-day
average volume; sell at the first failed retest of the 50-day after the break and before any new high (high within 1% of the 50-day, close under it,
after 5+ closes under it); the combination (heavy-volume break, else failed retest). Unsold positions exit at day 252.
Returns are from the break close. Account impact sizes each position at 0.5% account risk with a 1-ATR stop at the peak
(position = 0.5% / ATR%, capped at 25% of the account). Usage: python3 -I exits.py <panel dir> <episodes.csv> <rows.parquet> <out dir>

Copied unchanged into the repo 2026-12-24 (FINDINGS-AUDIT) from the quant-2 channel's leader-tops/code/.
Study doc: knowledge/leader-tops-2026-12.md."""
import sys, os, numpy as np, pandas as pd
pdir, epf, rowsf, outd = sys.argv[1:5]
ld = lambda k: pd.read_parquet(os.path.join(pdir, f"{k}.parquet")).astype("float64")
C, H, V = ld("close"), ld("high"), ld("volume")
st = [c for c in C.columns if c not in ("SPY", "QQQ", "IWM")]
C, H, V = C[st], H[st], V[st]
N = len(C); idx = C.index
s50 = C.rolling(50).mean()
fr = ((H >= 0.99 * s50) & (C < s50) & ((C < s50).astype(float).shift(1).rolling(5).sum() >= 5)).values
vv = (V / V.rolling(50).mean()).values
Cv = C.values
EP = pd.read_csv(epf, parse_dates=["peak_date", "break_date"])
rows = pd.read_parquet(rowsf, columns=["ticker", "date", "atr14_pct"]).drop_duplicates(["ticker", "date"])
EP = EP.merge(rows.rename(columns={"date": "peak_date", "atr14_pct": "atr_pk"}), on=["ticker", "peak_date"], how="left")
EP = EP[(EP.break_i <= N - 253) & (EP.break_date >= "2017-12-01")]
col = {t: i for i, t in enumerate(st)}
recs = []
for e in EP.itertuples():
    j = col[e.ticker]; b = e.break_i; c = Cv[b:b + 253, j]; pc = c[0]
    end = 252
    heavy = vv[b, j] >= 2.0
    lim = int(e.days_break_to_newhigh) if pd.notna(e.days_break_to_newhigh) else 252  # stop watching once it makes a new high
    fi = np.where(fr[b + 1:b + 1 + lim, j])[0]
    rt = int(fi[0]) + 1 if len(fi) else None
    ex = {"hold": end, "sell_every_break": 0, "sell_heavy_break": 0 if heavy else end,
          "sell_failed_retest": rt if rt is not None else end, "heavy_then_retest": 0 if heavy else (rt if rt is not None else end)}
    size = min(0.005 / e.atr_pk, 0.25) if (e.atr_pk and np.isfinite(e.atr_pk) and e.atr_pk > 0) else np.nan
    for k, x in ex.items():
        r = c[x] / pc - 1
        recs.append({"ticker": e.ticker, "break_date": e.break_date, "outcome": e.outcome, "rule": k, "exit_day": x, "ret": r,
                     "dd_held": np.nanmin(c[:x + 1]) / pc - 1, "missed_up": (np.nanmax(c[x:end + 1]) / c[x] - 1) if x < end else 0.0,
                     "hold_ret": c[end] / pc - 1, "size": size, "acct": size * r if np.isfinite(size) else np.nan, "heavy": heavy, "retest": rt is not None})
X = pd.DataFrame(recs)
X["vs_hold"] = X.ret - X.hold_ret
X.to_csv(os.path.join(outd, "exits_trades.csv"), index=False)
X["period"] = np.where(X.break_date < "2022-01-01", "2017–21", "2022–25")
def summ(d):
    return pd.Series({"n": len(d), "sold_share": (d.exit_day < 252).mean(), "ret_min": d.ret.min(), "ret_med": d.ret.median(), "ret_mean": d.ret.mean(), "ret_max": d.ret.max(),
                      "dd_held_med": d.dd_held.median(), "dd_held_worst": d.dd_held.min(), "vs_hold_mean": d.vs_hold.mean(), "vs_hold_med": d.vs_hold.median(),
                      "better_than_hold": (d.vs_hold > 0).mean(), "worst_giveup": d.vs_hold.min(), "best_save": d.vs_hold.max(),
                      "missed_up_med_when_sold": d.missed_up[d.exit_day < 252].median(), "acct_mean_pct": 100 * d.acct.mean(), "acct_min_pct": 100 * d.acct.min(), "size_med": d["size"].median()})
S = X.groupby(["period", "rule"]).apply(summ)
pd.set_option("display.width", 250)
print(S.round(3).to_string())
S.to_csv(os.path.join(outd, "exits_summary.csv"))
S2 = X.groupby(["period", "outcome", "rule"]).apply(lambda d: pd.Series({"n": len(d), "ret_med": d.ret.median(), "ret_mean": d.ret.mean(), "vs_hold_mean": d.vs_hold.mean()}))
print(S2.round(3).to_string()); S2.to_csv(os.path.join(outd, "exits_by_outcome.csv"))
S3 = X.groupby(["rule"]).apply(summ); print(S3.round(3).to_string()); S3.to_csv(os.path.join(outd, "exits_all.csv"))
