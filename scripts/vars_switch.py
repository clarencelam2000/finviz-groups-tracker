"""The big-company VARS switch for the nightly radar (VARS-SWITCH, 2026-12-29; study knowledge/vars-regime-2026-12.md, scripts/vars_rs/regime.py
and switch_state.py). Every rule and line here is OURS; the owner asked to build it ("Build it ... ensure the app has all of it", 2026-12-29).

Two reads, each placed against its own 2003–2026 weekly history from the study (VS_HISTORY), and a state from them:
  mega   mega-cap leadership: the cap-weighted minus the equal-weighted return over the last VS_MEGA_SESSIONS sessions of the radar's
         $1B+ names that traded $20M+ a day at $5+ when the window began (weights = market cap then). Big companies leading = high.
  fast   the edge's fast record: lists of $5B+ RS 90+ names formed VS_FAST_OFFSETS sessions ago, the top third by VARS days minus the
         bottom third on their next VS_FAST_HOLD sessions (close to close, so QQQ cancels out), averaged, in points.
  state  on = mega not in the low third of its past AND fast above VS_FAST_ON; fading = one of the two; off = neither.
Also `big`: tonight's $5B+ RS 90+ names (VARS days' gates) by third of VARS days (3 = top third, the tested mark; 1 = bottom).
Market cap on an earlier session = tonight's cap × that close ÷ tonight's close (share counts held). Run inside theme_radar.py ->
top-level `vars_switch` (radar_recent.json, copied to waves); every night goes to VS_LOG (append-only)."""
import csv
from pathlib import Path

import numpy as np
import pandas as pd

import vars_days

VS_FLOOR_M = 5000            # $5B+ in $M: the tested big-company floor (the study's main floor; $10B gave the same picture)
VS_UNI_M = 1000              # mega's universe: $1B+ as the study panel
VS_MEGA_SESSIONS = 126       # mega's window (the study's)
VS_FAST_OFFSETS = tuple(range(66, 127, 5))   # lists formed 66..126 sessions ago, one every 5 sessions (13 lists), as the study's trail63
VS_FAST_HOLD = 63            # each list's result: its next 63 sessions
VS_MIN_SIDE = 3              # a list needs 3+ names in its top and bottom thirds
VS_MIN_LISTS = 10            # fewer usable lists than this: no fast record tonight (the study always had 13)
VS_MEGA_LOW = 1 / 3          # mega under this share of its own past = low third
VS_FAST_ON = 0.0             # fast above this = the edge still pays
ROOT = Path(__file__).resolve().parent.parent
VS_HISTORY = ROOT / "data" / "themes" / "vars_switch_history.csv"   # study weekly rows 2003–2026 (date, mega, fast); frozen
VS_LOG = ROOT / "data" / "themes" / "vars_switch.csv"
VS_COLS = ["date", "state", "mega", "p_mega", "fast", "p_fast", "lists", "n_big", "top"]


def _gates(C, V, d):
    x = (C * V).loc[:d].iloc[-50:]
    return C.loc[d], x.mean().where(x.count() >= 20)   # the study's 50-session mean needs 20 sessions


def caps_on(mc: dict, C: pd.DataFrame, s, d) -> pd.Series:
    """PURE. Market cap in $M on session s from tonight's caps (session d): cap × close(s) ÷ close(d)."""
    m = pd.Series(mc, dtype=float).reindex(C.columns)
    return m * C.loc[s] / C.loc[d]


def thirds(counts: pd.Series, rs: pd.Series, px: pd.Series, dv: pd.Series, cap: pd.Series, floor=VS_FLOOR_M) -> pd.Series:
    """PURE. Ticker → 3 / 2 / 1 (top / middle / bottom third by VARS days) among RS 90+ names at $floor M+ that pass VARS days' gates."""
    ok = [t for t in counts.index if rs.get(t, np.nan) >= vars_days.VD_MIN_RS and px.get(t, np.nan) >= vars_days.VD_MIN_PRICE
          and dv.get(t, np.nan) >= vars_days.VD_MIN_DV and cap.get(t, np.nan) >= floor]
    if not ok:
        return pd.Series(dtype=int)
    r = counts[ok].rank(pct=True)
    return pd.Series(np.where(r > 2 / 3, 3, np.where(r <= 1 / 3, 1, 2)), index=r.index).astype(int)


def mega(C: pd.DataFrame, V: pd.DataFrame, mc: dict, d) -> tuple[float, int] | None:
    """PURE. (cap-weighted minus equal-weighted VS_MEGA_SESSIONS-session return in points, names) on session d."""
    i = C.index.get_loc(d)
    if i < VS_MEGA_SESSIONS + 50:
        return None
    s = C.index[i - VS_MEGA_SESSIONS]
    c = C.ffill(limit=5)
    cap = caps_on(mc, c, s, d)
    px, dv = _gates(c, V, s)
    r = c.loc[d] / c.loc[s] - 1
    u = (cap >= VS_UNI_M) & (dv >= vars_days.VD_MIN_DV) & (px >= vars_days.VD_MIN_PRICE) & r.notna() & cap.notna()
    if u.sum() < 50:
        return None
    w = cap[u]
    return float(((w * r[u]).sum() / w.sum() - r[u].mean()) * 100), int(u.sum())


def fast(C, H, L, V, rs: pd.DataFrame, mc: dict, bench: pd.DataFrame, d) -> tuple[float, int] | None:
    """PURE. (mean top-minus-bottom-third gap in points of the lists formed VS_FAST_OFFSETS sessions ago, lists used)."""
    i = C.index.get_loc(d)
    c = C.ffill(limit=5)
    gaps = []
    for k in VS_FAST_OFFSETS:
        if i - k < 0 or i - k + VS_FAST_HOLD > i:
            continue
        s, e = C.index[i - k], C.index[i - k + VS_FAST_HOLD]
        cnt = vars_days.day_counts(C, H, L, bench, s)
        if cnt is None or s not in rs.index:
            continue
        px, dv = _gates(c, V, s)
        th = thirds(cnt, rs.loc[s], px, dv, caps_on(mc, c, s, d))
        r = c.loc[e] / c.loc[s] - 1
        a, b = r.reindex(th.index[th == 3]).dropna(), r.reindex(th.index[th == 1]).dropna()
        if len(a) >= VS_MIN_SIDE and len(b) >= VS_MIN_SIDE:
            gaps.append((a.mean() - b.mean()) * 100)
    return (float(np.mean(gaps)), len(gaps)) if len(gaps) >= VS_MIN_LISTS else None


def load_history(path: Path = VS_HISTORY) -> pd.DataFrame | None:
    try:
        return pd.read_csv(path, parse_dates=["date"])
    except (OSError, ValueError) as e:
        print(f"::warning::vars_switch: history not read: {e!r}")
        return None


def pct_of_past(v: float | None, past: pd.Series) -> float | None:
    """PURE. Share of the earlier values below v (the study's own-past percentile)."""
    past = past.dropna()
    return None if v is None or not len(past) else round(float((past < v).mean()), 3)


def state_of(p_mega: float | None, f: float | None) -> str | None:
    if p_mega is None or f is None:
        return None
    a, b = p_mega >= VS_MEGA_LOW, f > VS_FAST_ON
    return "on" if a and b else ("fading" if a or b else "off")


def block(C, H, L, V, rs: pd.DataFrame, mc: dict, bench: pd.DataFrame, d, hist: pd.DataFrame | None) -> dict | None:
    """PURE. The radar's `vars_switch` block on session d, or None without SPY's bars or caps."""
    if not mc or bench is None:
        return None
    m, f = mega(C, V, mc, d), fast(C, H, L, V, rs, mc, bench, d)
    past = hist[hist.date < d] if hist is not None else None
    p_m = pct_of_past(m[0], past.mega) if m and past is not None else None
    p_f = pct_of_past(f[0], past.fast) if f and past is not None else None
    out = {"date": d.strftime("%Y-%m-%d"), "state": state_of(p_m, f[0] if f else None),
           "mega": None if not m else round(m[0], 2), "p_mega": p_m, "mega_names": None if not m else m[1],
           "fast": None if not f else round(f[0], 2), "p_fast": p_f, "lists": None if not f else f[1],
           "floor_m": VS_FLOOR_M, "mega_low": round(VS_MEGA_LOW, 3), "fast_on": VS_FAST_ON, "big": {}}
    cnt = vars_days.day_counts(C, H, L, bench, d)
    if cnt is not None and d in rs.index:
        c = C.ffill(limit=5)
        px, dv = _gates(c, V, d)
        th = thirds(cnt, rs.loc[d], px, dv, caps_on(mc, c, d, d))
        out["big"] = {t: int(v) for t, v in sorted(th.items())}
    out["n_big"] = len(out["big"])
    return out


def append_log(b: dict | None, path: Path = VS_LOG) -> int:
    """Append tonight's read once (append-only; a rerun of a logged session adds nothing)."""
    if not b:
        return 0
    if path.exists():
        with path.open(newline="") as f:
            if any(r["date"] >= b["date"] for r in csv.DictReader(f)):
                return 0
    new = not path.exists()
    with path.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(VS_COLS)
        w.writerow([b["date"], b["state"], b["mega"], b["p_mega"], b["fast"], b["p_fast"], b["lists"], b["n_big"],
                    " ".join(t for t, v in b["big"].items() if v == 3)])
    return 1
