"""Group / theme features from the app's own Finviz industry and theme member lists (data/themes/*.json in the repo,
current membership, so membership is hindsight), plus correlation-peer break counts.
Tests: (1) at the break, final vs pullback; (2) on leader-days, does the group rolling over while the stock is near highs
warn of a -20% drop first or a top-from-here. Usage: python3 -I groups.py <panel dir> <repo data/themes dir> <rows.parquet> <episodes.csv> <out dir>

Copied unchanged into the repo 2026-12-24 (FINDINGS-AUDIT) from the quant-2 channel's leader-tops/code/.
The original run used data/themes/*_members.json as of 2026-12-18; later commits change the lists, so pin that date
(git show <commit>:data/themes/industry_members.json) to reproduce exactly. Study doc: knowledge/leader-tops-2026-12.md."""
import sys, os, json
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
pdir, tdir, rowsf, epf, outd = sys.argv[1:6]
ld = lambda k: pd.read_parquet(os.path.join(pdir, f"{k}.parquet")).astype("float64")
C, V = ld("close"), ld("volume")
spy = C["SPY"]
st = [c for c in C.columns if c not in ("SPY", "QQQ", "IWM")]
C, V = C[st], V[st]
N, idx = len(C), C.index
EP = pd.read_csv(epf, parse_dates=["peak_date", "break_date"])
ema = lambda p, n: p.ewm(span=n, adjust=False, min_periods=n).mean()
sma = lambda p, n: p.rolling(n, min_periods=n).mean()
# his app's RS rating formula (theme_radar.rs_score: weights 2,1,1,1 on 63/126/189/252) ranked over this universe
rs_score = sum(w * (C / C.shift(n) - 1) for n, w in zip((63, 126, 189, 252), (2, 1, 1, 1)))
rs = (rs_score.rank(axis=1, pct=True) * 99).clip(lower=1)
below50 = (C < sma(C, 50)).astype(float).where(C.notna())
below21 = (C < ema(C, 21)).astype(float).where(C.notna())
off15 = (C / C.rolling(63, min_periods=20).max() <= 0.85).astype(float).where(C.notna())
ext200 = C / sma(C, 200) - 1
brk = pd.DataFrame(0.0, index=idx, columns=st)
for t, b in zip(EP.ticker, EP.break_i):
    brk.iat[b, st.index(t)] = 1.0
brk10 = brk.rolling(10, min_periods=1).sum().clip(upper=1)
brk20 = brk.rolling(20, min_periods=1).sum().clip(upper=1)
D1 = C.pct_change(fill_method=None)

def groups(kind):
    d = json.load(open(os.path.join(tdir, f"{kind}_members.json")))[{"industry": "industries", "theme": "themes"}[kind]]
    mem = {g: [m for m in (v["members"] if isinstance(v, dict) else v) if m in st] for g, v in d.items()}
    return {g: m for g, m in mem.items() if len(m) >= 5}

out = {}
for kind in ("industry", "theme"):
    G = groups(kind)
    names = list(G)
    M = np.zeros((len(st), len(names)))
    for j, g in enumerate(names):
        for m in G[g]:
            M[st.index(m), j] = 1
    def share(X, M=M, names=names):
        v = np.nan_to_num(X.values); ok = (~np.isnan(X.values)).astype(float)
        return pd.DataFrame((v @ M) / np.maximum(ok @ M, 1), index=idx, columns=names)
    gb50, gb21, goff, gbrk10, gbrk20 = share(below50), share(below21), share(off15), share(brk10 * C.notna()), share(brk20 * C.notna())
    grs = pd.DataFrame({g: rs[G[g]].median(axis=1) for g in names})
    gext = pd.DataFrame({g: ext200[G[g]].median(axis=1) for g in names})
    gidx = pd.DataFrame({g: (1 + D1[G[g]].median(axis=1).fillna(0)).cumprod() for g in names})  # like the radar's basket idx
    feats = {"b50": gb50, "b21": gb21, "off15": goff, "brk10": gbrk10, "brk20": gbrk20, "rs": grs, "rs_chg21": grs - grs.shift(21),
             "ext200": gext, "idx_d21": gidx / ema(gidx, 21) - 1, "idx_d50": gidx / sma(gidx, 50) - 1, "idx_dd63": gidx / gidx.rolling(63).max() - 1,
             "idx_ret21": gidx / gidx.shift(21) - 1, "rsrank": (gidx / gidx.shift(63)).rank(axis=1, pct=True), "b50_chg10": gb50 - gb50.shift(10)}
    # per stock: average over its groups (industry: usually one)
    tg = {t: [names.index(g) for g in names if t in G[g]] for t in st}
    out[kind] = (feats, tg)
    print(kind, len(names), "groups; stocks covered", sum(1 for t in st if tg[t]))

def stock_feats(pairs):
    """pairs: list of (date_i, ticker) -> DataFrame of group features (industry_*, theme_*)."""
    recs = []
    for di, t in pairs:
        r = {}
        for kind, (feats, tg) in out.items():
            gi = tg.get(t, [])
            for k, P in feats.items():
                r[f"{kind}_{k}"] = float(np.nanmean(P.values[di, gi])) if gi else np.nan
        recs.append(r)
    return pd.DataFrame(recs)

# ---- (1) at the break ----
E = EP[(EP.break_date >= "2017-12-01")].copy().reset_index(drop=True)
GF = stock_feats(list(zip(E.break_i, E.ticker)))
E = pd.concat([E, GF], axis=1)
# own-break excluded from break shares: subtract the stock itself from its group share where possible
rows = pd.read_parquet(rowsf, columns=["ticker", "date", "dist_sma200_pct", "ret_126", "vol_v50", "peer_med_rs", "rs_pct"]).drop_duplicates(["ticker", "date"])
E = E.merge(rows, left_on=["ticker", "break_date"], right_on=["ticker", "date"], how="left")
E.to_csv(os.path.join(outd, "groups_at_break.csv"), index=False)
Cc = E[E.outcome.isin(["final", "recovered"])].copy(); Cc["y"] = (Cc.outcome == "final").astype(int)
def auc(y, x):
    m = np.isfinite(x)
    return roc_auc_score(y[m], x[m]) if m.sum() > 60 and len(set(y[m])) > 1 else np.nan
res = []
for f in GF.columns:
    a = auc(Cc.y.values[Cc.break_date < "2021-01-01"], Cc[f].values[Cc.break_date < "2021-01-01"])
    b = auc(Cc.y.values[Cc.break_date >= "2022-01-01"], Cc[f].values[Cc.break_date >= "2022-01-01"])
    res.append({"feature": f, "auc_2017_20": a, "auc_2022_25": b, "coverage": float(Cc[f].notna().mean()),
                "med_final": Cc.loc[Cc.y == 1, f].median(), "med_pullback": Cc.loc[Cc.y == 0, f].median()})
RG = pd.DataFrame(res); RG["stable"] = np.where(np.sign(RG.auc_2017_20 - .5) == np.sign(RG.auc_2022_25 - .5), np.minimum((RG.auc_2017_20 - .5).abs(), (RG.auc_2022_25 - .5).abs()), 0)
RG = RG.sort_values("stable", ascending=False); RG.to_csv(os.path.join(outd, "groups_break_univariate.csv"), index=False)
pd.set_option("display.width", 220)
print("BREAK: final vs pullback, group features"); print(RG.round(3).head(28).to_string())
# extended-stock subset (the MU/SNDK miss): stock 80%+ above its 200-day at the break
X = Cc[Cc.dist_sma200_pct >= 0.8]
print("extended breaks (>=80% above 200d):", len(X), "final rate", round(X.y.mean(), 3))
for f in ["industry_brk10", "industry_b50", "industry_off15", "theme_brk10", "theme_b50", "industry_rs_chg21", "industry_idx_dd63", "theme_idx_dd63", "industry_ext200"]:
    q = X[f].median()
    hi, lo = X[X[f] > q], X[X[f] <= q]
    print(f"  {f}: above median {q:.3f}: final {hi.y.mean():.3f} (n {len(hi)}) | at/below: {lo.y.mean():.3f} (n {len(lo)}); by half:",
          [(p, round(Y[Y[f] > q].y.mean(), 3), round(Y[Y[f] <= q].y.mean(), 3), len(Y)) for p, Y in (("17-20", X[X.break_date < "2021"]), ("22-25", X[X.break_date >= "2022"]))])

# ---- (2) leader-days: group rolling over while the stock is near its high ----
R = pd.read_parquet(rowsf, columns=["ticker", "date", "is_leader", "step_row", "avail", "dist_high252", "y_dd20_first", "fmaxgain126", "fmaxdd126", "xr63"]).drop_duplicates(["ticker", "date"])
R = R[R.is_leader & R.step_row & R.avail & (R.date >= "2017-12-01")].reset_index(drop=True)
di = idx.get_indexer(R.date)
GL = stock_feats(list(zip(di, R.ticker)))
R = pd.concat([R, GL], axis=1)
R["y_top_here"] = ((R.fmaxgain126 < 0.05) & (R.fmaxdd126 <= -0.25)).astype(int)
R.to_parquet(os.path.join(outd, "groups_leader_days.parquet"))
res = []
for f in GL.columns:
    r = {"feature": f}
    for y in ("y_dd20_first", "y_top_here"):
        for p, m in (("a", R.date < "2021-07-01"), ("b", R.date >= "2022-01-01")):
            r[f"{y}_{p}"] = auc(R[y].values[m], R[f].values[m])
    res.append(r)
RL = pd.DataFrame(res); print("LEADER-DAYS: AUC by half"); print(RL.round(3).to_string())
RL.to_csv(os.path.join(outd, "groups_leaderday_univariate.csv"), index=False)
# divergence: stock within 5% of its high while its industry basket is under its 21EMA / 10%+ off its 63d high
nh = R.dist_high252 >= -0.05
for name, fl in (("industry basket under its 21EMA", R.industry_idx_d21 < 0), ("industry basket 10%+ off its 63-day high", R.industry_idx_dd63 <= -0.10),
                 ("half the industry under its 50-day", R.industry_b50 >= 0.5), ("a quarter of the industry broke 15% in 20 days", R.industry_brk20 >= 0.25),
                 ("theme basket under its 21EMA", R.theme_idx_d21 < 0), ("industry RS down 10+ in 21 days", R.industry_rs_chg21 <= -10)):
    for p, m in (("2017-21", R.date < "2022-01-01"), ("2022-26", R.date >= "2022-01-01")):
        A_ = R[m & nh]
        on = fl[m & nh].fillna(False)
        print(f"near-high leader + {name} [{p}]: n_on {int(on.sum())}  dd20_first {A_.y_dd20_first[on].mean():.3f} vs {A_.y_dd20_first[~on].mean():.3f}  top_here {A_.y_top_here[on].mean():.3f} vs {A_.y_top_here[~on].mean():.3f}  xr63 {A_.xr63[on].median():.3f} vs {A_.xr63[~on].median():.3f}")
# cases
cs = E[E.ticker.isin(["MU", "SNDK", "DELL", "HPE", "ANF", "NVDA", "SMCI", "WDC", "STX"]) & (E.break_date >= "2021-01-01")]
print(cs[["ticker", "peak_date", "break_date", "outcome", "industry_brk10", "industry_b50", "industry_off15", "industry_rs_chg21", "industry_idx_dd63", "theme_brk10", "theme_b50"]].round(2).to_string())
