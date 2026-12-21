"""analyze_market_breadth_gates.py — does index breadth on the prior close change the R of the owner's stock
entries? (BREADTH-GATES, 2026-12-21; part 3 of BREADTH-STUDY)

Research only. Owner ask (2026-12-21, DeanFi advance-decline data set): "constituents of the QQQ under their
50 moving average … if that is under like 20 … under in the teens or under 10 … everything is washed out. And
at least in the short term, we should expect the selling to decrease because there are no more sellers left."

Inputs (built by the earlier BREADTH-STUDY steps, see knowledge/market-breadth-study-2026-12.md):
  BREADTH_DIR/breadth_ndx.csv, breadth_spx.csv   point-in-time Nasdaq-100 / S&P 500 breadth
                                                 (scripts/market_breadth.py, ~1 min)
  BREADTH_DIR/stock_trades.pkl                   79,402 managed stock trades 2005-2026
                                                 (scripts/analyze_market_breadth.stock_trades, ~1 min)
  CACHE/<SYM>.csv.gz                             Yahoo daily bars (scripts/breadth_bars.py): index members,
                                                 QQQ, SPY, and (for --parts sibling) the radar universe

What each part measures (every condition is read at the PRIOR session's close, t-1, so an entry on day t
only uses what was known before it; no look-ahead):
  gates    R of trades whose prior session meets each market condition vs the rest, per setup (uar_pdl,
           pdh) and exit (r_sma50, r_ema21), with the EV notes (eval_harness.distribution) and a per-date
           mean (each entry date counts once), plus the share of sessions each condition is on.
  robust   robustness_cuts.suite on the headline rules, dose curves (overheat level, washout window,
           washout level) and by-year tables.
  sibling  the same trades rebuilt on the app's radar universe (today's ~2,300 $1B+ members, survivorship,
           2016-2026, no index-membership restriction) + "radar-universe breadth" as the gate.
  thesis   "after a washout the selling decreases": QQQ's realized downside in the 5/10 sessions after the
           first close of NDX % above 50-day under 20/15/10 vs the sessions before and vs all sessions; when
           the episode's lowest close came, and how much further it fell.
  exits    QQQ's path (return, MAE, MFE) 20/40/60 sessions after NDX % above 50-day first crosses 85 / 90.

Definitions and constants (3-places rule: here; research-only, not in README/CLAUDE.md config tables):
  WASH_LEVEL        20    NDX % above 50-day "washout" level
  WASH_WINDOW       20    "within N sessions" of a washout (sessions since the last close under the level,
                          0 = still under it on the prior close)
  OVERHEAT_LEVELS   (80, 85, 90)
  THRUST_LOW/HIGH   20 / 60, THRUST_SPAN 15: p50 from under 20 to over 60 within 15 sessions (event = the
                    first session over 60; one per washout, re-armed by a fresh close under 20)
  QQQ_OFF_HIGH      (0.08, 0.10)  QQQ close at least this far below its 252-session closing high
  RSI_N             14 (Wilder)
  EPISODE_RECOVER   50, EPISODE_MAX 120: a washout episode runs from the signal to the first close with NDX
                    p50 >= 50 again, capped at 120 sessions (our choice; the thesis test's episode low)
  START             2005-01-01 (first trade date); halves for the index trades are 2005-15 / 2016-26
                    (HALF_SPLIT 2016); the radar trades use the repo's 2016-21 / 2022-26 (2022)
  Interactions added while tuning (our choice, 2026-12-21): "NDX p50>=80 & washout within 60" (early
  overheat) and "NDX p50>=80 & no washout in 120" (late overheat: 80%+ above the 50-day with no close under
  20 for 120+ sessions), after the overheat row turned out to be carried by the late cases.
  The FTD window is a series port of scripts/market_state.ftd_state (same constants, same order of
  updates); tests/test_analyze_market_breadth_gates.py checks the last state matches on prefixes.

Survivorship: index trades use point-in-time members but Yahoo no longer serves many delisted names
(coverage ~50% 2003-08, 90%+ since 2019). Radar trades use today's member list.

Rerun (from the repo root; gates/robust/thesis/exits ~10 s, sibling ~3 min the first time, then seconds):
    python3 scripts/analyze_market_breadth_gates.py --breadth-dir /mnt/project-files/breadth-study \
        --cache /tmp/bcache --out /mnt/project-files/breadth-study/gates --parts gates,robust,thesis,exits
    python3 scripts/analyze_market_breadth_gates.py --breadth-dir /mnt/project-files/breadth-study \
        --cache /tmp/bcache --out /mnt/project-files/breadth-study/gates --parts sibling
  (sibling writes radar_trades.pkl + breadth_radar.csv to --out and reuses them on a rerun; --rebuild to
  redo them.) Check figure: gates, uar_pdl r_sma50, "NDX p50 >= 80" should read n 4,085, -0.116R
  (all uar_pdl trades n 22,757, +0.090R; "NDX p50<20 within 20" n 4,930, +0.178R; late overheat n 1,261,
  -0.436R), on the bar cache of 2026-12-18 (2,415 symbols).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_breadth as mb  # noqa: E402
import market_state as ms  # noqa: E402
import robustness_cuts as rc  # noqa: E402
from eval_harness import distribution  # noqa: E402

WASH_LEVEL = 20
WASH_WINDOW = 20
OVERHEAT_LEVELS = (80, 85, 90)
THRUST_LOW, THRUST_HIGH, THRUST_SPAN = 20, 60, 15
QQQ_OFF_HIGH = (0.08, 0.10)
RSI_N = 14
EPISODE_RECOVER = 50
EPISODE_MAX = 120
START = "2005-01-01"
HALF_SPLIT = 2016
RADAR_HALF_SPLIT = 2022
RADAR_START = "2016-01-01"
RADAR_BARS_FROM = "2014-01-02"
SETUPS = ("uar_pdl", "pdh")
EXITS = ("r_sma50", "r_ema21")
P50_BINS = (0, 10, 20, 30, 50, 70, 80, 90, 101)
SINCE_BINS = ((0, 0), (1, 10), (11, 20), (21, 40), (41, 60), (61, 120), (121, 10 ** 6))


# ── pure helpers ─────────────────────────────────────────────────────────
def sessions_since(mask) -> np.ndarray:
    """PURE. Sessions since the mask was last True (0 on a True session); a large number (9999) before the
    first True. NaN in the mask counts as False."""
    m = pd.Series(np.asarray(mask, dtype=object)).fillna(False).astype(bool).to_numpy()
    out = np.full(len(m), 9999.0)
    last = None
    for i, v in enumerate(m):
        if v:
            last = i
        if last is not None:
            out[i] = i - last
    return out


def rsi_wilder(close: pd.Series, n: int = RSI_N) -> pd.Series:
    """PURE. Wilder RSI (EMA alpha 1/n of gains and losses)."""
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)


def ftd_series(close, volume) -> list[str]:
    """PURE. Per-bar state (none / correction / ftd / post) of scripts/market_state.ftd_state, run once over
    the whole series (ftd_state only returns the last bar's state). Same constants and update order."""
    c = np.asarray(close, float)
    v = np.asarray(volume, float)
    peaks = pd.Series(c).rolling(ms.PEAK_WINDOW, min_periods=ms.PEAK_MIN).max().to_numpy()
    st, state, low_i, rally_low, until = [], "none", None, None, None
    for k in range(len(c)):
        pk = peaks[k]
        if state in ("ftd", "post") and c[k] < rally_low:
            state, low_i = "correction", k
        elif state == "post" and pk == pk and c[k] >= pk:
            state = "none"
        elif state == "ftd" and k > until:
            state = "post"
        if state == "none" and pk == pk and c[k] / pk - 1 <= -ms.FTD_DD:
            state, low_i = "correction", k
        if state == "correction":
            if c[k] <= c[low_i]:
                low_i = k
            day = k - low_i + 1
            if k > 0 and day >= ms.FTD_MIN_DAY and (c[k] / c[k - 1] - 1) * 100 >= ms.FTD_UP_PCT and v[k] > v[k - 1]:
                state, rally_low, until = "ftd", c[low_i], k + ms.FTD_WINDOW - 1
        st.append(state)
    return st


def first_event(mask: pd.Series) -> pd.Series:
    """PURE. True only on the first session of each run of True."""
    m = mask.fillna(False).astype(bool)
    return m & ~m.shift(1, fill_value=False)


def p50_thrust(p50: pd.Series, low=THRUST_LOW, high=THRUST_HIGH, span=THRUST_SPAN) -> pd.Series:
    """PURE. Session where p50 first closes over `high` within `span` sessions of a close under `low`. One
    event per washout: after a thrust, the next one needs a fresh close under `low` (as mb.zweig_thrust)."""
    v = p50.to_numpy(float)
    out = np.zeros(len(v), dtype=bool)
    last_low, armed = -10 ** 9, False
    for i, x in enumerate(v):
        if np.isnan(x):
            continue
        if x < low:
            last_low, armed = i, True
        elif armed and x > high and i - last_low <= span:
            out[i] = True
            armed = False
    return pd.Series(out, index=p50.index)


def market_frame(qqq: pd.DataFrame, ndx: pd.DataFrame, spx: pd.DataFrame) -> pd.DataFrame:
    """PURE. One row per QQQ session: numeric reads and every boolean condition used by the gate table.
    Conditions are as of that session's close (callers shift to the prior session)."""
    idx = qqq.index
    c = qqq["close"]
    B = ndx.reindex(idx)
    S = spx.reindex(idx)
    p50, p20 = B["pct_above_50"], B["pct_above_20"]
    s50 = c.rolling(50).mean()
    s200 = c.rolling(200).mean()
    pc = c.shift(1)
    tr = pd.concat([qqq.high - qqq.low, (qqq.high - pc).abs(), (qqq.low - pc).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean()
    peak = c.rolling(ms.PEAK_WINDOW, min_periods=ms.PEAK_MIN).max()
    dd = c / peak - 1
    rsi = rsi_wilder(c)
    F = pd.DataFrame(index=idx)
    F["ndx_p50"], F["spx_p50"] = p50, S["pct_above_50"]
    F["ndx_since"] = sessions_since((p50 < WASH_LEVEL).to_numpy())
    F["spx_since"] = sessions_since((S["pct_above_50"] < WASH_LEVEL).to_numpy())
    F.loc[p50.isna(), "ndx_since"] = np.nan
    F.loc[S["pct_above_50"].isna(), "spx_since"] = np.nan
    F["qqq_dd"], F["qqq_rsi"] = dd, rsi
    F["qqq_ext_pct"] = (c / s50 - 1) * 100
    F["qqq_ext_atr"] = (c - s50) / atr
    within = lambda m: pd.Series(sessions_since(m.to_numpy()) <= WASH_WINDOW, index=idx)  # noqa: E731
    wash = F["ndx_since"] <= WASH_WINDOW
    off8 = within(dd <= -0.08)
    cond = {
        "NDX p20<10 within 20": within(p20 < 10),
        "NDX new lows >10% within 20": within(B["pct_new_low"] > 10),
        "Zweig thrust within 20": within(mb.zweig_thrust(B["zweig_ema"].fillna(0.5))),
        "p50 thrust 20->60 within 20": within(p50_thrust(p50)),
        "p50 thrust 20->60 within 40": pd.Series(sessions_since(p50_thrust(p50).to_numpy()) <= 40, index=idx),
        "NDX p50<20 within 20": wash,
        "SPX p50<20 within 20": F["spx_since"] <= WASH_WINDOW,
        **{f"NDX p50 >= {x}": p50 >= x for x in OVERHEAT_LEVELS},
        "ctrl QQQ RSI<30 within 20": within(rsi < 30),
        "ctrl QQQ 8% off high within 20": off8,
        "ctrl QQQ 10% off high within 20": within(dd <= -0.10),
        "ctrl QQQ >=5% over 50SMA": F["qqq_ext_pct"] >= 5,
        "ctrl QQQ >=3 ATR over 50SMA": F["qqq_ext_atr"] >= 3,
        "ctrl QQQ RSI>70": rsi > 70,
        "ctrl QQQ > 200SMA": c > s200,
        "ctrl QQQ < 200SMA": c < s200,
        "ctrl FTD window (app)": pd.Series(ftd_series(c, qqq["volume"]), index=idx) == "ftd",
        "x NDX p50>=80 & QQQ <3 ATR over 50SMA": (p50 >= 80) & (F["qqq_ext_atr"] < 3),
        "x QQQ >=3 ATR & NDX p50<80": (p50 < 80) & (F["qqq_ext_atr"] >= 3),
        "x washout20 & QQQ 8% off within 20": wash & off8,
        "x QQQ 8% off within 20, NO washout": (~wash) & off8,
        "x washout20, NOT QQQ 8% off": wash & ~off8,
        "x QQQ<200 & washout20": (c < s200) & wash,
        "x QQQ<200 & no washout20": (c < s200) & ~wash,
        "x QQQ>200 & washout within 40": (c > s200) & (F["ndx_since"] <= 40),
        "x NDX p50>=80 & washout within 60": (p50 >= 80) & (F["ndx_since"] <= 60),
        "x NDX p50>=80 & no washout in 120": (p50 >= 80) & (F["ndx_since"] > 120),
    }
    for k, v in cond.items():
        F[k] = v.fillna(False).astype(bool)
    return F


def prior_values(F: pd.DataFrame, trade_dates) -> pd.DataFrame:
    """PURE. Each column of F as of the session BEFORE each trade date (F's index = the session calendar)."""
    return F.shift(1).reindex(pd.Index(trade_dates)).reset_index(drop=True)


def ev_row(r, years, dates, half_split=HALF_SPLIT) -> dict:
    """PURE. Compact EV notes: eval_harness.distribution fields + the per-date mean (each date once)."""
    r = np.asarray(r, float)
    ok = np.isfinite(r)
    if ok.sum() == 0:
        return {"n": 0}
    y = np.asarray(years)[ok]
    dt = np.asarray(dates)[ok]
    d = distribution(r[ok], years=y, dates=dt, half_split=half_split)
    per_date = pd.Series(r[ok]).groupby(dt).mean()
    keep = ("n", "mean", "win", "avg_win", "avg_loss", "share_5r", "share_10r", "h1", "h2", "years_pos",
            "worst_year", "worst_year_at", "streak", "median")
    out = {k: d.get(k) for k in keep}
    out["per_date"] = float(per_date.mean())
    out["dates"] = int(len(per_date))
    return out


def gate_table(T: pd.DataFrame, P: pd.DataFrame, conds: list[str], session_share: dict, setups=SETUPS,
               exits=EXITS, half_split=HALF_SPLIT) -> list[dict]:
    """PURE. T: trades (date, setup, r_* , year); P: prior-session booleans row-aligned with T. One row per
    condition × setup × exit: EV notes of trades with the condition on, plus the rest's n / R / per-date."""
    rows = []
    for setup in setups:
        s = T["setup"].to_numpy() == setup
        for ex in exits:
            r = T[ex].to_numpy(float)
            allm = s & np.isfinite(r)
            base = ev_row(r[allm], T["year"].to_numpy()[allm], T["date"].to_numpy()[allm], half_split)
            rows.append({"cond": "ALL", "setup": setup, "exit": ex, "on": base, "rest": None, "sess_on": 100.0})
            for cname in conds:
                m = P[cname].to_numpy(bool)
                on, off = allm & m, allm & ~m
                e_on = ev_row(r[on], T["year"].to_numpy()[on], T["date"].to_numpy()[on], half_split)
                rest = {"n": int(off.sum()), "mean": float(r[off].mean()) if off.any() else np.nan,
                        "per_date": float(pd.Series(r[off]).groupby(T["date"].to_numpy()[off]).mean().mean())
                        if off.any() else np.nan}
                rows.append({"cond": cname, "setup": setup, "exit": ex, "on": e_on, "rest": rest,
                             "sess_on": session_share.get(cname)})
    return rows


def bin_masks(x: pd.Series, edges=P50_BINS, label="NDX p50") -> dict[str, pd.Series]:
    """PURE. Half-open bins [lo, hi) of a numeric series → {label: bool series}."""
    return {f"{label} {lo}-{hi if hi < 101 else '100'}": (x >= lo) & (x < hi) for lo, hi in zip(edges[:-1], edges[1:])}


def since_masks(x: pd.Series, label: str) -> dict[str, pd.Series]:
    """PURE. Bins of sessions-since (inclusive ranges SINCE_BINS)."""
    out = {}
    for lo, hi in SINCE_BINS:
        name = f"{label} since p50<20: {lo}" if lo == hi else (
            f"{label} since p50<20: {lo}+" if hi >= 10 ** 6 else f"{label} since p50<20: {lo}-{hi}")
        out[name] = (x >= lo) & (x <= hi)
    return out


def downside(ret: np.ndarray, i: int, h: int, before: bool = False) -> tuple[float, int]:
    """PURE. Sum of negative daily returns (in %) and count of days <= -1% over the h sessions after i
    (i+1..i+h) or, with before=True, the h sessions ending at i (i-h+1..i). (nan, -1) if out of range."""
    lo, hi = (i - h + 1, i + 1) if before else (i + 1, i + h + 1)
    if lo < 1 or hi > len(ret):
        return np.nan, -1
    w = ret[lo:hi]
    return float(w[w < 0].sum() * 100), int((w <= -0.01).sum())


def episode_low(close: np.ndarray, p50: np.ndarray, i: int, recover=EPISODE_RECOVER, cap=EPISODE_MAX):
    """PURE. From signal index i to the first later session with p50 >= recover (capped at i+cap, and at the
    data end): (offset of the lowest close from i, % from the signal close to that low, episode length,
    whether the episode ended by recovery)."""
    end = min(len(close) - 1, i + cap)
    rec = False
    for j in range(i + 1, end + 1):
        if p50[j] == p50[j] and p50[j] >= recover:
            end, rec = j, True
            break
    w = close[i:end + 1]
    k = int(np.argmin(w))
    return k, float((w[k] / close[i] - 1) * 100), end - i, rec


def fwd_path(close, high, low, i: int, h: int):
    """PURE. (return %, MAE % (min low), MFE % (max high)) over i+1..i+h from close[i]; NaNs if short."""
    if i + h >= len(close):
        return np.nan, np.nan, np.nan
    c0 = close[i]
    return ((close[i + h] / c0 - 1) * 100, (low[i + 1:i + h + 1].min() / c0 - 1) * 100,
            (high[i + 1:i + h + 1].max() / c0 - 1) * 100)


# ── I/O and parts ────────────────────────────────────────────────────────
def _f(x, nd=2, sign=True):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "–"
    return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def row_md(name, on, rest=None, sess=None) -> str:
    if not on or on.get("n", 0) == 0:
        return f"| {name} | 0 |" + " |" * 11
    rr = "" if rest is None else f"{_f(rest['mean'])} ({rest['n']:,})"
    return (f"| {name} | {'' if sess is None else f'{sess:.0f}%'} | {on['n']:,} | {_f(on['mean'])} | {_f(on['per_date'])} | "
            f"{on['win'] * 100:.0f}% | {_f(on['avg_win'])} / {_f(on['avg_loss'])} | {on['share_10r'] * 100:.1f}% | "
            f"{_f(on['h1'])} / {_f(on['h2'])} | {on['years_pos']} | {_f(on['worst_year'])} ({on['worst_year_at']}) | {rr} |")


HDR = ("| condition (prior close) | sessions on | n | R/trade | per-date R | win | avg win / loss | 10R+ | h1 / h2 | "
       "years + | worst year | rest R (n) |\n|---|---|---|---|---|---|---|---|---|---|---|---|")


def load_inputs(bdir: Path, cache: Path):
    qqq = pd.read_csv(cache / "QQQ.csv.gz", index_col="date")
    ndx = pd.read_csv(bdir / "breadth_ndx.csv", index_col="date")
    spx = pd.read_csv(bdir / "breadth_spx.csv", index_col="date")
    T = pd.read_pickle(bdir / "stock_trades.pkl")
    T = T[T["date"] >= START].reset_index(drop=True)
    T["year"] = T["date"].str[:4].astype(int)
    return qqq, ndx, spx, T


def all_conditions(F: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Adds the bin masks to F's boolean columns; returns (bool frame, ordered names)."""
    extra = {**bin_masks(F["ndx_p50"]), **since_masks(F["ndx_since"], "NDX"), **since_masks(F["spx_since"], "SPX")}
    base = [c for c in F.columns if F[c].dtype == bool]
    D = pd.concat([F[base], pd.DataFrame(extra).fillna(False).astype(bool)], axis=1)
    return D, list(extra) + base


def session_shares(D: pd.DataFrame, start=START) -> dict:
    sub = D[D.index >= start]
    return {c: float(sub[c].mean() * 100) for c in D.columns}


def part_gates(T, D, names, shares, out: Path) -> str:
    P = prior_values(D, T["date"])
    rows = gate_table(T, P, names, shares)
    (out / "gates.json").write_text(json.dumps(_clean(rows), indent=1))
    md = ["## 1. Gate table (condition read at the prior close)", "",
          f"Trades: {len(T):,} (Top 20 RS among S&P 500 / Nasdaq-100 members, Focus gate), 2005-2026. "
          f"h1 / h2 = 2005-15 / 2016-26. per-date R = mean of each entry date's mean. 'sessions on' = share "
          f"of sessions since 2005 with the condition on.", ""]
    for ex in EXITS:
        for setup in SETUPS:
            md += [f"### {setup}, exit {ex}", "", HDR]
            for r in rows:
                if r["setup"] == setup and r["exit"] == ex:
                    md.append(row_md(r["cond"], r["on"], r["rest"], r["sess_on"]))
            md.append("")
    return "\n".join(md)


def _suite_frame(T, setup, ex="r_sma50"):
    d = T[(T.setup == setup) & T[ex].notna()].copy()
    d["r"] = d[ex]
    d["date"] = pd.to_datetime(d["date"])
    return d


def part_robust(T, D, F, out: Path) -> str:
    P = prior_values(D, T["date"])
    Fp = prior_values(F[["ndx_p50", "ndx_since"]], T["date"])
    qqq_dd = prior_values(D[["ctrl QQQ 8% off high within 20"]], T["date"])
    rules = {
        "(a) NDX p50 >= 80": P["NDX p50 >= 80"],
        "(b) NDX p50<20 within 20": P["NDX p50<20 within 20"],
        "(c) QQQ 8% off high within 20": qqq_dd["ctrl QQQ 8% off high within 20"],
        "(d) washout20, NOT QQQ 8% off": P["x washout20, NOT QQQ 8% off"],
        "(e) NDX p50>=80, no washout in 120": P["x NDX p50>=80 & no washout in 120"],
    }
    res = {}
    md = ["## 2. Robustness of the headline rules (exit r_sma50; base = all trades of the setup)", "",
          "robustness_cuts halves are 2005-21 / 2022-26 (the module's fixed split).", "", "```"]
    for setup in SETUPS:
        d = _suite_frame(T, setup)
        for lab, m in rules.items():
            mm = pd.Series(m.to_numpy(bool), index=T.index).loc[d.index]
            s = rc.suite(d, mm)
            res[f"{setup} {lab}"] = s
            md.append(rc.fmt(f"{setup} {lab}", s))
    md += ["```", ""]
    # dose curves
    md += ["### Dose curves (r_sma50)", ""]
    dose = {}
    for setup in SETUPS:
        sel = (T.setup == setup).to_numpy() & T["r_sma50"].notna().to_numpy()
        r, y, dt = T["r_sma50"].to_numpy(), T["year"].to_numpy(), T["date"].to_numpy()
        md += [f"**{setup}** — overheat: NDX p50 >= L at the prior close", "", HDR]
        for L in (70, 75, 80, 85, 90, 95):
            m = sel & (Fp["ndx_p50"].to_numpy() >= L)
            e = ev_row(r[m], y[m], dt[m]); dose[f"{setup} overheat {L}"] = e
            sess = float((F.loc[F.index >= START, "ndx_p50"] >= L).mean() * 100)
            md.append(row_md(f"p50 >= {L}", e, None, sess))
        md += ["", f"**{setup}** — washout recency: within W sessions of NDX p50 < 20", "", HDR]
        for W in (5, 10, 15, 20, 30, 40):
            m = sel & (Fp["ndx_since"].to_numpy() <= W)
            e = ev_row(r[m], y[m], dt[m]); dose[f"{setup} wash window {W}"] = e
            sess = float((F.loc[F.index >= START, "ndx_since"] <= W).mean() * 100)
            md.append(row_md(f"within {W}", e, None, sess))
        md += ["", f"**{setup}** — washout level: within 20 sessions of NDX p50 < X", "", HDR]
        p50 = F["ndx_p50"]
        for X in (10, 15, 20, 25, 30):
            sx = pd.Series(sessions_since((p50 < X).to_numpy()), index=F.index)
            sx[p50.isna()] = np.nan
            px = sx.shift(1).reindex(T["date"]).to_numpy()
            m = sel & (px <= 20)
            e = ev_row(r[m], y[m], dt[m]); dose[f"{setup} wash level {X}"] = e
            md.append(row_md(f"p50 < {X} within 20", e, None, float((sx[sx.index >= START] <= 20).mean() * 100)))
        md.append("")
    # by-year
    md += ["### By year (r_sma50): rule R (n) vs rest R", ""]
    by_year = {}
    for setup in SETUPS:
        d = _suite_frame(T, setup)
        md += [f"**{setup}**", "", "| year | (a) p50>=80 R (n) | rest | (b) washout20 R (n) | rest |", "|---|---|---|---|---|"]
        for yv, g in d.groupby("year"):
            cells = []
            for lab in ("(a) NDX p50 >= 80", "(b) NDX p50<20 within 20"):
                mm = pd.Series(rules[lab].to_numpy(bool), index=T.index).loc[g.index]
                on, off = g.loc[mm, "r"], g.loc[~mm, "r"]
                cells.append(f"{_f(on.mean()) if len(on) else '–'} ({len(on)}) | {_f(off.mean())}")
                by_year[f"{setup} {lab} {yv}"] = [len(on), on.mean() if len(on) else None, off.mean()]
            md.append(f"| {yv} | " + " | ".join(cells) + " |")
        md.append("")
    (out / "robust.json").write_text(json.dumps(_clean({"suites": res, "dose": dose, "by_year": by_year}), indent=1))
    return "\n".join(md)


def part_thesis(qqq, ndx, out: Path) -> str:
    idx = qqq.index
    c = qqq["close"].to_numpy(float)
    ret = np.r_[np.nan, c[1:] / c[:-1] - 1]
    p50 = ndx["pct_above_50"].reindex(idx)
    start_i = int(np.searchsorted(idx, "2004-01-01"))
    allw = {}
    for h in (5, 10):
        v = [downside(ret, i, h) for i in range(start_i, len(c))]
        v = [x for x in v if x[1] >= 0]
        allw[h] = (np.mean([x[0] for x in v]), np.mean([x[1] for x in v]))
    # conditional control: sessions where QQQ is >= 10% off its 252-session closing high
    peak = qqq["close"].rolling(ms.PEAK_WINDOW, min_periods=ms.PEAK_MIN).max().to_numpy()
    dd_idx = [i for i in range(start_i, len(c)) if peak[i] == peak[i] and c[i] / peak[i] - 1 <= -0.10]
    ctrl = {}
    for h in (5, 10):
        v = [downside(ret, i, h) for i in dd_idx]
        v = [x for x in v if x[1] >= 0]
        ctrl[h] = (np.mean([x[0] for x in v]), np.mean([x[1] for x in v]))
    res = {"all": allw, "ctrl_dd10": ctrl, "levels": {}}
    md = ["## 4. Thesis: does selling decrease after a washout? (QQQ, first close of NDX p50 under X, rearm at X+10)", "",
          "Downside = sum of QQQ's negative daily returns (%) in the window; big = days <= -1%. 'before' = the h "
          "sessions ending at the signal close (signal day included). Episode = signal to the first close with NDX "
          f"p50 >= {EPISODE_RECOVER} (cap {EPISODE_MAX} sessions); low = lowest QQQ close in it (offset 0 = the "
          "signal close itself was the low).", "",
          "| level | events | before 5: down / big | after 5 | before 10 | after 10 | all sessions after 5 / 10 | "
          "QQQ>=10% off high, after 5 / 10 | after-5 lighter than before-5 | low within 5 / 10 / 20 | median further drop | median days to low |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for X in (20, 15, 10):
        ev = mb.first_cross_below(p50, X, X + 10)
        ev = ev & (ev.index >= "2004-01-01")
        ii = [idx.get_loc(d) for d in ev[ev].index]
        st = {}
        for h in (5, 10):
            for lab, bef in (("after", False), ("before", True)):
                v = [downside(ret, i, h, before=bef) for i in ii]
                v = [x for x in v if x[1] >= 0]
                st[f"{lab}{h}"] = (np.mean([x[0] for x in v]), np.mean([x[1] for x in v]), len(v))
        eps = [episode_low(c, p50.to_numpy(float), i) for i in ii]
        offs = np.array([e[0] for e in eps]); drops = np.array([e[1] for e in eps])
        rows = [{"date": idx[i], "offset": int(e[0]), "drop": round(e[1], 2), "len": int(e[2]), "recovered": bool(e[3]),
                 "down5_after": downside(ret, i, 5)[0], "down5_before": downside(ret, i, 5, True)[0]}
                for i, e in zip(ii, eps)]
        res["levels"][X] = {"stats": st, "episodes": rows,
                            "low_within": {k: float((offs <= k).mean()) for k in (5, 10, 20)},
                            "median_drop": float(np.median(drops)), "median_offset": float(np.median(offs)),
                            "share_after5_lighter": float(np.mean([r["down5_after"] > r["down5_before"]
                                                                       for r in rows if np.isfinite(r["down5_after"])]))}
        L = res["levels"][X]
        md.append(f"| < {X} | {len(ii)} | {_f(st['before5'][0])} / {st['before5'][1]:.1f} | {_f(st['after5'][0])} / "
                  f"{st['after5'][1]:.1f} | {_f(st['before10'][0])} / {st['before10'][1]:.1f} | {_f(st['after10'][0])} / "
                  f"{st['after10'][1]:.1f} | {_f(allw[5][0])} / {_f(allw[10][0])} | {_f(ctrl[5][0])} / {_f(ctrl[10][0])} | "
                  f"{L['share_after5_lighter'] * 100:.0f}% | {L['low_within'][5] * 100:.0f}% / {L['low_within'][10] * 100:.0f}% / {L['low_within'][20] * 100:.0f}% | "
                  f"{_f(L['median_drop'])}% | {L['median_offset']:.0f} |")
    md += ["", f"All sessions: big down days per 5 / 10 = {allw[5][1]:.2f} / {allw[10][1]:.2f}; "
           f"QQQ >= 10% off high: {ctrl[5][1]:.2f} / {ctrl[10][1]:.2f}.", "",
           "Episodes (< 20): date, days to low, further drop %, episode length, 5d downside before → after:", ""]
    for r in res["levels"][20]["episodes"]:
        md.append(f"- {r['date']}: low +{r['offset']}d, {r['drop']:+.1f}%, len {r['len']}{'' if r['recovered'] else ' (cap/end)'}, "
                  f"{_f(r['down5_before'])} → {_f(r['down5_after'])}")
    (out / "thesis.json").write_text(json.dumps(_clean(res), indent=1))
    return "\n".join(md + [""])


def part_exits(qqq, ndx, out: Path) -> str:
    idx = qqq.index
    c, h, lo = (qqq[k].to_numpy(float) for k in ("close", "high", "low"))
    p50 = ndx["pct_above_50"].reindex(idx)
    start_i = int(np.searchsorted(idx, "2004-01-01"))
    H = (20, 40, 60)
    allp = {k: np.array([fwd_path(c, h, lo, i, k) for i in range(start_i, len(c))]) for k in H}
    s50 = qqq["close"].rolling(50).mean()
    ext = (qqq["close"] / s50 - 1) * 100
    events = {f"NDX p50 first >= {x}": mb.first_cross_below(-p50, -x, -(x - 10)) for x in (85, 90)}
    events["ctrl QQQ first >= 5% over 50SMA"] = mb.first_cross_below(-ext, -5, -2)
    events["ctrl QQQ RSI first > 70"] = mb.first_cross_below(-rsi_wilder(qqq["close"]), -70, -60)
    res = {"all": {}, "events": {}}
    md = ["## 5. Index-level overheat: QQQ path after the event (mean; MAE = worst low, MFE = best high, % from the event close)", "",
          "| event | n | ret 20 / 40 / 60 | MAE 20 / 40 / 60 | MFE 20 / 40 / 60 | share MAE40 <= -5% / -10% |",
          "|---|---|---|---|---|---|"]

    def line(name, A):
        r = {k: np.nanmean(A[k], axis=0) for k in H}
        a40 = A[40][:, 1]; a40 = a40[np.isfinite(a40)]
        sh = ((a40 <= -5).mean() * 100, (a40 <= -10).mean() * 100) if len(a40) else (np.nan, np.nan)
        n = int(np.isfinite(A[20][:, 0]).sum())
        md.append(f"| {name} | {n} | " + " / ".join(_f(r[k][0], 1) for k in H) + " | " + " / ".join(_f(r[k][1], 1) for k in H)
                  + " | " + " / ".join(_f(r[k][2], 1) for k in H) + f" | {sh[0]:.0f}% / {sh[1]:.0f}% |")
        return {k: r[k].tolist() for k in H} | {"mae40_le5": sh[0], "mae40_le10": sh[1], "n": n}

    res["all"] = line("all sessions (2004+)", allp)
    for name, ev in events.items():
        ev = ev & (ev.index >= "2004-01-01")
        ii = [idx.get_loc(d) for d in ev[ev].index]
        A = {k: np.array([fwd_path(c, h, lo, i, k) for i in ii]) for k in H}
        res["events"][name] = line(name, A) | {"dates": [idx[i] for i in ii]}
    (out / "exits.json").write_text(json.dumps(_clean(res), indent=1))
    return "\n".join(md + [""])


def build_radar(cache: Path, out: Path, names: list[str], rebuild=False):
    """Radar-universe trades (amb.stock_trades with every radar name a 'member' every day) and radar breadth."""
    import analyze_market_breadth as amb
    tp, bp = out / "radar_trades.pkl", out / "breadth_radar.csv"
    syms = sorted(s for s in names if (cache / f"{s}.csv.gz").exists())
    if tp.exists() and bp.exists() and not rebuild:
        return pd.read_pickle(tp), pd.read_csv(bp, index_col="date"), syms
    spy = pd.read_csv(cache / "SPY.csv.gz", index_col="date")
    dates = spy.index[spy.index >= RADAR_BARS_FROM]
    M = pd.DataFrame(True, index=dates, columns=syms)
    T = amb.stock_trades(cache, M, start=RADAR_START)
    T.to_pickle(tp)
    fr = {s: pd.read_csv(cache / f"{s}.csv.gz", index_col="date").reindex(dates) for s in syms}
    W = {k: pd.DataFrame({s: f[k] for s, f in fr.items()}) for k in ("close", "high", "low", "volume")}
    B = mb.breadth_panel(W["close"], W["high"], W["low"], W["volume"], None)
    B.index.name = "date"
    B.to_csv(bp, float_format="%.4f")
    return T, B, syms


def part_sibling(qqq, ndx, spx, Tidx, cache: Path, out: Path, rebuild=False, bdir: Path = Path(".")) -> str:
    rr = json.loads((Path(__file__).resolve().parent.parent / "data/themes/radar_recent.json").read_text())
    names = list(rr["names"])
    T, RB, syms = build_radar(cache, out, names, rebuild)
    T = T.copy()
    T["year"] = T["date"].str[:4].astype(int)
    F = market_frame(qqq, ndx, spx)
    rp = RB["pct_above_50"].reindex(F.index)
    rs = pd.Series(sessions_since((rp < WASH_LEVEL).to_numpy()), index=F.index)
    rs[rp.isna()] = np.nan
    F["radar p50 >= 80"] = (rp >= 80).fillna(False)
    F["radar p50<20 within 20"] = (rs <= WASH_WINDOW).fillna(False)
    for k, v in bin_masks(rp, label="radar p50").items():
        F[k] = v.fillna(False)
    keys = ["NDX p50 >= 80", "NDX p50<20 within 20", "ctrl QQQ 8% off high within 20", "ctrl QQQ > 200SMA",
            "ctrl QQQ < 200SMA", "radar p50 >= 80", "radar p50<20 within 20", "x NDX p50>=80 & no washout in 120",
            ] + list(bin_masks(rp, label="radar p50"))
    D = F[keys].astype(bool)
    shares = session_shares(D, RADAR_START)
    P = prior_values(D, T["date"])
    rows = gate_table(T, P, keys, shares, half_split=RADAR_HALF_SPLIT)
    # same radar-breadth gates on the index trades since 2016, next to NDX breadth on the same trades
    Ti = Tidx[Tidx["date"] >= RADAR_START].reset_index(drop=True)
    Pi = prior_values(D, Ti["date"])
    rows_i = gate_table(Ti, Pi, keys[:8], shares, exits=("r_sma50",), half_split=RADAR_HALF_SPLIT)
    corr = float(pd.concat([rp, F["ndx_p50"]], axis=1).loc[RADAR_START:].corr().iloc[0, 1])
    (out / "sibling.json").write_text(json.dumps(_clean({"radar_trades": rows, "index_trades_2016": rows_i,
                                                         "n_syms": len(syms), "corr_radar_ndx_p50": corr}), indent=1))
    md = ["## 3. Sibling: radar universe (today's ~2,300 $1B+ names, no index restriction), 2016-2026", "",
          f"{len(syms):,} radar names with bars; {len(T):,} trades (top 20 RS among radar names passing the Focus "
          f"gate). Survivorship: today's members. Radar breadth = % of radar names above their 50-day (all names "
          f"with a close that day). Correlation of radar p50 with NDX p50 since 2016: {corr:.2f}. "
          "h1 / h2 = 2016-21 / 2022-26.", ""]
    for ex in EXITS:
        for setup in SETUPS:
            md += [f"### radar trades: {setup}, exit {ex}", "", HDR]
            md += [row_md(r["cond"], r["on"], r["rest"], r["sess_on"]) for r in rows if r["setup"] == setup and r["exit"] == ex]
            md.append("")
    md += ["### index trades since 2016 (same gates, r_sma50) for comparison", ""]
    for setup in SETUPS:
        md += [f"**{setup}**", "", HDR]
        md += [row_md(r["cond"], r["on"], r["rest"], r["sess_on"]) for r in rows_i if r["setup"] == setup]
        md.append("")
    # Why the radar universe can disagree with the index trades: split radar trades by whether the name was an
    # S&P 500 / Nasdaq-100 member on the entry date (point in time), and run the robustness suite.
    extra = {}
    root = Path(__file__).resolve().parent.parent / "data" / "market"   # the committed point-in-time lists
    if (root / "ndx_membership.csv").exists() and (root / "sp500_membership.csv").exists():
        iv = pd.concat([pd.read_csv(root / "ndx_membership.csv", dtype=str),
                        pd.read_csv(root / "sp500_membership.csv", dtype=str)[["ticker", "start_date", "end_date"]]]
                       ).fillna("")
        iv["ticker"] = iv["ticker"].str.replace(".", "-", regex=False)
        ud = pd.Index(sorted(T["date"].unique()))
        M = mb.membership_mask(iv, ud, sorted(set(T["sym"])))
        T["in_index"] = [bool(M.at[d, s]) for d, s in zip(T["date"], T["sym"])]
        md += ["### radar trades split by index membership on the entry date (r_sma50)", "", HDR]
        for setup in SETUPS:
            for lab, sel in (("index member", T["in_index"]), ("not a member", ~T["in_index"])):
                for cname in ("ALL", "NDX p50 >= 80", "NDX p50<20 within 20", "radar p50 >= 80"):
                    m = (T["setup"] == setup) & sel & T["r_sma50"].notna()
                    if cname != "ALL":
                        m &= P[cname].to_numpy(bool)
                    e = ev_row(T.loc[m, "r_sma50"], T.loc[m, "year"], T.loc[m, "date"], RADAR_HALF_SPLIT)
                    extra[f"{setup} {lab} {cname}"] = e
                    md.append(row_md(f"{setup} · {lab} · {cname}", e))
        md.append("")
    md += ["### robustness on radar trades (r_sma50; base = all radar trades of the setup)", "", "```"]
    suites = {}
    for setup in SETUPS:
        d = T[(T.setup == setup) & T["r_sma50"].notna()].copy()
        d["r"] = d["r_sma50"]
        d["date"] = pd.to_datetime(d["date"])
        for cname in ("NDX p50 >= 80", "NDX p50<20 within 20", "radar p50 >= 80", "radar p50<20 within 20",
                      "x NDX p50>=80 & no washout in 120"):
            mm = pd.Series(P[cname].to_numpy(bool), index=T.index).loc[d.index]
            s = rc.suite(d, mm)
            suites[f"{setup} {cname}"] = s
            md.append(rc.fmt(f"radar {setup} {cname}", s))
    md += ["```", ""]
    (out / "sibling_extra.json").write_text(json.dumps(_clean({"membership_split": extra, "suites": suites}), indent=1))
    return "\n".join(md)


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else round(float(o), 4)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--breadth-dir", type=Path, required=True)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--parts", default="gates,robust,thesis,exits")
    ap.add_argument("--rebuild", action="store_true", help="rebuild radar trades / breadth for --parts sibling")
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    qqq, ndx, spx, T = load_inputs(a.breadth_dir, a.cache)
    F = market_frame(qqq, ndx, spx)
    D, names = all_conditions(F)
    shares = session_shares(D)
    parts = a.parts.split(",")
    order = ["gates", "robust", "sibling", "thesis", "exits"]
    for p in parts:
        if p == "gates":
            md = part_gates(T, D, names, shares, a.out)
        elif p == "robust":
            md = part_robust(T, D, F, a.out)
        elif p == "thesis":
            md = part_thesis(qqq, ndx, a.out)
        elif p == "exits":
            md = part_exits(qqq, ndx, a.out)
        elif p == "sibling":
            md = part_sibling(qqq, ndx, spx, T, a.cache, a.out, a.rebuild, a.breadth_dir)
        else:
            raise SystemExit(f"unknown part {p}")
        (a.out / f"part_{p}.md").write_text(md)
        print(p, "done")
    body = [(a.out / f"part_{p}.md").read_text() for p in order if (a.out / f"part_{p}.md").exists()]
    (a.out / "report.md").write_text("# Market breadth as a gate on stock entries (BREADTH-GATES, 2026-12-21)\n\n"
                                     "Generated by scripts/analyze_market_breadth_gates.py (Rerun block in its "
                                     "docstring).\n\n" + "\n\n".join(body))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
