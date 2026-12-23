"""Engine exit (advance.js port) over the 10-year picks-sources trades + per-trade features for tuning."""
import sys, math
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/finviz-groups-tracker/scripts")
import analyze_picks_sources as aps
from analyze_radar_stages import load_bars, setup_triggers, SLIPPAGE_ATR, MAX_HOLD
from analyze_r_expectancy import (ENGINE_TRIM_START_ATR, ENGINE_TRIM_PCT,
                                  ENGINE_SEVERE_BREAKDOWN_ATR)

ENGINE_TWO_CLOSE_EXIT = 2  # the rule when this study ran (the app turned it off on 2026-12-23)
ENGINE_BREAKEVEN_R = 1.0  # the engine's rules when this study ran (3.0 and no trailing stop since 2026-12-23, #670)
from theme_radar import load_baskets
from price_history import yahoo_symbol

CACHE = Path("/tmp/claude-0/s/157379002292/scratchpad/bars10y")
OUT = Path("/tmp/claude-0/s/157379002292/scratchpad")
b = load_baskets()
syms = sorted({yahoo_symbol(t) for kind in b.values() for v in kind.values() for t in v})
F = load_bars(CACHE, syms, "10y")
C = F["close"]
A = aps.atr(F["high"], F["low"], C)
S20 = C.rolling(20, min_periods=20).mean(); S50 = C.rolling(50, min_periods=50).mean()
E9 = C.ewm(span=9, adjust=False, min_periods=9).mean(); E21 = C.ewm(span=21, adjust=False, min_periods=21).mean()
E10 = C.ewm(span=10, adjust=False, min_periods=10).mean()
T = pd.read_pickle(OUT / "trades_deep.pkl")
cols = list(C.columns)
GROUPS = T.groupby("sym").indices
TJ = T["j"].to_numpy(); TS = T["setup"].to_numpy()


def engine(j, fill, stop0, o, h, l, c, s20, s50, a, pdh):
    """advance.js folded from bar j+1 (entry bar j). Returns (r_raw_units, hold, reason)."""
    n = len(c)
    risk = fill - stop0
    if pdh and l[j] <= stop0:
        return stop0, 0, 0.0, 0.0, "stop_entry_day"
    cur = floor = stop0; basis = "20ma"; caution = 0; top = 0; qty = 1.0; proceeds = 0.0
    end = min(n - 1, j + MAX_HOLD)
    for k in range(j + 1, end + 1):
        if l[k] <= cur:
            px = o[k] if o[k] < cur else cur
            return px, k - j, 1 - qty, proceeds, "stop"
        if s50[k] == s50[k] and c[k] < s50[k]:
            return c[k], k - j, 1 - qty, proceeds, "below50"
        if a[k] == a[k] and a[k] > 0 and (c[k - 1] - c[k]) / a[k] >= ENGINE_SEVERE_BREAKDOWN_ATR:
            return c[k], k - j, 1 - qty, proceeds, "severe"
        if s20[k] == s20[k]:
            if c[k] < s20[k]:
                caution += 1
                if caution >= ENGINE_TWO_CLOSE_EXIT:
                    return c[k], k - j, 1 - qty, proceeds, "two_below20"
            else:
                caution = 0
        if (h[k] - fill) / risk >= ENGINE_BREAKEVEN_R:
            floor = max(floor, fill)
        want = "50ma" if (s50[k] == s50[k] and s50[k] > fill) else "20ma"
        trail = s50[k] if want == "50ma" else s20[k]
        if trail == trail:
            if want != basis:
                cur, basis = max(floor, trail), want
            else:
                cur = max(cur, trail, floor)
        else:
            cur = max(cur, floor)
        if s50[k] == s50[k] and a[k] == a[k] and a[k] > 0:
            ext = (c[k] - s50[k]) / a[k]
            for m in range(ENGINE_TRIM_START_ATR, int(math.floor(ext)) + 1):
                if m > top:
                    piece = qty * ENGINE_TRIM_PCT
                    qty -= piece; proceeds += piece * c[k]; top = m
    return c[end], end - j, 1 - qty, proceeds, "open_or_max"


def work(sym):
    ci = cols.index(sym)
    o, h, l, c = (F[k][sym].to_numpy() for k in ("open", "high", "low", "close"))
    s20, s50, a = S20[sym].to_numpy(), S50[sym].to_numpy(), A[sym].to_numpy()
    trig = setup_triggers(o, h, l, c, E10[sym].to_numpy(), E21[sym].to_numpy(), s50)
    look = {st: dict(zip(idx, zip(ent, stp))) for st, (idx, ent, stp) in trig.items()}
    rows = GROUPS[sym]
    out = []
    e9, e21 = E9[sym].to_numpy(), E21[sym].to_numpy()
    for ridx in rows:
        j, st = int(TJ[ridx]), TS[ridx]
        en, sp = look[st][j]
        p = j - 1
        slip = SLIPPAGE_ATR * a[p]
        risk = en + slip - sp
        px, hold, sold, proc, why = engine(j, en, sp, o, h, l, c, s20, s50, a, st == "pdh")
        gross = proc + (1 - sold) * px
        r = (gross - slip - (en + slip)) / risk
        up9 = e9[p] > e9[p - 5] if p >= 5 else False
        up21 = e21[p] > e21[p - 5] if p >= 5 else False
        out.append((ridx, r, hold, why, bool(up9), bool(up21)))
    return out


if __name__ == "__main__":
    with Pool(4) as pool:
        res = [x for part in pool.imap_unordered(work, T["sym"].unique(), chunksize=20) for x in part]
    R = pd.DataFrame(res, columns=["ridx", "r_engine", "hold_engine", "why_engine", "e9_up", "e21_up"]).set_index("ridx").sort_index()
    T = T.reset_index(drop=True).join(R)
    T.to_pickle(OUT / "trades_engine.pkl")
    print("done", len(T), T["r_engine"].notna().sum())
