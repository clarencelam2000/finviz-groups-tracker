"""analyze_enhanced_volume.py — do the reads of TraderLion's "Enhanced Volume" add anything to our entries?

Research only (ENHANCED-VOLUME, owner ask 2026-12-22: "take a deep look at" TraderLion's Enhanced Volume on
TradingView, "see if you can build something like this … and then see if worth building into our app").
Study doc: knowledge/enhanced-volume-study-2026-12.md. Setup ledger rows 180-187.

The TradingView script is PROTECTED SOURCE: its Pine code is not public. Every definition below is our
reading of its description (features list on the script page, last updated 2022-04-07); each threshold the
page does not give is OUR choice and is marked "ours". Constants:
  VOL_AVG          50    volume average length (ours: the page names an SMA but no length; 50 = MarketSmith's)
  HIGH_RV          2.0   "high relative volume": volume >= 2x the prior 50-day average. The page highlights
                         "% Chg" >= 100% in green, so 2x is the closest number it gives; the bar-colour
                         threshold itself is a setting with an unknown default (ours)
  UPPER_POS        0.5   "close in the high part of the bar's range": close at or above the bar's midpoint (ours)
  LOW_RV           0.5   "low relative volume" (orange bars): volume <= 0.5x the average (ours)
  HV1_SESSIONS     252   HV1 = highest volume in over a year: today's volume is the most of the last 252 sessions
  HVE_SESSIONS     2520  HVE = highest volume "ever", which TradingView caps at ~10 years (page's own note)
  UD_SESSIONS      50    up/down volume: volume on up-close days / volume on down-close days (page: 20 or 50
                         days on dailies; green > 1.5, red < 0.8, both from the page)
  NOISE_SHUFFLES   200   label shuffles within each year for the noise line (5th / 95th pct of the edge)
  NOISE_SEED       7

Trades: radar Top 10 / 20 / 30 RS (deployment replica, rank on the prior day's RS among names above their 50 SMA,
$15M+/day, within 20% of the high) x setups pdh (prior-day-high break, stop = prior low) and uar_pdl (undercut and
rally of the prior day's low, stop under the day's low), exits r_sma50 / r_ema21 (close under the MA), 0.02 ATR
slippage a side, 2017-01 -> 2026-12-18. Built by analyze_overheat_twin_sweep.radar_trades_topn (same pickle).

Every feature is read at the PRIOR session's close (known before the entry), except the "entry-day" block,
which uses the entry day's own full volume and close. For uar_pdl the entry is that day's close, so these are
known at entry. For pdh (an intraday buy-stop) they are look-ahead; the script therefore also re-prices every
pdh trigger as a buy at the breakout day's CLOSE (rc_sma50 / rc_ema21, stop = that day's low) so the breakout
day's own volume can be tested without look-ahead.

Every number in the study doc comes from this script's report (enhanced_volume.md): reads, doses (volume multiple at a
weak close, close position, neighbours, controls) and, for the Top 20 cells, the rule-7 checks (stop-width table,
stops >= 0.1 ATR, without the worst trade, share of the winners' R in the top 10). The joined table is cached as
OUT/ev_trades.pkl; pass --rebuild after changing the features or the inputs.

Rerun (~3 min):
    mkdir -p /tmp/bc && tar xzf /mnt/project-files/breadth-study/cache/bars_daily_2000_2026-12-18.tar.gz -C /tmp/bc
    python3 scripts/analyze_overheat_twin_sweep.py --breadth-dir /mnt/project-files/breadth-study \
        --cache /tmp/bc/bcache --out /mnt/project-files/breadth-study/twin_sweep   # only if the pickle is missing
    python3 scripts/analyze_enhanced_volume.py --cache /tmp/bc/bcache \
        --trades /mnt/project-files/breadth-study/twin_sweep/radar_trades_topn.pkl --out /tmp/ev_out --rebuild
Check figures: Top 20 RS, uar_pdl, r_sma50, all trades -> n 7,070, R +0.213; pdh after a heavy (>= 2x),
weak-close prior day -> n 174, R -0.79 (ledger row 181).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

import eval_harness as eh
from analyze_radar_stages import SLIPPAGE_ATR, exit_trade, next_below
from analyze_radar_tails import atr

VOL_AVG = 50
HIGH_RV = 2.0
UPPER_POS = 0.5
LOW_RV = 0.5
HV1_SESSIONS = 252
HVE_SESSIONS = 2520
UD_SESSIONS = 50
NOISE_SHUFFLES = 200
NOISE_SEED = 7
LISTS = ("top10", "top20", "top30")
SETUPS = ("uar_pdl", "pdh")
EXITS = ("r_sma50", "r_ema21")


def volume_features(df: pd.DataFrame) -> pd.DataFrame:
    """Per-session reads of the indicator for one symbol's daily bars (date-indexed, oldest first). Pure."""
    o, h, l, c, v = (df[k].astype(float) for k in ("open", "high", "low", "close", "volume"))
    v = v.where(v > 0)
    avg = v.shift(1).rolling(VOL_AVG, min_periods=VOL_AVG).mean()          # prior 50 sessions, today excluded
    rv = v / avg
    rng = (h - l).where(h > l)
    pos = (c - l) / rng                                                      # 0 = closed on the low, 1 = high
    up = c > c.shift(1)
    dn = c < c.shift(1)
    n_hist = pd.Series(np.arange(1, len(v) + 1), index=v.index)
    hv1 = (v >= v.rolling(HV1_SESSIONS, min_periods=HV1_SESSIONS).max()) & (n_hist >= HV1_SESSIONS)
    hve = (v >= v.rolling(HVE_SESSIONS, min_periods=HVE_SESSIONS).max()) & (n_hist >= HVE_SESSIONS)
    hvipo = (v >= v.cummax()) & (n_hist < HVE_SESSIONS) & (n_hist >= 20)    # young names: most since the first bar
    upv = (v * up).rolling(UD_SESSIONS, min_periods=UD_SESSIONS).sum()
    dnv = (v * dn).rolling(UD_SESSIONS, min_periods=UD_SESSIONS).sum()
    lime = (rv >= HIGH_RV) & (pos >= UPPER_POS)
    out = pd.DataFrame({
        "rv": rv, "pos": pos, "up": up,
        "lime": lime, "hi_weak": (rv >= HIGH_RV) & (pos < UPPER_POS), "orange": rv <= LOW_RV,
        "hv1": hv1, "hv1_up": hv1 & up, "hv1_dn": hv1 & dn,
        "hve": hve | hvipo, "ud": upv / dnv.where(dnv > 0),
        "dv20": (c * v).rolling(20, min_periods=20).mean() / 1e6,
    })
    for k in (5, 10, 15, 20, 30, 40, 60):
        out[f"lime_{k}"] = lime.astype(float).rolling(k, min_periods=1).sum()
        out[f"hv1up_{k}"] = (hv1 & up).astype(float).rolling(k, min_periods=1).sum() > 0
        out[f"hv1dn_{k}"] = (hv1 & dn).astype(float).rolling(k, min_periods=1).sum() > 0
        out[f"hve_{k}"] = (hve | hvipo).astype(float).rolling(k, min_periods=1).sum() > 0
    out["orange_3"] = (rv <= LOW_RV).astype(float).rolling(3, min_periods=1).sum()
    return out


def attach(T: pd.DataFrame, cache: Path) -> pd.DataFrame:
    """Join each trade with its symbol's reads at the prior session (p_*) and at the entry session (e_*)."""
    rows = []
    for sym, g in T.groupby("sym"):
        p = cache / f"{sym}.csv.gz"
        if not p.exists():
            continue
        df = pd.read_csv(p, index_col="date")
        X = volume_features(df)
        idx = X.index.get_indexer(g["date"].astype(str).str[:10])
        ok = idx >= 1
        Xp = X.iloc[idx[ok] - 1].reset_index(drop=True).add_prefix("p_")
        Xe = X.iloc[idx[ok]][["rv", "pos", "lime", "hi_weak", "hv1_up", "orange"]].reset_index(drop=True).add_prefix("e_")
        G = g[ok].reset_index(drop=True)
        G = pd.concat([G, close_entry(df, idx[ok], G["setup"].to_numpy())], axis=1)
        rows.append(pd.concat([G, Xp, Xe], axis=1))
    D = pd.concat(rows, ignore_index=True)
    D["year"] = D["date"].astype(str).str[:4].astype(int)
    return D


def close_entry(df: pd.DataFrame, js: np.ndarray, setups: np.ndarray) -> pd.DataFrame:
    """The breakout bought at the CLOSE of the pdh day instead of the intraday break (stop = that day's low,
    same exits and slippage). Lets the breakout day's own volume and close be known at entry. NaN for U&R
    rows (their entry is already the close of the undercut day)."""
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    a = atr(df["high"], df["low"], df["close"]).to_numpy(float)
    nbs = {"sma50": next_below(c, pd.Series(c).rolling(50, min_periods=50).mean().to_numpy()),
           "ema21": next_below(c, pd.Series(c).ewm(span=21, adjust=False, min_periods=21).mean().to_numpy())}
    out = {"rc_sma50": [], "rc_ema21": [], "rc_stop_atr": []}
    for j, st_ in zip(js, setups):
        p = j - 1
        if st_ != "pdh" or not (a[p] > 0):
            for k in out:
                out[k].append(np.nan)
            continue
        en, st = c[j], l[j]
        slip = SLIPPAGE_ATR * a[p]
        risk = en + slip - st
        out["rc_stop_atr"].append((en - st) / a[p])
        for ex in ("sma50", "ema21"):
            px, _ = exit_trade(j, en, st, o, l, c, nbs[ex], check_entry_day=False) if risk > 0 else (np.nan, j)
            out[f"rc_{ex}"].append((px - slip - (en + slip)) / risk if np.isfinite(px) and risk > 0 else np.nan)
    return pd.DataFrame(out)


def noise_line(r: np.ndarray, m: np.ndarray, years: np.ndarray, rng) -> tuple[float, float]:
    """5th / 95th percentile of (mean on − mean off) when the on-labels are shuffled within each year."""
    edges = []
    groups = [np.flatnonzero(years == y) for y in np.unique(years)]
    for _ in range(NOISE_SHUFFLES):
        mm = m.copy()
        for gi in groups:
            mm[gi] = rng.permutation(mm[gi])
        if mm.any() and (~mm).any():
            edges.append(r[mm].mean() - r[~mm].mean())
    return float(np.percentile(edges, 5)), float(np.percentile(edges, 95))


def row(name: str, sub: pd.DataFrame, m: np.ndarray, ex: str, rng, noise=True) -> dict:
    r = sub[ex].to_numpy(float)
    ok = np.isfinite(r)
    r, m, y, dts = r[ok], m[ok], sub["year"].to_numpy()[ok], sub["date"].astype(str).to_numpy()[ok]
    on = eh.distribution(r[m], years=y[m], dates=dts[m])
    off = r[~m]
    out = {"read": name, "n_on": int(m.sum()), "share_on": float(m.mean())}
    if not on.get("n"):
        return out
    rs = np.sort(r[m])[::-1]
    out.update({
        "R_on": on["mean"], "R_off": float(off.mean()) if len(off) else np.nan,
        "edge": on["mean"] - (float(off.mean()) if len(off) else np.nan),
        "win": on["win"], "avg_win": on["avg_win"], "avg_loss": on["avg_loss"], "share_10r": on["share_10r"],
        "h1": on.get("h1"), "h2": on.get("h2"), "years_pos": on.get("years_pos"), "worst_year": on.get("worst_year"),
        "streak": on["streak"],
        "drop1": float(rs[1:].mean()) if len(rs) > 1 else np.nan,
        "drop3": float(rs[3:].mean()) if len(rs) > 3 else np.nan,
        "max": on["max"],
    })
    # edge by half and by year (on vs off inside the same half / year)
    for hn, hm in (("eh1", y < eh.HALF_SPLIT_YEAR), ("eh2", y >= eh.HALF_SPLIT_YEAR)):
        a, b = r[hm & m], r[hm & ~m]
        out[hn] = float(a.mean() - b.mean()) if len(a) >= 20 and len(b) >= 20 else np.nan
    ye = [r[(y == yy) & m].mean() - r[(y == yy) & ~m].mean() for yy in np.unique(y)
          if ((y == yy) & m).sum() >= 5 and ((y == yy) & ~m).sum() >= 5]
    out["years_edge_pos"] = f"{sum(e > 0 for e in ye)}/{len(ye)}"
    if noise and 0 < m.sum() < len(m):
        out["noise5"], out["noise95"] = noise_line(r, m, y, rng)
    return out


def reads(D: pd.DataFrame) -> dict[str, np.ndarray]:
    """Binary reads to test, all at the prior close except the e_ block."""
    ud = D["p_ud"]
    R = {
        "prior day lime (>= 2x avg, close upper half)": D["p_lime"],
        "prior day high volume, close lower half": D["p_hi_weak"],
        "prior day volume >= 1.5x avg": D["p_rv"] >= 1.5,
        "prior day orange (<= 0.5x avg)": D["p_orange"],
        "prior day volume <= 0.7x avg": D["p_rv"] <= 0.7,
        "2+ orange days in the last 3": D["p_orange_3"] >= 2,
        "lime bar in the last 5 sessions": D["p_lime_5"] > 0,
        "lime bar in the last 10 sessions": D["p_lime_10"] > 0,
        "lime bar in the last 20 sessions": D["p_lime_20"] > 0,
        "2+ lime bars in the last 20": D["p_lime_20"] >= 2,
        "3+ lime bars in the last 60": D["p_lime_60"] >= 3,
        "HV1 up day in the last 5": D["p_hv1up_5"],
        "HV1 up day in the last 20": D["p_hv1up_20"],
        "HV1 up day in the last 60": D["p_hv1up_60"],
        "HV1 up day 6-20 sessions ago, none in the last 5": D["p_hv1up_20"] & ~D["p_hv1up_5"],
        "HV1 down day in the last 20": D["p_hv1dn_20"],
        "HVE / HVIPO in the last 20": D["p_hve_20"],
        "HVE / HVIPO in the last 60": D["p_hve_60"],
        "U/D volume 50d > 1.5 (green)": ud > 1.5,
        "U/D volume 50d < 0.8 (red)": ud < 0.8,
        "U/D volume 50d 0.8-1.5": (ud >= 0.8) & (ud <= 1.5),
        "[entry day] entry day lime": D["e_lime"],
        "[entry day] entry day >= 1.5x avg": D["e_rv"] >= 1.5,
        "[entry day] entry day close upper half (any volume)": D["e_pos"] >= UPPER_POS,
        "[entry day] entry day upper half AND >= 1.5x": (D["e_pos"] >= UPPER_POS) & (D["e_rv"] >= 1.5),
        "[entry day] entry day upper half AND < 1.5x": (D["e_pos"] >= UPPER_POS) & (D["e_rv"] < 1.5),
    }
    return {k: v.fillna(False).to_numpy(bool) for k, v in R.items()}


def doses(D: pd.DataFrame) -> dict[str, list[tuple[str, np.ndarray]]]:
    """Dose curves: one read tightened step by step (on = at or past the step)."""
    out = {
        "prior-day volume x avg (>=)": [(f">= {t}", (D["p_rv"] >= t).fillna(False).to_numpy(bool)) for t in (1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0)],
        "prior-day volume x avg (<=)": [(f"<= {t}", (D["p_rv"] <= t).fillna(False).to_numpy(bool)) for t in (1.0, 0.85, 0.7, 0.6, 0.5, 0.4)],
        "U/D volume 50d (>=)": [(f">= {t}", (D["p_ud"] >= t).fillna(False).to_numpy(bool)) for t in (0.8, 1.0, 1.2, 1.5, 1.8, 2.2)],
        "HV1 up day within the last N sessions": [(f"N={k}", D[f"p_hv1up_{k}"].fillna(False).to_numpy(bool)) for k in (5, 10, 15, 20, 30, 40, 60)],
        "prior day >= 1.5x avg, close position < (weak close)": [(f"< {t}", ((D["p_rv"] >= 1.5) & (D["p_pos"] < t)).fillna(False).to_numpy(bool)) for t in (0.7, 0.5, 0.35, 0.2)],
        "prior day close in the lower half, volume x avg (>=)": [(f">= {t}", ((D["p_rv"] >= t) & (D["p_pos"] < UPPER_POS)).fillna(False).to_numpy(bool)) for t in (1.0, 1.25, 1.5, 2.0, 2.5, 3.0)],
        "prior day close in the upper half, volume x avg (>=)": [(f">= {t}", ((D["p_rv"] >= t) & (D["p_pos"] >= UPPER_POS)).fillna(False).to_numpy(bool)) for t in (1.0, 1.5, 2.0, 3.0)],
        "weak-close neighbours (close position < p, volume >= v)": [(f"p {p_} v {v_}", ((D["p_rv"] >= v_) & (D["p_pos"] < p_)).fillna(False).to_numpy(bool)) for p_, v_ in ((0.4, 2.0), (0.6, 2.0), (0.5, 1.75), (0.5, 2.25))],
        "controls": [("weak close, volume < 1x", ((D["p_pos"] < UPPER_POS) & (D["p_rv"] < 1)).fillna(False).to_numpy(bool)),
                     ("down day, volume >= 2x", ((~D["p_up"].astype(bool)) & (D["p_rv"] >= 2)).fillna(False).to_numpy(bool)),
                     ("up day, >= 2x, weak close", (D["p_up"].astype(bool) & D["p_hi_weak"]).fillna(False).to_numpy(bool)),
                     ("down day, >= 2x, weak close", ((~D["p_up"].astype(bool)) & D["p_hi_weak"]).fillna(False).to_numpy(bool))],
        "prior day close position <= (any volume)": [(f"<= {t}", (D["p_pos"] <= t).fillna(False).to_numpy(bool)) for t in (0.7, 0.5, 0.35, 0.2)],
        "lime bars in the last 20 (>=)": [(f">= {t}", (D["p_lime_20"] >= t).fillna(False).to_numpy(bool)) for t in (1, 2, 3, 4)],
        "[entry day] entry-day volume x avg (>=)": [(f">= {t}", (D["e_rv"] >= t).fillna(False).to_numpy(bool)) for t in (1.0, 1.5, 2.0, 3.0)],
    }
    return out


STOP_BINS = (0, 0.05, 0.1, 0.25, 0.5, 1.0, np.inf)   # working agreement rule 7 stop-width table, in ATR


def checks(sub: pd.DataFrame, m: np.ndarray, ex: str, stop_col: str) -> list[str]:
    """Rule 7 / 11 checks for one read: stops >= 0.1 ATR, the stop-width table, median stop, the worst and best
    trades and the R without the worst one or the top 3 / top 10 (how much rests on the tail)."""
    r, st = sub[ex].to_numpy(float), sub[stop_col].to_numpy(float)
    ok = np.isfinite(r) & np.isfinite(st)
    r, st, m = r[ok], st[ok], m[ok]
    md = [f"Checks, exit {ex}: median stop {np.median(st[m]):.2f} ATR with the read vs {np.median(st[~m]):.2f} without; "
          f"stops >= 0.1 ATR: {fmt(r[m & (st >= 0.1)].mean())} vs {fmt(r[~m & (st >= 0.1)].mean())}; "
          f"without the worst trade {fmt(np.sort(r[m])[1:].mean())}; top 10 trades = "
          f"{np.sort(r[m])[::-1][:10].sum() / max(r[m][r[m] > 0].sum(), 1e-9) * 100:.0f}% of the read's winning R "
          f"(rest {np.sort(r[~m])[::-1][:10].sum() / max(r[~m][r[~m] > 0].sum(), 1e-9) * 100:.0f}%); "
          f"without the top 10: {fmt(np.sort(r[m])[::-1][10:].mean())} vs {fmt(np.sort(r[~m])[::-1][10:].mean())}", "",
          "| stop ATR | n with | R with | n without | R without |", "|---|---|---|---|---|"]
    for a, b in zip(STOP_BINS[:-1], STOP_BINS[1:]):
        w = (st >= a) & (st < b)
        md.append(f"| {a:g}-{b:g} | {int((w & m).sum())} | {fmt(r[w & m].mean()) if (w & m).any() else ''} | "
                  f"{int((w & ~m).sum())} | {fmt(r[w & ~m].mean()) if (w & ~m).any() else ''} |")
    return md + [""]


CHECK_READS = ("prior day high volume, close lower half", "[entry day] entry day lime", "prior day lime (>= 2x avg, close upper half)")


def fmt(x, d=2, sign=True):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return ""
    return f"{x:+.{d}f}" if sign else f"{x:.{d}f}"


def table(rows: list[dict]) -> list[str]:
    md = ["| read | n on | share | R on | R off | edge | noise 5/95 | edge h1 / h2 | yrs edge+ | win | avg W / L | 10R+ | R drop top 1 / 3 | streak |",
          "|---" * 14 + "|"]
    for r in rows:
        if "R_on" not in r:
            md.append(f"| {r['read']} | {r['n_on']} | | | | | | | | | | | | |")
            continue
        nz = f"{fmt(r.get('noise5'))} / {fmt(r.get('noise95'))}" if "noise5" in r else ""
        flag = " **" if "noise95" in r and (r["edge"] > r["noise95"] or r["edge"] < r["noise5"]) else ""
        md.append(f"| {r['read']} | {r['n_on']} | {r['share_on'] * 100:.0f}% | {fmt(r['R_on'])} | {fmt(r['R_off'])} | "
                  f"{fmt(r['edge'])}{flag} | {nz} | {fmt(r.get('eh1'))} / {fmt(r.get('eh2'))} | {r['years_edge_pos']} | "
                  f"{r['win'] * 100:.0f}% | {fmt(r['avg_win'])} / {fmt(r['avg_loss'])} | {r['share_10r'] * 100:.1f}% | "
                  f"{fmt(r['drop1'])} / {fmt(r['drop3'])} | {r['streak']} |")
    return md


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cache", type=Path, default=Path("/tmp/bc/bcache"))
    ap.add_argument("--trades", type=Path, default=Path("/mnt/project-files/breadth-study/twin_sweep/radar_trades_topn.pkl"))
    ap.add_argument("--out", type=Path, default=Path("/tmp/ev_out"))
    ap.add_argument("--rebuild", action="store_true", help="rebuild the joined trade table (ev_trades.pkl) from --trades/--cache")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    T = pd.read_pickle(args.trades)
    T = T[T["setup"].isin(SETUPS)].reset_index(drop=True)
    fp = args.out / "ev_trades.pkl"
    D = pd.read_pickle(fp) if fp.exists() and not args.rebuild else attach(T, args.cache)
    for k in [c for c in D.columns if c.startswith(("p_", "e_")) and D[c].dtype == object]:
        D[k] = D[k].astype("boolean")
    D.to_pickle(fp)
    rng = np.random.default_rng(NOISE_SEED)
    md = ["# Enhanced Volume reads on Top N RS entries (ENHANCED-VOLUME)", "",
          "Edge = R of trades with the read on minus trades with it off, same list, setup and exit. "
          "** = outside the shuffled-label noise line (5th-95th pct, shuffled within each year). "
          "h1 / h2 = 2017-21 / 2022-26. Prior-close reads unless marked [entry day].", ""]
    res = {}
    for lst in LISTS:
        for setup in SETUPS:
            for ex in EXITS + (("rc_sma50", "rc_ema21") if setup == "pdh" else ()):
                sub = D[D[lst] & (D["setup"] == setup)].reset_index(drop=True)
                base = eh.distribution(sub[ex], years=sub["year"], dates=sub["date"].astype(str))
                key = f"{lst} {setup} {ex}"
                md += [f"## {key}", "", f"All trades: n {base['n']:,}, R {fmt(base['mean'], 3)}, win {base['win'] * 100:.0f}%, "
                       f"10R+ {base['share_10r'] * 100:.1f}%, h1 / h2 {fmt(base['h1'])} / {fmt(base['h2'])}, years + {base['years_pos']}", ""]
                full = (lst == "top20")
                R = reads(sub)
                rows = [row(k, sub, m, ex, rng, noise=full) for k, m in R.items()]
                md += table(rows) + [""]
                res[key] = {"base": {k: base[k] for k in ("n", "mean", "win", "share_10r", "h1", "h2", "years_pos")}, "reads": rows}
                if full:
                    stop_col = "rc_stop_atr" if ex.startswith("rc_") else "stop_atr"
                    for cr in CHECK_READS:
                        md += [f"Read: {cr}"] + checks(sub, R[cr], ex, stop_col)
                    for dn, steps in doses(sub).items():
                        md += [f"Dose: {dn}", ""] + table([row(f"{dn} {lab}", sub, m, ex, rng, noise=False) for lab, m in steps]) + [""]
    (args.out / "enhanced_volume.md").write_text("\n".join(md))
    (args.out / "enhanced_volume.json").write_text(json.dumps(res, default=float, indent=1))
    print("\n".join(md[:60]))


if __name__ == "__main__":
    main()
