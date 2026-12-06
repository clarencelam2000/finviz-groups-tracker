#!/usr/bin/env python3
"""In-trade facts vs the rest of the trade (R expectancy study, 2026-12-06, research only).

The entry study only uses facts known by the entry. This one asks a management question:
once a trade is on, what does the end of day 1 (and day 2) say about the rest of it?
A fact at the day-N close is fair to use for any decision taken at or after that close
(cut, hold, trim) — it is not look-ahead for that decision.

Scored on the `engine` exit (advance.js port), which takes no day-1 close decision, so the
whole remaining trade is observable. For each trade alive at the entry-day close:
  d1_r     close of the entry day vs the fill, in R (same R as the study, after slippage)
  d1_clv   where the entry day closed in its range (0 = low, 1 = high)
  d2_r     the same at the next session's close (if still alive)
  rest_r   final R minus d1_r: what holding past the day-1 close added
Output: per bucket, per-date mean final R / rest R, tail counts, and how many of the eventual
TAIL_R winners came from that bucket (the cost of a cut rule there).

Re-run: python3 scripts/analyze_r_in_trade.py   (needs exports/r_expectancy/r_trades.csv and
the daily-bar cache from scripts/analyze_r_expectancy.py)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_r_expectancy as rx  # noqa: E402
from search_r_criteria import TAIL_R  # noqa: E402

# D1_R_EDGES — day-1 close buckets, in R vs the fill. Below 0 = closed red vs the fill.
D1_R_EDGES = [-np.inf, -0.5, 0.0, 1.0, 3.0, np.inf]
# D1_CLV_EDGES — where the entry day closed in its own range.
D1_CLV_EDGES = [0.0, 0.33, 0.67, 1.0001]
SETUPS = ["uar5_ema21", "uar5_prior_low", "uar5_sma50", "uar5_swing_low", "pdh5", "orh5", "pivot30"]
SINCE = "2026-09-11"


# Exit reasons that happen intraday (the trade is gone before that session's close). Any other
# reason (close below an MA, open) leaves the session's close observable while still in the trade.
INTRADAY_EXITS = {"stop", "stop_ambiguous", "stop_gap", "stop_hit", "gap_down_below_stop", "severe_breakdown", "void"}


def _alive_at_close(trade: dict, session: int) -> bool:
    """True when the trade was still on at the close of its `session`-th day (1 = entry day).
    Uses the managed result (`hold` = sessions held incl. the exit day, `reason`), not the bar
    low: an undercut-and-rally stop IS the day's low, so a low-vs-stop test would drop them all."""
    hold = int(trade.get("hold", 0) or 0)
    return hold > session or (hold == session and trade.get("reason") not in INTRADAY_EXITS)


def day_facts(trade: dict, bars: pd.DataFrame, slippage_atr: float = rx.SLIPPAGE_ATR) -> dict | None:
    """PURE. Facts at the entry-day and next-day closes for one trade, or None when the
    trade did not survive the entry day or bars are missing."""
    d = bars.index[bars["date"] == trade["entry_date"]]
    if len(d) == 0 or not np.isfinite(trade.get("atr", np.nan)):
        return None
    i = d[0]
    b = bars.loc[i]
    fill, stop = trade["fill"], trade["stop"]
    if not _alive_at_close(trade, 1):
        return None
    risk = fill - stop + slippage_atr * trade["atr"]
    if risk <= 0:
        return None
    rng = b["high"] - b["low"]
    out = {"d1_r": (b["close"] - fill) / risk,
           "d1_clv": (b["close"] - b["low"]) / rng if rng > 0 else np.nan,
           "d2_r": np.nan}
    if i + 1 in bars.index and _alive_at_close(trade, 2):
        out["d2_r"] = (bars.loc[i + 1, "close"] - fill) / risk
    return out


def bucket_table(t: pd.DataFrame, col: str, edges) -> pd.DataFrame:
    """Per bucket of `col`: trades, dates, per-date mean final R and rest R, tail trades,
    and the bucket's share of all tail trades among the alive trades."""
    t = t.assign(bucket=pd.cut(t[col], edges, right=False))
    tails = (t["r"] >= TAIL_R).sum()
    rows = []
    for b, g in t.groupby("bucket", observed=True):
        per = g.groupby("date")[["r", "rest_r"]].mean()
        rows.append({"bucket": str(b), "n": len(g), "dates": g["date"].nunique(),
                     "final_r": per["r"].mean(), "rest_r": per["rest_r"].mean(),
                     "win": (g["r"] > 0).mean(), "tail_n": int((g["r"] >= TAIL_R).sum()),
                     "tail_share": (g["r"] >= TAIL_R).sum() / tails if tails else np.nan})
    return pd.DataFrame(rows)


def main() -> None:
    t = pd.read_csv(rx.CACHE_DIR / "r_trades.csv")
    t = t[(t["exit"] == "engine") & t["setup"].isin(SETUPS) & (t["entry_date"] >= SINCE)]
    bars = rx.fetch_bars(t["ticker"].unique(), fetch=False)
    facts = []
    for row in t.itertuples(index=False):
        b = bars.get(row.ticker)
        f = day_facts(row._asdict(), b.reset_index(drop=True)) if b is not None and len(b) else None
        facts.append(f or {"d1_r": np.nan, "d1_clv": np.nan, "d2_r": np.nan})
    t = pd.concat([t.reset_index(drop=True), pd.DataFrame(facts)], axis=1)
    alive = t.dropna(subset=["d1_r"]).assign(rest_r=lambda x: x["r"] - x["d1_r"])
    pd.set_option("display.width", 200)
    print(f"alive at the entry-day close: {len(alive)} of {len(t)} trades (engine exit, since {SINCE})")
    for s, g in alive.groupby("setup"):
        print(f"\n== {s}  ({len(g)} alive, {int((g['r'] >= TAIL_R).sum())} tail trades)")
        print("day-1 close in R:")
        print(bucket_table(g, "d1_r", D1_R_EDGES).round(2).to_string(index=False))
        print("day-1 close location in its range:")
        print(bucket_table(g, "d1_clv", D1_CLV_EDGES).round(2).to_string(index=False))
    alive.to_csv(rx.CACHE_DIR / "r_in_trade.csv", index=False)


if __name__ == "__main__":
    main()
