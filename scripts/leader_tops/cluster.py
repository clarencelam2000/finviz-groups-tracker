"""Do leaders that break in a crowd (many leaders breaking 15% in the same 2 weeks) top for good more often?
Usage: python3 -I cluster.py <episodes.csv> <rows.parquet> <out dir>

Copied unchanged into the repo 2026-12-24 (FINDINGS-AUDIT) from the quant-2 channel's leader-tops/code/.
Study doc: knowledge/leader-tops-2026-12.md."""
import sys, os, numpy as np, pandas as pd
epf, rows, outd = sys.argv[1:4]
EP = pd.read_csv(epf, parse_dates=["peak_date", "break_date"])
bi = EP.break_i.values
# breaks among all leaders in the 10 trading days up to and including this break (excluding itself)
cnt = np.array([((bi <= b) & (bi > b - 10)).sum() - 1 for b in bi])
EP["crowd10"] = cnt
pk = EP.peak_i.values
EP["peak_crowd10"] = np.array([((pk <= p + 5) & (pk >= p - 5)).sum() - 1 for p in pk])  # peaks within +-5 days (descriptive only: uses 5 future days)
df = pd.read_parquet(rows, columns=["ticker", "date", "n_leaders", "peer_med_rs", "dist_sma200_pct", "vol_v50", "ret_126", "spy_dist_sma50", "qqq_dist_sma50"]).drop_duplicates(["ticker", "date"])
E = EP.merge(df, left_on=["ticker", "break_date"], right_on=["ticker", "date"], how="left")
E["crowd_share"] = E.crowd10 / E.n_leaders.clip(lower=1)
C = E[E.outcome.isin(["final", "recovered"]) & (E.break_date >= "2017-12-01")].copy()
C["y"] = (C.outcome == "final").astype(float)
for part, P in (("2017-2021", C.break_date < "2022-01-01"), ("2022-2025", C.break_date >= "2022-01-01"), ("all", C.break_date > "1900")):
    X = C[P]
    b = pd.cut(X.crowd10, [-1, 2, 5, 10, 20, 999])
    print(part, "base", round(X.y.mean(), 3)); print(X.groupby(b).agg(n=("y", "size"), final=("y", "mean")).round(3).to_string())
    b2 = pd.qcut(X.crowd_share.rank(method="first"), 4, labels=False)
    print(X.groupby(b2).agg(n=("y", "size"), final=("y", "mean"), share_med=("crowd_share", "median")).round(3).to_string())
    # does crowding hold when the market itself is weak? split by QQQ vs its 50-day
    print(X.groupby([X.crowd10 >= 10, X.qqq_dist_sma50 < 0]).agg(n=("y", "size"), final=("y", "mean")).round(3).to_string())
E.to_csv(os.path.join(outd, "episodes_with_crowd.csv"), index=False)
O = E[E.outcome == "open"].sort_values("crowd10", ascending=False)
print(O[["ticker", "peak_date", "break_date", "crowd10", "trough_vs_peak", "run_gain"]].head(25).round(2).to_string())
