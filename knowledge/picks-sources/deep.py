"""Follow-up cuts for PICKS-SOURCES (owner Qs 2026-12-16): regimes, top-N sizes, RS line by regime, themes."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/finviz-groups-tracker/scripts")
import analyze_picks_sources as aps
from theme_radar import fetch_one, load_baskets, trend_template
from analyze_radar_tails import ohlc_from_chart
from analyze_radar_stages import load_bars, r_stats
from price_history import yahoo_symbol

CACHE = Path("/tmp/claude-0/s/157379002292/scratchpad/bars10y")
OUT = Path("/tmp/claude-0/s/157379002292/scratchpad")
b = load_baskets(); ind = b["industry"]; thm = b.get("theme", {})
syms = sorted({yahoo_symbol(t) for kind in b.values() for v in kind.values() for t in v})
F = load_bars(CACHE, syms, "10y"); C = F["close"]
mem = {g: [c for c in dict.fromkeys(yahoo_symbol(t) for t in v) if c in C.columns] for g, v in ind.items()}
mem = {g: c for g, c in mem.items() if len(c) >= aps.MIN_GROUP_NAMES}
mem_of = {s: g for g, ss in mem.items() for s in ss}
def bench(sym):
    x = ohlc_from_chart(fetch_one(sym, rng="10y", cache_dir=CACHE) or {})
    return None if x is None else x["close"].reindex(C.index).ffill()
spy, qqq = bench("SPY"), bench("QQQ")
sel = aps.proxy_selection(aps.basket_returns(C, mem))
S, A = aps.build_sets(F, mem_of, sel, spy)
gate = S["base"]
s50 = C.rolling(50, min_periods=50).mean()
dv = (C * F["volume"]).rolling(20, min_periods=20).mean() / 1e6
tt = trend_template(C)
pre = ((C > s50) & (dv >= aps.MIN_DOLLAR_VOL_M) & (tt["h52"] >= -aps.NEAR_HIGH_PCT)).shift(1, fill_value=False).astype(bool)
rs_lag = tt["rs"].shift(1)
for n in (10, 50, 75, 100, 150):
    S[f"live_rs_top{n}"] = (aps.top_n_per_row(rs_lag, pre, n) & gate).fillna(False)
# rank bands of the lagged RS list (incremental slices)
rk = rs_lag.where(pre).rank(axis=1, ascending=False, method="first")
for lo, hi in ((21, 30), (31, 50), (51, 100), (101, 150)):
    S[f"live_rank_{lo}_{hi}"] = ((rk >= lo) & (rk <= hi) & gate).fillna(False)
in_sel = S["picks"] | ~(S["outside"] | S["picks"])  # placeholder not used
S["live_top20_in_groups"] = S["live_rs_top20"] & S["picks"]
S["live_top20_out_groups"] = S["live_rs_top20"] & S["outside"]
# themes: top 5 theme baskets by 1M median-member return (prior session), their gated members
tmem = {t: [c for c in dict.fromkeys(yahoo_symbol(x) for x in v) if c in C.columns] for t, v in thm.items()}
tmem = {t: c for t, c in tmem.items() if len(c) >= aps.MIN_GROUP_NAMES}
if tmem:
    TR = aps.basket_returns(C, tmem)["m"]
    top_t = TR.rank(axis=1, ascending=False, method="first") <= 5
    in_t = pd.DataFrame(False, index=C.index, columns=C.columns)
    for t, cs in tmem.items():
        in_t[cs] = in_t[cs].values | top_t[t].values[:, None]
    S["theme_top5"] = gate & in_t
    S["theme_top5_rs_top20"] = aps.top_n_per_row(tt["rs"], gate & in_t, 20) & gate
S = {k: v.fillna(False).astype(bool) for k, v in S.items()}
tp = OUT / "trades_deep.pkl"
if tp.exists():
    T = pd.read_pickle(tp)
    missing = [k for k in S if k not in T.columns]
    if missing:
        T = aps.build_trades(F, S, A, aps.WARMUP); T.to_pickle(tp)
else:
    T = aps.build_trades(F, S, A, aps.WARMUP); T.to_pickle(tp)
print("trades", len(T), flush=True)
dates = C.index
T["date"] = dates[T["j"].to_numpy()]
T["year"] = T["date"].dt.year
T["ym"] = T["date"].dt.to_period("M").astype(str)
pj = T["j"].to_numpy() - 1

def regimes(x, tag):
    e21 = x.ewm(span=21, adjust=False).mean(); m50 = x.rolling(50).mean(); m150 = x.rolling(150).mean(); m200 = x.rolling(200).mean()
    up200 = m200 > m200.shift(20)
    st2 = (x > m50) & (m50 > m150) & (m150 > m200) & up200
    st4 = (x < m50) & (m50 < m150) & (m150 < m200) & ~up200
    dd = x / x.rolling(252, min_periods=60).max() - 1
    corr = dd.rolling(60).min() <= -0.08
    turn = corr & (x > e21) & (e21 > e21.shift(5))
    return {f"{tag}>200": x > m200, f"{tag}>21e": x > e21, f"{tag}>50": x > m50,
            f"{tag}_stage2": st2, f"{tag}_stage4": st4, f"{tag}_stage_other": ~st2 & ~st4,
            f"{tag}_rebound_after_8pct": turn, f"{tag}_in_correction_below21e": corr & (x <= e21)}
REG = {**regimes(spy, "SPY"), **regimes(qqq, "QQQ")}
SETS = ["base", "picks", "leaders", "live_rs_top10", "live_rs_top20", "live_rs_top30", "live_rs_top50",
        "live_rs_top75", "live_rs_top100", "live_rs_top150", "live_rank_21_30", "live_rank_31_50",
        "live_rank_51_100", "live_rank_101_150", "live_top20_in_groups", "live_top20_out_groups",
        "rsl", "rsl_before_price", "rsl_out", "theme_top5", "theme_top5_rs_top20", "picks_tt_weak", "picks_rs_low"]
SETS = [s for s in SETS if s in T.columns]
R = "r_sma50"
def st(m):
    r = T.loc[m, R].to_numpy(); r = r[~np.isnan(r)]
    if len(r) < 30: return None
    return {"n": int(len(r)), "exp": round(float(r.mean()), 3), "ge10": round(float((r >= 10).mean() * 100), 2),
            "win": round(float((r > 0).mean() * 100), 1)}
out = {"overall": {s: st(T[s].to_numpy()) for s in SETS}}
# also ema21 exit overall
out["overall_ema21"] = {s: (lambda r: {"n": int(len(r)), "exp": round(float(np.nanmean(r)), 3)})(T.loc[T[s], "r_ema21"].to_numpy()) for s in SETS}
out["regime"] = {}
for rn, flag in REG.items():
    f = flag.to_numpy()[pj].astype(bool)
    out["regime"][rn] = {"share_of_trades": round(float(f.mean() * 100), 1),
                         **{s: st(T[s].to_numpy() & f) for s in SETS}}
# by year
out["year"] = {s: {int(y): st((T[s] & (T["year"] == y)).to_numpy()) for y in sorted(T["year"].unique())} for s in SETS}
# by month: per set, mean R per month and diff vs base
mon = {}
for s in ["base", "picks", "live_rs_top20", "live_rs_top50", "rsl", "rsl_before_price"]:
    g = T[T[s]].groupby("ym")[R].agg(["mean", "size"])
    mon[s] = g
mt = pd.DataFrame({s: mon[s]["mean"] for s in mon})
mt["n_top20"] = mon["live_rs_top20"]["size"]
mt.to_csv(OUT / "monthly.csv")
d = (mt["live_rs_top20"] - mt["base"]).dropna()
w = mt["n_top20"].reindex(d.index)
out["monthly_summary"] = {"months": int(len(d)), "months_top20_beats_base": int((d > 0).sum()),
                          "months_with_20plus_trades": int((w >= 20).sum()),
                          "beats_base_when_20plus": int((d[w >= 20] > 0).sum()),
                          "median_diff": round(float(d.median()), 3),
                          "top5_months_contrib_share": None}
# concentration: share of top20 total R from best 5 months
tot = (mon["live_rs_top20"]["mean"] * mon["live_rs_top20"]["size"])
out["monthly_summary"]["total_R"] = round(float(tot.sum()), 1)
out["monthly_summary"]["best5_months"] = {k: round(float(v), 1) for k, v in tot.nlargest(5).items()}
out["monthly_summary"]["worst5_months"] = {k: round(float(v), 1) for k, v in tot.nsmallest(5).items()}
out["monthly_summary"]["total_R_ex_best5"] = round(float(tot.sum() - tot.nlargest(5).sum()), 1)
# rsl in combined uptrend / rebound regimes
combo = {"SPY>50 & QQQ>50": REG["SPY>50"] & REG["QQQ>50"], "SPY stage2": REG["SPY_stage2"],
         "SPY rebound": REG["SPY_rebound_after_8pct"], "QQQ rebound": REG["QQQ_rebound_after_8pct"],
         "SPY<50": ~REG["SPY>50"]}
out["rsl_by_regime"] = {}
for cn, flag in combo.items():
    f = flag.to_numpy()[pj].astype(bool)
    out["rsl_by_regime"][cn] = {s: st(T[s].to_numpy() & f) for s in ["base", "picks", "rsl", "rsl_before_price", "rsl_out", "live_rs_top20"]}
# rsl & top20 overlap
out["overlap"] = {"rsl_and_top20": int((T["rsl"] & T["live_rs_top20"]).sum()), "top20": int(T["live_rs_top20"].sum()),
                  "rsl": int(T["rsl"].sum()), "rsl_and_top20_stat": st((T["rsl"] & T["live_rs_top20"]).to_numpy()),
                  "rslp_and_top20_stat": st((T["rsl_before_price"] & T["live_rs_top20"]).to_numpy()),
                  "rsl_not_top20_stat": st((T["rsl"] & ~T["live_rs_top20"]).to_numpy())}
out["set_size_median"] = {s: float(S[s].iloc[aps.WARMUP:].sum(axis=1).median()) for s in SETS if s in S}
(OUT / "deep.json").write_text(json.dumps(out, indent=1, default=str))
print("done")
