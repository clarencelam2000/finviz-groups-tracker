"""VARS days for the nightly radar (VARS-DAYS, 2026-12-28; the owner's volatility-adjusted RS idea; study knowledge/vars-rs-2026-12.md).

A VARS day is a session on which the stock's move in its own ATRs beat SPY's move in SPY's ATRs. Counted over the last VD_SESSIONS sessions and
ranked among that night's RS 90+ names, as in the study (scripts/vars_rs/variants.py `days_126`; names: finalists.py `lead`). Run inside
theme_radar.py -> top-level `vars` (radar_recent.json, copied to radar_waves.json); every night's names go to data/themes/vars_days.csv."""
import csv
from pathlib import Path

import numpy as np
import pandas as pd

VD_SESSIONS = 126        # sessions counted (the study's main read; 84 to 252 gave much the same)
VD_ATR = 14              # Wilder ATR length on both sides
VD_MIN_RS = 90           # the read was tested on RS 90+ names only; below that it isn't shown
VD_MIN_DV = 20e6         # study gate: 50-session average dollar volume
VD_MIN_PRICE = 5.0       # study gate: price that day
VD_FEW = 59              # "RS from a few big days": this many VARS days or fewer (47% of 126, the study's fixed line)
VD_MIN_NAMES = 20        # fewer ranked names than this: no ranks tonight
VD_CSV = Path(__file__).resolve().parent.parent / "data" / "themes" / "vars_days.csv"
VD_COLS = ["date", "ticker", "rs", "days", "rank", "n"]


def atr_units(C: pd.DataFrame, H: pd.DataFrame, L: pd.DataFrame) -> pd.DataFrame:
    """PURE. Each day's close-to-close move in that day's ATRs. Holes of up to 5 sessions are carried, as in the study."""
    c = C.ffill(limit=5)
    p = c.shift()
    tr = pd.DataFrame(np.fmax(np.fmax(H - L, (H - p).abs()), (L - p).abs()), index=C.index, columns=C.columns)
    atr = tr.ewm(alpha=1 / VD_ATR, adjust=False, min_periods=VD_ATR).mean().ffill(limit=5)
    return (c - p) / atr.where(atr > 0)


def day_counts(C: pd.DataFrame, H: pd.DataFrame, L: pd.DataFrame, bench: pd.DataFrame | None, d) -> pd.Series | None:
    """PURE. Ticker → VARS days over the last VD_SESSIONS sessions, for every stock with all of them; None without SPY's bars.
    The plain count (radar name field `vd`): ranks, fifths and the tested results are for vars_days()'s RS 90+ names only."""
    if bench is None or not len(bench) or not {"high", "low"} <= set(bench) or d not in bench.index:
        return None
    C, H, L = (x.loc[:d].iloc[-(VD_SESSIONS + 120):] for x in (C, H, L))   # 120 sessions let the ATR settle
    b = bench.reindex(C.index)
    spy = atr_units(*(b[[k]].rename(columns={k: "SPY"}) for k in ("close", "high", "low")))["SPY"]
    u = atr_units(C, H, L).sub(spy, axis=0).iloc[-VD_SESSIONS:]
    return (u > 0).sum()[u.notna().all()].astype(int) if len(u) == VD_SESSIONS else None


def vars_days(C: pd.DataFrame, H: pd.DataFrame, L: pd.DataFrame, V: pd.DataFrame, rs: pd.DataFrame, bench: pd.DataFrame, d) -> dict | None:
    """PURE. {date, n, sessions, min_rs, few, items: {ticker: [days, rank, fifth]}} on session d. rank 1 = most days (ties share the better one);
    fifth 5 = most, 1 = fewest, from the average rank as in the study. None without SPY's bars or with under VD_MIN_NAMES names."""
    cnt = day_counts(C, H, L, bench, d)
    if cnt is None:
        return None
    r, px, dv = rs.loc[d], C.loc[d], (C * V).loc[:d].iloc[-50:].mean()
    n = cnt[[t for t in cnt.index if r[t] >= VD_MIN_RS and px[t] >= VD_MIN_PRICE and dv[t] >= VD_MIN_DV]]
    if len(n) < VD_MIN_NAMES:
        return None
    top, avg = n.rank(ascending=False, method="min").astype(int), n.rank() / len(n)
    fifth = np.minimum((avg * 5).to_numpy(), 5 - 1e-6).astype(int) + 1
    items = {t: [int(n[t]), int(top[t]), int(f)] for t, f in zip(n.index, fifth)}
    return {"date": d.strftime("%Y-%m-%d"), "n": len(n), "sessions": VD_SESSIONS, "min_rs": VD_MIN_RS, "few": VD_FEW,
            "items": dict(sorted(items.items(), key=lambda x: (x[1][1], x[0])))}


def append_log(block: dict | None, rs: dict, path: Path = VD_CSV) -> int:
    """Append tonight's names once (append-only; a rerun of a logged session adds nothing). Returns rows added."""
    if not block:
        return 0
    if path.exists():
        with path.open(newline="") as f:
            if any(r["date"] >= block["date"] for r in csv.DictReader(f)):
                return 0
    new = not path.exists()
    with path.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(VD_COLS)
        w.writerows([block["date"], t, rs.get(t), v[0], v[1], block["n"]] for t, v in block["items"].items())
    return len(block["items"])
