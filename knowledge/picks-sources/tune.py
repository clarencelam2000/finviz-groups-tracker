"""Tune market + stock conditions for RS / RS-line sets (owner ask 2026-12-17). Reads trades_engine.pkl."""
import sys, json, itertools
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/finviz-groups-tracker/scripts")
from theme_radar import fetch_one
from analyze_radar_tails import ohlc_from_chart
from analyze_radar_stages import load_bars

OUT = Path("/tmp/claude-0/s/157379002292/scratchpad"); CACHE = OUT / "bars10y"
T = pd.read_pickle(OUT / "trades_engine.pkl")
C = load_bars(CACHE, ["AAPL"], "10y")["close"]  # session index only
dates = C.index

FTD_DD = 0.08        # drawdown from the 252-session closing high that starts a correction
FTD_MIN_DAY = 4      # follow-through on day 4+ of the rally attempt (low day = day 1)
FTD_UP_PCT = 1.25    # index close up at least this % ...
FTD_WINDOW = 40      # ... on higher volume; regime lasts this many sessions or until the rally low breaks


def bench(sym):
    x = ohlc_from_chart(fetch_one(sym, rng="10y", cache_dir=CACHE) or {})
    return x.reindex(dates).ffill()


def own_up(c):
    e21 = c.ewm(span=21, adjust=False).mean(); s50 = c.rolling(50).mean()
    return (c > e21) & (e21 > e21.shift(5)) & (e21 > s50) & (s50 > s50.shift(5))


def ftd(c, v):
    """Follow-through day regime. States: none -> corr (close >= FTD_DD under the 252-session
    closing high) -> ftd (day FTD_MIN_DAY+ of the rally attempt, close up >= FTD_UP_PCT on higher
    volume) for FTD_WINDOW sessions -> post. A close under the rally low (ftd/post) goes back to
    corr; a new 252-session closing high (post) goes back to none."""
    c, v = c.to_numpy(), v.to_numpy()
    n = len(c); out = np.zeros(n, bool); events = []
    peak = pd.Series(c).rolling(252, min_periods=60).max().to_numpy()
    state, low_i, rally_low, until = "none", None, None, -1
    for k in range(1, n):
        if state in ("ftd", "post") and c[k] < rally_low:
            state, low_i = "corr", k
        elif state == "post" and c[k] >= peak[k]:
            state = "none"
        elif state == "ftd" and k > until:
            state = "post"
        if state == "none" and peak[k] == peak[k] and c[k] / peak[k] - 1 <= -FTD_DD:
            state, low_i = "corr", k
        if state == "corr":
            if c[k] <= c[low_i]:
                low_i = k
            day = k - low_i + 1
            if day >= FTD_MIN_DAY and (c[k] / c[k - 1] - 1) * 100 >= FTD_UP_PCT and v[k] > v[k - 1]:
                events.append(str(dates[k].date())); rally_low = c[low_i]
                state, until = "ftd", k + FTD_WINDOW - 1
        out[k] = state == "ftd"
    return out, events


def rebound(c):
    e21 = c.ewm(span=21, adjust=False).mean()
    dd = c / c.rolling(252, min_periods=60).max() - 1
    return (dd.rolling(60).min() <= -0.08) & (c > e21) & (e21 > e21.shift(5))


spy, qqq = bench("SPY"), bench("QQQ")
fs, ev_s = ftd(spy["close"], spy["volume"]); fq, ev_q = ftd(qqq["close"], qqq["volume"])
tape = {
    "all": np.ones(len(dates), bool),
    "up_SPY": own_up(spy["close"]).to_numpy(), "up_QQQ": own_up(qqq["close"]).to_numpy(),
    "ftd_SPY": fs, "ftd_QQQ": fq,
    "my_up": (((spy["close"] > spy["close"].rolling(50).mean()) & (qqq["close"] > qqq["close"].rolling(50).mean()))
              | rebound(spy["close"]) | rebound(qqq["close"])).to_numpy(),
}
tape["up_any"] = tape["up_SPY"] | tape["up_QQQ"]
tape["up_both"] = tape["up_SPY"] & tape["up_QQQ"]
tape["ftd_any"] = fs | fq
tape["up_or_ftd"] = tape["up_any"] | tape["ftd_any"]
tape["not_up_or_ftd"] = ~tape["up_or_ftd"]
pj = T["j"].to_numpy() - 1
TP = {k: v[pj] for k, v in tape.items()}
T["year"] = dates[T["j"].to_numpy()].year

SETS = ["base", "picks", "leaders", "live_rs_top10", "live_rs_top20", "live_rs_top50", "rsl", "rsl_before_price"]
SETUPS = {"all": None, "uar_any": ["uar_pdl", "uar_ema10", "uar_ema21", "uar_sma50"], "pdh": ["pdh"],
          "uar_pdl": ["uar_pdl"], "uar_ema10": ["uar_ema10"], "uar_ema21": ["uar_ema21"], "uar_sma50": ["uar_sma50"]}
TREND = {"any": None, "e9e21_up": True}
CAPS = [None, 0.5, 0.75, 1.0, 1.5]
EXITS = ["r_engine", "r_sma50", "r_ema21"]
setup_v = T["setup"].to_numpy(); stop_v = T["stop_atr"].to_numpy(); trend_v = (T["e9_up"] & T["e21_up"]).to_numpy()
year_v = T["year"].to_numpy()


def stats(m, rc):
    r = T[rc].to_numpy()[m]; y = year_v[m]; ok = ~np.isnan(r); r, y = r[ok], y[ok]
    if len(r) < 200:
        return None
    w, l = r[r > 0], r[r <= 0]
    ys = pd.Series(r).groupby(y).agg(["mean", "size"])
    ys = ys[ys["size"] >= 20]
    return {"n": int(len(r)), "per_yr": round(len(r) / 9.0), "exp": round(float(r.mean()), 3),
            "win": round(float((r > 0).mean() * 100), 1), "avgW": round(float(w.mean()), 2) if len(w) else None,
            "avgL": round(float(l.mean()), 2) if len(l) else None, "ge10": round(float((r >= 10).mean() * 100), 2),
            "yrs_pos": f"{int((ys['mean'] > 0).sum())}/{len(ys)}",
            "h1": round(float(r[y <= 2021].mean()), 3) if (y <= 2021).sum() >= 50 else None,
            "h2": round(float(r[y >= 2022].mean()), 3) if (y >= 2022).sum() >= 50 else None}


rows = []
for s in SETS:
    sm = T[s].to_numpy()
    for tn, tv in TP.items():
        for su, sl in SETUPS.items():
            m1 = sm & tv & (np.ones(len(T), bool) if sl is None else np.isin(setup_v, sl))
            for trn, trv in TREND.items():
                m2 = m1 & (trend_v if trv else True)
                for cap in CAPS:
                    m = m2 & (stop_v <= cap if cap else True)
                    for rc in EXITS:
                        st = stats(m, rc)
                        if st:
                            rows.append({"set": s, "tape": tn, "setup": su, "trend": trn, "cap": cap or "-", "exit": rc[2:], **st})
D = pd.DataFrame(rows)
D.to_csv(OUT / "tune.csv", index=False)
json.dump({"ftd_spy": ev_s, "ftd_qqq": ev_q,
           "tape_share": {k: round(float(v[280:].mean()), 3) for k, v in tape.items()}}, open(OUT / "tape.json", "w"), indent=1)
print("cells", len(D))
