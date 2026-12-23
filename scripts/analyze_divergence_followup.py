#!/usr/bin/env python3
"""Divergence follow-up (DIVERGENCE-FOLLOWUP, 2026-12-23): chart-style RSI + PPO divergences.

Questions (owner): why wait 5 bars to confirm a swing; do divergences resolve at the 50-day;
does RSI + PPO diverging together on SPY/QQQ warn of a stall; does the bullish mirror work with
real entries. Results: knowledge/divergence-followup-2026-12.md (Rerun block there).

  python3 scripts/analyze_divergence_followup.py index  --idx DIR
  python3 scripts/analyze_divergence_followup.py stocks --bars DIR            # DIR has SPY.json too
  python3 scripts/analyze_divergence_followup.py gate   --idx DIR --trades momrank_trades.pkl --bars DIR  # j = SPY session index
DIR holds Yahoo chart v8 daily JSON per symbol (stocks 10y; index files GSPC IXIC NDX SPY QQQ, max history;
`index --fetch` downloads the index files).

Event: swing high = highest high of LEFT bars before and `right` bars after; compared with the HIGHEST earlier
swing high 5-60 sessions back; must be a higher high with a dip >= DIP_ATR between. "div" = RSI (peak within a
bar of the swing) AND PPO line lower; "conf" = both higher. Lows mirror it. Everything is read at the close of
the day the swing is known (swing + right). No look-ahead. Universe = today's members (survivorship).
"""
import argparse, json, sys, urllib.request, warnings
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_radar_tails import ohlc_from_chart
warnings.filterwarnings("ignore")

LEFT = 5              # bars to the left of a swing (PR #655's piv5)
RIGHTS = (0, 1, 2, 3, 5, 8)  # confirmation waits compared
LOOK = 60             # how far back the first peak may be, sessions
DIP_ATR = 2.0         # min pullback between the peaks, ATR(14)
MA_TOUCH_ATR = 0.25   # "met the 50-day" = low within this many ATR of the SMA(50)
MA_MIN_DIST = 1.0     # only events at least this far from the SMA(50) can "go back to" it
SLIP = 0.02           # ATR per side, as in analyze_r_expectancy
MIN_DVOL = 15e6       # 20-session dollar volume floor for stocks
BASE_STEP = 20        # every Nth session sampled as an ordinary day
WAIT_ENTRY = 10       # sessions after confirmation in which an entry may trigger
INDEX = {"GSPC": "^GSPC", "IXIC": "^IXIC", "NDX": "^NDX", "SPY": "SPY", "QQQ": "QQQ"}
# First year Yahoo carries a real daily high/low (before: close only).
INDEX_FROM = {"GSPC": 1962, "IXIC": 1985, "NDX": 1985, "SPY": 1993, "QQQ": 1999}


def load(p):
    try:
        d = ohlc_from_chart(json.loads(Path(p).read_text()))
        return d[d.close.notna()]
    except Exception:
        return pd.DataFrame()


def indicators(d):
    """RSI(14, Wilder), PPO line (12/26 EMA, %), ATR(14), SMA(50), EMA(21)."""
    c = d.close; x = c.diff()
    w = lambda s: s.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    e = lambda n: c.ewm(span=n, adjust=False, min_periods=n).mean()
    pc = c.shift()
    tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
    return d.assign(rsi=100 - 100 / (1 + w(x.clip(lower=0)) / w(-x.clip(upper=0))), ppo=(e(12) / e(26) - 1) * 100,
                    atr=tr.rolling(14).mean(), s50=c.rolling(50).mean(), e21=e(21), s200=c.rolling(200).mean())


def swings(x, left, right):
    """Indices whose value is >= every one of `left` bars before and `right` bars after (all known)."""
    s = pd.Series(x); ok = s >= s.shift(1).rolling(left).max()
    if right:
        ok &= s >= s[::-1].shift(1).rolling(right).max()[::-1]
    return np.flatnonzero(ok.to_numpy())


def events(sym, z, side, right=5, dip=DIP_ATR, hor=(10, 20, 40, 60), look=LOOK):
    s = 1 if side == "bear" else -1
    c, r, p, A, m50 = (z[k].to_numpy() for k in ("close", "rsi", "ppo", "atr", "s50"))
    H, L = (z.high.to_numpy(), z.low.to_numpy()) if s == 1 else (-z.low.to_numpy(), -z.high.to_numpy())
    C, M = s * c, s * m50; n = len(c)
    rs = pd.Series(s * r)
    first = swings(H, LEFT, LEFT); out = []
    rlive = np.fmax(rs, rs.shift()).to_numpy()                      # known at the swing bar
    rfull = rs.rolling(3, center=True, min_periods=2).max().to_numpy()
    for i in swings(H, LEFT, right):
        d = i + right
        if i < 60 or d >= n - 1 or not A[d] > 0 or not np.isfinite(M[d]):
            continue
        q = first[(first <= i - LEFT) & (first >= i - look)]
        if not len(q):
            continue
        k = q[np.argmax(H[q])]
        if H[i] <= H[k] or H[k] - L[k:i + 1].min() < dip * A[k]:
            continue
        ri = rfull[i] if right else rlive[i]
        e = dict(sym=sym, d=d, i=i, k=k, date=z.index[d], side=side, r0=s * rfull[k], r1=s * ri,
                 rd=ri < rfull[k], pd_=s * p[i] < s * p[k], gap=rfull[k] - ri,
                 dist=(H[i] - C[d]) / A[d], mv=H[i] / H[k] - 1 if s == 1 else 1 - H[i] / H[k],
                 ma=(C[d] - M[d]) / A[d], up200=c[d] > z.s200.iat[d])
        fh, fl, fc, fm = H[d + 1:], L[d + 1:], C[d + 1:], M[d + 1:]
        a = A[d]
        first_ix = lambda b: (int(np.argmax(b)) + 1) if b.any() else 9999
        e["t_new"] = first_ix(fh[:120] > H[i])
        e["t_ma"] = first_ix(fl[:120] <= fm[:120] + MA_TOUCH_ATR * a)
        e["t_cl"] = first_ix(fc[:120] < fm[:120])
        e["t_dn"], e["t_up"] = first_ix(fl[:40] <= C[d] - 3 * a), first_ix(fh[:40] >= C[d] + 3 * a)
        e["left"] = n - 1 - d
        e["t_5"] = first_ix(fl[:120] <= (H[i] * .95 if s == 1 else H[i] * 1.05))
        for h in hor:
            e[f"ret{h}"] = s * (c[d + h] / c[d] - 1) * 100 if d + h < n else np.nan
        # share of the gap to the 50-day closed by price moving (rest: the average caught up)
        if e["t_ma"] <= 40 and e["ma"] >= MA_MIN_DIST:
            j_ = d + e["t_ma"]; e["pmove"] = (C[d] - L[j_]) / a
        t = d + e["t_ma"]                                            # what happens after the first touch
        if e["t_ma"] <= 40 and t + 20 < n:
            b = C[t]; x_ = first_ix(H[t + 1:t + 21] >= b + 2 * A[t]); y_ = first_ix(L[t + 1:t + 21] <= b - 2 * A[t])
            e["held"] = float(x_ < y_) if min(x_, y_) < 9999 else np.nan
        out.append(e)
    return out


def finish(E):
    E = E.copy()
    E["div"], E["conf"] = E.rd & E.pd_, ~E.rd & ~E.pd_
    for h in (10, 20, 40):
        ok = E.left >= h
        E[f"new{h}"] = np.where(ok, E.t_new <= h, np.nan); E[f"ma{h}"] = np.where(ok, E.t_ma <= h, np.nan)
        E[f"cl{h}"] = np.where(ok, E.t_cl <= h, np.nan)
    ok = E.left >= 40
    E["against"] = np.where(ok, (E.t_dn <= E.t_up) & (E.t_dn < 9999), np.nan)
    E["ma_first"] = np.where(ok, (E.t_ma <= 40) & (E.t_ma <= E.t_new), np.nan)
    E["drop5"] = np.where(ok, (E.t_5 <= 40) & (E.t_5 <= E.t_new), np.nan)
    return E


def matched(X, y, by=("dist", "ma"), t="t"):
    """Treated minus control inside cells of `by` quantiles x year block; SE clustered by month."""
    Z = X[X[y].notna()].copy(); nq = 4 if len(Z) > 3000 else 2 if len(Z) > 120 else 1
    for b in by:
        Z["_" + b] = pd.qcut(Z[b].rank(method="first"), nq, labels=False)
    Z["_y"] = Z.date.dt.year if len(Z) > 3000 else Z.date.dt.year // 10
    k = ["_" + b for b in by] + ["_y"]; g = Z.groupby(k)[t]
    n1 = g.transform("sum"); n0 = g.transform("size") - n1; keep = (n1 > 0) & (n0 > 0)
    Z, n1, n0 = Z[keep], n1[keep], n0[keep]
    if not len(Z):
        return np.nan, np.nan
    T = Z[t].to_numpy(bool); w = np.where(T, 1., -n1 / n0) / T.sum()
    mu = Z.groupby(k + [t])[y].transform("mean")
    return float((w * Z[y]).sum()), float(np.sqrt(((w * (Z[y] - mu)).groupby(Z.date.dt.to_period("M")).sum() ** 2).sum()))


def row(lab, X, cols, by=("dist", "ma")):
    n1, n0 = int(X.t.sum()), int((~X.t).sum()); s = f"{lab:34s}{n1:6d}/{n0:<6d}"
    if min(n1, n0) < 15:
        print(s + " too few"); return
    for y in cols:
        m = 1 if y.startswith("ret") else 100; e, se = matched(X, y, by)
        s += f"| {y} {X[y][X.t].mean()*m:.1f} v {X[y][~X.t].mean()*m:.1f} [{e*m:+.1f} ({se*m:.1f})] "
    print(s)


def dc(E):
    X = E[E["div"] | E["conf"]]; return X.assign(t=X["div"])


# ---- bullish entries -------------------------------------------------------------------------------------
def entries(z, E):
    """First prior-day-high break and first undercut & rally (of the prior low / the swing low) in the
    WAIT_ENTRY sessions after a bullish event is known; stop = prior day's low (break) or entry-day low (U&R,
    bought at the close); plus buying the confirmation close."""
    o, h, l, c, A, s50, e21 = (z[k].to_numpy() for k in ("open", "high", "low", "close", "atr", "s50", "e21")); n = len(c); out = []
    def trade(j, px, stop, ma, intraday, wait_above=False):
        # ledger exit: first close below the average after entry; wait_above: only once it has closed above it
        en = px + SLIP * A[j]; R = en - stop
        if not R > 0: return np.nan
        if intraday and l[j] <= stop: return (min(stop, px) - SLIP * A[j] - en) / R  # order unknown: count as stopped
        arm = not wait_above or c[j] > ma[j]
        for t in range(j + 1, min(n, j + 121)):
            if l[t] <= stop: return (min(o[t], stop) - SLIP * A[t] - en) / R
            if arm and c[t] < ma[t]: return (c[t] - SLIP * A[t] - en) / R
            arm |= c[t] > ma[t]
        t = min(n - 1, j + 120); return (c[t] - SLIP * A[t] - en) / R
    for e in E:
        d, i = e["d"], e["i"]
        got = {"confirm": (d, c[d], l[i], False)}
        for j in range(d + 1, min(n - 1, d + 1 + WAIT_ENTRY)):
            if "pdh" not in got and h[j] > h[j - 1]: got["pdh"] = (j, max(o[j], h[j - 1]), l[j - 1], True)
            if "ur_prior" not in got and l[j] < l[j - 1] and c[j] > l[j - 1]: got["ur_prior"] = (j, c[j], l[j], False)
            if "ur_swing" not in got and l[j] < l[i] and c[j] > l[i]: got["ur_swing"] = (j, c[j], l[j], False)
        for k, (j, px, st, intr) in got.items():
            out.append(dict(sym=e["sym"], date=z.index[j], setup=k, div=e["rd"] and e["pd_"], conf=not e["rd"] and not e["pd_"],
                            owner=e["r0"] <= 30 < e["r1"], stop=(px - st) / A[j], r50=trade(j, px, st, s50, intr), r21=trade(j, px, st, e21, intr), r50w=trade(j, px, st, s50, intr, True)))
    return out


def hash_day(s):
    """Fixed per-symbol offset so ordinary days are not the same dates for every stock."""
    return sum(map(ord, s)) % BASE_STEP


def job(a):
    f, quick = a; d = load(f)
    if len(d) < 260: return [], []
    s = Path(f).stem; z = indicators(d); dv = (d.close * d.volume).rolling(20).mean().to_numpy(); ev, tr = [], []
    c, m, A, l = (z[k].to_numpy() for k in ("close", "s50", "atr", "low")); n = len(c)
    for t in range(60 + hash_day(s), n - 1, BASE_STEP):             # ordinary days, for the 50-day question
        if A[t] > 0 and dv[t] >= MIN_DVOL and (c[t] - m[t]) / A[t] >= MA_MIN_DIST:
            b = l[t + 1:t + 121] <= m[t + 1:t + 121] + MA_TOUCH_ATR * A[t]
            ev.append(dict(sym=s, d=t, date=z.index[t], side="base", right=5, ma=(c[t] - m[t]) / A[t], rd=False, pd_=False,
                           t_ma=int(np.argmax(b)) + 1 if b.any() else 9999, left=n - 1 - t, t_new=9999, t_cl=9999, t_dn=9999, t_up=9999, t_5=9999))
    for side in ("bear", "bull"):
        for R in ((5,) if quick else RIGHTS) if side == "bear" else ((2, 5) if quick else (0, 2, 5)):
            X = [dict(e, right=R) for e in events(s, z, side, R) if dv[e["d"]] >= MIN_DVOL]; ev += X
            if side == "bull" and R in (2, 5): tr += [dict(t, right=R) for t in entries(z, X)]
    return ev, tr


def ma_table(E, lab, by=("ma", "dist")):
    X = dc(E[E.ma >= MA_MIN_DIST])
    row(lab, X, ("ma10", "ma20", "ma40", "cl40", "ma_first", "held"), by)
    q = lambda b: X[b & (X.t_ma <= 120) & (X.left >= 120)].t_ma.median()
    print(f"{'':34s} median distance to 50-day {X.ma[X.t].median():.1f} v {X.ma[~X.t].median():.1f} ATR; median sessions to touch, of those that did in 120: {q(X.t):.0f} v {q(~X.t):.0f}; "
          f"median price move to the touch {X.pmove[X.t].median():.1f} v {X.pmove[~X.t].median():.1f} ATR")


def stocks(a):
    fs = [str(f) for f in sorted(Path(a.bars).glob("*.json")) if f.stem not in ("SPY", "QQQ")]
    with Pool() as P: R = P.map(job, [(f, a.quick) for f in fs], chunksize=25)
    E = finish(pd.DataFrame([e for r in R for e in r[0]])); T = pd.DataFrame([t for r in R for t in r[1]])
    print("## 1. How long to wait: single stocks, RSI+PPO both diverging v both confirming")
    for R_ in sorted(E[E.side == "bear"].right.unique()):
        X = dc(E[(E.side == "bear") & (E.right == R_)]); print(f"wait {R_}: median ATR below the high {X.dist[X.t].median():.2f}", end="  "); row("", X, ("against", "new20", "ret20"))
    print("\n## 2. Back to the 50-day (events >= 1 ATR from it), matched on distance to it + year")
    for side in ("bear", "bull"):
        for R_ in ((5,) if a.quick else (0, 5)):
            Y = E[(E.side == side) & (E.right == R_)]; ma_table(Y, f"{side} wait {R_}")
        for lab, f in (("2016-21", Y.date.dt.year <= 2021), ("2022-26", Y.date.dt.year >= 2022), ("ma 1-3 ATR", Y.ma.between(1, 3)), ("ma 3-6 ATR", Y.ma.between(3, 6)), ("ma > 6 ATR", Y.ma > 6)):
            ma_table(Y[f], f"  {side} wait 5, {lab}")
    Y = E[(E.right == 5) & (E.ma >= MA_MIN_DIST)]
    for lab, k in (("divergence", "div"), ("confirmed high", "conf")):
        X = Y[((Y.side == "bear") & Y[k]) | (Y.side == "base")]; row(f"{lab} v ordinary day", X.assign(t=X.side == "bear"), ("ma10", "ma20", "ma40"), ("ma",))
    print("\n## 4. Bullish divergence + real entries (R after slippage; 50SMA / 21EMA close exits)")
    T["yr"] = pd.to_datetime(T.date).dt.year; T = T[T.r50.notna()]
    f = lambda x, k: f"{x[k].mean():+.2f}R" if len(x) else "-"
    for R_ in (2, 5):
        for su in ("confirm", "pdh", "ur_prior", "ur_swing"):
            t = T[(T.right == R_) & (T.setup == su)]
            for lab, x in (("div", t[t["div"]]), ("div & RSI<=30 then >30", t[t["div"] & t.owner]), ("no div (both confirm)", t[t.conf])):
                h1, h2 = x[x.yr <= 2021], x[x.yr >= 2022]; w = x.r50 > 0; chk = x[x.stop >= .1]
                yy = x.groupby("yr").r50.mean()
                print(f"wait {R_} {su:9s}{lab:24s} n {len(x):6d} stop {x.stop.median():.2f} | 50SMA {f(x,'r50')} (stops>=.1 {f(chk,'r50')}) win {w.mean()*100:.0f}% avg win {x.r50[w].mean():.1f} loss {x.r50[~w].mean():.2f} 10R+ {(x.r50>=10).mean()*100:.1f}% ex-top3 {np.sort(x.r50)[:-3].mean():+.2f} | halves {f(h1,'r50')} {f(h2,'r50')} yrs+ {(yy>0).sum()}/{len(yy)} | 21EMA {f(x,'r21')} | 50SMA exit only after a close above it {f(x,'r50w')}")


def index(a):
    D = {}
    for s, y in INDEX_FROM.items():
        p = Path(a.idx) / f"{s}.json"
        if a.fetch and not p.exists():
            u = f"https://query1.finance.yahoo.com/v8/finance/chart/{INDEX[s].replace('^', '%5E')}?period1=-1500000000&period2=1900000000&interval=1d"
            p.write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40).read())
        d = load(p); D[s] = indicators(d[d.index.year >= y])
    ev = lambda s, **k: finish(pd.DataFrame(events(s, D[s], k.pop("side", "bear"), **k)))
    cols = ("new10", "new20", "new40", "against", "drop5", "ret20", "ret40", "ret60")
    print("## 3a. RSI+PPO both diverging v both confirming, wait 5")
    B = {s: ev(s) for s in D}
    for s, E in B.items():
        X = dc(E); row(s, X, cols); print(f"{'':10s}median sessions to the next new high {X.t_new[X.t & (X.left>=120)].clip(upper=121).median():.0f} v {X.t_new[~X.t & (X.left>=120)].clip(upper=121).median():.0f}")
    print("-- by era"); 
    for s, cuts in (("GSPC", (1962, 1978, 1993, 2010, 2027)), ("IXIC", (1985, 1999, 2010, 2027)), ("NDX", (1985, 1999, 2010, 2027))):
        for lo, hi in zip(cuts, cuts[1:]): row(f"{s} {lo}-{hi-1}", dc(B[s][B[s].date.dt.year.between(lo, hi - 1)]), cols[1:6])
    print("-- wait"); 
    for s in ("GSPC", "NDX"):
        for R_ in RIGHTS: E = ev(s, right=R_); row(f"{s} wait {R_} ({E.dist.median():.1f} ATR late)", dc(E), cols[1:6])
    print("-- other definitions (wait 5)")
    for s in ("GSPC", "NDX"):
        E = B[s]
        for lab, t, q in (("RSI only", E.rd, ~E.rd), ("PPO only", E.pd_, ~E.pd_), ("70 rule", (E.r0 >= 70) & (E.r1 < 70), (E.r0 >= 70) & (E.r1 >= 70)), ("both, RSI 5+ lower", E["div"] & (E.gap >= 5), E.conf), ("both, RSI 10+ lower", E["div"] & (E.gap >= 10), E.conf), ("both, above 200d", E["div"] & E.up200, E.conf & E.up200), ("both, 3+ ATR over 50d", E["div"] & (E.ma >= 3), E.conf & (E.ma >= 3))):
            X = E[t | q]; row(f"{s} {lab}", X.assign(t=t[t | q]), cols[1:6])
        for dp in (1, 3, 4): row(f"{s} dip {dp} ATR", dc(ev(s, dip=dp)), cols[1:6])
        for lk in (30, 90): row(f"{s} look {lk}", dc(ev(s, look=lk)), cols[1:6])
    print("\n## 3b. 50-day"); 
    for s in ("GSPC", "NDX", "SPY", "QQQ"): ma_table(B[s], s)
    print("\n## 3c. Bullish mirror")
    for s in ("GSPC", "NDX", "SPY", "QQQ"): row(s, dc(ev(s, side="bull")), cols[1:])
    print("\n## 3d. Noise: labels circularly shifted, share of 500 shifts with a gap this low or lower (new20)")
    g = np.random.default_rng(1)
    for s in ("GSPC", "NDX"):
        X = dc(B[s]); L = X.t.to_numpy(); e0 = matched(X, "new20")[0]
        z = [matched(X.assign(t=np.roll(L, int(g.integers(5, len(L) - 5)))), "new20")[0] for _ in range(500)]
        print(s, f"{e0*100:+.1f}", "share", np.mean(np.array(z) <= e0), "5th pct", round(np.nanpercentile(z, 5) * 100, 1))
    print("-- the reading at the close of the high itself (wait 0), 3 ATR down before 3 ATR up")
    for s, cuts in (("GSPC", (1962, 1978, 1993, 2010, 2027)), ("NDX", (1985, 1999, 2010, 2027)), ("IXIC", (1985, 1999, 2010, 2027)), ("SPY", (1993, 2010, 2027)), ("QQQ", (1999, 2010, 2027))):
        E = dc(ev(s, right=0)).reset_index(drop=True); row(f"{s} all", E, ("against", "new20", "ret10", "ret20", "ret40"))
        for lo, hi in zip(cuts, cuts[1:]): row(f"  {lo}-{hi-1}", E[E.date.dt.year.between(lo, hi - 1)], ("against", "ret20"))
        L = E.t.to_numpy(); e0 = matched(E, "against")[0]
        z = [matched(E.assign(t=np.roll(L, int(g.integers(20, len(L) - 20)))), "against")[0] for _ in range(300)]
        print("  share of shifts this high", np.mean(np.array(z) >= e0))
    print("\n## 3e. Every SPY / QQQ divergence since 2020")
    for s in ("SPY", "QQQ"):
        for _, e in B[s][B[s]["div"] & (B[s].date >= "2020")].iterrows():
            z = D[s]; print(f"{s} {z.index[e.k].date()}->{z.index[e.i].date()} RSI {e.r0:.0f}->{e.r1:.0f} known {e.date.date()} | new high in {e.t_new if e.t_new<9999 else '>120/none'} | 50d in {e.t_ma if e.t_ma<9999 else '-'} | 5% off the high first {bool(e.t_5<e.t_new)} | 20d {e.ret20:+.1f}% 40d {e.ret40:+.1f}%")


def gate(a):
    """Do long entries do worse in the K sessions after SPY / QQQ shows a divergence? State known at the prior close.

    U&R = the ledger's any-U&R trade (uar_trades: 9/21 EMA rising, stop cap). Noise = the on-sessions moved along
    the calendar (circular shift), same count and run lengths; the latest event sets the state (a confirmed high ends a window); `grid` = share of shifts whose best cell in the whole
    K x wait x index grid of that list / setup is as bad as the real best (in z units)."""
    from analyze_momentum_rank import uar_trades
    T = pd.read_pickle(a.trades); dates = load(Path(a.bars) / "SPY.json").index; n = len(dates)
    D = {s: indicators(load(Path(a.idx) / f"{s}.json")) for s in ("SPY", "QQQ")}
    q = D["QQQ"]; dd = q.close / q.close.rolling(252, min_periods=60).max() - 1
    calm = (dd <= -.08).rolling(120, min_periods=1).max() == 0
    twin = np.r_[False, ((q.rsi > 70) & calm).reindex(dates, fill_value=False).to_numpy(bool)[:-1]]
    s2 = D["SPY"]; up = np.r_[False, (s2.close > s2.close.rolling(200).mean()).reindex(dates, fill_value=False).to_numpy(bool)[:-1]]
    st = {}
    for s in D:
        for R_ in (0, 2, 5):
            E = finish(pd.DataFrame(events(s, D[s], "bear", R_))).sort_values("d")
            for K in (5, 10, 15, 20, 30, 40):
                v = np.zeros(n, int)
                for _, e in E.iterrows():
                    if e["div"] or e["conf"]:
                        p = dates.searchsorted(e.date)
                        if p < n and dates[p] == e.date: v[p + 1:p + 1 + K] = 2 if e["div"] else 1
                st[s, R_, K] = v
    print("\n## 5. Long entries in the K sessions after an index divergence, 50SMA exit, R after slippage")
    g = np.random.default_rng(1); shifts = g.integers(60, n - 60, 1000); U = uar_trades(T)
    for N in (20, 30, 50):
        for lab, B in (("U&R", U), ("prior-day-high", T[T.setup == "pdh"])):
            X = B[B[f"in_rs{N}"] & B.r_s50.notna()]; j = X.j.to_numpy(); r = X.r_s50.to_numpy(); y = X.year.to_numpy(); sa = X.stop_atr.to_numpy()
            S1, C1 = np.bincount(j, r, n), np.bincount(j, minlength=n)
            def gap(m, S1=S1, C1=C1):
                a_, b_ = m @ S1, m @ C1; return a_ / b_ - (S1.sum() - a_) / (C1.sum() - b_)
            print(f"\n### Top {N} {lab}: all {r.mean():+.2f}R / {len(r)}"); zr, zs = [], np.zeros((0, len(shifts)))
            for (s, R_, K), v in st.items():
                m = (v == 2).astype(float); G = gap(m); sh = np.array([gap(np.roll(m, k)) for k in shifts]); sd = sh.std()
                zr.append((G - sh.mean()) / sd); zs = np.vstack([zs, (sh - sh.mean()) / sd])
                if K not in (5, 10, 20, 40): continue
                f = lambda b, r=r: f"{r[b].mean():+.2f}" if b.sum() > 20 else "  - "
                d, c, o = v[j] == 2, v[j] == 1, v[j] == 0; h = y <= 2021
                yr = [(r[d & (y == Y)].mean() - r[~d & (y == Y)].mean()) for Y in np.unique(y) if (d & (y == Y)).sum() > 10]
                w = r[d] > 0
                print(f"{s} wait {R_} K{K:<2d} div {f(d)}R/{d.sum():<5d} conf {f(c)} neither {f(o)} | halves div {f(d&h)} {f(d&~h)} other {f(~d&h)} {f(~d&~h)} | worse yrs {sum(x<0 for x in yr)}/{len(yr)} | win {w.mean()*100:.1f}% avg win {r[d][w].mean():.1f} loss {r[d][~w].mean():.2f} stops>=.1 {f(d&(sa>=.1))} v {f(~d&(sa>=.1))} 10R+ {(r[d]>=10).mean()*100:.1f}% v {(r[~d]>=10).mean()*100:.1f}% | rest ex-top3 {np.sort(r[~d])[:-3].mean():+.2f} | no twin {f(d&~twin[j])} | SPY>200d div {f(d&up[j])} other {f(~d&up[j])} | shifts as bad {np.mean(sh<=G)*100:.1f}% runs {int((np.diff(m)==1).sum())}")
            print(f"grid: best z {min(zr):.2f}; share of shifts with a cell that bad {np.mean(zs.min(0) <= min(zr))*100:.1f}%")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=("index", "stocks", "gate")); ap.add_argument("--fetch", action="store_true"); ap.add_argument("--quick", action="store_true", help="wait-5 (bull 2, 5) only, ~1 min")
    for o in ("bars", "idx", "trades"): ap.add_argument("--" + o)
    a = ap.parse_args(); globals()[a.mode](a)
