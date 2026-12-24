"""lg_features.py — generic stock-day features for the leader-greens studies (ours, 2026-12-24).

own_features(D) yields (name, family, definition, frame-or-market-series). Every frame uses rows <= t only.
read(D, rows, cols) evaluates them at (session row, ticker col) pairs without holding all frames at once.
library(D, rows, cols) adds the repo's shared feature list (scripts/feature_library.py, 165 features).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import lg_core as g


def _ret(C, n):
    return (C / C.shift(n) - 1) * 100


def _rsi(C, n=14):
    d = C.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return 100 * up / (up + dn).where(up + dn > 0)


def _since(hit):
    a = hit.to_numpy(bool)
    row = np.arange(len(a))[:, None]
    last = np.maximum.accumulate(np.where(a, row, -1), axis=0)
    return pd.DataFrame(np.where(last >= 0, row - last, np.nan), index=hit.index, columns=hit.columns)


def _streak(on):
    a = on.to_numpy(bool).astype(np.int32)
    out = np.zeros_like(a)
    for r in range(len(a)):
        out[r] = (out[r - 1] + 1) * a[r] if r else a[r]
    return pd.DataFrame(out, index=on.index, columns=on.columns)


def own_features(D):
    C, H, L, O, V, A = D["C"], D["H"], D["L"], D["O"], D["V"], D["A"]
    RS, liq = D["RS"], D["liq"]
    atrp = A / C * 100
    # --- strength / RS ---
    yield "rs", "strength", "RS rating 1-99 (app definition)", RS
    for n in (5, 10, 21, 63):
        yield f"rs_chg{n}", "strength", f"RS rating change over {n} sessions", RS - RS.shift(n)
    for n in (21, 63):
        yield f"rs_max{n}", "strength", f"highest RS rating in {n} sessions", RS.rolling(n, min_periods=1).max()
        yield f"rs_min{n}", "strength", f"lowest RS rating in {n} sessions", RS.rolling(n, min_periods=1).min()
    yield "rs_days90_63", "strength", "sessions with RS >= 90 in the last 63", (RS >= 90).rolling(63, min_periods=1).sum()
    yield "rs_days80_126", "strength", "sessions with RS >= 80 in the last 126", (RS >= 80).rolling(126, min_periods=1).sum()
    yield "rs_streak90", "strength", "sessions in a row with RS >= 90", _streak(RS >= 90)
    for n in (5, 10, 21, 42, 63, 126, 189, 252):
        yield f"ret{n}", "strength", f"% return over {n} sessions", _ret(C, n)
    spy = D["spy"]
    qqq = D["qqq"]
    rl = C.div(spy, axis=0)
    rlq = C.div(qqq, axis=0)
    for n in (63, 126, 252):
        yield f"rsl_dd{n}", "strength", f"RS line (close/SPY) % below its {n}-session high", (rl / rl.rolling(n, min_periods=n // 2).max() - 1) * 100
    yield "rslq_dd252", "strength", "RS line vs QQQ % below its 252-session high", (rlq / rlq.rolling(252, min_periods=126).max() - 1) * 100
    for n in (10, 21, 50):
        yield f"rsl_slope{n}", "strength", f"RS line % change over {n} sessions", _ret(rl, n)
    yield "rsl_since_hi", "strength", "sessions since the RS line's 252-session high", _since(rl >= rl.rolling(252, min_periods=126).max())
    pr_dd = (C / D["hi252"] - 1) * 100
    yield "rsl_minus_price_dd", "strength", "RS line drawdown minus price drawdown from 252 highs (RS holding up > 0)", (rl / rl.rolling(252, min_periods=126).max() - 1) * 100 - pr_dd
    xr = RS.rank(axis=1, ascending=False)
    yield "rs_rank", "strength", "rank by RS score across the universe (1 = best)", xr
    # --- trend ---
    for n in (10, 20, 50, 100, 150, 200):
        m = D[f"s{n}"]
        yield f"d_s{n}_pct", "trend", f"% from the {n}SMA", (C / m - 1) * 100
        yield f"d_s{n}_atr", "trend", f"distance from the {n}SMA in ATR", (C - m) / A
    for n in (9, 21, 50):
        m = D[f"e{n}"]
        yield f"d_e{n}_atr", "trend", f"distance from the {n}EMA in ATR", (C - m) / A
    for n in (50, 150, 200):
        m = D[f"s{n}"]
        for k in (10, 21, 63):
            yield f"slope_s{n}_{k}", "trend", f"% change of the {n}SMA over {k} sessions", _ret(m, k)
    yield "stack_10_21_50_200", "trend", "10SMA > 21EMA > 50SMA > 200SMA (1/0)", ((D["s10"] > D["e21"]) & (D["e21"] > D["s50"]) & (D["s50"] > D["s200"])).astype(float)
    yield "s50_over_s200_pct", "trend", "% the 50SMA sits above the 200SMA", (D["s50"] / D["s200"] - 1) * 100
    yield "e21_over_s50_pct", "trend", "% the 21EMA sits above the 50SMA", (D["e21"] / D["s50"] - 1) * 100
    for n in (21, 50, 200):
        m = D[f"e{n}"] if n == 21 else D[f"s{n}"]
        below = C < m
        yield f"since_below_{n}", "trend", f"sessions since the last close below the {n}MA", _since(below)
        yield f"days_below_{n}_63", "trend", f"closes below the {n}MA in the last 63", below.rolling(63, min_periods=1).sum()
    yield "pct_from_hi252", "trend", "% below the 252-session closing high", pr_dd
    yield "pct_from_lo252", "trend", "% above the 252-session closing low", (C / D["lo252"] - 1) * 100
    yield "since_hi252", "trend", "sessions since the 252-session closing high", _since(C >= D["hi252"])
    yield "since_lo252", "trend", "sessions since the 252-session closing low", _since(C <= D["lo252"])
    hi63 = C.rolling(63, min_periods=20).max()
    yield "pct_from_hi63", "trend", "% below the 63-session closing high", (C / hi63 - 1) * 100
    yield "hi_count_63", "trend", "new 252-session closing highs in the last 63", (C >= D["hi252"]).rolling(63, min_periods=1).sum()
    yield "rsi14", "trend", "RSI 14", _rsi(C, 14)
    yield "rsi2", "trend", "RSI 2", _rsi(C, 2)
    yield "rsi50", "trend", "RSI 50", _rsi(C, 50)
    # --- volatility ---
    yield "atrp", "volatility", "ATR as % of price", atrp
    for n in (21, 63):
        yield f"atrp_vs{n}", "volatility", f"ATR% / its {n}-session average", atrp / atrp.rolling(n, min_periods=n).mean()
    lr = np.log(C).diff()
    for n in (10, 21, 63):
        yield f"vol{n}", "volatility", f"{n}-session stdev of daily log returns (%)", lr.rolling(n, min_periods=n).std() * 100
    yield "vol10_over_63", "volatility", "10-session over 63-session realised vol", lr.rolling(10).std() / lr.rolling(63).std()
    bb = C.rolling(20).std() * 4 / D["s20"] * 100
    yield "bbw20", "volatility", "Bollinger width (4 sd / 20SMA, %)", bb
    yield "bbw20_pctile", "volatility", "Bollinger width vs its 126-session range (0-1)", (bb - bb.rolling(126).min()) / (bb.rolling(126).max() - bb.rolling(126).min())
    rng = (H - L) / C * 100
    yield "adr20", "volatility", "average daily range % over 20", rng.rolling(20).mean()
    yield "range_today_atr", "volatility", "today's range in ATR", (H - L) / A
    yield "nr7", "volatility", "today's range is the smallest of 7 (1/0)", ((H - L) <= (H - L).rolling(7).min()).astype(float)
    yield "inside_day", "volatility", "inside day (1/0)", ((H <= H.shift(1)) & (L >= L.shift(1))).astype(float)
    yield "tight_closes5", "volatility", "range of the last 5 closes in ATR", (C.rolling(5).max() - C.rolling(5).min()) / A
    yield "tight_closes10", "volatility", "range of the last 10 closes in ATR", (C.rolling(10).max() - C.rolling(10).min()) / A
    # --- volume ---
    v50 = V.rolling(50, min_periods=20).mean()
    yield "vol_ratio", "volume", "today's volume / 50-day average", V / v50
    for n in (5, 10, 20):
        yield f"vol_ratio{n}", "volume", f"{n}-session average volume / 50-day average", V.rolling(n).mean() / v50
    up = C > C.shift(1)
    upv = (V * up).rolling(50).sum()
    dnv = (V * (~up)).rolling(50).sum()
    yield "updown_vol50", "volume", "up-day volume / down-day volume over 50", upv / dnv.replace(0, np.nan)
    yield "updown_vol20", "volume", "up-day volume / down-day volume over 20", (V * up).rolling(20).sum() / (V * (~up)).rolling(20).sum().replace(0, np.nan)
    dist = (C < C.shift(1) * 0.998) & (V > V.shift(1))
    yield "dist_days25", "volume", "distribution days (down 0.2%+ on higher volume) in 25", dist.rolling(25).sum()
    acc = (C > C.shift(1) * 1.002) & (V > V.shift(1))
    yield "acc_days25", "volume", "accumulation days (up 0.2%+ on higher volume) in 25", acc.rolling(25).sum()
    yield "acc_minus_dist25", "volume", "accumulation minus distribution days in 25", acc.rolling(25).sum() - dist.rolling(25).sum()
    big = V > 2 * v50
    yield "bigvol_up_63", "volume", "up days on 2x volume in 63", (big & up).rolling(63).sum()
    yield "bigvol_dn_63", "volume", "down days on 2x volume in 63", (big & ~up).rolling(63).sum()
    obv = (np.sign(C.diff()) * V).cumsum()
    yield "obv_slope21", "volume", "OBV change over 21 / 50-day avg volume", (obv - obv.shift(21)) / v50
    yield "dv50_log", "volume", "log10 of 50-day average dollar volume", np.log10(D["DV50"])
    yield "dv_chg63", "volume", "50-day dollar volume / its value 63 sessions ago", D["DV50"] / D["DV50"].shift(63)
    yield "price_log", "volume", "log10 of price", np.log10(C)
    # --- candle ---
    cl = (C - L) / (H - L).replace(0, np.nan)
    yield "close_loc", "candle", "close location in today's range (0 low - 1 high)", cl
    yield "close_loc5", "candle", "average close location over 5", cl.rolling(5).mean()
    yield "lower_wick_atr", "candle", "lower wick (min(o,c) - low) in ATR", (np.minimum(O, C) - L) / A
    yield "gap_atr", "candle", "today's open vs prior close in ATR", (O - C.shift(1)) / A
    yield "gaps_up_63", "candle", "gaps up of 1+ ATR in 63", ((O - C.shift(1)) / A >= 1).rolling(63).sum()
    yield "gaps_dn_63", "candle", "gaps down of 1+ ATR in 63", ((O - C.shift(1)) / A <= -1).rolling(63).sum()
    yield "up_days10", "candle", "up closes in the last 10", up.rolling(10).sum()
    yield "day_ret_atr", "candle", "today's close-to-close move in ATR", C.diff() / A
    yield "max_up_day21_atr", "candle", "largest up close in 21 sessions, ATR", (C.diff() / A).rolling(21).max()
    yield "max_dn_day21_atr", "candle", "largest down close in 21 sessions, ATR", (C.diff() / A).rolling(21).min()
    yield "undercut_prior_low", "candle", "low under prior low and close back above it (1/0)", ((L < L.shift(1)) & (C > L.shift(1))).astype(float)
    # --- trend quality ---
    for n in (21, 63):
        lc = np.log(C)
        t = np.arange(n) - (n - 1) / 2
        lc.rolling(n).apply(lambda y: np.dot(t, y) / np.dot(t, t), raw=True) if False else None  # noqa: B023 (called within the same iteration)  # noqa: B023 (called within the same iteration)  # noqa: B023 (called within the same iteration)
        er = (C - C.shift(n)).abs() / C.diff().abs().rolling(n).sum()
        yield f"eff_ratio{n}", "trend", f"Kaufman efficiency ratio over {n}", er
    # --- market (Series) ---
    for n in (21, 50, 200):
        m = qqq.rolling(n).mean()
        yield f"qqq_d{n}", "market", f"QQQ % from its {n}SMA", (qqq / m - 1) * 100
    yield "qqq_dd252", "market", "QQQ % below its 252-session high", (qqq / qqq.rolling(252, min_periods=100).max() - 1) * 100
    yield "qqq_ret21", "market", "QQQ 21-session return", _ret(qqq, 21)
    yield "qqq_ret63", "market", "QQQ 63-session return", _ret(qqq, 63)
    yield "qqq_rsi14", "market", "QQQ RSI 14", _rsi(qqq, 14)
    L_ = liq & C.notna()
    for n in (20, 50, 200):
        m = D[f"s{n}"] if n != 20 else D["s20"]
        yield f"brd_above{n}", "market", f"% of liquid names above their {n}SMA", ((C > m) & L_).sum(axis=1) / L_.sum(axis=1) * 100
    yield "brd_newhi", "market", "% of liquid names at a 252 closing high", ((C >= D["hi252"]) & L_).sum(axis=1) / L_.sum(axis=1) * 100
    yield "brd_newlo", "market", "% of liquid names at a 252 closing low", ((C <= D["lo252"]) & L_).sum(axis=1) / L_.sum(axis=1) * 100
    lead = (RS >= 90) & L_
    yield "leaders_above50", "market", "% of RS>=90 liquid names above their 50SMA", ((C > D["s50"]) & lead).sum(axis=1) / lead.sum(axis=1).replace(0, np.nan) * 100
    yield "leaders_dd15", "market", "% of RS>=90 liquid names 15%+ below 63-session high", ((C / hi63 < 0.85) & lead).sum(axis=1) / lead.sum(axis=1).replace(0, np.nan) * 100
    if "VIX" in D:
        vix = D["VIX"]
        yield "vix", "market", "VIX close", vix
        yield "vix_vs50", "market", "VIX / its 50-day average", vix / vix.rolling(50).mean()
    # --- relative to market ---
    sr = C.pct_change()
    qr = qqq.pct_change()
    cov = sr.rolling(120, min_periods=60).cov(qr)
    beta = cov.div(qr.rolling(120, min_periods=60).var(), axis=0)
    yield "beta120", "relative", "beta to QQQ over 120 sessions", beta
    yield "corr60", "relative", "correlation with QQQ over 60 sessions", sr.rolling(60, min_periods=40).corr(qr)
    for n in (21, 63):
        yield f"xs_qqq{n}", "relative", f"{n}-session return minus QQQ's", _ret(C, n).sub(_ret(qqq, n), axis=0)


def read(D, rows, cols, extra=None):
    """DataFrame of own features at (rows, cols) numpy index arrays."""
    rows = np.asarray(rows)
    cols = np.asarray(cols)
    out, meta = {}, {}
    for name, fam, text, v in own_features(D):
        a = v.to_numpy(float) if hasattr(v, "to_numpy") else np.asarray(v, float)
        out[name] = (a[rows] if a.ndim == 1 else a[rows, cols]).astype("float32")
        meta[name] = (fam, text)
    return pd.DataFrame(out), meta


def group_features(D, rows, cols, t2i):
    """Industry peers (today's Finviz members): peers' median RS, % above 50SMA, median 63d return, # RS>=90."""
    C, RS = D["C"], D["RS"]
    cols_names = C.columns
    groups = {}
    for j, t in enumerate(cols_names):
        groups.setdefault(t2i.get(t, "?"), []).append(j)
    rsa = RS.to_numpy(float)
    ab50 = (C > D["s50"]).to_numpy(float)
    r63 = _ret(C, 63).to_numpy(float)
    ddh = (C / D["hi252"] - 1).to_numpy(float) * 100
    med_rs, pct50, med63, n90, med_dd, gsize = (np.full(len(rows), np.nan, "float32") for _ in range(6))
    for k, (r, c) in enumerate(zip(rows, cols)):
        gi = groups.get(t2i.get(cols_names[c], "?"), [])
        peers = [j for j in gi if j != c]
        if len(peers) < 3 or t2i.get(cols_names[c]) is None:
            continue
        p = np.array(peers)
        med_rs[k] = np.nanmedian(rsa[r, p])
        pct50[k] = np.nanmean(ab50[r, p]) * 100
        med63[k] = np.nanmedian(r63[r, p])
        n90[k] = np.nansum(rsa[r, p] >= 90)
        med_dd[k] = np.nanmedian(ddh[r, p])
        gsize[k] = len(p)
    return pd.DataFrame(dict(g_peer_med_rs=med_rs, g_peer_pct_above50=pct50, g_peer_med_ret63=med63, g_peer_n_rs90=n90,
                             g_peer_med_dd252=med_dd, g_size=gsize))


def library(D, rows, cols):
    """The repo's shared 165-feature list (scripts/feature_library.py), read at the event rows.
    Non-entry-day families are read at row-1 (the library's rule); entry-day family at row."""
    import feature_library as fl
    import json as _j
    ind = _j.load(open(g.PANEL / "industry_members.json"))["industries"]
    th = _j.load(open(g.PANEL / "theme_members.json"))["themes"]
    F = {"open": D["O"], "high": D["H"], "low": D["L"], "close": D["C"], "volume": D["V"]}
    spy = pd.DataFrame({"close": D["spy"], "high": D["H"]["SPY"], "low": D["L"]["SPY"], "open": D["O"]["SPY"], "volume": D["V"]["SPY"]})
    qqq = pd.DataFrame({"close": D["qqq"], "high": D["H"]["QQQ"], "low": D["L"]["QQQ"], "open": D["O"]["QQQ"], "volume": D["V"]["QQQ"]})
    x = fl.context(F, spy, qqq, ind, th)
    out, meta = {}, {}
    rows = np.asarray(rows)
    cols = np.asarray(cols)
    for fam in fl.FAMILIES:
        try:
            vals, text = fl.read(x, fam, rows, cols)
        except Exception as e:  # keep going; report the family
            print("library family failed", fam, e)
            continue
        for k, v in vals.items():
            out["lib_" + k] = v
            meta["lib_" + k] = ("lib:" + fam, text[k])
    return pd.DataFrame(out), meta
