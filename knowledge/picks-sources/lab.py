"""Owner round 2026-12-17 (3): Webster FTD state machine, Webby MA checklist, market overlay exits,
first-pullback setups. Reuses exits.py's 10-year bars and sets. Writes lab_market.pkl + lab_trades.pkl."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
OUT = Path("/tmp/claude-0/s/157379002292/scratchpad")
sys.path.insert(0, str(OUT))
import exits as X  # noqa: E402  (top level builds F, C, A, SETS, SPY, QQQ, E9, E21, S50)

dates = X.C.index
UP, OUT_, RALLY, CONF, TROUBLE = 0, 1, 2, 3, 4
NAMES = {UP: "up", OUT_: "out", RALLY: "rally", CONF: "ftd", TROUBLE: "trouble"}


def webster(b, pct=1.0, vol=True, pink=True, pre="ma", trouble="trading", update=True, min_day=4):
    """Mike Webster FTD state machine on one index (spec from the owner's file, 2026-12-17).
    up = no correction being tracked; out = seeking a bottom (pre: close under 21EMA and 50SMA, or 8%
    off the 252-session closing high); rally = day 1..3 (or later, no FTD yet); ftd = confirmed;
    trouble = close under the most recent FTD's low (trading low) or true low (min(low, prior close)).
    Intraday low under the rally low resets to out (rally attempt or FTD failed). A new 252-session
    closing high while ftd/trouble ends the cycle (-> up). update=True: each later qualifying day
    (day 4+, +pct, higher volume) is a new FTD and moves the line in the sand to its low."""
    o, h, l, c, v = (b[k].to_numpy() for k in ("open", "high", "low", "close", "volume"))
    n = len(c)
    e21 = pd.Series(c).ewm(span=21, adjust=False).mean().to_numpy()
    s50 = pd.Series(c).rolling(50).mean().to_numpy()
    peak = pd.Series(c).rolling(252, min_periods=60).max().to_numpy()
    st = np.full(n, UP); day = np.zeros(n, int)
    s, cyc_low, rally_low, d, fl, ft = UP, np.inf, np.nan, 0, np.nan, np.nan
    ftd_days = []
    for k in range(1, n):
        if not np.isfinite(c[k]) or not np.isfinite(c[k - 1]):
            st[k] = s; continue
        gain = (c[k] / c[k - 1] - 1) * 100
        rng = h[k] - l[k]
        up_day = c[k] > c[k - 1]
        pink_day = pink and (c[k] < c[k - 1]) and rng > 0 and (c[k] - l[k]) / rng >= 0.5
        qual = gain >= pct and (not vol or v[k] > v[k - 1])
        if s == UP:
            weak = (pre in ("ma", "both") and c[k] < e21[k] and c[k] < s50[k]) or \
                   (pre in ("dd", "both") and np.isfinite(peak[k]) and c[k] / peak[k] - 1 <= -0.08)
            if pre == "both":
                weak = c[k] < e21[k] and c[k] < s50[k] and np.isfinite(peak[k]) and c[k] / peak[k] - 1 <= -0.05
            if weak:
                s, cyc_low = OUT_, l[k]
        elif s in (CONF, TROUBLE):
            if l[k] < rally_low:
                s, cyc_low = OUT_, l[k]
            elif c[k] >= peak[k]:
                s = UP
            else:
                d += 1
                if qual and d >= min_day and (update or s == TROUBLE):
                    s, fl, ft = CONF, l[k], min(l[k], c[k - 1]); ftd_days.append(k)
                elif s == CONF:
                    line = fl if trouble in ("trading", "tiered") else ft
                    if c[k] < line:
                        s = TROUBLE
        elif s == RALLY:
            if l[k] < rally_low:
                s, cyc_low = OUT_, l[k]
            else:
                d += 1
                if d >= min_day and qual:
                    s, fl, ft = CONF, l[k], min(l[k], c[k - 1]); ftd_days.append(k)
        if s == OUT_:
            cyc_low = min(cyc_low, l[k])
            if up_day or pink_day:
                s, d, rally_low = RALLY, 1, cyc_low
        st[k] = s; day[k] = d
    return st, day, ftd_days


def webby(b, line, stage_days=3):
    """Webby trend change checklist, bullish side: 0 = close under the line; 1 = close above; 2 = a day
    since crossing with low > line and close up; 3 = stage_days such days in a row. Bearish side is
    the mirror and is returned negative (-1..-3) when the close is under the line."""
    h, l, c = (b[k].to_numpy() for k in ("high", "low", "close"))
    n = len(c); out = np.zeros(n, int); bull = bear = 0; run_b = run_s = 0
    for k in range(1, n):
        L = line[k]
        if not np.isfinite(L):
            continue
        if c[k] > L:
            bear = 0; run_s = 0
            good = l[k] > L and c[k] > c[k - 1]
            run_b = run_b + 1 if good else 0
            bull = max(bull, 1, 2 if good else 0, 3 if run_b >= stage_days else 0)
            out[k] = bull
        else:
            bull = 0; run_b = 0
            badd = h[k] < L and c[k] < c[k - 1]
            run_s = run_s + 1 if badd else 0
            bear = max(bear, 1, 2 if badd else 0, 3 if run_s >= stage_days else 0)
            out[k] = -bear
    return out


M = {}
for nm, b in (("SPY", X.SPY), ("QQQ", X.QQQ)):
    c = b["close"]
    e21 = c.ewm(span=21, adjust=False).mean().to_numpy(); s50 = c.rolling(50).mean().to_numpy()
    for cfg, kw in {
        "w": {},                                            # Webster defaults: 1.0%, volume on, pink on, MA precondition
        "w_novol": dict(vol=False),                         # Webster's own no-volume mode
        "w_125": dict(pct=1.25),                            # high-vol threshold
        "w_nopink": dict(pink=False),
        "w_dd": dict(pre="dd"),                             # correction = 8% off the high (our old rule)
        "w_true": dict(trouble="true"),                     # gap-adjusted line in the sand
        "w_noupd": dict(update=False),                      # line = first FTD's low only
        "w_novol_noupd": dict(vol=False, update=False),
    }.items():
        st, day, fd = webster(b, **kw)
        M[f"{cfg}_{nm}"] = st; M[f"{cfg}_{nm}_day"] = day
        print(nm, cfg, "FTDs", len(fd), "share ftd/trouble/up/out/rally", [round((st == s).mean(), 2) for s in (CONF, TROUBLE, UP, OUT_, RALLY)], flush=True)
    M[f"webby21_{nm}"] = webby(b, e21); M[f"webby50_{nm}"] = webby(b, s50)
    M[f"close_{nm}"] = c.to_numpy()
MK = pd.DataFrame(M, index=dates)
MK.to_pickle(OUT / "lab_market.pkl")

# ── per-trade paths for overlay exits and first-pullback facts ─────────────────
FT = pd.read_pickle(OUT / "feat_trades.pkl")
cols = list(X.C.columns)
Cv, Lv, Hv = X.C.to_numpy(), X.F["low"].to_numpy(), X.F["high"].to_numpy()
S50v, E21v, E9v, Av = X.S50.to_numpy(), X.E21.to_numpy(), X.E9.to_numpy(), X.A.to_numpy()
ci = FT["sym"].map({s: i for i, s in enumerate(cols)}).to_numpy()
jj = FT["j"].to_numpy()
# first pullback facts at the prior bar p = j-1: highest close-to-21EMA/9EMA extension (in ATR) in the
# last 20 sessions, and how many earlier sessions since that peak touched the line (low <= line).
peak21 = np.full(len(FT), np.nan); touch21 = np.full(len(FT), -1); peak9 = np.full(len(FT), np.nan); touch9 = np.full(len(FT), -1)
for r in range(len(FT)):
    i, j = ci[r], jj[r]; p = j - 1
    if p < 25:
        continue
    a = Av[p - 20:p + 1, i]
    for lineV, PK, TC in ((E21v, peak21, touch21), (E9v, peak9, touch9)):
        ext = (Cv[p - 20:p + 1, i] - lineV[p - 20:p + 1, i]) / a
        if not np.isfinite(ext).any():
            continue
        m = int(np.nanargmax(ext)); PK[r] = ext[m]
        lows = Lv[p - 20 + m + 1:j, i]; lv = lineV[p - 20 + m + 1:j, i]
        TC[r] = int((lows <= lv).sum())   # touches between the peak and the entry bar (not counting entry day)
FT["peak21_atr20"], FT["touch21_since"], FT["peak9_atr20"], FT["touch9_since"] = peak21, touch21, peak9, touch9


def overlay_exit(off):
    """R if the trade is also sold at the close of the first session after entry where off[k] is True
    (before its own close<50SMA exit). off is a per-session bool array."""
    out = np.full(len(FT), np.nan)
    hold = FT["h_close_s50"].to_numpy(); r0 = FT["r_close_s50"].to_numpy()
    for r in range(len(FT)):
        i, j = ci[r], jj[r]; ex = j + int(hold[r]) if np.isfinite(hold[r]) else j
        ks = np.nonzero(off[j + 1:ex])[0]
        if len(ks) == 0:
            out[r] = r0[r]; continue
        k = j + 1 + ks[0]
        a = Av[j - 1, i]; slip = X.SLIPPAGE_ATR * a
        en, sp = (Cv[j, i], Lv[j, i]) if FT["setup"].iat[r].startswith("uar") else (np.nan, np.nan)
        if not np.isfinite(en):
            out[r] = r0[r]; continue
        risk = en + slip - sp
        out[r] = (Cv[k, i] - slip - (en + slip)) / risk
    return out


def bull(cfg, s):
    return np.isin(MK[f"{cfg}_{s}"].to_numpy(), [UP, CONF])


for cfg in ("w", "w_novol", "w_noupd"):
    anyb = bull(cfg, "SPY") | bull(cfg, "QQQ")
    FT[f"r_ovl_{cfg}_any"] = overlay_exit(~anyb)                      # sell when neither index is up/ftd
    trouble_q = np.isin(MK[f"{cfg}_QQQ"].to_numpy(), [TROUBLE, OUT_, RALLY])
    FT[f"r_ovl_{cfg}_qqq"] = overlay_exit(trouble_q)                  # sell when QQQ leaves up/ftd
FT["r_ovl_webby21_qqq_bear2"] = overlay_exit(MK["webby21_QQQ"].to_numpy() <= -2)
FT["r_ovl_webby50_qqq_bear1"] = overlay_exit(MK["webby50_QQQ"].to_numpy() <= -1)
FT["exit_j"] = FT["j"] + FT["h_close_s50"].fillna(0).astype(int)
FT.to_pickle(OUT / "lab_trades.pkl")
print("done", len(FT), flush=True)
