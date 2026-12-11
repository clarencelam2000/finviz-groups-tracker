"""Theme/industry breadth research code (2026-12-10). RESEARCH ONLY, not pipeline code, untested.

Reproduces knowledge/theme-breadth-overheat-2026-12.md. Usage: see README.md in this folder.

Data:
  - Daily bars: Yahoo chart API (2y, adjusted close), cached one JSON per ticker in BARS_DIR.
  - Baskets: dict name -> list of tickers (Finviz themes/sub-themes, Finviz industries, hand lists).
Definitions (constants below):
  - b10 / b21 = % of basket names closing above SMA(10) / EMA(21, adjust=False).
  - Basket price = equal-weight index: cumulative mean of members' daily log returns.
  - Thrust = b21 >= THRUST_HI having been <= THRUST_LO within the prior THRUST_WINDOW sessions.
  - Broad episode = >= BROAD_SHARE % of industries thrusted in the last BROAD_DAYS sessions.
"""
import json, time, pathlib, urllib.request
import numpy as np, pandas as pd

BARS_DIR = pathlib.Path("bars")
YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=2y&interval=1d"
MIN_NAMES = 8          # basket needs >= this many names with an EMA(21) on a day to be measured
THRUST_LO, THRUST_HI, THRUST_WINDOW = 30, 70, 10   # % above 21 EMA: <=30 -> >=70 within 10 sessions
THRUST_COOLDOWN = 15   # sessions before the same basket can thrust again
BROAD_SHARE, BROAD_DAYS, BROAD_GAP_DAYS = 25, 5, 30  # broad episode definition (industries)
EARLY_LOOKBACK_DAYS = 21  # "early" = thrusted within this many calendar days up to episode confirmation

def fetch(tickers, pause=0.15):
    BARS_DIR.mkdir(exist_ok=True)
    for t in tickers:
        p = BARS_DIR / f"{t}.json"
        if p.exists(): continue
        try:
            r = urllib.request.urlopen(urllib.request.Request(YAHOO.format(sym=t), headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read()
            p.write_bytes(r)
        except Exception as e:
            print("FAIL", t, e)
        time.sleep(pause)

def close(sym):
    j = json.loads((BARS_DIR / f"{sym}.json").read_text())["chart"]["result"][0]
    ts = pd.to_datetime(j["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
    adj = j["indicators"].get("adjclose", [{}])[0].get("adjclose") or j["indicators"]["quote"][0]["close"]
    s = pd.Series(adj, index=ts, dtype=float).dropna()
    return s[~s.index.duplicated(keep="last")]

def load(tickers):
    d = {}
    for t in tickers:
        if (BARS_DIR / f"{t}.json").exists():
            try:
                s = close(t)
                if len(s) > 60: d[t] = s
            except Exception:
                pass
    return pd.DataFrame(d).sort_index()

def basket_stats(C):
    """Daily b10, b21, n (names measured) and equal-weight price index for a close-price frame."""
    if C.empty: return pd.DataFrame(columns=["b10", "b21", "n", "px"])
    sma10 = C.rolling(10, min_periods=10).mean()
    ema21 = C.ewm(span=21, adjust=False, min_periods=21).mean()
    v21, v10 = ema21.notna(), sma10.notna()
    df = pd.DataFrame({
        "b10": ((C > sma10) & v10).sum(1) / v10.sum(1) * 100,
        "b21": ((C > ema21) & v21).sum(1) / v21.sum(1) * 100,
        "n": v21.sum(1),
        "px": np.exp(np.log(C / C.shift(1)).mean(1).fillna(0).cumsum()),
    })
    return df[df.n >= MIN_NAMES]

def thrust_days(df):
    """Boolean Series: thrust fired on this day (with cooldown)."""
    b = df.b21.values; out = np.zeros(len(b), bool); last = -999
    for j in range(THRUST_WINDOW, len(b)):
        if b[j] >= THRUST_HI and b[j - THRUST_WINDOW:j].min() <= THRUST_LO and j - last > THRUST_COOLDOWN:
            out[j] = True; last = j
    return pd.Series(out, index=df.index)

def forward(df, h):
    return np.log(df.px.shift(-h) / df.px) * 100

def thrust_table(D, h=20):
    """Per basket: thrust count, median h-session return after thrust vs on all days."""
    rows = []
    for k, df in D.items():
        if len(df) < 40: continue
        t = thrust_days(df); f = forward(df, h)
        rows.append({"basket": k, "names": int(df.n.iloc[-1]), "thrusts": int(t.sum()),
                     "after_thrust": f[t].median(), "all_days": f.median()})
    R = pd.DataFrame(rows); R["edge"] = R.after_thrust - R.all_days
    return R

def broad_episodes(DI):
    """Episode start dates from an industries basket dict."""
    T = pd.DataFrame({k: thrust_days(d) for k, d in DI.items() if len(d) > 40}).fillna(False)
    share = T.rolling(BROAD_DAYS).sum().gt(0).sum(1) / T.notna().sum(1) * 100
    ep, last = [], None
    for d, v in share.items():
        if v >= BROAD_SHARE and (last is None or (d - last).days > BROAD_GAP_DAYS):
            ep.append(d); last = d
    return ep, share

def early_thrusters(D, episodes, horizons=(20, 40)):
    """Real-time test: baskets that thrusted in [e - EARLY_LOOKBACK_DAYS, e] vs the rest,
    forward log return from e, excess vs the mean of all baskets measured that day."""
    TH = {k: thrust_days(d) for k, d in D.items() if len(d) > 40}
    rows = []
    for e in episodes:
        early = {k for k, t in TH.items() if t[(t.index >= e - pd.Timedelta(days=EARLY_LOOKBACK_DAYS)) & (t.index <= e)].any()}
        r = {"episode": e.date(), "early": len(early)}
        for h in horizons:
            s = pd.Series({k: forward(d, h).get(e, np.nan) for k, d in D.items() if e in d.index}).dropna()
            if s.empty: continue
            r[f"early_x{h}"] = s[s.index.isin(early)].mean() - s.mean()
            r[f"rest_x{h}"] = s[~s.index.isin(early)].mean() - s.mean()
            r[f"early_names_{h}"] = ", ".join(sorted(early & set(s.index)))[:200]
        rows.append(r)
    return pd.DataFrame(rows)
