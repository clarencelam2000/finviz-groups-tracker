"""Build RS ranks, leader flags, labels and 300+ features; extract rows for recent leaders.
Usage: python3 -I features.py <panel dir> <out parquet>
Every feature at date t uses only bars up to and including t. Labels use bars after t only.

Copied unchanged into the repo 2026-12-24 (FINDINGS-AUDIT) from the quant-2 channel's leader-tops/code/features.py.
Study doc: knowledge/leader-tops-2026-12.md.
"""
import sys, os, time
import numpy as np, pandas as pd

pdir, outp = sys.argv[1], sys.argv[2]
T0 = time.time()
ld = lambda k: pd.read_parquet(os.path.join(pdir, f"{k}.parquet")).astype("float64")
C, H, L, O, V = ld("close"), ld("high"), ld("low"), ld("open"), ld("volume")
etfs = open(os.path.join(pdir, "etfs.txt")).read().split()
spy, qqq = C["SPY"], C["QQQ"]
stocks = [c for c in C.columns if c not in etfs]
C, H, L, O, V = (x[stocks] for x in (C, H, L, O, V))
# mask bad prints
bad = (C <= 0) | (H < L)
for x in (C, H, L, O):
    x[bad] = np.nan
idx = C.index
N = len(idx)
print("panels", C.shape, round(time.time() - T0, 1))

ema = lambda p, n: p.ewm(span=n, adjust=False, min_periods=n).mean()
sma = lambda p, n: p.rolling(n, min_periods=n).mean()
rsum = lambda b, n: b.astype(float).rolling(n, min_periods=1).sum()
Cp = C.shift(1)
TR = pd.DataFrame(np.fmax(np.fmax((H - L).values, (H - Cp).abs().values), (L - Cp).abs().values), index=idx, columns=C.columns)
ATR = TR.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
ret = lambda n: C / C.shift(n) - 1
D1 = C.pct_change(fill_method=None)


def days_since(b):
    """trading days since b was last True (inclusive: 0 if today)."""
    pos = pd.DataFrame(np.where(b.values, np.arange(N)[:, None], np.nan), index=b.index, columns=b.columns).ffill()
    return np.arange(N)[:, None] - pos


def rsi(p, n):
    d = p.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def stochpos(x, n):
    lo, hi = x.rolling(n, min_periods=n // 2).min(), x.rolling(n, min_periods=n // 2).max()
    return (x - lo) / (hi - lo).replace(0, np.nan)


# ---------- RS rank (my choice: IBD-style weights) ----------
rs_raw = 0.4 * ret(63) + 0.2 * ret(126) + 0.2 * ret(189) + 0.2 * ret(252)
dvol50 = sma(C * V, 50)
elig = (dvol50 >= 5e6) & C.notna()  # no price floor: adjusted prices leak future splits
rs_pct = rs_raw.where(elig).rank(axis=1, pct=True) * 100
h252 = H.rolling(252, min_periods=200).max()
leader = (rs_pct >= 95) & (dvol50 >= 20e6) & (C >= 0.85 * h252)
recent_leader = (leader.astype(float).rolling(63, min_periods=1).max() > 0)
print("rs done", round(time.time() - T0, 1))

# ---------- labels (forward only) ----------
def fwd_max(p, n):  # max over t+1..t+n
    return p[::-1].rolling(n, min_periods=1).max()[::-1].shift(-1)

def fwd_min(p, n):
    return p[::-1].rolling(n, min_periods=1).min()[::-1].shift(-1)

lab = {}
fh126, fl126 = fwd_max(H, 126), fwd_min(L, 126)
lab["y_top126"] = ((fh126 < 1.02 * h252) & (fl126 <= 0.75 * h252)).astype(float)
fh63, fl63 = fwd_max(H, 63), fwd_min(L, 63)
lab["y_top63"] = ((fh63 < 1.02 * h252) & (fl63 <= 0.80 * h252)).astype(float)
# path: -20% from close before +20% from close within 126d
dn_hit = pd.DataFrame(np.nan, index=idx, columns=C.columns)
Cv, Hv, Lv = C.values, H.values, L.values
first_dn = np.full(Cv.shape, np.nan); first_up = np.full(Cv.shape, np.nan)
for k in range(1, 127):
    Ls = np.roll(Lv, -k, axis=0); Hs = np.roll(Hv, -k, axis=0)
    Ls[-k:] = np.nan; Hs[-k:] = np.nan
    hitd = (Ls <= 0.8 * Cv) & np.isnan(first_dn); first_dn[hitd] = k
    hitu = (Hs >= 1.2 * Cv) & np.isnan(first_up); first_up[hitu] = k
fd = np.where(np.isnan(first_dn), 999, first_dn); fu = np.where(np.isnan(first_up), 999, first_up)
lab["y_dd20_first"] = pd.DataFrame(np.where(fd < fu, 1.0, 0.0), index=idx, columns=C.columns)
lab["d_to_dd20"] = pd.DataFrame(np.where(fd < 999, fd, np.nan), index=idx, columns=C.columns)
lab["y_rs_lost63"] = (rs_pct.shift(-63) < 70).astype(float).where(rs_pct.shift(-63).notna())
lab["y_rs_lost126"] = (rs_pct.shift(-126) < 70).astype(float).where(rs_pct.shift(-126).notna())
for n in (21, 63, 126):
    lab[f"xr{n}"] = (C.shift(-n) / C - 1).sub(spy.shift(-n) / spy - 1, axis=0)
lab["fmaxgain126"] = fh126 / C - 1
lab["fmaxdd126"] = fl126 / C - 1
lab["h252"] = h252
# label availability: need 126 forward bars
avail = pd.Series(np.arange(N) < N - 126, index=idx)
print("labels done", round(time.time() - T0, 1))

# ---------- rows to extract ----------
step = (np.arange(N) % 5 == 0)
cases = [t for t in ["DELL", "HPE", "SNDK", "MU", "ANF", "NVDA", "SMCI", "PLTR", "CELH", "TSLA", "AVGO", "VST", "APP", "HOOD", "CVNA"] if t in C.columns]
casecol = np.isin(C.columns, cases)
# ---------- leader episodes: peak -> first close 15% below peak (the "break") ----------
ldr21 = leader.astype(float).rolling(22, min_periods=1).max().values > 0
Cv_, eps = C.values, []
for j, tk in enumerate(C.columns):
    c = Cv_[:, j]; pv, pi, armed = -1.0, -1, True
    for t in range(N):
        x = c[t]
        if not np.isfinite(x):
            continue
        if x > pv:
            pv, pi, armed = x, t, True
            continue
        if armed and x <= 0.85 * pv and ldr21[pi, j] and t - pi <= 252:
            armed = False
            fut = c[t + 1:t + 253]
            nh = np.where(fut > pv)[0]
            nh_k = int(nh[0]) + 1 if len(nh) else None
            seg = c[t:t + 1 + nh_k - 1] if nh_k else c[t:t + 253]  # break close through the bar before the new high
            trough = np.nanmin(seg) / pv if len(seg) else np.nan
            if N - 1 - t < 252:  # less than a full year after the break: not judged (a quick recovery would bias the recent sample)
                outc = "open"
            elif nh_k is not None and trough > 0.70:
                outc = "recovered"
            elif nh_k is None and trough <= 0.65:
                outc = "final"
            else:
                outc = "mixed"
            lo = np.nanmin(c[max(0, pi - 252):pi + 1])
            eps.append({"ticker": tk, "peak_i": pi, "break_i": t, "peak_date": idx[pi], "break_date": idx[t], "peak_close": pv,
                        "days_peak_to_break": t - pi, "outcome": outc, "trough_vs_peak": trough,
                        "days_break_to_newhigh": nh_k, "run_gain": pv / lo - 1})
EP = pd.DataFrame(eps)
EP.to_csv(os.path.join(os.path.dirname(outp), "episodes.csv"), index=False)
print("episodes", len(EP), EP.outcome.value_counts().to_dict())
evmask = np.zeros(C.shape, bool)
evmask[EP.peak_i.values, [C.columns.get_loc(t) for t in EP.ticker]] = True
evmask[EP.break_i.values, [C.columns.get_loc(t) for t in EP.ticker]] = True
rowmask = (recent_leader.values & (C.index.year.values >= 2017)[:, None] & (step[:, None] | casecol[None, :])) | (evmask & (C.index.year.values >= 2017)[:, None])
ri, ci = np.where(rowmask)
print("rows", len(ri))
F = {}


def put(name, panel):
    a = panel.values if hasattr(panel, "values") else panel
    if a.ndim == 1:
        F[name] = a[ri].astype("float32")
    else:
        F[name] = a[ri, ci].astype("float32")


# ===== features =====
for n in (1, 2, 3, 5, 10, 15, 21, 42, 63, 126, 189, 252):
    put(f"ret_{n}", ret(n))
MA = {"ema9": ema(C, 9), "ema10": ema(C, 10), "ema21": ema(C, 21), "sma50": sma(C, 50), "sma100": sma(C, 100),
      "sma150": sma(C, 150), "sma200": sma(C, 200)}
for k, m in MA.items():
    put(f"dist_{k}_pct", C / m - 1)
    put(f"dist_{k}_atr", (C - m) / ATR)
for k in ("ema9", "ema21", "sma50", "sma200"):
    for n in (5, 10, 21):
        put(f"slope_{k}_{n}", MA[k] / MA[k].shift(n) - 1)
put("stack_9_21", (MA["ema9"] > MA["ema21"]).astype(float))
put("stack_21_50", (MA["ema21"] > MA["sma50"]).astype(float))
put("stack_50_200", (MA["sma50"] > MA["sma200"]).astype(float))
put("stack_full", ((MA["ema9"] > MA["ema21"]) & (MA["ema21"] > MA["sma50"]) & (MA["sma50"] > MA["sma200"])).astype(float))
put("gap_21_50_pct", MA["ema21"] / MA["sma50"] - 1)
put("gap_50_200_pct", MA["sma50"] / MA["sma200"] - 1)
for k in ("ema10", "ema21", "sma50"):
    b = C < MA[k]
    for n in (5, 10, 21):
        put(f"below_{k}_n{n}", rsum(b, n))
    put(f"dsince_below_{k}", days_since(b))
    put(f"dsince_above_{k}", days_since(~b))
put("dsince_below_sma200", days_since(C < MA["sma200"]))
# crossing events
put("first_close_below_ema21_after20", ((C < MA["ema21"]) & (days_since(C < MA["ema21"]).shift(1) >= 20)).astype(float))
put("first_close_below_sma50_after40", ((C < MA["sma50"]) & (days_since(C < MA["sma50"]).shift(1) >= 40)).astype(float))
put("ema21_cross_below_50_n10", rsum((MA["ema21"] < MA["sma50"]) & (MA["ema21"].shift(1) >= MA["sma50"].shift(1)), 10))
print("ma done", round(time.time() - T0, 1))
# volatility
put("atr14_pct", ATR / C)
ATR5 = TR.rolling(5).mean(); ATR50 = TR.rolling(50).mean()
put("atr5_atr50", ATR5 / ATR50)
put("atr14_atr63", ATR / TR.rolling(63).mean())
for n in (10, 21, 63, 126):
    put(f"rv{n}", D1.rolling(n).std() * np.sqrt(252))
put("rv10_rv63", D1.rolling(10).std() / D1.rolling(63).std())
put("rv21_rv126", D1.rolling(21).std() / D1.rolling(126).std())
dn_sd = D1.where(D1 < 0, 0).rolling(21).std(); up_sd = D1.where(D1 > 0, 0).rolling(21).std()
put("downvol_upvol_21", dn_sd / up_sd)
dn_sd63 = D1.where(D1 < 0, 0).rolling(63).std(); up_sd63 = D1.where(D1 > 0, 0).rolling(63).std()
put("downvol_upvol_63", dn_sd63 / up_sd63)
put("range5_range63", (H - L).rolling(5).mean() / (H - L).rolling(63).mean())
sd20 = C.rolling(20).std(); m20 = sma(C, 20)
bbw = 4 * sd20 / m20
put("bbwidth20", bbw)
put("bbwidth20_pos252", stochpos(bbw, 252))
put("above_bb_upper_n21", rsum(C > m20 + 2 * sd20, 21))
put("above_bb_upper_n5", rsum(C > m20 + 2 * sd20, 5))
put("below_bb_lower_n10", rsum(C < m20 - 2 * sd20, 10))
kel = MA["ema21"] + 2 * ATR
put("above_keltner_n10", rsum(C > kel, 10))
put("skew63", D1.rolling(63).skew())
put("kurt63", D1.rolling(63).kurt())
put("maxdd_in_63", (C / C.rolling(63).max() - 1).rolling(63).min())
print("vol done", round(time.time() - T0, 1))
# volume
v50 = sma(V, 50)
put("vol_v50", V / v50)
for n in (5, 10, 21):
    put(f"v{n}_v50", sma(V, n) / v50)
put("v50_v200", v50 / sma(V, 200))
put("v21_v63", sma(V, 21) / sma(V, 63))
up = D1 > 0; dn = D1 < 0
for n in (10, 21, 50):
    put(f"updown_vol_{n}", (V.where(up, 0)).rolling(n).sum() / (V.where(dn, 0)).rolling(n).sum().replace(0, np.nan))
dist_day = (D1 <= -0.002) & (V > V.shift(1))
heavy_dist = (D1 <= -0.01) & (V > 1.5 * v50)
acc_day = (D1 >= 0.01) & (V > 1.5 * v50)
for n in (10, 25, 50):
    put(f"distdays_{n}", rsum(dist_day, n))
    put(f"heavydist_{n}", rsum(heavy_dist, n))
    put(f"accdays_{n}", rsum(acc_day, n))
    put(f"acc_minus_heavydist_{n}", rsum(acc_day, n) - rsum(heavy_dist, n))
vmax252 = V.rolling(252, min_periods=150).max()
topv = V >= vmax252
put("dsince_maxvol252", days_since(topv))
put("maxvol252_was_down", (D1.where(topv).ffill(limit=252) < 0).astype(float))
vmax21_dn = V.where(dn).rolling(21, min_periods=1).max() / v50
vmax21_up = V.where(up).rolling(21, min_periods=1).max() / v50
put("maxdnvol21_v50", vmax21_dn)
put("maxupvol21_v50", vmax21_up)
put("maxdn_minus_maxup_vol21", vmax21_dn - vmax21_up)
obv = (np.sign(D1.fillna(0)) * V).cumsum()
put("obv_pos252", stochpos(obv, 252))
put("obv_pos63", stochpos(obv, 63))
put("price_pos63_minus_obv_pos63", stochpos(C, 63) - stochpos(obv, 63))
clv = ((C - L) - (H - C)) / (H - L).replace(0, np.nan)
put("cmf20", (clv * V).rolling(20).sum() / V.rolling(20).sum())
put("cmf50", (clv * V).rolling(50).sum() / V.rolling(50).sum())
tp = (H + L + C) / 3; mf = tp * V
pmf = mf.where(tp > tp.shift(1), 0).rolling(14).sum(); nmf = mf.where(tp < tp.shift(1), 0).rolling(14).sum()
put("mfi14", 100 - 100 / (1 + pmf / nmf.replace(0, np.nan)))
put("churn_n10", rsum((V > 1.5 * v50) & ((H - L) < 0.7 * ATR), 10))
put("dvol_rank_chg63", (C * V).rolling(21).mean().rank(axis=1, pct=True) - (C * V).rolling(21).mean().shift(63).rank(axis=1, pct=True))
print("volume done", round(time.time() - T0, 1))
# candles
put("clv_1", clv)
for n in (5, 10, 21):
    put(f"clv_m{n}", clv.rolling(n).mean())
rng = (H - L).replace(0, np.nan)
uw = (H - np.maximum(C, O)) / rng; lw = (np.minimum(C, O) - L) / rng
for n in (1, 5, 10, 21):
    put(f"upwick_m{n}", uw.rolling(n).mean())
    put(f"lowwick_m{n}", lw.rolling(n).mean())
put("body_m10", ((C - O).abs() / rng).rolling(10).mean())
h20p = H.shift(1).rolling(20).max()
bear_rev = (H > h20p) & (clv < -0.33)
for n in (5, 10, 21, 63):
    put(f"bear_reversal_n{n}", rsum(bear_rev, n))
outside_dn = (H > H.shift(1)) & (L < L.shift(1)) & (C < L.shift(1) + 0.25 * (H.shift(1) - L.shift(1)))
for n in (10, 21):
    put(f"outside_down_n{n}", rsum(outside_dn, n))
key_rev = (H >= h252) & (C < Cp)
put("key_reversal_52wh_n21", rsum(key_rev, 21))
put("key_reversal_52wh_n63", rsum(key_rev, 63))
gap = O / Cp - 1
for n in (10, 21, 63):
    put(f"gapups_n{n}", rsum(gap >= 0.02, n))
    put(f"gapdowns_n{n}", rsum(gap <= -0.02, n))
ext21_atr = (C - MA["ema21"]) / ATR
exh_gap = (gap * C / ATR >= 1) & (ext21_atr.shift(1) >= 3)
put("exhaustion_gaps_n21", rsum(exh_gap, 21))
gd_unfilled = (gap <= -0.02) & (H < Cp)
put("unfilled_gapdown_n21", rsum(gd_unfilled, 21))
D1atr = (C - Cp) / ATR.shift(1)
for n in (5, 10, 21, 63):
    put(f"maxdown_atr_n{n}", D1atr.rolling(n).min())
for n in (5, 10, 21):
    put(f"maxup_atr_n{n}", D1atr.rolling(n).max())
put("down_streak", days_since(D1 >= 0))
put("up_streak", days_since(D1 <= 0))
for n in (10, 21, 63):
    put(f"pct_up_days_{n}", rsum(up, n) / n)
widest63 = rng >= rng.rolling(63).max()
put("widest_range63_down_n5", rsum(widest63 & dn, 5))
put("widest_range63_up_n5", rsum(widest63 & up, 5))
put("ret3d_max_atr21", ((C - C.shift(3)) / ATR).rolling(21).max())
print("candles done", round(time.time() - T0, 1))
# highs / lows / structure
for n in (10, 21, 63, 252):
    hh = H.rolling(n, min_periods=n // 2).max()
    put(f"dist_high{n}", C / hh - 1)
put("dist_high252_atr", (C - h252) / ATR)
put("dsince_high252", days_since(H >= h252))
put("dsince_high63", days_since(H >= H.rolling(63).max()))
put("dsince_high21", days_since(H >= H.rolling(21).max()))
nh252 = H >= h252
for n in (21, 63, 126):
    put(f"newhighs252_n{n}", rsum(nh252, n))
nl20 = L <= L.rolling(20).min()
for n in (10, 21):
    put(f"newlows20_n{n}", rsum(nl20, n))
put("dist_low21", C / L.rolling(21).min() - 1)
put("dist_low63", C / L.rolling(63).min() - 1)
put("dsince_low63", days_since(L <= L.rolling(63).min()))
put("failed_breakout10", ((H.rolling(10).max() >= h252.shift(0)) & (C < 0.95 * h252)).astype(float))
hA = H.rolling(21).max(); hB = H.shift(21).rolling(21).max()
lA = L.rolling(21).min(); lB = L.shift(21).rolling(21).min()
put("lower_high_21v21", (hA < hB).astype(float))
put("lower_low_21v21", (lA < lB).astype(float))
put("higher_low_21v21", (lA > lB).astype(float))
put("hi21_vs_prev_hi21", hA / hB - 1)
put("lo21_vs_prev_lo21", lA / lB - 1)
print("highs done", round(time.time() - T0, 1))
# climax / extension relative to own history
e50 = C / MA["sma50"] - 1
put("ext50_pos252", stochpos(e50, 252))
put("ext21atr_pos252", stochpos(ext21_atr, 252))
put("ret21_pos252", stochpos(ret(21), 252))
put("ret10_pos252", stochpos(ret(10), 252))
put("accel_21_63", ret(21) - ret(63) / 3)
put("accel_10_21", ret(10) - ret(21) / 2)
put("accel_63_126", ret(63) - ret(126) / 2)
lc = np.log(C)
put("logslope21_vs63", (lc - lc.shift(21)) / 21 - (lc - lc.shift(63)) / 63)
mx_r21 = ret(21).rolling(252, min_periods=100).max()
put("ret21_over_max252", ret(21) / mx_r21.replace(0, np.nan))
put("ext50_max63", e50.rolling(63).max())
put("ext50_now_minus_max63", e50 - e50.rolling(63).max())
e200 = C / MA["sma200"] - 1
put("ext200_max63", e200.rolling(63).max())
put("ext200_now_minus_max63", e200 - e200.rolling(63).max())
put("ext21atr_max21", ext21_atr.rolling(21).max())
put("ext21atr_now_minus_max21", ext21_atr - ext21_atr.rolling(21).max())
climax = (rsum(up, 15) >= 11) & (ret(15) >= 0.25)
put("climax_run_n21", rsum(climax, 21))
put("climax_run_n63", rsum(climax, 63))
put("maxret21_in63", ret(21).rolling(63).max())
put("maxret21_in63_minus_now", ret(21).rolling(63).max() - ret(21))
# run maturity
put("run_len_above200", days_since(C <= MA["sma200"]))
put("gain_from_low252", C / L.rolling(252, min_periods=150).min() - 1)
put("gain_from_low504", C / L.rolling(504, min_periods=300).min() - 1)
runmax = C.rolling(252, min_periods=100).max()
dd = C / C.cummax() - 1
# base count: pullbacks >=15% from a 63-day high, counted on fresh entries over 252 days
inpb = (C / C.rolling(63, min_periods=20).max() <= 0.85)
put("bases15_n252", rsum(inpb & ~inpb.shift(1, fill_value=False), 252))
put("bases10_n252", rsum((C / C.rolling(63, min_periods=20).max() <= 0.90) & ~(C.shift(1) / C.shift(1).rolling(63, min_periods=20).max() <= 0.90), 252))
put("dsince_pullback15", days_since(inpb))
put("depth_pullback_126", (C / C.rolling(63, min_periods=20).max() - 1).rolling(126).min())
put("rs95_days_252", rsum(rs_pct >= 95, 252))
put("rs90_days_126", rsum(rs_pct >= 90, 126))
put("leader_days_252", rsum(leader, 252))
print("climax done", round(time.time() - T0, 1))
# RS
put("rs_pct", rs_pct)
put("rs_raw", rs_raw)
for n in (5, 10, 21, 42, 63):
    put(f"rs_chg{n}", rs_pct - rs_pct.shift(n))
put("rs_max63_minus_now", rs_pct.rolling(63).max() - rs_pct)
put("rs_min21", rs_pct.rolling(21).min())
put("rs_rank_of_rs63", rs_raw.where(elig).rank(axis=1, ascending=False))
rsl = C.div(spy, axis=0)
rslq = C.div(qqq, axis=0)
for k, m in (("ema21", ema(rsl, 21)), ("sma50", sma(rsl, 50)), ("sma150", sma(rsl, 150))):
    put(f"rsl_dist_{k}", rsl / m - 1)
for n in (10, 21, 63):
    put(f"rsl_slope{n}", rsl / rsl.shift(n) - 1)
rslh = rsl.rolling(252, min_periods=150).max()
put("rsl_dsince_high252", days_since(rsl >= rslh))
put("rsl_dd_high252", rsl / rslh - 1)
put("rsl_dd_high63", rsl / rsl.rolling(63).max() - 1)
put("rs_divergence63", ((H >= H.rolling(63).max()) & (rsl < 0.97 * rsl.rolling(63).max())).astype(float).rolling(5).max())
put("rs_divergence_n21", rsum((H >= H.rolling(63).max()) & (rsl < 0.97 * rsl.rolling(63).max()), 21))
put("rsl_leads_price", stochpos(rsl, 63) - stochpos(C, 63))
put("rslq_dist_sma50", rslq / sma(rslq, 50) - 1)
put("rslq_slope21", rslq / rslq.shift(21) - 1)
put("rsl_below_ema21_n10", rsum(rsl < ema(rsl, 21), 10))
print("rs feats done", round(time.time() - T0, 1))
# oscillators
R14 = rsi(C, 14)
for n in (2, 5, 14, 21, 70):
    put(f"rsi{n}", rsi(C, n) if n != 14 else R14)
put("rsi14_max21_minus_now", R14.rolling(21).max() - R14)
put("rsi14_max63", R14.rolling(63).max())
put("rsi14_over80_n21", rsum(R14 > 80, 21))
prev_hi_rsi = R14.where(H >= H.rolling(63).max()).ffill()
put("rsi_bear_div63", ((H >= H.rolling(63).max()) & (R14 < R14.rolling(63).max() - 5)).astype(float).rolling(10).max())
m1 = ema(C, 12) - ema(C, 26); sig = ema(m1, 9); hist = m1 - sig
put("macd_pct", m1 / C); put("macdhist_pct", hist / C)
put("macdhist_chg5", (hist - hist.shift(5)) / C)
put("macd_below_sig_n10", rsum(m1 < sig, 10))
put("macd_bear_div63", ((H >= H.rolling(63).max()) & (m1 < 0.8 * m1.rolling(63).max())).astype(float).rolling(10).max())
put("macdhist_bear_div63", ((H >= H.rolling(63).max()) & (hist < 0.5 * hist.rolling(63).max())).astype(float).rolling(10).max())
ll14 = L.rolling(14).min(); hh14 = H.rolling(14).max()
K = 100 * (C - ll14) / (hh14 - ll14).replace(0, np.nan)
put("stoch_k14", K); put("stoch_d3", K.rolling(3).mean())
put("cci20", (tp - sma(tp, 20)) / (0.015 * tp.rolling(20).apply(lambda x: np.mean(np.abs(x - x.mean())), raw=True)) if False else (tp - sma(tp, 20)) / (0.015 * tp.rolling(20).std()))
put("roc10_chg21", ret(10) - ret(10).shift(21))
dmp = (H - H.shift(1)).clip(lower=0); dmn = (L.shift(1) - L).clip(lower=0)
dmp, dmn = dmp.where(dmp > dmn, 0), dmn.where(dmn > dmp, 0)
pdi = 100 * dmp.ewm(alpha=1 / 14, adjust=False).mean() / ATR; ndi = 100 * dmn.ewm(alpha=1 / 14, adjust=False).mean() / ATR
dx = 100 * (pdi - ndi).abs() / (pdi + ndi).replace(0, np.nan)
adx = dx.ewm(alpha=1 / 14, adjust=False).mean()
put("adx14", adx); put("di_diff", pdi - ndi); put("adx_chg10", adx - adx.shift(10))
put("aroon_up25", 100 * (25 - days_since(H >= H.rolling(26).max()).clip(upper=25)) / 25)
put("aroon_dn25", 100 * (25 - days_since(L <= L.rolling(26).min()).clip(upper=25)) / 25)
put("tsi", ema(ema(D1, 25), 13) / ema(ema(D1.abs(), 25), 13))
print("osc done", round(time.time() - T0, 1))
# weekly scale (5-day blocks ending today)
h5, l5 = H.rolling(5).max(), L.rolling(5).min()
put("weekly_reversal", ((h5 >= h252) & ((C - l5) / (h5 - l5).replace(0, np.nan) < 0.25)).astype(float))
put("weekly_range_vs_avg", (h5 - l5) / (h5 - l5).rolling(50).mean())
put("weekly_clv", (2 * C - h5 - l5) / (h5 - l5).replace(0, np.nan))
wk_up = (C > C.shift(5)).astype(float)
streak = wk_up.copy() * 0
acc = None
for k in range(0, 50, 5):
    b = (C.shift(k) > C.shift(k + 5))
    acc = b if acc is None else (acc & b)
    streak = streak + acc.astype(float)
put("weeks_up_streak", streak)
put("weekly_down_big_vol", ((ret(5) <= -0.07) & (sma(V, 5) > 1.3 * v50)).astype(float).rolling(15).max())
# earnings-like event proxy: |gap|>=4% and vol >= 2.5x avg
ev = (gap.abs() >= 0.04) & (V >= 2.5 * v50)
put("dsince_event", days_since(ev))
put("last_event_gap", gap.where(ev).ffill(limit=70))
put("last_event_dayret_atr", D1atr.where(ev).ffill(limit=70))
put("last_event_clv", clv.where(ev).ffill(limit=70))
put("since_event_drift", C / C.where(ev).ffill(limit=70) - 1)
put("event_gapdown_n63", rsum(ev & (gap < 0), 63))
put("event_gapup_faded_n63", rsum(ev & (gap > 0) & (C < O), 63))
print("weekly/event done", round(time.time() - T0, 1))
# market & cohort (date-level)
def mkt(name, s):
    F[name] = s.values[ri].astype("float32")

for nm, s in (("spy", spy), ("qqq", qqq)):
    mkt(f"{nm}_dist_ema21", s / ema(s, 21) - 1)
    mkt(f"{nm}_dist_sma50", s / sma(s, 50) - 1)
    mkt(f"{nm}_dist_sma200", s / sma(s, 200) - 1)
    for n in (5, 21, 63):
        mkt(f"{nm}_ret{n}", s / s.shift(n) - 1)
    mkt(f"{nm}_rsi14", rsi(s, 14))
    mkt(f"{nm}_dd252", s / s.rolling(252).max() - 1)
E = elig
mkt("brd_above50", ((C > MA["sma50"]) & E).sum(1) / E.sum(1))
mkt("brd_above200", ((C > MA["sma200"]) & E).sum(1) / E.sum(1))
b50 = ((C > MA["sma50"]) & E).sum(1) / E.sum(1)
mkt("brd_above50_chg10", b50 - b50.shift(10))
mkt("brd_nh_minus_nl", (((H >= h252) & E).sum(1) - ((L <= L.rolling(252, min_periods=200).min()) & E).sum(1)) / E.sum(1))
L90 = (rs_pct >= 90)
mkt("ldr_below_ema21", ((C < MA["ema21"]) & L90).sum(1) / L90.sum(1))
lb50 = ((C < MA["sma50"]) & L90).sum(1) / L90.sum(1)
mkt("ldr_below_sma50", lb50)
mkt("ldr_below_sma50_chg10", lb50 - lb50.shift(10))
mkt("ldr_med_ret21", ret(21).where(L90).median(1))
mkt("ldr_med_dd252", (C / h252 - 1).where(L90).median(1))
mkt("ldr_newhigh5", ((H.rolling(5).max() >= h252) & L90).sum(1) / L90.sum(1))
mkt("ldr_med_ext50", e50.where(L90).median(1))
mkt("ldr_heavydist_10", rsum(heavy_dist, 10).where(L90).mean(1))
mkt("xs_dispersion21", ret(21).where(E).std(1))
mkt("n_leaders", leader.sum(1))
# own stock vs leader cohort
put("ext50_vs_ldr_med", e50.sub(e50.where(L90).median(1), axis=0))
put("ret21_vs_ldr_med", ret(21).sub(ret(21).where(L90).median(1), axis=0))
print("market done", round(time.time() - T0, 1))

# ---------- peer (theme) features: 10 most-correlated names on 126d returns ----------
peer = {k: np.full(len(ri), np.nan, dtype="float32") for k in
        ("peer_below_sma50", "peer_below_ema21", "peer_med_ret21", "peer_med_rs_chg21", "peer_med_dd252", "peer_med_rs", "peer_heavydist10")}
belowS = (C < MA["sma50"]).values; belowE = (C < MA["ema21"]).values
r21v = ret(21).values; rsv = rs_pct.values; rsc = (rs_pct - rs_pct.shift(21)).values
ddv = (C / h252 - 1).values; hdv = rsum(heavy_dist, 10).values
D1v = D1.values; Ev = E.values
rowdates = np.unique(ri)
for d in rowdates:
    if d < 130:
        continue
    cand = np.where(Ev[d])[0]
    X = np.nan_to_num(D1v[d - 125:d + 1][:, cand])
    X = (X - X.mean(0)) / (X.std(0) + 1e-12)
    sel = np.where(ri == d)[0]
    tgt = ci[sel]
    pos = {c: i for i, c in enumerate(cand)}
    for s, t in zip(sel, tgt):
        if t not in pos:
            continue
        cc = X.T @ X[:, pos[t]] / X.shape[0]
        cc[pos[t]] = -9
        top = cand[np.argsort(-cc)[:10]]
        peer["peer_below_sma50"][s] = belowS[d, top].mean()
        peer["peer_below_ema21"][s] = belowE[d, top].mean()
        peer["peer_med_ret21"][s] = np.nanmedian(r21v[d, top])
        peer["peer_med_rs_chg21"][s] = np.nanmedian(rsc[d, top])
        peer["peer_med_dd252"][s] = np.nanmedian(ddv[d, top])
        peer["peer_med_rs"][s] = np.nanmedian(rsv[d, top])
        peer["peer_heavydist10"][s] = np.nanmean(hdv[d, top])
F.update(peer)
print("peers done", round(time.time() - T0, 1))

# own-history position of key features (stochastic position over 252d)
for k, p in (("atr14_pct", ATR / C), ("vol_v50", V / v50), ("rsi14", R14), ("rsl_slope21", rsl / rsl.shift(21) - 1),
             ("dist_sma200_pct", e200), ("clv_m10", clv.rolling(10).mean()), ("updown_vol_21", (V.where(up, 0)).rolling(21).sum() / (V.where(dn, 0)).rolling(21).sum().replace(0, np.nan)),
             ("rs_raw", rs_raw), ("bbw", bbw), ("rv21", D1.rolling(21).std())):
    put(f"pos252_{k}", stochpos(p, 252))

out = pd.DataFrame(F)
out.insert(0, "ticker", np.array(C.columns)[ci])
out.insert(0, "date", idx[ri])
out["is_leader"] = leader.values[ri, ci]
out["avail"] = avail.values[ri]
out["step_row"] = step[ri]
for k, p in lab.items():
    out[k] = p.values[ri, ci].astype("float32")
out.to_parquet(outp)
nfeat = len(F)
print("FEATURES", nfeat, "rows", len(out), "secs", round(time.time() - T0, 1))
# also save panels needed later
pd.DataFrame({"rs_pct": rs_pct.stack()}).to_parquet(os.path.join(os.path.dirname(outp), "rs_pct_long.parquet"))
leader.to_parquet(os.path.join(os.path.dirname(outp), "leader_panel.parquet"))
