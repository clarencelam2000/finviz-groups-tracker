"""Confirmation timeline: after a leader's peak, when does each 'it has topped' signal first fire,
how far down is the stock by then, and how often does it also fire in peaks that went on to new highs?
Usage: python3 -I timeline.py <panel dir> <episodes.csv> <out dir>

Copied unchanged into the repo 2026-12-24 (FINDINGS-AUDIT) from the quant-2 channel's leader-tops/code/.
Study doc: knowledge/leader-tops-2026-12.md."""
import sys, os
import numpy as np, pandas as pd
pdir, epf, outd = sys.argv[1:4]
ld = lambda k: pd.read_parquet(os.path.join(pdir, f"{k}.parquet")).astype("float64")
C, H, L, V = ld("close"), ld("high"), ld("low"), ld("volume")
spy = C["SPY"]
etfs = open(os.path.join(pdir, "etfs.txt")).read().split()
st = [c for c in C.columns if c not in etfs]
C, H, L, V = C[st], H[st], L[st], V[st]
EP = pd.read_csv(epf, parse_dates=["peak_date", "break_date"])
ema = lambda p, n: p.ewm(span=n, adjust=False, min_periods=n).mean()
sma = lambda p, n: p.rolling(n, min_periods=n).mean()
e21, s50, s200 = ema(C, 21), sma(C, 50), sma(C, 200)
rs_raw = 0.4 * (C / C.shift(63) - 1) + 0.2 * (C / C.shift(126) - 1) + 0.2 * (C / C.shift(189) - 1) + 0.2 * (C / C.shift(252) - 1)
dv = sma(C * V, 50)
rs = rs_raw.where(dv >= 5e6).rank(axis=1, pct=True) * 100
rsl = C.div(spy, axis=0)
v50 = sma(V, 50); D1 = C.pct_change(fill_method=None)
gap = (C.shift(0) * 0 + pd.read_parquet(os.path.join(pdir, "open.parquet"))[st].astype(float)) / C.shift(1) - 1
heavy = ((D1 <= -0.01) & (V > 1.5 * v50)).astype(float).rolling(10).sum() >= 3
evdn = (gap <= -0.04) & (V >= 2.5 * v50)
wkdn = (C / C.shift(5) - 1 <= -0.07) & (sma(V, 5) > 1.3 * v50)
SIG = {
    "Close 10% under peak": None, "Close 15% under peak (the break)": None, "Close 20% under peak": None, "Close 25% under peak": None,
    "First close under 21EMA": C < e21,
    "First close under 50-day": C < s50,
    "2nd straight close under 50-day": (C < s50) & (C.shift(1) < s50.shift(1)),
    "Close under 200-day": C < s200,
    "21EMA under 50-day": e21 < s50,
    "50-day turns down (vs 5 days ago)": s50 < s50.shift(5),
    "RS line 10% off its 63d high": rsl / rsl.rolling(63).max() <= 0.90,
    "RS line 15% off its 63d high": rsl / rsl.rolling(63).max() <= 0.85,
    "RS line under its 50-day": rsl < sma(rsl, 50),
    "RS rank under 90": rs < 90, "RS rank under 80": rs < 80, "RS rank under 70": rs < 70,
    "3+ heavy distribution days in 10": heavy,
    "Gap down 4%+ on 2.5x volume": evdn,
    "Down 7%+ week on 1.3x volume": wkdn,
    "Under 50-day AND RS line under its 50-day": (C < s50) & (rsl < sma(rsl, 50)),
    "Lower high, then undercut of post-peak low": None,
    "Failed retest: high reaches the 50-day, close stays under (after 5+ days under)": (H >= 0.99 * s50) & (C < s50) & ((C < s50).astype(float).shift(1).rolling(5).sum() >= 5),
    "10 straight closes under the 50-day": (C < s50).astype(float).rolling(10).sum() >= 10,
    "15 of the last 20 closes under the 50-day": (C < s50).astype(float).rolling(20).sum() >= 15,
    "5 straight closes under the 200-day": (C < s200).astype(float).rolling(5).sum() >= 5,
    "50-day crosses under the 200-day": (s50 < s200),
    "RS line at a 3-month low": rsl <= rsl.rolling(63).min(),
    "RS rank under 50": rs < 50,
}
Cv = C.values; N = len(C)
masks = {k: (v.values if v is not None else None) for k, v in SIG.items()}
cols = {c: i for i, c in enumerate(C.columns)}
rec = []
for e in EP.itertuples():
    if e.outcome not in ("final", "recovered", "open"):
        continue
    j = cols[e.ticker]; p = e.peak_i; pv = e.peak_close
    if e.outcome == "recovered":
        end = e.break_i + int(e.days_break_to_newhigh)  # new-high bar (excluded)
    else:
        end = min(N, e.break_i + 253)
    c = Cv[p + 1:end, j]
    r = {"ticker": e.ticker, "peak_date": e.peak_date, "outcome": e.outcome, "peak_close": pv, "run_gain": e.run_gain}
    trough = np.nanmin(c) if len(c) else np.nan
    for k, m in masks.items():
        if k.startswith("Close ") and "under peak" in k:
            th = 1 - int(k.split("%")[0].split()[-1]) / 100
            hit = np.where(c <= th * pv)[0]
        elif k.startswith("Lower high"):
            mn, bounced, hit = np.inf, False, []
            for q, x in enumerate(c):
                if x < mn:
                    if bounced:
                        hit = [q]; break
                    mn = x
                elif x >= 1.08 * mn:
                    bounced = True
            hit = np.array(hit)
        else:
            hit = np.where(m[p + 1:end, j])[0]
        if len(hit):
            q = int(hit[0])
            r[k + "|days"] = q + 1
            r[k + "|dd"] = c[q] / pv - 1
            r[k + "|left"] = (np.nanmin(c[q:]) / c[q] - 1) if e.outcome == "final" else np.nan
    rec.append(r)
T = pd.DataFrame(rec)
T.to_csv(os.path.join(outd, "timeline_events.csv"), index=False)
closed = T[T.outcome.isin(["final", "recovered"]) & (T.peak_date >= "2017-12-01")]
nf, nr = (closed.outcome == "final").sum(), (closed.outcome == "recovered").sum()
rows = []
for k in SIG:
    f = closed[closed.outcome == "final"]; rr = closed[closed.outcome == "recovered"]
    ff, fr = f[k + "|days"].notna().mean(), rr[k + "|days"].notna().mean()
    rows.append({"signal": k, "fires_in_final_tops": ff, "fires_in_pullbacks_before_new_high": fr,
                 "P_final_if_fires": (ff * nf) / (ff * nf + fr * nr) if ff + fr > 0 else np.nan,
                 "median_days_after_peak_final": f[k + "|days"].median(), "median_dd_at_fire_final": f[k + "|dd"].median(),
                 "median_further_drop_after_fire_final": f[k + "|left"].median(),
                 "median_dd_at_fire_pullbacks": rr[k + "|dd"].median()})
R = pd.DataFrame(rows)
R.to_csv(os.path.join(outd, "timeline_signals.csv"), index=False)
pd.set_option("display.width", 250)
print("closed episodes since Dec 2017: final", nf, "recovered", nr, "base P(final)", nf / (nf + nr))
print(R.round(3).to_string())
# split halves for stability
for part, P in (("2017-2021 peaks", closed.peak_date < "2022-01-01"), ("2022+ peaks", closed.peak_date >= "2022-01-01")):
    X = closed[P]; nf2, nr2 = (X.outcome == "final").sum(), (X.outcome == "recovered").sum()
    out = {}
    for k in SIG:
        ff = X[X.outcome == "final"][k + "|days"].notna().mean(); fr = X[X.outcome == "recovered"][k + "|days"].notna().mean()
        out[k] = round((ff * nf2) / (ff * nf2 + fr * nr2), 3) if ff + fr > 0 else None
    print(part, "base", round(nf2 / (nf2 + nr2), 3), out)
cases = T[T.ticker.isin(["DELL", "HPE", "SNDK", "MU", "ANF", "NVDA", "SMCI", "CELH"]) & (T.peak_date >= "2021-01-01")]
cases.to_csv(os.path.join(outd, "timeline_cases.csv"), index=False)
