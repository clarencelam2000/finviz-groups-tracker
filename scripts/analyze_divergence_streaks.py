#!/usr/bin/env python3
"""Divergence, second follow-up (DIVERGENCE-STREAKS, 2026-12-23): distance above the 50-day, strings of
higher highs with falling indicators, weekly charts, and long trades back to 2003.

  python3 scripts/analyze_divergence_streaks.py dist   --bars DIR10Y
  python3 scripts/analyze_divergence_streaks.py index  --idx DIR
  python3 scripts/analyze_divergence_streaks.py build  --bars DIR25Y --out trades.pkl
  python3 scripts/analyze_divergence_streaks.py trades --idx DIR --bars DIR25Y --trades trades.pkl [--top 20]
DIR10Y / DIR: as in analyze_divergence_followup.py. DIR25Y: the same symbols fetched with range=25y.
  python3 scripts/analyze_divergence_streaks.py bar    --idx DIR --bars DIR25Y --trades trades.pkl
  python3 scripts/analyze_divergence_streaks.py usebuild --bars DIR25Y --out use.pkl      # strings as trades (~3 min)
  python3 scripts/analyze_divergence_streaks.py use|dip|sell|sellcuts --trades use.pkl [--idx DIR] ; week10 --idx DIR
Results and Rerun block: knowledge/divergence-followup-2026-12.md.

String event, read at the close of day d: d's high is the highest of the last LEFT+1 bars and above the last
confirmed swing high (LEFT bars before, CONF after, so known by d). Walking back swing by swing, `n` = how many
steps in a row had a higher price high AND a lower RSI and PPO line at that high (0 = the newest step did not
diverge); `up` = steps in a row with a higher price high. One plain divergence = 1; three higher highs with
falling indicators = 2. No look-ahead. Universe = today's members (survivorship).
"""
import argparse, sys, warnings
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_divergence_followup as df
from analyze_radar_stages import SLIPPAGE_ATR, exit_trade, next_below
from theme_radar import trend_template
warnings.filterwarnings("ignore")

LEFT, CONF = 5, 3          # daily swing: bars before / after
W_LEFT, W_CONF = 3, 2      # weekly swing
STEP_DIP_ATR = 1.0         # min dip between neighbouring highs of a string
STEP_MAX = {"D": 60, "W": 40}   # max bars between neighbouring highs
WARM = 280                 # sessions before the first trade (52-week template)
MIN_DV_M, NEAR_HIGH, EXT_MAX = 15.0, -20.0, 4.0   # list gate, as analyze_picks_sources
STOP_CAP = 1.0             # ledger U&R stop cap, ATR


def weekly(d):
    return d.resample("W-FRI").agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna()


def strings(z, tf="D", ind=("rsi", "ppo")):
    """PURE. DataFrame per new-high bar: d, n (diverging steps), up, conf (newest step: every indicator higher)."""
    L, R = (LEFT, CONF) if tf == "D" else (W_LEFT, W_CONF)
    H, Lo, A = (z[k].to_numpy() for k in ("high", "low", "atr")); out = []
    piv = df.swings(H, L, R); live = df.swings(H, L, 0)
    val = {k: (z[k].rolling(3, center=True, min_periods=2).max().to_numpy(), np.fmax(z[k], z[k].shift()).to_numpy()) for k in ind}
    for d in live:
        P = piv[piv <= d - R]; P = P[P < d]
        if d < 60 // (1 if tf == "D" else 2) or not len(P) or not A[d] > 0: continue
        chain, cur = [], d
        for p in P[::-1]:
            if cur - p > STEP_MAX[tf]: break
            if H[p] >= H[cur]: break
            if H[p] - Lo[p:cur + 1].min() < STEP_DIP_ATR * A[p]: continue
            chain.append((p, cur)); cur = p
        if not chain: continue
        lo = [[(val[k][1][b] if b == d else val[k][0][b]) < val[k][0][a] for k in ind] for a, b in chain]
        n = 0
        while n < len(lo) and all(lo[n]): n += 1
        out.append((d, n, len(chain), not any(lo[0]), chain[0][0]))
    return pd.DataFrame(out, columns=["d", "n", "up", "conf", "p1"])


def outcomes(z, E, hor, drops, ma):
    """Forward path from the close of d. drop{x}_{h} = close-to-low fall of x% within h bars; ma_{h} = met the average."""
    C, L, H, A, M = (z[k].to_numpy() for k in ("close", "low", "high", "atr", ma)); n = len(C); E = E.copy(); d = E.d.to_numpy()
    E["date"] = z.index[d]; E["ma"] = (C[d] - M[d]) / A[d]
    for h in hor:
        ok = d + h < n
        lo = np.array([L[i + 1:i + 1 + h].min() if i + h < n else np.nan for i in d]); hi = np.array([H[i + 1:i + 1 + h].max() if i + h < n else np.nan for i in d])
        E[f"ret{h}"] = [(C[i + h] / C[i] - 1) * 100 if i + h < n else np.nan for i in d]
        E[f"dn{h}"], E[f"up{h}"] = (lo / C[d] - 1) * 100, (hi / C[d] - 1) * 100
        for x in drops: E[f"drop{x}_{h}"] = np.where(ok, lo <= C[d] * (1 - x / 100), np.nan)
        E[f"ma_{h}"] = [float((L[i + 1:i + 1 + h] <= M[i + 1:i + 1 + h] + .25 * A[i]).any()) if i + h < n else np.nan for i in d]
    return E


def table(E, cols, lab, noise=0, key=None):
    """Rows: newest step confirmed / 1 / 2 / 3+ diverging steps, plus matched gaps against confirmed."""
    print(f"-- {lab}")
    G = [("RSI & PPO higher", E.conf)] + [("1 step diverging", E.n == 1), ("2 in a row", E.n == 2), ("3+ in a row", E.n >= 3), ("2+ in a row", E.n >= 2), ("any (1+)", E.n >= 1)]
    m = lambda c: 1 if c[:3] in ("ret",) or c[:2] in ("dn",) or (c[:2] == "up") else 100
    for g, b in G:
        s = f"   {g:18s}{int(b.sum()):6d} "
        if b.sum() < 15: print(s + "too few"); continue
        for c in cols:
            s += f"| {c} {E[c][b].mean()*m(c):5.1f}"
            if g != "RSI & PPO higher":
                X = E[b | E.conf].assign(t=b[b | E.conf]); e, se = df.matched(X, c, ("ma",)); s += f" [{e*m(c):+.1f} ({se*m(c):.1f})]"
                if noise and c == key:
                    r = np.random.default_rng(1); X = X.reset_index(drop=True); L = X.t.to_numpy()
                    sh = [df.matched(X.assign(t=np.roll(L, int(r.integers(20, len(L) - 20)))), c, ("ma",))[0] for _ in range(noise)]
                    s += f" shifts as high {np.mean(np.array(sh) >= e)*100:.0f}%"
        print(s)


# ---- 1. distance above the 50-day --------------------------------------------------------------------------
def dist_job(f):
    d = df.load(f)
    if len(d) < 260: return []
    z = df.indicators(d); dv = (d.close * d.volume).rolling(20).mean().to_numpy(); s = Path(f).stem; out = []
    H, L, C, A, M = (z[k].to_numpy() for k in ("high", "low", "close", "atr", "s50")); n = len(C)
    def rec(kind, t):
        ma = (C[t] - M[t]) / A[t]
        if not (A[t] > 0 and ma >= 1 and dv[t] >= df.MIN_DVOL) or t + 60 >= n: return
        b = L[t + 1:t + 121] <= M[t + 1:t + 121] + .25 * A[t]; u = H[t + 1:t + 121] >= C[t] + 2 * A[t]
        g = lambda x: int(np.argmax(x)) + 1 if x.any() else 999
        tm, tu = g(b), g(u); e = dict(kind=kind, date=z.index[t], ma=ma, tm=tm, first=float(tm < tu))
        for h in (5, 10, 20, 40, 60): e[f"w{h}"] = float(tm <= h)
        for h in (20,): e["ret20"] = (C[t + 20] / C[t] - 1) * 100; e["dn20"] = (L[t + 1:t + 21].min() - C[t]) / A[t]; e["up20"] = (H[t + 1:t + 21].max() - C[t]) / A[t]
        out.append(e)
    for R in (0, 5):
        for e in df.events(s, z, "bear", R, hor=()):
            if e["rd"] == e["pd_"]: rec(("div" if e["rd"] else "conf") + str(R), e["d"])
    S_ = strings(z)
    for d_, n_ in zip(S_.d, S_.n):
        if n_ >= 2: rec("str2" if n_ == 2 else "str3", d_)
    for t in range(60 + df.hash_day(s), n - 61, df.BASE_STEP): rec("day", t)
    return out


def dist(a):
    fs = [str(f) for f in sorted(Path(a.bars).glob("*.json")) if f.stem not in ("SPY", "QQQ")]
    with Pool() as P: E = pd.DataFrame([e for r in P.imap_unordered(dist_job, fs, chunksize=25) for e in r])
    E["yr"] = E.date.dt.year
    print("## 1. Back to the 50-day by starting distance, single stocks. 'first' = met the 50-day before trading 2 ATR higher")
    for lo in (1, 2, 3, 4, 5, 6):
        X = E[E.ma >= lo]; print(f"\nat least {lo} ATR above")
        for k, lab in (("day", "ordinary day"), ("conf0", "new high, RSI & PPO higher"), ("div0", "new high, both diverging"), ("str2", "2 diverging steps"), ("str3", "3+ diverging steps"), ("conf5", "5 days later: confirmed"), ("div5", "5 days later: diverging")):
            Y = X[X.kind == k]
            if len(Y) < 100: print(f"  {lab:28s}{len(Y):7d} too few"); continue
            s = f"  {lab:28s}{len(Y):7d} avg {Y.ma.mean():.1f} | " + " ".join(f"{h}d {Y[f'w{h}'].mean()*100:.0f}%" for h in (5, 10, 20, 40, 60)) + f" | first {Y['first'].mean()*100:.0f}% | 20d ret {Y.ret20.mean():+.1f}% low {Y.dn20.mean():+.1f} high {Y.up20.mean():+.1f} ATR"
            c = {"div0": "conf0", "str2": "conf0", "str3": "conf0", "div5": "conf5"}.get(k)
            if c:
                Z = X[X.kind.isin([k, c])]; Z = Z.assign(t=Z.kind == k); s += " | matched " + " ".join(f"{q} {e*(1 if q=='ret20' else 100):+.1f} ({v*(1 if q=='ret20' else 100):.1f})" for q in ("w10", "w20", "w40", "first", "ret20") for e, v in [df.matched(Z, q, ("ma",))])
                h = [df.matched(Z[b], "w20", ("ma",))[0] * 100 for b in (Z.yr <= 2021, Z.yr >= 2022)]; s += f" halves w20 {h[0]:+.1f} {h[1]:+.1f}"
            print(s)


# ---- 2-3. strings and weekly on the indexes ----------------------------------------------------------------
def index(a):
    D = {s: df.load(Path(a.idx) / f"{s}.json") for s in df.INDEX}; D = {s: d[d.index.year >= df.INDEX_FROM[s]] for s, d in D.items()}
    print("## 2. Daily strings, every new-high close; drops measured from that close")
    for s, d in D.items():
        z = df.indicators(d); E = outcomes(z, strings(z), (20, 40, 60), (3, 5, 8), "s50")
        table(E, ("drop3_20", "drop5_40", "drop8_60", "ma_20", "dn40", "up40", "ret20", "ret60"), s, 200, "drop5_40")
        if s in ("GSPC", "NDX"):
            for lo, hi in ((1962, 1992), (1993, 2009), (2010, 2026)):
                X = E[E.date.dt.year.between(lo, hi)]; table(X, ("drop5_40", "drop8_60", "ret20"), f"{s} {lo}-{hi}")
        F = E.drop_duplicates("p1"); table(F, ("drop3_20", "drop5_40", "drop8_60", "ret20"), f"{s}, first new-high close of each leg only")
    print("\n## 3. Weekly charts, every new-high weekly close; drops within 13 / 26 weeks; average = 10-week")
    for s, d in D.items():
        w = weekly(d); z = df.indicators(w); z["s10"] = z.close.rolling(10).mean()
        E = outcomes(z, strings(z, "W"), (4, 8, 13, 26), (5, 8, 10), "s10")
        table(E, ("drop5_8", "drop8_13", "drop10_26", "ma_4", "ma_8", "dn13", "up13", "ret8", "ret13", "ret26"), s, 200, "drop8_13")
        for lab, k in (("RSI only", ("rsi",)), ("PPO only", ("ppo",))):
            table(outcomes(z, strings(z, "W", k), (13,), (8,), "s10"), ("drop8_13", "ret13"), f"{s} {lab}")
        if s in ("GSPC", "NDX"):
            for lo, hi in ((1962, 1992), (1993, 2009), (2010, 2026)): table(E[E.date.dt.year.between(lo, hi)], ("drop8_13", "ret13"), f"{s} {lo}-{hi}")
        if s in ("SPY", "QQQ"):
            for _, e in E[(E.n >= 1) & (E.date >= "2018")].iterrows(): print(f"     {s} week {e.date.date()} steps {e.n} | 13w low {e.dn13:+.1f}% high {e.up13:+.1f}% ret {e.ret13:+.1f}%")


# ---- 4. long trades back to 2003 ---------------------------------------------------------------------------
G = {}


def trade_job(s):
    o, h, l, c = (G["F"][k][s].to_numpy() for k in ("open", "high", "low", "close")); a = G["A"][s].to_numpy(); rk = G["rank"][s].to_numpy(); n = len(c)
    x = pd.Series(c); e = {k: x.ewm(span=k, adjust=False, min_periods=k).mean().to_numpy() for k in (9, 10, 21)}; s50 = x.rolling(50).mean().to_numpy(); nb = next_below(c, s50); out = []
    for j in range(WARM, n - 1):
        p = j - 1
        if not rk[p] <= 50 or not a[p] > 0 or np.isnan(c[j]): continue
        slip = SLIPPAGE_ATR * a[p]; T = []
        if h[j] > h[p]: T.append(("pdh", max(o[j], h[p]), l[p]))
        if e[9][p] > e[9][p - 5] and e[21][p] > e[21][p - 5] and any(l[j] < v < c[j] for v in (l[p], e[9][p], e[10][p], e[21][p], s50[p])) and (c[j] - l[j]) / a[p] <= STOP_CAP: T.append(("uar", c[j], l[j]))
        for su, en, st in T:
            risk = en + slip - st
            if risk > 0:
                px, _ = exit_trade(j, en, st, o, l, c, nb, check_entry_day=su == "pdh")
                if px == px: out.append((s, G["idx"][j], su, rk[p], (en - st) / a[p], (px - slip - en - slip) / risk))
    return out


def build(a):
    B = {f.stem: df.load(f) for f in sorted(Path(a.bars).glob("*.json"))}; spy = B.pop("SPY"); B.pop("QQQ", None); ix = spy.index
    F = {k: pd.DataFrame({s: d[k] for s, d in B.items() if len(d) > WARM}).reindex(ix) for k in ("open", "high", "low", "close", "volume")}; del B
    C, H, L = F["close"], F["high"], F["low"]; pc = C.shift()
    A = pd.DataFrame(np.fmax(H - L, np.fmax((H - pc).abs(), (L - pc).abs()))).rolling(14).mean()
    tt = trend_template(C); s50 = C.rolling(50, min_periods=50).mean(); dv = (C * F["volume"]).rolling(20).mean() / 1e6; ext = (C - s50) / A
    pre = (C > s50) & (dv >= MIN_DV_M) & (tt["h52"] >= NEAR_HIGH); rank = tt["rs"].where(pre).rank(axis=1, ascending=False, method="first").where(ext <= EXT_MAX)
    wide = tt["rs"].where(pre).rank(axis=1, ascending=False, method="first")     # before the 0-4 ATR gate
    G.update(F=F, A=A, rank=rank, wide=wide, idx=ix)
    if a.mode == "usebuild":
        todo = list(C.columns[((wide <= 30) | (rank <= 50)).any()])
        with Pool() as P: T = pd.DataFrame([r for x in P.imap_unordered(use_job, todo, chunksize=8) for r in x])
        T.to_pickle(a.out); print(len(T)); return
    todo = list(C.columns[(rank <= 50).any()])
    print("names in the pre-filter per day by year", pre.sum(axis=1).groupby(ix.year).median().astype(int).to_dict())
    with Pool() as P: T = pd.DataFrame([r for x in P.imap_unordered(trade_job, todo, chunksize=10) for r in x], columns=["sym", "date", "setup", "rank", "stop_atr", "r"])
    T.to_pickle(a.out); print(len(T), T.groupby(["setup", T.date.dt.year]).r.agg(["size", "mean"]).round(2).unstack(0).to_string())


def states(a, ix):
    """{(signal, K): bool array on ix}: session is within K sessions after the signal, known at the prior close."""
    out = {}
    for s in ("SPY", "QQQ"):
        d = df.load(Path(a.idx) / f"{s}.json"); z = df.indicators(d); w = weekly(d); zw = df.indicators(w)
        E0, E5 = (df.finish(pd.DataFrame(df.events(s, z, "bear", r))) for r in (0, 5)); X, W = strings(z), strings(zw, "W")
        last = pd.Series(d.index, index=d.index).resample("W-FRI").last().reindex(w.index)   # last session of each week
        sig = {"plain, day of high": E0.date[E0["div"]], "plain, 5 days later": E5.date[E5["div"]], "string 2+": z.index[X.d[X.n >= 2]], "string 3+": z.index[X.d[X.n >= 3]],
               "new high, both higher": E0.date[E0.conf], "weekly 1+": last.iloc[W.d[W.n >= 1]], "weekly 2+": last.iloc[W.d[W.n >= 2]], "weekly both higher": last.iloc[W.d[W.conf]]}
        for k, dd in sig.items():
            for K in (5, 10, 20, 40):
                v = np.zeros(len(ix), bool)
                for p in ix.get_indexer(pd.DatetimeIndex(dd)):
                    if p >= 0: v[p + 1:p + 1 + K] = True
                out[s, k, K] = v
    return out


def trades(a):
    T = pd.read_pickle(a.trades); ix = df.load(Path(a.bars) / "SPY.json").index; j = ix.get_indexer(T.date); T["y"] = T.date.dt.year; st = states(a, ix); n = len(ix)
    lo = j.min(); g = np.random.default_rng(1); sh = g.integers(60, n - lo - 60, 1000)
    print("## 4. Long entries after an index signal v every other session, R (50SMA exit, after slippage)")
    for N in ([int(a.top)] if a.top else (20, 30, 50)):
        for su in ("uar", "pdh"):
            m = ((T["rank"] <= N) & (T.setup == su)).to_numpy(); r, y, jj = T.r.to_numpy()[m], T.y.to_numpy()[m], j[m] - lo; big = T.stop_atr.to_numpy()[m] >= .1
            S1, C1 = np.bincount(jj, r, n - lo), np.bincount(jj, minlength=n - lo)
            print(f"\n### Top {N} {'U&R' if su == 'uar' else 'prior-day-high'}: {r.mean():+.2f}R / {len(r)} | 2003-17 {r[y<=2017].mean():+.2f} 2018-26 {r[y>=2018].mean():+.2f}")
            for (s, k, K), v in st.items():
                if N != 20 and K != 10: continue
                v = v[lo:].astype(float); d = v[jj] > 0
                if d.sum() < 100: continue
                gap = lambda q, S1=S1, C1=C1: (q @ S1) / (q @ C1) - (S1.sum() - q @ S1) / (C1.sum() - q @ C1)
                G0 = gap(v); z = np.array([gap(np.roll(v, x)) for x in sh]); f = lambda b, r=r: f"{r[b].mean():+.2f}" if b.sum() >= 30 else " n/a"
                yr = [r[d & (y == Y)].mean() - r[~d & (y == Y)].mean() for Y in np.unique(y) if (d & (y == Y)).sum() >= 20]; w = r[d] > 0
                print(f"{s} {k:22s} K{K:<2d} {f(d)}R/{d.sum():<6d} rest {f(~d)} | " + " ".join(f"{A}-{B % 100:02d}: {f(d&(y>=A)&(y<=B))} v {f(~d&(y>=A)&(y<=B))}" for A, B in ((2003, 2009), (2010, 2017), (2018, 2026))) + f" | worse yrs {sum(q < 0 for q in yr)}/{len(yr)} | win {w.mean()*100:.0f} v {(r[~d]>0).mean()*100:.0f}% 10R+ {(r[d]>=10).mean()*100:.1f} v {(r[~d]>=10).mean()*100:.1f}% avg win {r[d][w].mean():.1f} loss {r[d][~w].mean():.2f} | ex-top3 rest {np.sort(r[~d])[:-3].mean():+.2f} | stops>=.1 {f(d&big)} v {f(~d&big)} | shifts as bad {np.mean(z<=G0)*100:.1f}%")


def spells(v):
    """PURE. Number of separate runs of True."""
    v = np.asarray(v, bool); return int((v & ~np.r_[False, v[:-1]]).sum())


def bar(a):
    """Rule 15 checks for one sign: SPY plain divergence read on the day of the high, breakouts."""
    T = pd.read_pickle(a.trades); ix = df.load(Path(a.bars) / "SPY.json").index; j = ix.get_indexer(T.date); lo = j.min(); y = T.date.dt.year.to_numpy()
    D = {s: df.load(Path(a.idx) / f"{s}.json") for s in ("SPY", "QQQ", "GSPC", "NDX")}; Z = {s: df.indicators(d) for s, d in D.items()}
    def sig(s="SPY", left=5, dip=2.0, look=60, kind="div"):
        df.LEFT = left; E = pd.DataFrame(df.events(s, Z[s], "bear", 0, dip, (), look)); df.LEFT = 5
        return E.date[{"div": E.rd & E.pd_, "rsi": E.rd, "ppo": E.pd_, "conf": ~E.rd & ~E.pd_, "any": E.rd | True}[kind]]
    def on(dd, K=10):
        v = np.zeros(len(ix), bool)
        for p in ix.get_indexer(pd.DatetimeIndex(dd)):
            if p >= 0: v[p + 1:p + 1 + K] = True
        return v
    c = D["QQQ"].close; dd = c / c.rolling(252, min_periods=60).max() - 1 <= -.08
    since = (~dd).astype(int).groupby(dd.cumsum()).cumsum(); twin = ((Z["QQQ"].rsi > 70) & (since > 120)).reindex(ix).fillna(False).shift(1, fill_value=False).to_numpy(bool)
    c = D["SPY"].close; near = (c >= c.rolling(252, min_periods=60).max() * .99).reindex(ix).fillna(False).shift(1, fill_value=False).to_numpy(bool)
    sh = np.random.default_rng(1).integers(60, len(ix) - lo - 60, 1000)
    def line(lab, v, m, base=None):
        base = np.ones(len(ix), bool) if base is None else base
        m = m & base[j]; r, d, yy = T.r.to_numpy()[m], v[j][m], y[m]; n = len(ix) - lo; S1, C1 = np.bincount(j[m] - lo, r, n), np.bincount(j[m] - lo, minlength=n); w = v[lo:].astype(float)
        if d.sum() < 100: print(f"{lab:44s} too few ({d.sum()})"); return
        g = lambda q: (q @ S1) / (q @ C1) - ((1 - q) @ S1) / ((1 - q) @ C1); G0 = g(w); z = np.array([g(np.roll(w, x)) for x in sh])
        yr = [r[d & (yy == Y)].mean() - r[~d & (yy == Y)].mean() for Y in np.unique(yy) if (d & (yy == Y)).sum() >= 20 and (~d & (yy == Y)).sum() >= 20]
        e = [r[d & b].mean() - r[~d & b].mean() if (d & b).sum() >= 30 and (~d & b).sum() >= 30 else np.nan for b in ((yy <= 2009), (yy >= 2010) & (yy <= 2017), yy >= 2018, yy <= 2017)]
        x = lambda k: np.sort(r[d])[:-k].mean() - np.sort(r[~d])[:-k].mean()
        print(f"{lab:44s} {r[d].mean():+.2f} v {r[~d].mean():+.2f} = {G0:+.2f}R /{d.sum():<6d} spells {spells((v & base)[lo:]):3d} on {(v & base)[lo:].sum()/base[lo:].sum()*100:3.0f}% | 03-09 {e[0]:+.2f} 10-17 {e[1]:+.2f} 18-26 {e[2]:+.2f} (03-17 {e[3]:+.2f}) | yrs {sum(q < 0 for q in yr)}/{len(yr)} | less top 1 {x(1):+.2f} top 3 {x(3):+.2f} | shifts as bad {np.mean(z <= G0)*100:.1f}%")
    for su in ("pdh", "uar"):
        M = {N: ((T["rank"] <= N) & (T.setup == su)).to_numpy() for N in (10, 20, 30, 50)}; m = M[30]; v0 = on(sig())
        print(f"\n#### {'prior-day-high break' if su == 'pdh' else 'U&R'} (Top 30, 10 sessions unless said)")
        for N in M: line(f"Top {N}", v0, M[N])
        Y = ix.year.to_numpy()
        for A, B in ((2003, 2017), (2018, 2026), (2017, 2021), (2022, 2026)): line(f"years {A}-{B} only", v0, m, (Y >= A) & (Y <= B))
        line("this sign and QQQ overbought both on", v0 & twin, m); line("this sign on, QQQ overbought off", v0 & ~twin, m, ~twin)
        for K in (3, 5, 8, 10, 12, 15, 20, 30, 40): line(f"sessions after: {K}", on(sig(), K), m)
        for q in (3, 4, 5, 7, 10): line(f"swing bars {q}", on(sig(left=q)), m)
        for q in (1., 1.5, 2., 2.5, 3.): line(f"dip {q} ATR", on(sig(dip=q)), m)
        for q in (30, 45, 60, 90): line(f"first high up to {q} back", on(sig(look=q)), m)
        for q, lab in (("rsi", "RSI lower alone"), ("ppo", "PPO lower alone"), ("div", "both lower"), ("conf", "both higher (control)"), ("any", "any such new high")): line(lab, on(sig(kind=q)), m)
        for q in ("GSPC", "QQQ", "NDX"): line(f"read on {q}", on(sig(q)), m)
        cf = on(sig(kind="conf")); line("diverging v both-higher days only", v0 & ~cf, m, v0 ^ cf)
        line("among days SPY within 1% of 52w high", v0, m, near); line("without QQQ overbought days", v0, m, ~twin); line("QQQ overbought sign itself", twin, m)
        for N in (10, 20, 30, 50): line(f"QQQ overbought sign, 2003-2016 only, Top {N}", twin, M[N], Y <= 2016)
        line("QQQ overbought sign, 2003-2016, no divergence", twin & ~v0, m, (Y <= 2016) & ~v0)
        big = T.stop_atr.to_numpy() >= .1; line("stops >= 0.1 ATR", v0, m & big)
    print("\nsessions with both signs on", int((v0 & twin)[lo:].sum()), "of", int(v0[lo:].sum()), "divergence and", int(twin[lo:].sum()), "overbought")
    print("sign starts since 2024:", ", ".join(str(ix[k].date()) for k in np.flatnonzero(v0 & ~np.r_[False, v0[:-1]]) if ix[k].year >= 2024), "| last session", ix[-1].date(), "on" if v0[-1] else "off")


def exit_after(k, sig, below21):
    """PURE. (index to sell at once, index of the first close under the 21EMA after the signal) for a trade whose
    normal exit is bar k; sig = first signal bar while held, or None. Neither is ever later than k."""
    if sig is None or sig >= k: return k, k
    b = np.flatnonzero(below21[sig + 1:k + 1]); return sig, (sig + 1 + int(b[0]) if len(b) else k)


def use_job(s):
    """Top 30 RS entries of one stock with its own string state at the prior close, and exits driven by a string."""
    d = pd.DataFrame({k: G["F"][k][s] for k in ("open", "high", "low", "close", "volume")}); o, h, l, c = (d[k].to_numpy() for k in ("open", "high", "low", "close"))
    a, rk, wd, n = G["A"][s].to_numpy(), G["rank"][s].to_numpy(), G["wide"][s].to_numpy(), len(c); x = pd.Series(c)
    z = df.indicators(d.dropna()); E = strings(z); E["g"] = G["idx"].get_indexer(z.index[E.d]); E = E[E.g >= 0]
    st, cf = np.full(n, -1), np.zeros(n, bool); st[E.g] = E.n; cf[E.g[E.conf]] = True      # -1 = no new-high event that day
    e = {k: x.ewm(span=k, adjust=False, min_periods=k).mean().to_numpy() for k in (9, 10, 21)}; s50 = x.rolling(50).mean().to_numpy(); nb = next_below(c, s50); ma = (c - s50) / a; b21 = c < e[21]; out = []
    ev = np.flatnonzero(st >= 0)
    for j in range(WARM, n - 1):
        p = j - 1
        if not (wd[p] <= 30 or rk[p] <= 50) or not a[p] > 0 or np.isnan(c[j]): continue
        slip = SLIPPAGE_ATR * a[p]; T = []
        if h[j] > h[p]: T.append(("pdh", max(o[j], h[p]), l[p]))
        lev = {"pdl": l[p], "e9": e[9][p], "e10": e[10][p], "e21": e[21][p], "s50": s50[p]}; u = [q for q, v in lev.items() if l[j] < v < c[j]]
        if u and (c[j] - l[j]) / a[p] <= STOP_CAP and e[9][p] > e[9][p - 5] and e[21][p] > e[21][p - 5]: T.append(("uar", c[j], l[j]))
        q = ev[(ev <= p) & (ev > p - 20)]; last = q[-1] if len(q) else -1; w = q[ma[q] >= 3]
        base = dict(sym=s, date=G["idx"][j], rank=rk[p], wide=wd[p], ext=ma[p], steps=st[last] if len(q) else -1, conf=bool(len(q) and cf[last]), age=p - last if len(q) else 99,
                    best=st[w].max() if len(w) else -1, dma="e21" in u or "s50" in u)   # best = longest string at 3+ ATR in the last 20 sessions
        for su, en, sp in T:
            risk = en + slip - sp
            if not risk > 0: continue
            px, k = exit_trade(j, en, sp, o, l, c, nb, check_entry_day=su == "pdh")
            if px != px: continue
            r = lambda v, en=en, slip=slip, risk=risk: (v - slip - en - slip) / risk
            row = dict(base, setup=su, stop_atr=(en - sp) / a[p], r=r(px), hold=k - j)
            for lab, m in (("s1", st >= 1), ("s2", st >= 2), ("s3", st >= 3), ("cf", cf)):
                for D in (0, 3, 4):
                    f = np.flatnonzero(m[j + 1:k] & (ma[j + 1:k] >= D)) if k > j + 1 else []
                    sig = j + 1 + int(f[0]) if len(f) else None; now, tr = exit_after(k, sig, b21)
                    if sig is not None: row[f"now_{lab}_{D}"], row[f"tr_{lab}_{D}"] = r(c[now]), r(c[tr]) if tr < k else r(px)
            out.append(row)
    return out


def use(a):
    """Three uses of a stock's own string: at the entry, while holding, and for the pullback after it."""
    T = pd.read_pickle(a.trades); T["y"] = T.date.dt.year; mo = T.date.dt.to_period("M"); g = np.random.default_rng(1)
    def f(r): return f"{r.mean():+.2f}R /{len(r):<6d} win {(r > 0).mean()*100:2.0f}% 10R+ {(r >= 10).mean()*100:3.1f}%" if len(r) >= 40 else f"too few ({len(r)})"
    def boot(num, den, m):          # months resampled; share of draws with the difference at or above zero
        X = pd.DataFrame({"m": m, **{f"n{i}": v for i, v in enumerate(num)}, **{f"d{i}": v for i, v in enumerate(den)}}).groupby("m").sum().to_numpy(float); k = len(num)
        W = g.multinomial(len(X), np.ones(len(X)) / len(X), 2000) @ X; v = W[:, :k] / np.maximum(W[:, k:], 1); q = v[:, 0] - v[:, 1] if k == 2 else v[:, 0]; return f"{np.mean(q >= 0)*100:.0f}% of month draws >= 0"
    def cmp(lab, X, t, c):
        A, B = X[t], X[c]; s = f"  {lab:38s} {f(A.r)}"
        if len(A) >= 40:
            yr = [(y, A.r[A.y == y].mean() - B.r[B.y == y].mean()) for y in sorted(set(A.y)) if (A.y == y).sum() >= 10 and (B.y == y).sum() >= 10]
            s += f" | v control {A.r.mean()-B.r.mean():+.2f} worse yrs {sum(q < 0 for _, q in yr)}/{len(yr)} less top 3 {np.sort(A.r)[:-3].mean():+.2f} | " + boot((A.r.reindex(X.index).fillna(0), B.r.reindex(X.index).fillna(0)), (t * 1, c * 1), mo[X.index])
        print(s)
    ERA = (("2017-26", 2017, 2026), ("2017-21", 2017, 2021), ("2022-26", 2022, 2026), ("2003-16", 2003, 2016))
    for su, nm in (("pdh", "prior-day-high break"), ("uar", "U&R")):
        for era, lo, hi in ERA:
            B = T[(T.setup == su) & T.y.between(lo, hi)]; X = B[B["rank"] <= 30]; print(f"\n## A. Buying, {nm}, Top 30 RS, {era}. State = the stock's last new high in 10 sessions"); fr = X.age < 10
            print(f"  {'all entries':38s} {f(X.r)}"); C = fr & X.conf; print(f"  {'last high: both higher (control)':38s} {f(X.r[C])}")
            for k, m in (("1 step", X.steps == 1), ("2 steps", X.steps == 2), ("3+ steps", X.steps >= 3), ("2+ steps", X.steps >= 2)): cmp(k, X, fr & m, C)
            for D in (2, 3):
                Y = X[X.ext >= D]; fy = Y.age < 10; cmp(f"2+ steps, {D}-4 ATR over the 50-day", Y, fy & (Y.steps >= 2), fy & Y.conf)
            Y = B[(B.ext > 4) & (B.wide <= 30)]; fy = Y.age < 10; cmp("2+ steps, over 4 ATR (outside the list gate)", Y, fy & (Y.steps >= 2), fy & Y.conf)
        for era, lo, hi in ERA:
            X = T[(T.setup == su) & T.y.between(lo, hi) & (T["rank"] <= 30)]; print(f"\n## B. Holding, {nm}, Top 30 RS, {era}: act at the first signal while held v the normal 50SMA exit, same trades")
            for lab, nl in (("s1", "1+ steps"), ("s2", "2+ steps"), ("s3", "3+ steps"), ("cf", "both higher (control)")):
                for D in (0, 3, 4):
                    Y = X[X[f"now_{lab}_{D}"].notna()]
                    if len(Y) < 40: print(f"  {nl:22s} {D}+ ATR too few ({len(Y)})"); continue
                    s = f"  {nl:22s} {D}+ ATR /{len(Y):<5d} hold {Y.r.mean():+.2f}"
                    for k, kn in (("now", "sell at the close"), ("tr", "then exit under 21EMA")):
                        q = Y[f"{k}_{lab}_{D}"] - Y.r; yr = q.groupby(Y.y).mean()[Y.groupby("y").size() >= 10]; w = q.sort_values()
                        s += f" | {kn} {Y[f'{k}_{lab}_{D}'].mean():+.2f} ({q.mean():+.2f}; half off {q.mean()/2:+.2f}; better yrs {(yr > 0).sum()}/{len(yr)}; less 3 biggest misses {w[3:].mean():+.2f}; " + boot((q,), (np.ones(len(q)),), mo[Y.index]) + ")"
                    print(s)
    print("\n## C. Buying the pullback: U&R of the 21EMA or 50SMA, within 20 sessions of a new high made 3+ ATR over the 50-day")
    for era, lo, hi in ERA:
        X = T[(T.setup == "uar") & T.dma & T.y.between(lo, hi) & (T["rank"] <= 30)]; C = X.best == 0; print(f" {era}: all {f(X.r)}\n  {'longest string 0 (control)':38s} {f(X.r[C])}")
        for k, m in (("1 step", X.best == 1), ("2+ steps", X.best >= 2)): cmp(k, X, m, C)


def sell(a):
    """How often selling at the close of the signal beat the 50SMA exit, and by how much each way. Top 30 RS, last 10 years."""
    T = pd.read_pickle(a.trades); T = T[(T["rank"] <= 30) & (T.date.dt.year >= 2017)]
    for su in ("pdh", "uar"):
        for lab, nm in (("cf", "new high, both higher"), ("s1", "1+ steps"), ("s2", "2+ steps"), ("s3", "3+ steps")):
            for D in (0, 3, 4):
                Y = T[(T.setup == su) & T[f"now_{lab}_{D}"].notna()]; n = Y[f"now_{lab}_{D}"]; q = n - Y.r; w = q > 0
                print(f"{su} {nm:22s} {D}+ ATR n {len(Y):5d} | hold {Y.r.mean():+.2f} sell {n.mean():+.2f} | selling better {w.mean()*100:.0f}% of trades, by {q[w].mean():.2f}R; worse by {-q[~w].mean():.2f}R | 10R+ hold {(Y.r >= 10).mean()*100:.0f}% sell {(n >= 10).mean()*100:.0f}% | stop >= 0.1 ATR {q[Y.stop_atr >= .1].mean():+.2f}")


def sellcuts(a):
    """Hold v sell at the first 2+ string 3+ ATR up, last 10 years: list size, year, QQQ tape, 120-session cap, EV notes."""
    T = pd.read_pickle(a.trades); T = T[T.date.dt.year >= 2017]; c = df.load(Path(a.idx) / "QQQ.json").close
    up = {n: (c > c.rolling(n).mean()).shift() for n in (50, 200)}
    for su in ("pdh", "uar"):
        X = T[(T.setup == su) & T.now_s2_3.notna()]; g = lambda Y: f"n {len(Y):5d} hold {Y.r.mean():+.2f} sell {Y.now_s2_3.mean():+.2f} gap {(Y.now_s2_3 - Y.r).mean():+.2f}"
        for n in (10, 20, 30, 50): print(su, f"Top {n}", g(X[X["rank"] <= n]))
        X = X[X["rank"] <= 30]
        for n, u in up.items():
            m = u.reindex(X.date).to_numpy() == True  # noqa: E712
            print(su, f"entered with QQQ over its {n}-day", g(X[m]), "| under", g(X[~m]))
        k = X.hold >= 120; print(su, "at the 120-session cap", g(X[k]), "| rest", g(X[~k])); print(su, "stocks", X.sym.nunique(), "stock-months", X.groupby([X.sym, X.date.dt.to_period("M")]).ngroups)
        for col, nm in (("r", "hold"), ("now_s2_3", "sell")): v = X[col]; w = v > 0; print(su, nm, f"win {w.mean()*100:.0f}% avg win {v[w].mean():+.1f} avg loss {v[~w].mean():+.2f} 10R+ {(v >= 10).mean()*100:.1f}%")
        print(su, "gap by year", " ".join(f"{y}: {(Y.now_s2_3 - Y.r).mean():+.2f}/{len(Y)}" for y, Y in X.groupby(X.date.dt.year)))


def week10(a):
    """SPY and QQQ weekly, last 10 years only (indicators warmed on earlier bars). Runs of adjacent new-high weeks count once in `legs`."""
    for s in ("SPY", "QQQ"):
        z = df.indicators(weekly(df.load(Path(a.idx) / f"{s}.json"))); z["s10"] = z.close.rolling(10).mean(); E = outcomes(z, strings(z, "W"), (8, 13, 26), (5, 8, 10), "s10"); E = E[E.date >= z.index[-1] - pd.DateOffset(years=10)]
        print(f"## {s} weekly, {E.date.min().date()} to {E.date.max().date()}")
        for lab, m in (("both higher", E.conf), ("diverging", E.n >= 1), ("2+ in a row", E.n >= 2)):
            X = E[m & E.ret13.notna()]; print(f"  {lab:12s} n {len(X):3d} legs {X.p1.nunique():2d} | 5% drop in 8w {X.drop5_8.mean()*100:3.0f}% | 8% drop in 13w {X.drop8_13.mean()*100:3.0f}% | 10% drop in 26w {X.drop10_26.mean()*100:3.0f}% | avg 13w {X.ret13.mean():+.1f}% 26w {X.ret26.mean():+.1f}% | up after 13w {(X.ret13 > 0).mean()*100:.0f}%")


def shuffle_stat(X, t, c, g, n):
    """Mean R gap (t - c) with the labels reassigned n times among a month's stocks: the whole stock keeps one draw a month,
    so its several entries move together. Returns (actual gap, array of shuffled gaps)."""
    Y = X[t | c]; r = Y.r.to_numpy(); lab = t[Y.index].to_numpy(); mo = Y.date.dt.to_period("M"); gid = Y.groupby([mo, Y.sym]).ngroup().to_numpy(); u = pd.DataFrame({"g": gid, "m": mo.to_numpy(), "l": lab.astype(float)}).groupby("g").agg(m=("m", "first"), l=("l", "mean"))
    code = pd.factorize(u.m)[0]; share = u.l.to_numpy(); order = np.argsort(code, kind="stable"); gap = lambda w: (r * w).sum() / w.sum() - (r * (1 - w)).sum() / (1 - w).sum(); out = np.empty(n)
    for i in range(n): z = np.empty(len(u)); z[order] = share[np.lexsort((g.random(len(u)), code))]; out[i] = gap(z[gid])
    return gap(lab.astype(float)), out


def dip(a):
    """Split by entry and era so the shuffles run side by side."""
    T = pd.read_pickle(a.trades); T["y"] = T.date.dt.year; G["dip"] = T[T.age < 10]
    with Pool() as P: print("".join(P.map(dip_part, [(su, i) for su in ("uar", "pdh") for i in range(5)])) + dip_part(None))


def dip_part(w):
    """U&R in a stock stretched over its 50-day whose last new highs were a string: the full checks on the one entry result that stood out."""
    T = G["dip"]; g = np.random.default_rng(2); buf = []; print = lambda *x: buf.append(" ".join(map(str, x)) + "\n")   # noqa: A001
    def ev(r): w, q = r[r > 0], r[r <= 0]; s = np.sort(r); return f"{r.mean():+.2f}R /{len(r):<5d} win {len(w)/len(r)*100:2.0f}% (avg {w.mean():+.1f} / {q.mean():+.2f}) 10R+ {(r >= 10).mean()*100:.1f}% less top 1/3/5 {s[:-1].mean():+.2f} {s[:-3].mean():+.2f} {s[:-5].mean():+.2f}" if len(r) >= 20 else f"n {len(r)}"
    ERA = (("last 10 years", 2017, 2026), ("2017-21", 2017, 2021), ("2022-26", 2022, 2026), ("2003-16", 2003, 2016), ("all", 2003, 2026))
    def line(lab, X, k, noise=0, hi=99):
        t, c = X.steps.between(k, hi), X.conf
        if t.sum() < 20 or c.sum() < 20: print(f"  {lab:34s} too few ({t.sum()})"); return
        A, B = X.r[t], X.r[c]; ya, yb = X[t].groupby("y").r.agg(["mean", "size"]), X[c].groupby("y").r.mean(); ya = ya[ya["size"] >= 5]; q = (ya["mean"] - yb).dropna(); s = f"  {lab:34s} {A.mean():+.2f}/{len(A):<4d} v {B.mean():+.2f}/{len(B):<5d} gap {A.mean()-B.mean():+.2f} (control less top 3 {np.sort(B)[:-3].mean():+.2f}) worse yrs {(q < 0).sum()}/{len(q)}"
        if noise: v, sh = shuffle_stat(X, t, c, g, noise); s += f" | shuffles as bad {(sh <= v).mean()*100:.1f}%"
        print(s)
    for su, nm in (("uar", "U&R"), ("pdh", "prior-day-high break")):
        for i, (era, lo, hi) in enumerate(ERA):
            if w != (su, i): continue
            X = T[(T.setup == su) & T.y.between(lo, hi)]; print(f"\n## {nm}, {era}: string (2+) v both higher, last new high in 10 sessions")
            for d0, d1 in ((0, 1), (1, 2), (2, 3), (3, 4), (2, 4)): line(f"Top 30, {d0}-{d1} ATR over the 50-day", X[(X["rank"] <= 30) & (X.ext >= d0) & (X.ext < d1)], 2, 300)
            line("Top 30 before the gate, 4+ ATR", X[(X.wide <= 30) & (X.ext >= 4)], 2, 300); Z = X[(X.ext >= 2) & (X.ext < 4)]
            for k, h, kn in ((1, 1, "exactly 1 step"), (2, 2, "exactly 2"), (3, 99, "3+")): line(f"Top 30, 2-4 ATR, {kn}", Z[Z["rank"] <= 30], k, 0, h)
            for n in (10, 20, 50): line(f"Top {n}, 2-4 ATR", Z[Z["rank"] <= n], 2, 300)
            line("Top 30, 2-4 ATR, stop >= 0.1 ATR", Z[(Z["rank"] <= 30) & (Z.stop_atr >= .1)], 2)
            for q in (5, 3): line(f"Top 30, 2-4 ATR, high in {q} sessions", Z[(Z["rank"] <= 30) & (Z.age < q)], 2)
    if w: return "".join(buf)
    X = T[(T.setup == "uar") & (T["rank"] <= 30) & T.ext.between(2, 4) & (T.y >= 2017)]; t = X.steps >= 2; print("\n## EV notes, U&R, Top 30, 2-4 ATR, last 10 years"); print("  string     ", ev(X.r[t].to_numpy())); print("  both higher", ev(X.r[X.conf].to_numpy()))
    print("  by year string / both higher:", " ".join(f"{y}: {X.r[t & (X.y == y)].mean():+.2f}/{(t & (X.y == y)).sum()} {X.r[X.conf & (X.y == y)].mean():+.2f}" for y in sorted(set(X.y))))
    return "".join(buf)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=("dist", "index", "build", "trades", "bar", "usebuild", "use", "week10", "dip", "sell", "sellcuts"))
    for o in ("bars", "idx", "trades", "out", "top"): ap.add_argument("--" + o)
    a = ap.parse_args(); (build if a.mode == "usebuild" else globals()[a.mode])(a)
