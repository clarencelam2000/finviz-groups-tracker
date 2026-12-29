"""
replay_picks.py — deterministically reconstruct a historical Picks (All/Focus) view.

Given `data/picks/picks.csv` (raw scraped data, all columns needed for replay already
present) and `data/picks/display_methodology.json` (versioned filter/ranking constants),
reproduces exactly what the PWA would have shown for any past date under any
methodology version — enabling A/B testing across methodology changes.

Mirrors the JS logic in docs/index.html (renderPicks / computeFocusScores). v1 covers
the original Phase 3b formula; v2 (effective 2026-07-01) adds the Phase 3d Focus
liquidity gate/penalty and earnings-proximity penalty; v3 (2026-07-16) rebalances
Focus score weights; v4 (2026-08-12, Phase 2) adds an overhead-supply penalty based
on % below the 52-week high; v6 (2026-09-02) adds the volatility floor gate
(passesVolatilityFloor(), VOLATILITY_FLOOR_PCT) to both the base filter and the Focus
DQ band; v8 (2026-12-02) adds the 3-up burst penalty (R2) read from the close_spark
column (burst_penalty_frac()); v9 (2026-12-04, EMRG-15) puts the Focus group component on an
all-industry percentile read from data/industries/deltas.csv for the picks date
(Rotation groups take max(mid, regime)), falling back to raw grp_sum_mid_rank when that
date has no delta rows. Still NOT modeled by any version: the opt-in Phase 4 Ariel-match filter (see
data/picks/ariel_match_config.json — documentation-only, no anti-drift guard, by
design) and renderMorning's use of the same volatility-floor gate (that surface isn't
governed by base_filter/focus_dq to begin with — see display_methodology.json v6's
known_gaps note).

IMPORTANT caveat for the earnings penalty: docs/index.html always computes
"days until earnings" relative to the viewer's wall-clock `now` at render time, not
the picks date. This script instead uses the replay `--date` as that reference, which
reproduces what a viewer would have seen live on that date — not what re-running the
JS parser today would produce for a past date. See display_methodology.json v2's
`focus_score.earnings_penalty.note` for the full explanation.

See planning/picks-methodology-tracking.md for the full design spec this implements.
"""

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import picks_store  # noqa: E402
from picks_config import is_unhooked_row  # noqa: E402

BASE_DIR = Path(__file__).parent.parent
# Monthly picks history dir (PICKS-CSV-SIZE, #455); read via picks_store, which also
# accepts a single CSV file (tests monkeypatch this to one).
PICKS_CSV = BASE_DIR / "data" / "picks" / "history"
# v9 (EMRG-15) Focus group component reads industry deltas for the picks date.
INDUSTRY_DELTAS_CSV = BASE_DIR / "data" / "industries" / "deltas.csv"
METHODOLOGY_PATH = BASE_DIR / "data" / "picks" / "display_methodology.json"

PICKS_PIPELINE_START_DATE = "2026-06-25"

# Mirrors EARNINGS_MONTH_ABBR in docs/index.html.
_EARNINGS_MONTH_ABBR = {
    "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
    "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
}


def _parse_cap_b(series: pd.Series) -> pd.Series:
    """Parse 'Market Cap' strings like '345.79B', '456M', '1.2T' -> float billions.
    Mirrors JS _pCapB(). Returns NaN for '-' or unparseable values."""

    def _one(v):
        if not v or str(v).strip() in ("", "-"):
            return float("nan")
        s = str(v).strip()
        suffix_map = {"T": 1000, "B": 1, "M": 0.001, "K": 0.000001}
        last = s[-1].upper()
        if last in suffix_map:
            try:
                return float(s[:-1]) * suffix_map[last]
            except (ValueError, TypeError):
                return float("nan")
        try:
            return float(s)
        except (ValueError, TypeError):
            return float("nan")

    return series.apply(_one)


def _parse_pct(series: pd.Series) -> pd.Series:
    """Parse SMA* distance strings like '8.33%' or '8.33' -> float.
    Mirrors JS _pPct(): strips '%' suffix then parses. Returns NaN for '-'."""
    return pd.to_numeric(
        series.astype(str).str.replace("%", "", regex=False),
        errors="coerce",
    )


def _parse_vol_raw(series: pd.Series) -> pd.Series:
    """Parse 'Avg Volume' strings like '9.24M', '850K' -> float raw units.
    Mirrors JS _pVolRaw(). NOT the same scale as _parse_cap_b (that's $B; this is shares)."""

    def _one(v):
        if not v or str(v).strip() in ("", "-"):
            return float("nan")
        s = str(v).strip()
        suffix_map = {"T": 1e12, "B": 1e9, "M": 1e6, "K": 1e3}
        last = s[-1].upper()
        if last in suffix_map:
            try:
                return float(s[:-1]) * suffix_map[last]
            except (ValueError, TypeError):
                return float("nan")
        try:
            return float(s.replace(",", ""))
        except (ValueError, TypeError):
            return float("nan")

    return series.apply(_one)


def avg_dollar_volume(df: pd.DataFrame) -> pd.Series:
    """Price * Avg Volume. Mirrors JS focusDollarVol()."""
    vol = _parse_vol_raw(df["Avg Volume"])
    price = pd.to_numeric(df["Price"], errors="coerce")
    return vol * price


def atr_pct_of_price(df: pd.DataFrame) -> pd.Series:
    """ATR as % of price. Mirrors JS atrPctOfPrice(). NaN when ATR/Price is
    unparseable or Price <= 0."""
    atr = pd.to_numeric(df["ATR"], errors="coerce")
    price = pd.to_numeric(df["Price"], errors="coerce")
    return (atr / price * 100).where(price > 0)


def passes_volatility_floor(df: pd.DataFrame, params: dict) -> pd.Series:
    """Mirrors JS passesVolatilityFloor(): a row fails when 'Volatility W' % OR
    ATR/Price % is below params['min_exclusive_pct']. Missing data passes through
    (NaN means "unknown", not "low") -- only a positively-measured low value excludes."""
    floor = params["min_exclusive_pct"]
    vw = _parse_pct(df["Volatility W"])
    atr_pct = atr_pct_of_price(df)
    fails = (vw.notna() & (vw < floor)) | (atr_pct.notna() & (atr_pct < floor))
    return ~fails


def parse_earnings_days_until(value, as_of: dt.date):
    """Days from `as_of` to the next occurrence of a Finviz 'Earnings' column value
    ('Mon DD', optionally suffixed '/a' or '/b'). Mirrors JS parseEarningsInfo(), but
    takes an explicit `as_of` reference date instead of wall-clock 'now' -- see the
    earnings_penalty note in display_methodology.json v2 for why this matters for replay.
    Returns None if unparseable or blank ('-')."""
    if value is None or str(value).strip() in ("", "-"):
        return None
    m = re.match(r"^([A-Za-z]{3})\s+(\d{1,2})(?:/([ab]))?$", str(value).strip())
    if not m or m.group(1) not in _EARNINGS_MONTH_ABBR:
        return None
    month = _EARNINGS_MONTH_ABBR[m.group(1)]
    day = int(m.group(2))
    try:
        date = dt.date(as_of.year, month, day)
    except ValueError:
        return None
    if (as_of - date).days > 180:
        try:
            date = dt.date(as_of.year + 1, month, day)
        except ValueError:
            return None
    return (date - as_of).days


def liquidity_penalty_frac(dol_vol: float, params: dict) -> float:
    """Mirrors JS liquidityPenaltyFrac(). 0 at/above ramp_start; ramps to max_fraction
    at `floor` (the focus_dq.liquidity min_inclusive -- unreachable below it since
    those rows are excluded from Focus entirely)."""
    ramp_start = params["ramp_start"]
    floor = params["floor"]
    if pd.isna(dol_vol) or dol_vol >= ramp_start:
        return 0.0
    t = (ramp_start - dol_vol) / (ramp_start - floor)
    return params["max_fraction"] * max(0.0, min(1.0, t))


def earnings_penalty_frac(earnings_value, as_of: dt.date, params: dict) -> float:
    """Mirrors JS earningsPenaltyFrac(), with `as_of` as the replay-date reference
    instead of wall-clock 'now' (see display_methodology.json v2 note)."""
    d = parse_earnings_days_until(earnings_value, as_of)
    if d is None:
        return 0.0
    carryover_days = params["post_earnings_carryover_days"]
    if d == -carryover_days:
        return params["max_fraction"] * params["post_earnings_carryover_fraction"]
    caution_days = params["caution_days"]
    imminent_days = params["imminent_days"]
    if d < -carryover_days or d >= caution_days:
        return 0.0
    if d <= imminent_days:
        return params["max_fraction"]
    t = (caution_days - d) / (caution_days - imminent_days)
    return params["max_fraction"] * t


def overhead_penalty_frac(w52h_value, params: dict) -> float:
    """Mirrors JS overheadPenaltyFrac(). '52W High' is a signed % string like '-14.1%';
    ohMag = -parsed_value = % below the 52-week high. NaN/unparseable -> 0 penalty
    (same isNaN->0 convention as the extension penalty). Ramps 0 -> max_fraction as
    ohMag goes ramp_start -> ramp_end, clamped [0, 1].

    NOTE: '52W High' is usually <= 0 (price at/below its 52wk high), but Finviz data can
    lag and briefly report a *positive* value when a stock has already broken to a new
    high before the stored 52W High catches up (observed in production, not hypothetical).
    That makes ohMag negative, which the final max(0.0, ...) clamp already resolves to a
    0 penalty -- same as an ordinary near-high row, which is the correct read: a stock
    already above its old high has no overhead supply. Do not special-case this upstream;
    the existing clamp is the intended handling."""
    if w52h_value is None or str(w52h_value).strip() in ("", "-"):
        return 0.0
    try:
        parsed = float(str(w52h_value).replace("%", ""))
    except (ValueError, TypeError):
        return 0.0
    if pd.isna(parsed):
        return 0.0
    oh_mag = -parsed
    ramp_start = params["ramp_start"]
    ramp_end = params["ramp_end"]
    t = (oh_mag - ramp_start) / (ramp_end - ramp_start)
    return params["max_fraction"] * max(0.0, min(1.0, t))


def burst_penalty_frac(close_spark, atr_value, params: dict) -> float:
    """Mirrors JS burstPenaltyFrac() — the owner's locked 3-up burst down-rank (R2,
    knowledge/swing-style-rulings.md). Fires only when the last `up_streak` closes each
    rose (close > prior close) AND burst_atr = (close[t] - close[t-up_streak]) / ATR is
    above ramp_start; ramps 0 -> max_fraction from ramp_start to ramp_end ATR.

    A plain 3-up streak with a small net move is NOT penalized (the owner's study: plain
    3-up is noise; the ATR magnitude is the signal). Missing/short close_spark or missing
    ATR -> 0 penalty (close_spark is "" when Yahoo failed or for rows before 2026-12-02)."""
    if close_spark is None or pd.isna(close_spark) or str(close_spark).strip() == "":
        return 0.0
    try:
        closes = [float(x) for x in str(close_spark).split("|") if x != ""]
        atr = float(str(atr_value).replace("%", ""))
    except (ValueError, TypeError):
        return 0.0
    n = params["up_streak"]
    if len(closes) < n + 1 or pd.isna(atr) or atr <= 0:
        return 0.0
    tail = closes[-(n + 1):]
    if not all(tail[i] > tail[i - 1] for i in range(1, n + 1)):
        return 0.0
    burst_atr = (tail[-1] - tail[0]) / atr
    t = (burst_atr - params["ramp_start"]) / (params["ramp_end"] - params["ramp_start"])
    return params["max_fraction"] * max(0.0, min(1.0, t))


def load_methodology(date: str, override: str = None) -> dict:
    """Return the methodology version entry in effect on `date` (or `override`).

    Lookup: largest `effective_date` <= `date` among `versions[]` (assumed
    newest-first, per display_methodology.json's authoring convention).
    """
    registry = json.loads(METHODOLOGY_PATH.read_text())
    versions = registry["versions"]

    if override is not None:
        for v in versions:
            if v["version"] == override:
                return v
        raise ValueError(f"Unknown methodology version {override!r}")

    for v in versions:
        if v["effective_date"] <= date:
            return v
    raise ValueError(f"No methodology version effective on or before {date!r}")


def normalize_inv(series: pd.Series, min_pool: int) -> pd.Series:
    """Inverted normalization: lower raw -> higher score (1.0 = best).
    Mirrors JS computeFocusScores' normalizeInv() exactly.
    NaN always -> 0.5 (neutral). n=1 valid value -> 1.0.
    """
    valid = series.dropna()
    if len(valid) == 0:
        return pd.Series(0.5, index=series.index)
    n = len(series)
    if n < min_pool:
        # Rank-based percentile for small pools (avoids jumpy min-max).
        sorted_valid = sorted(valid.tolist())
        m = len(sorted_valid)

        def _rank_score(v):
            if pd.isna(v):
                return 0.5  # NaN -> neutral (not 1.0 even when m=1)
            rank = sorted_valid.index(v)  # 0 = lowest raw = best
            return 1.0 if m == 1 else 1.0 - rank / (m - 1)

        return series.map(_rank_score)
    mn, mx = valid.min(), valid.max()
    if mx == mn:
        return pd.Series(0.5, index=series.index)
    return ((mx - series) / (mx - mn)).fillna(0.5)


def _load_and_filter_to_date(target_date: str) -> pd.DataFrame:
    df = picks_store.load_date_df(PICKS_CSV, target_date)
    if len(df) and "selector_version" in df.columns:   # PICKS-FROM-LISTS: the old buckets aren't that day's Picks list
        df = df[[not is_unhooked_row(c, v) for c, v in zip(df["list_category"], df["selector_version"])]]
    if len(df) == 0:
        if target_date < PICKS_PIPELINE_START_DATE:
            raise ValueError(
                f"No picks for {target_date}: picks pipeline started "
                f"{PICKS_PIPELINE_START_DATE}."
            )
        raise ValueError(
            f"No picks found for {target_date}. The date is valid but no data was "
            "captured (possible causes: weekend/holiday, Cloudflare block that "
            "aborted the run before writing)."
        )
    return df.reset_index(drop=True)


def _apply_base_filter(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    # Volatility floor (v6, 2026-09-02): mirrors passesPicksBaseFilter's first check
    # in docs/index.html. Absent in pre-v6 methodology entries -> no-op, matching the
    # live PWA before VOLATILITY_FLOOR_PCT existed.
    vol_floor = p["base_filter"].get("volatility_floor")
    if vol_floor is not None:
        df = df[passes_volatility_floor(df, vol_floor)].copy()

    cap_b = _parse_cap_b(df["Market Cap"])
    df = df[cap_b > p["base_filter"]["min_market_cap_b"]].copy()

    sma50 = _parse_pct(df["SMA50"])
    sma200 = _parse_pct(df["SMA200"])
    sma20 = _parse_pct(df["SMA20"])

    ma_pass = (sma50 > 0) | (sma200 > 0) | (sma50 > sma20)
    return df[ma_pass].copy()


def _replay_all(df: pd.DataFrame, p: dict) -> pd.DataFrame:
    cat_order = p["all_view_sort"]["category_order"]

    atr_n = pd.to_numeric(df["atr_ext_50"], errors="coerce")
    cat_rank = (
        df["list_category"]
        .map({c: i for i, c in enumerate(cat_order)})
        .fillna(len(cat_order))
    )

    return (
        df.assign(_cat_rank=cat_rank, _atr_n=atr_n)
        .sort_values(
            ["_cat_rank", "group", "_atr_n"],
            ascending=[True, True, True],
            na_position="last",
        )
        .drop(columns=["_cat_rank", "_atr_n"])
        .reset_index(drop=True)
    )


def _pct_strictly_worse(values: pd.Series, higher_better: bool) -> pd.Series:
    """Mirror of focusGroupPercentiles()'s pctOf in docs/index.html:
    (count of valid values strictly worse) / (n - 1); NaN stays NaN; ties share."""
    valid = values.dropna()
    n = len(valid)

    def _one(v):
        if pd.isna(v) or n < 2:
            return float("nan")
        worse = (valid < v).sum() if higher_better else (valid > v).sum()
        return worse / (n - 1)

    return values.map(_one)


def group_percentiles(deltas: pd.DataFrame) -> dict:
    """v9 (EMRG-15): group name -> (pct_mid, pct_regime) among all industries on
    one delta date. Returns {} when fewer than 2 rows (caller falls back to v7)."""
    if deltas is None or len(deltas) < 2:
        return {}
    num = lambda c: pd.to_numeric(deltas[c], errors="coerce")
    mid = num("rank_month") + num("rank_quarter") + num("rank_half")
    reg = num("regime_short_long")
    mid_p = _pct_strictly_worse(mid, higher_better=False)
    reg_p = _pct_strictly_worse(reg, higher_better=True)
    return {name: (m, r) for name, m, r in zip(deltas["name"], mid_p, reg_p)}


def _load_industry_deltas(date: str) -> pd.DataFrame:
    if not INDUSTRY_DELTAS_CSV.exists():
        return None
    d = pd.read_csv(INDUSTRY_DELTAS_CSV, dtype=str)
    d = d[d["date"] == date]
    return d if len(d) else None


def _uses_group_percentile(p: dict) -> bool:
    comp = p["focus_score"].get("components", {}).get("group", {})
    return "industries/deltas.csv" in str(comp.get("source", ""))


def _replay_focus(df: pd.DataFrame, p: dict, as_of: dt.date, group_pct: dict = None) -> pd.DataFrame:
    # focus_dq is a flat {col, min_exclusive, max_inclusive} in v1, and a
    # {"atr": {...}, "liquidity": {...}} nested dict from v2 onward.
    focus_dq = p["focus_dq"]
    atr_dq = focus_dq.get("atr", focus_dq)

    atr = pd.to_numeric(df["atr_ext_50"], errors="coerce")
    dq_mask = (atr > atr_dq["min_exclusive"]) & (atr <= atr_dq["max_inclusive"])

    # Volatility floor (v6, 2026-09-02): mirrors isFocusEligible's first check in
    # docs/index.html. Absent in pre-v6 methodology entries -> no-op.
    vol_floor_dq = focus_dq.get("volatility_floor")
    if vol_floor_dq is not None:
        dq_mask = dq_mask & passes_volatility_floor(df, vol_floor_dq)

    liquidity_dq = focus_dq.get("liquidity")
    if liquidity_dq is not None:
        dol_vol_dq = avg_dollar_volume(df)
        dq_mask = dq_mask & (dol_vol_dq >= liquidity_dq["min_inclusive"])

    focus_candidates = df[dq_mask].copy()

    if len(focus_candidates) == 0:
        focus_candidates["focus_score"] = pd.Series(dtype=float)
        return focus_candidates

    liq_penalty_params = p["focus_score"].get("liquidity_penalty")
    earn_penalty_params = p["focus_score"].get("earnings_penalty")
    overhead_penalty_params = p["focus_score"].get("overhead_penalty")
    burst_penalty_params = p["focus_score"].get("burst_penalty")  # v8+, absent before

    def _liq_earn_multiplier(rows: pd.DataFrame) -> pd.Series:
        """(1 - liqPenaltyFrac) * (1 - earnPenaltyFrac) * (1 - overheadPenaltyFrac), or 1.0
        where the methodology version doesn't model that haircut (v1)."""
        mult = pd.Series(1.0, index=rows.index)
        if liq_penalty_params is not None:
            dol_vol = avg_dollar_volume(rows)
            mult *= 1 - dol_vol.map(lambda v: liquidity_penalty_frac(v, liq_penalty_params))
        if earn_penalty_params is not None and "Earnings" in rows.columns:
            mult *= 1 - rows["Earnings"].map(
                lambda v: earnings_penalty_frac(v, as_of, earn_penalty_params)
            )
        if overhead_penalty_params is not None and "52W High" in rows.columns:
            mult *= 1 - rows["52W High"].map(
                lambda v: overhead_penalty_frac(v, overhead_penalty_params)
            )
        if (burst_penalty_params is not None and "close_spark" in rows.columns
                and "ATR" in rows.columns):
            mult *= 1 - pd.Series(
                [burst_penalty_frac(cs, a, burst_penalty_params)
                 for cs, a in zip(rows["close_spark"], rows["ATR"])],
                index=rows.index,
            )
        return mult

    if len(focus_candidates) == 1:
        # JS short-circuits the group/tight/quiet normalization and extension penalty
        # at n=1, but liquidity/earnings penalties still apply (computeFocusScores n===1 branch).
        focus_candidates["focus_score"] = 1.0 * _liq_earn_multiplier(focus_candidates)
        return focus_candidates

    raw_group = pd.to_numeric(focus_candidates["grp_sum_mid_rank"], errors="coerce")
    if group_pct:
        # v9 (EMRG-15): shared all-industry percentile; Rotation groups take the
        # better of sustained-strength and regime percentile. Mirrors computeFocusScores.
        rotation_groups = set(df.loc[df["list_category"] == "rotation", "group"])
        top_n = p["focus_score"]["components"]["group"].get("rotation_groups_top_n")
        if top_n:   # v11: no rotation rows any more; the same groups from their definition (top N by regime_short_long)
            regs = sorted(((r, g) for g, (_, r) in group_pct.items() if not pd.isna(r)), key=lambda x: -x[0])
            rotation_groups = {g for _, g in regs[:top_n]}

        def _g(group):
            g = group_pct.get(group)
            if g is None:
                return float("nan")
            m, r = g
            if group in rotation_groups:
                # JS Math.max propagates NaN; match it.
                pct = float("nan") if pd.isna(m) or pd.isna(r) else max(m, r)
            else:
                pct = m
            return float("nan") if pd.isna(pct) else 1 - pct

        raw_group = focus_candidates["group"].map(_g).astype(float)

    r20 = pd.to_numeric(focus_candidates["risk_20ma_pct"], errors="coerce")
    r50 = pd.to_numeric(focus_candidates["risk_50ma_pct"], errors="coerce")
    raw_tight = pd.DataFrame({"r20": r20, "r50": r50}).apply(
        lambda row: min(
            (v for v in [row.r20, row.r50] if pd.notna(v) and v > 0),
            default=float("nan"),
        ),
        axis=1,
    )

    raw_quiet = pd.to_numeric(focus_candidates["range_atr"], errors="coerce")

    min_pool = p["focus_score"]["normalization"]["fallback_threshold"]
    w = p["focus_score"]["weights"]

    norm_group = normalize_inv(raw_group, min_pool)
    norm_tight = normalize_inv(raw_tight, min_pool)
    norm_quiet = normalize_inv(raw_quiet, min_pool)

    base = w["group"] * norm_group + w["tight"] * norm_tight + w["quiet"] * norm_quiet

    ep = p["focus_score"]["extension_penalty"]
    atr_focus = pd.to_numeric(focus_candidates["atr_ext_50"], errors="coerce")
    penalty_t = (
        ((atr_focus - ep["ramp_start"]) / (ep["ramp_end"] - ep["ramp_start"]))
        .clip(0, 1)
        .fillna(0)
    )
    penalty_frac = ep["max_fraction"] * penalty_t

    focus_candidates["focus_score"] = (
        base * (1 - penalty_frac) * _liq_earn_multiplier(focus_candidates)
    )
    return focus_candidates.sort_values("focus_score", ascending=False).reset_index(drop=True)


def replay(date: str = None, view: str = "all", methodology_version: str = None,
           as_of: str = None) -> pd.DataFrame:
    """Return picks in display order for the given date and view.

    Minimum output columns: ticker, group, list_category, atr_ext_50;
    Focus view adds focus_score.

    `as_of` (YYYY-MM-DD, default = `date`) is the day days-to-earnings is counted from.
    The PWA counts from the reader's clock, so the Focus list the owner sees at 10:05 on
    the next session scores earnings one day closer than a replay of the picks date
    (found 2026-12-11: HEI 25 in the app vs 31 replayed). `collect_morning` passes its
    run date so the scrape universe matches the app; the default reproduces what the app
    showed on the picks evening.
    """
    if date is None:
        all_dates = picks_store.load_history_df(PICKS_CSV, usecols=["date"])["date"].dropna()
        if len(all_dates) == 0:
            raise ValueError("picks.csv has no rows to replay.")
        date = all_dates.max()

    df = _load_and_filter_to_date(date)

    methodology = load_methodology(date, override=methodology_version)
    p = methodology["params"]

    if view == "all" and p["base_filter"].get("all_view") == "volatility_floor":   # v11
        df = df[passes_volatility_floor(df, p["base_filter"]["volatility_floor"])].copy()
    else:
        df = _apply_base_filter(df, p)

    if view == "all":
        out = _replay_all(df, p)
        cols = ["ticker", "group", "list_category", "atr_ext_50"]
    elif view == "focus":
        as_of = dt.datetime.strptime(as_of or date, "%Y-%m-%d").date()
        # v9+: group component from industry deltas on the picks date; falls back to
        # raw grp_sum_mid_rank (v7 rule) when that date has no delta rows, same as the PWA.
        group_pct = group_percentiles(_load_industry_deltas(date)) if _uses_group_percentile(p) else None
        out = _replay_focus(df, p, as_of, group_pct)
        cols = ["ticker", "group", "list_category", "atr_ext_50", "focus_score"]
    else:
        raise ValueError(f"view must be 'all' or 'focus', got {view!r}")

    return out[[c for c in cols if c in out.columns]]


def main():
    parser = argparse.ArgumentParser(description="Replay a historical Picks view.")
    parser.add_argument("--date", default=None, help="YYYY-MM-DD (default: max date in picks.csv)")
    parser.add_argument("--view", choices=["all", "focus"], default="all")
    parser.add_argument("--methodology-version", default=None, help="e.g. v1 (default: version effective on --date)")
    parser.add_argument("--pretty", action="store_true", help="styled terminal table (default: TSV)")
    args = parser.parse_args()

    try:
        out = replay(date=args.date, view=args.view, methodology_version=args.methodology_version)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    if args.pretty:
        print(out.to_string(index=False))
    else:
        print(out.to_csv(index=False, sep="\t"), end="")


if __name__ == "__main__":
    main()
