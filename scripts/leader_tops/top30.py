"""Recheck the break-day card on breaks of names that were on the app's Top 30 / Top 20 RS list (replica, as in the app's
studies: RS rating = theme_radar.rs_rating (weights 2,1,1,1 on 63/126/189/252, ranked over all names, 1-99); pre-filter
20-day $ volume >= $15M (stands in for the $2B floor), within 20% of the 52-week closing high, close above the 50-day SMA;
list = top N by RS score). Usage: python3 -I top30.py <panel dir> <episodes.csv> <break_card.csv> <out dir>

Copied unchanged into the repo 2026-12-24 (FINDINGS-AUDIT) from the quant-2 channel's leader-tops/code/.
Study doc: knowledge/leader-tops-2026-12.md."""
import sys, os, numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
pdir, epf, cardf, outd = sys.argv[1:5]
ld = lambda k: pd.read_parquet(os.path.join(pdir, f"{k}.parquet")).astype("float64")
C, V = ld("close"), ld("volume")
st = [c for c in C.columns if c not in ("SPY", "QQQ", "IWM")]
C, V = C[st], V[st]
score = sum(w * (C / C.shift(n) - 1) for n, w in zip((63, 126, 189, 252), (2, 1, 1, 1)))
rating = (score.rank(axis=1, pct=True) * 99).clip(lower=1).round()
pre = ((C * V).rolling(20).mean() >= 15e6) & (C >= 0.80 * C.rolling(252, min_periods=200).max()) & (C > C.rolling(50).mean())
s = score.where(pre)
rk = s.rank(axis=1, ascending=False)
on30 = (rk <= 30).shift(1, fill_value=False)  # the app uses the prior day's RS
on20 = (rk <= 20).shift(1, fill_value=False)
EP = pd.read_csv(epf, parse_dates=["peak_date", "break_date"])
B = pd.read_csv(cardf, parse_dates=["peak_date", "break_date"])
w30 = on30.astype(float).rolling(22, min_periods=1).max().values
w20 = on20.astype(float).rolling(22, min_periods=1).max().values
col = {t: i for i, t in enumerate(st)}
EP["on_top30"] = [w30[p, col[t]] > 0 for p, t in zip(EP.peak_i, EP.ticker)]
EP["on_top20"] = [w20[p, col[t]] > 0 for p, t in zip(EP.peak_i, EP.ticker)]
EP["app_rs_at_break"] = [rating.values[b, col[t]] for b, t in zip(EP.break_i, EP.ticker)]
B = B.merge(EP[["ticker", "break_date", "on_top30", "on_top20", "app_rs_at_break"]], on=["ticker", "break_date"])
B.to_csv(os.path.join(outd, "break_card_top30.csv"), index=False)
print("breaks since Dec 2017:", len(B), "on Top 30 within 21d of peak:", int(B.on_top30.sum()), "Top 20:", int(B.on_top20.sum()))
FL = {"thin cushion": B.dist_sma200_pct <= 0.10, "faded 6-mo trend": B.ret_126 < 0.30, "heavy break": B.vol_v50 >= 2.0, "weak group": B.peer_med_rs < 75}
for lst in ("on_top30", "on_top20"):
    for part, m in (("2017-20", B.break_date < "2021-01-01"), ("2022-25", B.break_date >= "2022-01-01")):
        X = B[m & B[lst] & B.outcome.isin(["final", "recovered"])]
        y = X.outcome == "final"
        g = X.groupby(np.minimum(X.card, 3)).apply(lambda d: pd.Series({"n": len(d), "final": (d.outcome == "final").mean()}))
        print(f"{lst} {part}: n {len(X)} base {y.mean():.3f} card AUC {roc_auc_score(y, X.card):.3f}")
        print("   ", g.round(3).to_dict())
        for k, f in FL.items():
            f = f[X.index]
            print(f"    {k}: on {int(f.sum())} final {y[f].mean():.3f} | off {y[~f].mean():.3f}")
# app RS rating at the break vs outcome
X = B[B.on_top30 & B.outcome.isin(["final", "recovered"])]
print(X.groupby(pd.cut(X.app_rs_at_break, [0, 80, 90, 95, 99])).apply(lambda d: pd.Series({"n": len(d), "final": (d.outcome == "final").mean()})).round(3).to_string())
