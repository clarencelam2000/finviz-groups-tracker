"""App features joined onto R-expectancy trades by (date, ticker) (issue #404, research only).

Everything here is known by the pick-date close, except the Morning-store features, which
are the 10:05 ET read on the entry session and are set to NaN for any fill before 10:05
(using them earlier would be look-ahead).

join_app_features(trades) adds, prefixed `app_`:
  - parsed Finviz screener columns from the picks history (valuation, growth, margins,
    ownership, performance, volatility, MAs as %-distance, RSI(14), volume, analyst target,
    earnings distance, surprise, news recency, sector);
  - the selecting group's grp_* metrics and the pick's metrics (atr_ext_50, stage2, ...);
  - bucket flags (one per list_category) and the number of buckets that picked it;
  - the Focus score and rank from replay_picks (cached);
  - Morning store status at 10:05 (entry session).
"""
from __future__ import annotations

import re
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import picks_store  # noqa: E402
from analyze_r_expectancy import CACHE_DIR, ROOT  # noqa: E402
from picks_config import PICKS_HISTORY_DIR  # noqa: E402

MORNING_CSV = ROOT / "data" / "picks" / "sessions" / "morning.csv"
INDUSTRY_DELTAS = ROOT / "data" / "industries" / "deltas.csv"
# Industry-group columns joined on (pick date, group) — the group's state that day.
INDUSTRY_COLS = ["rank_month_delta_5d", "rank_month_delta_10d", "rank_week_delta_5d", "momentum_weighted_fast",
                 "momentum_accel", "regime_short_long", "rank_trend_slope", "rs_week", "rs_month",
                 "rs_slope", "rs_cross", "rank_week", "rank_month"]
FOCUS_CACHE = CACHE_DIR / "focus_scores.csv"
# Bucket priority used to pick ONE row per (date, ticker) for the grp_* columns (a ticker
# picked by two buckets carries the same group; grp_category_rank differs by bucket).
BUCKET_ORDER = ["rotation", "leaders", "sustained_strength", "freshness", "emerging", "accel",
                "rs_new_high", "all_green"]
NUMERIC_COLS = [
    "Market Cap", "P/E", "Forward P/E", "PEG", "P/S", "EPS Q/Q", "Sales Q/Q", "EPS This Y", "EPS Next Y",
    "EPS YoY TTM", "Sales YoY TTM", "EPS Past 3Y", "Sales Past 3Y", "Gross M", "Oper M", "Profit M", "ROE",
    "Insider Trans", "Inst Trans", "Inst Own", "Perf Week", "Perf Month", "Perf Quart", "Perf Half",
    "Perf YTD", "Perf Year", "Volatility W", "Volatility M", "Beta", "SMA20", "SMA50", "SMA200", "RSI",
    "Avg Volume", "Rel Volume", "Recom", "52W High", "52W Low", "Change from Open", "Gap", "EPS Surprise",
    "Revenue Surprise", "Change",
    "grp_category_rank", "grp_sum_mid_rank", "grp_rank_month", "grp_rank_quarter", "grp_rank_half",
    "grp_momentum_confirmed", "grp_momentum_score", "grp_momentum_score_pctile", "grp_momentum_accel",
    "grp_momentum_weighted_mid", "grp_rank_agreement", "grp_regime_short_long", "grp_rs_score",
    "grp_rs_agreement", "grp_rs_confirmed", "grp_rs_accel", "grp_rs_new_high", "grp_rs_slope",
    "atr_ext_50", "risk_20ma_pct", "risk_50ma_pct", "range_atr", "stage2", "tight_range_7",
]
CAT_COLS = ["Sector", "grp_rank_basis"]
_SUFFIX = {"K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}
_MON = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}


def parse_num(v) -> float:
    """PURE. Finviz cell -> float: '12.3%' -> 12.3, '1.66M' -> 1660000, '19,243,454' -> 19243454,
    '-' / '' -> NaN."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return np.nan
    s = str(v).strip().replace(",", "")
    if s in ("", "-", "nan"):
        return np.nan
    s = s.rstrip("%")
    mult = 1.0
    if s and s[-1] in _SUFFIX:
        mult, s = _SUFFIX[s[-1]], s[:-1]
    try:
        return float(s) * mult
    except ValueError:
        return np.nan


def days_to_earnings(earn: str, asof: str) -> float:
    """PURE. Finviz 'Nov 04/b' vs the pick date -> signed calendar days (year inferred:
    within +/-183 days of the pick date)."""
    m = re.match(r"^([A-Z][a-z]{2})\s+(\d{1,2})", str(earn or ""))
    if not m or m.group(1) not in _MON:
        return np.nan
    a = datetime.strptime(asof, "%Y-%m-%d")
    best = None
    for y in (a.year - 1, a.year, a.year + 1):
        try:
            d = (datetime(y, _MON[m.group(1)], int(m.group(2))) - a).days
        except ValueError:
            continue
        if best is None or abs(d) < abs(best):
            best = d
    return float(best) if best is not None else np.nan


def news_hours(v) -> float:
    """PURE. Finviz 'News Time' ('9 hours', '35 min', 'Nov-28', ...) -> hours, NaN if a date."""
    m = re.match(r"^(\d+)\s*(min|hour|day)", str(v or ""))
    if not m:
        return np.nan
    n = float(m.group(1))
    return n / 60 if m.group(2) == "min" else n if m.group(2) == "hour" else n * 24


def pick_table(history=PICKS_HISTORY_DIR) -> pd.DataFrame:
    """One row per (date, ticker) of parsed app features from the picks history."""
    df = picks_store.load_history_df(history)
    order = {b: i for i, b in enumerate(BUCKET_ORDER)}
    df["_o"] = df["list_category"].map(order).fillna(99)
    cats = df.groupby(["date", "ticker"])["list_category"].agg(lambda s: sorted(set(s)))
    df = df.sort_values("_o").drop_duplicates(["date", "ticker"]).set_index(["date", "ticker"])
    out = pd.DataFrame(index=df.index)
    for c in NUMERIC_COLS:
        if c in df:
            out[f"app_{c}"] = df[c].map(parse_num)
    for c in CAT_COLS:
        if c in df:
            out[f"app_{c}"] = df[c]
    out["app_days_to_earnings"] = [days_to_earnings(e, d) for (d, _), e in zip(df.index, df["Earnings"])]
    out["app_news_hours"] = df["News Time"].map(news_hours)
    price = df["Price"].map(parse_num)
    out["app_dollar_vol_m"] = price * out["app_Avg Volume"] / 1e6
    out["app_target_upside"] = (df["Target Price"].map(parse_num) / price - 1) * 100
    # Derived app reads (docs/index.html), recomputed from the row.
    sma20, sma50 = df["SMA20"].map(parse_num), df["SMA50"].map(parse_num)
    atr = df["ATR"].map(parse_num)
    ma20, ma50 = price / (1 + sma20 / 100), price / (1 + sma50 / 100)
    hi = pd.concat([price, ma20, ma50], axis=1).max(axis=1)
    lo = pd.concat([price, ma20, ma50], axis=1).min(axis=1)
    out["app_ma_bunch_atr"] = (hi - lo) / atr                    # Pre-Power of 3 fires at <= 1.5
    out["app_vol_w_over_m"] = out["app_Volatility W"] / out["app_Volatility M"]   # < 1 contracting
    out["app_atr_pct"] = atr / price * 100
    out["app_ariel_tier"] = ariel_tier(df.reset_index(), out.reset_index(drop=True)).to_numpy()
    all_cats = sorted({c for v in cats for c in v})
    for c in all_cats:
        out[f"app_b_{c}"] = cats.map(lambda v, c=c: c in v)
    out["app_n_buckets"] = cats.map(len)
    out["app_selector"] = df["selector_version"]
    return out.reset_index()


def _industry_deltas() -> pd.DataFrame:
    if not INDUSTRY_DELTAS.exists():
        return pd.DataFrame(columns=["date", "name"])
    d = pd.read_csv(INDUSTRY_DELTAS)
    return d


def ariel_tier(df: pd.DataFrame, feats: pd.DataFrame) -> pd.Series:
    """Ariel-match tier per row (docs/index.html arielMatch): 2 = full, 1 = soft, 0 = fails.
    Group gate = rank of rank_month+rank_quarter among all industries that date (top 40
    full, 41-50 soft); liquidity = avg dollar volume >= $100M (hard); ATR% 4-7 full,
    3-4 / 7-9 soft; growth = EPS and Sales YoY TTM both >= 25 full, >= 15 soft."""
    d = _industry_deltas()
    if len(d):
        d["mq"] = d["rank_month"] + d["rank_quarter"]
        d["grank"] = d.groupby("date")["mq"].rank(method="min")
        g = dict(zip(zip(d["date"], d["name"]), d["grank"]))
        gr = pd.Series([g.get((a, b), np.nan) for a, b in zip(df["date"], df["group"])])
    else:
        gr = pd.Series(np.nan, index=range(len(df)))
    group = np.where(gr <= 40, 2, np.where(gr <= 50, 1, 0))
    liq = feats["app_dollar_vol_m"].to_numpy() >= 100
    ap = feats["app_atr_pct"].to_numpy()
    atrg = np.where((ap >= 4) & (ap <= 7), 2, np.where(((ap >= 3) & (ap < 4)) | ((ap > 7) & (ap <= 9)), 1, 0))
    e, sl = feats["app_EPS YoY TTM"].to_numpy(), feats["app_Sales YoY TTM"].to_numpy()
    growth = np.where((e >= 25) & (sl >= 25), 2, np.where((e >= 15) & (sl >= 15), 1, 0))
    tier = np.minimum(np.minimum(group, atrg), growth)
    return pd.Series(np.where(liq, tier, 0))


def focus_table(dates, cache: Path = FOCUS_CACHE) -> pd.DataFrame:
    """(date, ticker, app_focus_score, app_focus_rank) from replay_picks, cached."""
    from replay_picks import replay
    have = pd.read_csv(cache, dtype={"date": str}) if cache.exists() else pd.DataFrame(
        columns=["date", "ticker", "app_focus_score", "app_focus_rank"])
    new = []
    for d in sorted(set(dates) - set(have["date"])):
        try:
            f = replay(d, "focus").reset_index(drop=True)
        except Exception as e:  # pragma: no cover
            print(f"  focus replay skipped {d}: {e}")
            continue
        new.append(pd.DataFrame({"date": d, "ticker": f["ticker"], "app_focus_score": f["focus_score"],
                                 "app_focus_rank": np.arange(1, len(f) + 1)}))
    if new:
        have = pd.concat([have] + new, ignore_index=True)
        cache.parent.mkdir(parents=True, exist_ok=True)
        have.to_csv(cache, index=False)
    # replay lists a ticker once per bucket row; keep its best (first) Focus position.
    have = have.sort_values(["date", "app_focus_rank"]).drop_duplicates(["date", "ticker"])
    have["app_focus_rank"] = have.groupby("date").cumcount() + 1
    return have


def morning_table(path: Path = MORNING_CSV) -> pd.DataFrame:
    """(entry_date, ticker) -> 10:05 status facts."""
    if not path.exists():
        return pd.DataFrame(columns=["entry_date", "ticker"])
    m = pd.read_csv(path, dtype=str)
    m = m.drop_duplicates(["date", "ticker"], keep="last")
    out = pd.DataFrame({"entry_date": m["date"], "ticker": m["ticker"], "app_m_status": m["status"]})
    out["app_m_atr_from_lod"] = m["atr_from_lod"].map(parse_num)
    out["app_m_change"] = m["change"].map(parse_num)
    if "reclaim_ref" in m:
        out["app_m_reclaim_ref"] = m["reclaim_ref"].fillna("")
    if {"or_high", "or_low", "atr"} <= set(m.columns):
        out["app_m_or_width_atr"] = (m["or_high"].map(parse_num) - m["or_low"].map(parse_num)) / m["atr"].map(parse_num)
    return out


def join_app_features(t: pd.DataFrame) -> pd.DataFrame:
    n0 = len(t)
    pt = pick_table()
    t = t.merge(pt, on=["date", "ticker"], how="left")
    d = _industry_deltas()
    if len(d):
        grp = picks_store.load_history_df(PICKS_HISTORY_DIR, usecols=["date", "ticker", "group"]).drop_duplicates(
            ["date", "ticker"])
        cols = [c for c in INDUSTRY_COLS if c in d]
        ind = d[["date", "name"] + cols].rename(columns={"name": "group", **{c: f"app_ind_{c}" for c in cols}})
        t = t.merge(grp.merge(ind, on=["date", "group"], how="left").drop(columns="group"),
                    on=["date", "ticker"], how="left")
    t = t.merge(focus_table(t["date"].unique()), on=["date", "ticker"], how="left")
    t = t.copy()
    t["app_in_focus100"] = t["app_focus_rank"] <= 100
    mt = morning_table()
    if len(mt):
        t = t.merge(mt, on=["entry_date", "ticker"], how="left")
        early = t["fill_time"].fillna("").astype(str) < "10:05"
        early |= t["fill_time"].isna() & ~t["setup"].str.endswith("_close")
        for c in [c for c in t.columns if c.startswith("app_m_")]:
            t.loc[early, c] = np.nan
    assert len(t) == n0, f"feature join duplicated rows: {n0} -> {len(t)}"
    return t.copy()
