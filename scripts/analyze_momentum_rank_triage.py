"""analyze_momentum_rank_triage.py — Bonde's chart triage on the momentum lists (research only).

STOCKBEE-TRIAGE (2026-12-20). Study doc: knowledge/stockbee-momentum-rank-2026-12.md § Triage.

Owner ask (2026-12-20): "Throw away vertical spikes, messy charts, and buyouts; keep the 1-2
cleanest flags/bases on a focused breakout watchlist. Bonde tries to do this. Is that something we
can do too?" (the quoted line and the video examples are the handoff's, i.e. another AI's summary of
Pradeep Bonde's 2025-08-12 video, not the owner's rules).

What this script does, with everything else held at the setup-ledger defaults (look-ahead: every
list and feature is read at the PRIOR close p = j - 1, the trade is entered on bar j):
1. Measures each chart property Bonde eyeballs, as a number at p:
   - spike:   big1_10 = largest one-day % gain of the last 10 sessions; spike_share = big1_10 / the
              10-session % gain (how much of the move came from one day); gap10 = largest overnight gap.
   - vertical: ext10_atr = (close - EMA10) / ATR14; up10 = share of up closes in the last 10.
   - messy:   er40 = efficiency ratio over 40 sessions (|net move| / sum of |daily moves|);
              r2_40 = R^2 of log close on time over 40 sessions; dn40 = count of closes down >= 1.5
              ATR in the last 40 sessions.
   - buyout / pin: atr_ratio = ATR5 / ATR50 (range collapsing), range5 (5-day high-low / close).
   - event gap: spike40 = largest one-day log gain of the last 40 sessions / the 40-session log gain
              (a gap that made the whole move, then flat: the handoff's ABVX "pin" read).
   - flag / base: tight5 = (5-day high - 5-day low) / ATR14; off_hi20 = close / 20-day high - 1;
              vol_dry = 5-day / 50-day average volume; leg40 = 40-day high / 40-day low;
              since_hi10 = sessions since the 10-session high; flag_atr = (that high - the lowest
              low since it) / ATR14; flag_depth = close / that high - 1.
2. Bins every feature inside each list and reports R/trade with the full EV notes (rule 17 b: look
   for a step, not a slope), and compares the 10R+ winners with the stop-outs (rule 17 a).
3. Builds triage rules from the features that hold up, as points (rule 17 c), drops each once
   (17 d), checks by year (17 e), and keeps the 1-2 cleanest names per day (the handoff's ask).
4. Adds Bonde's own entry, which the ledger doesn't have: a FLAG BREAKOUT. Buy when the day's high
   clears the prior FLAG_K-session high (entry = max(open, flag high)); stop = the flag's low
   (lowest low of those FLAG_K sessions, known at entry). Same exits. The U&R entries stay as the
   main read (they are what the app's Picks use).

Lists (read at p; "gate" = the ledger gate incl. the <= 4 ATR over SMA50 extension cap):
   rs20      top 20 by RS rating inside pre, then gate (the ledger's Top 20 RS)
   stack     rs20 AND C/SMA40 rank <= 20 inside pre (the STOCKBEE-MOMRANK finding)
   sb20u / sb40u     top 20 by C/SMA20 / C/SMA40 inside pre, NO gate (Bonde's sort on our universe)
   sbp10u / sbp40u   top 20 by C/SMA10 / C/SMA40 inside his own pre-filter (c >= 3, 100k shares), NO gate
The ungated lists let the triage do the job our extension gate does today.

Rerun (from the repo root; the bar cache is the one analyze_momentum_rank.py builds):
    python3 scripts/analyze_momentum_rank_triage.py --bars-cache /tmp/bars10y --out knowledge/stockbee
    # builds the lists (~3 min), the triage trade table (~6 min on 4 cores) -> OUT/triage_trades.pkl,
    # prints every table to stdout (saved as OUT/triage_out.txt) and writes OUT/triage_results.json.
    python3 scripts/analyze_momentum_rank_triage.py --bars-cache /tmp/bars10y --out knowledge/stockbee --trades-in knowledge/stockbee/triage_trades.pkl
    python3 scripts/analyze_momentum_rank_triage.py --video --video-cache /tmp/bars_video   # Bonde's own examples, 2025-08-11
Check figure: the "rs20 / U&R / s50" row should read n 6,332, +0.48R (the study's Top 20 RS row).
"""
from __future__ import annotations

import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_momentum_rank as amr  # noqa: E402
import analyze_picks_sources as aps  # noqa: E402
from analyze_radar_stages import SLIPPAGE_ATR, exit_trade, next_below  # noqa: E402

# ── Research constants (study doc § Triage; change and re-run) ─────────────
FLAG_K = 5             # flag length in sessions for the breakout entry (handoff: "tight 3-4 / 4-day flag")
DOWN_BIG_ATR = 1.5     # dn40: a close down at least this many ATR counts as a "messy" day
LISTS = ("rs20", "stack", "sb20u", "sb40u", "sbp10u", "sbp40u")
FEATURES = ("big1_10", "spike_share", "spike40", "gap10", "ext10_atr", "up10", "er40", "r2_40", "dn40",
            "atr_ratio", "range5", "tight5", "off_hi20", "vol_dry", "leg40", "since_hi10", "flag_atr", "flag_depth")
EXITS = ("s50", "e21", "e10")
VIDEO = {"VSAT": "HTF coiling (his watchlist pick)", "ABVX": "buyout / event pin (skip)",
         "MP": "parabolic extension (short context)", "SUPX": "120-day leader building a base",
         "MPU": "120-day leader building a base", "SY": "120-day leader building a base"}
VIDEO_DATE = "2025-08-11"   # the screen's prices match the 2025-08-11 close (ABVX $69.00)

G: dict = {}


def features(O, H, L, C, V, A) -> dict[str, pd.DataFrame]:
    """PURE. The triage features as wide frames (sessions x tickers), value at bar t uses bars <= t."""
    ret1 = C / C.shift(1) - 1
    r10 = C / C.shift(10) - 1
    big1 = ret1.rolling(10, min_periods=10).max()
    gap = (O / C.shift(1) - 1).rolling(10, min_periods=10).max()
    e10 = C.ewm(span=10, adjust=False, min_periods=10).mean()
    d = C.diff()
    er = (C - C.shift(40)).abs() / d.abs().rolling(40, min_periods=40).sum()
    lc = np.log(C.where(C > 0))
    t = pd.Series(np.arange(len(C), dtype=float), index=C.index)
    r2 = lc.rolling(40, min_periods=40).corr(t) ** 2
    dn = (d <= -DOWN_BIG_ATR * A.shift(1)).astype(float).rolling(40, min_periods=40).sum()
    tr = pd.concat([H - L, (H - C.shift(1)).abs(), (L - C.shift(1)).abs()]).groupby(level=0).max()
    tr = tr.reindex(C.index)
    atr5 = tr.rolling(5, min_periods=5).mean()
    atr50 = tr.rolling(50, min_periods=50).mean()
    hi40, lo40 = H.rolling(40, min_periods=40).max(), L.rolling(40, min_periods=40).min()
    lr = np.log(C / C.shift(1))
    lr40 = np.log(C / C.shift(40))
    # the flag: bars since the 10-session high, and the range / depth of the bars after it
    h10 = H.rolling(10, min_periods=10).max()
    since = pd.DataFrame(np.nan, index=C.index, columns=C.columns)
    for k in range(9, -1, -1):
        since = since.mask(H.shift(k) == h10, float(k))
    flow = pd.DataFrame(np.nan, index=C.index, columns=C.columns)
    for k in range(10):
        flow = flow.mask(since == k, L.rolling(k + 1, min_periods=1).min())
    with np.errstate(invalid="ignore", divide="ignore"):
        return {
            "big1_10": big1,
            "spike_share": (big1 / r10).where(r10 > 0.02),
            "gap10": gap,
            "ext10_atr": (C - e10) / A,
            "up10": (d > 0).astype(float).rolling(10, min_periods=10).mean(),
            "er40": er,
            "r2_40": r2,
            "dn40": dn,
            "atr_ratio": atr5 / atr50,
            "range5": (H.rolling(5).max() - L.rolling(5).min()) / C,
            "tight5": (H.rolling(5).max() - L.rolling(5).min()) / A,
            "off_hi20": C / H.rolling(20, min_periods=20).max() - 1,
            "vol_dry": V.rolling(5, min_periods=5).mean() / V.rolling(50, min_periods=50).mean(),
            "leg40": hi40 / lo40,
            "spike40": (lr.rolling(40, min_periods=40).max() / lr40).where(lr40 > 0.05),
            "since_hi10": since,
            "flag_atr": (h10 - flow) / A,
            "flag_depth": C / h10 - 1,
        }


def build(cache: Path) -> None:
    amr.build(cache)
    g = amr.G
    F, C, A = g["F"], g["C"], g["A"]
    pre, sbpre, MA, rs = g["pre"], g["sbpre"], g["MA"], g["rs"]
    gate = g["Lframes"]["base"]
    top = aps.top_n_per_row
    rank40 = g["rank_sb"][40]
    rs20 = g["Lframes"]["rs20"]
    Lf = {"rs20": rs20, "stack": rs20 & (rank40 <= 20),
          "sb20u": top(MA[20], pre, 20), "sb40u": top(MA[40], pre, 20),
          "sbp10u": top(MA[10], sbpre, 20), "sbp40u": top(MA[40], sbpre, 20)}
    Lf = {k: v.fillna(False).astype(bool) for k, v in Lf.items()}
    Fe = features(F["open"], F["high"], F["low"], C, F["volume"], A)
    G.update(F=F, C=C, A=A, Lf=Lf, L={k: v.to_numpy() for k, v in Lf.items()}, Fe=Fe, cols=list(C.columns),
             gate=gate, mkt=g["mkt"], rank40=rank40, rs=rs,
             E9=g["E9"], E10=g["E10"], E21=g["E21"], S50=g["S50"])


def work(sym: str) -> list[dict]:
    """U&R (ledger) and flag-breakout triggers of one symbol whose prior close is in a triage list."""
    F, C, A, Lm, cols = G["F"], G["C"], G["A"], G["L"], G["cols"]
    ci = cols.index(sym)
    anyl = np.zeros(len(C), bool)
    for v in Lm.values():
        anyl |= v[:, ci]
    if not anyl.any():
        return []
    o, h, l, c = (F[x][sym].to_numpy() for x in ("open", "high", "low", "close"))
    a = A[sym].to_numpy()
    e9, e10, e21, s50 = (G[k][sym].to_numpy() for k in ("E9", "E10", "E21", "S50"))
    nb = {"s50": next_below(c, s50), "e21": next_below(c, e21), "e10": next_below(c, e10)}
    gate = G["gate"][sym].to_numpy()
    trig = {}
    with np.errstate(invalid="ignore"):
        pl = np.r_[np.nan, l[:-1]]
        for name, lev in (("uar_pdl", pl), ("uar_ema9", np.r_[np.nan, e9[:-1]]), ("uar_ema10", np.r_[np.nan, e10[:-1]]),
                          ("uar_ema21", np.r_[np.nan, e21[:-1]]), ("uar_sma50", np.r_[np.nan, s50[:-1]])):
            m = (l < lev) & (c > lev) & ~np.isnan(lev); idx = np.nonzero(m)[0]
            trig[name] = (idx, c[idx], l[idx])
        fh = pd.Series(h).rolling(FLAG_K, min_periods=FLAG_K).max().shift(1).to_numpy()
        fl = pd.Series(l).rolling(FLAG_K, min_periods=FLAG_K).min().shift(1).to_numpy()
        m = (h > fh) & ~np.isnan(fh) & ~np.isnan(o); idx = np.nonzero(m)[0]
        trig["flag_bo"] = (idx, np.maximum(o[idx], fh[idx]), fl[idx])
    fe = {k: v[sym].to_numpy() for k, v in G["Fe"].items()}
    rs, r40 = G["rs"][sym].to_numpy(), G["rank40"][sym].to_numpy()
    out = []
    for setup, (idx, ent, stp) in trig.items():
        for j, en, sp in zip(idx, ent, stp):
            p = j - 1
            if j < aps.WARMUP or p < 5 or not anyl[p] or not (a[p] > 0):
                continue
            slip = SLIPPAGE_ATR * a[p]; risk = en + slip - sp
            if not (risk > 0):
                continue
            row = {"sym": sym, "j": int(j), "setup": setup, "stop_atr": (en - sp) / a[p], "stop_pct": (en - sp) / en * 100,
                   "e9_up": bool(e9[p] > e9[p - 5]), "e21_up": bool(e21[p] > e21[p - 5]), "gate": bool(gate[p]),
                   "ext50_atr": (c[p] - s50[p]) / a[p], "rs": rs[p], "rank40": r40[p]}
            for ex in EXITS:
                px, k = exit_trade(j, en, sp, o, l, c, nb[ex], check_entry_day=(setup == "flag_bo"))
                row[f"r_{ex}"] = (px - slip - (en + slip)) / risk if not np.isnan(px) else np.nan
                row[f"hold_{ex}"] = int(k - j)
            row["move_atr"] = row["r_s50"] * risk / a[p] if np.isfinite(row["r_s50"]) else np.nan
            for k, v in fe.items():
                row[k] = v[p]
            for k, v in Lm.items():
                row[f"in_{k}"] = bool(v[p, ci])
            out.append(row)
    return out


def trade_table(procs: int = 4) -> pd.DataFrame:
    Lm, cols = G["L"], G["cols"]
    anyl = np.zeros(next(iter(Lm.values())).shape, bool)
    for v in Lm.values():
        anyl |= v
    todo = [s for i, s in enumerate(cols) if anyl[:, i].any()]
    with Pool(procs) as pool:
        res = [r for part in pool.imap_unordered(work, todo, chunksize=8) for r in part]
    T = pd.DataFrame(res)
    T["date"] = G["C"].index[T["j"].to_numpy()]
    T["year"] = T["date"].dt.year
    pj = T["j"].to_numpy() - 1
    for k, v in G["mkt"].items():
        T[f"t_{k}"] = v[pj]
    return T


# ── Trade selections ───────────────────────────────────────────────────────
def uar(T: pd.DataFrame) -> pd.DataFrame:
    """Ledger entry: any U&R, EMA9 & EMA21 rising, stop <= 1 ATR, one trade per (stock, day)."""
    d = T[T["setup"].str.startswith("uar") & T["e9_up"] & T["e21_up"] & (T["stop_atr"] <= amr.STOP_CAP_ATR)]
    return d.sort_values(["sym", "j", "setup"]).drop_duplicates(["sym", "j"])


def flag(T: pd.DataFrame, cap: float | None = None) -> pd.DataFrame:
    """Bonde's flag breakout, same stock condition; cap = optional stop cap in ATR."""
    d = T[(T["setup"] == "flag_bo") & T["e9_up"] & T["e21_up"]]
    return d if cap is None else d[d["stop_atr"] <= cap]


def line(lab: str, d: pd.DataFrame, col: str = "r_s50") -> str:
    e = amr.ev(d[col].to_numpy(float), d["year"].to_numpy())
    if not e.get("n"):
        return f"{lab:<46} n 0"
    hold = d.loc[d[col] >= 10, col.replace("r_", "hold_")]
    tail = d[d[col] >= 10]
    return (f"{lab:<46} n {e['n']:>6,}  {e['exp']:+.2f}R  win {e['win']:>4.1f}%  avgW {e['avgW']}  avgL {e['avgL']}  "
            f"10R+ {e['ge10']:.1f}%  halves {e['h1']}/{e['h2']}  yrs+ {e['yrs_pos']}  "
            f"tail_n {len(tail)} tail_dates {tail['date'].nunique()} tail_syms {tail['sym'].nunique()}  "
            f"hold10R+ {int(hold.median()) if len(hold) else '-'}")


def bins(d: pd.DataFrame, f: str, q: int = 5) -> list[str]:
    x = d[f]
    ok = x.notna()
    if ok.sum() < 200:
        return [f"  {f}: too few"]
    try:
        b = pd.qcut(x[ok], q, duplicates="drop")
    except ValueError:
        return [f"  {f}: no spread"]
    out = []
    for iv, g in d[ok].groupby(b, observed=True):
        out.append(line(f"  {f} {iv.left:.3g}..{iv.right:.3g}", g))
    return out


def winners_vs_losers(d: pd.DataFrame) -> list[str]:
    w, s = d[d["r_s50"] >= 10], d[d["r_s50"] <= -0.9]
    out = [f"  {'feature':<12} {'10R+ (n %d)' % len(w):>14} {'stop-outs (n %d)' % len(s):>18} {'all':>8}"]
    for f in FEATURES:
        out.append(f"  {f:<12} {w[f].median():>14.3f} {s[f].median():>18.3f} {d[f].median():>8.3f}")
    return out


# ── Triage rules ───────────────────────────────────────────────────────────
# Each item is one point; the thresholds are set in the study doc from the bins (look for a step).
def triage_points(d: pd.DataFrame, items: dict) -> pd.Series:
    pts = pd.Series(0, index=d.index)
    for k, fn in items.items():
        pts = pts + fn(d).fillna(False).astype(int)
    return pts


ITEMS = {
    "no_spike": lambda d: ~(d["spike_share"] >= 0.5),    # no single day is half the 10-day move
    "no_event_gap": lambda d: ~(d["spike40"] >= 0.6),    # no one day is 60%+ of the 40-day move
    "not_messy": lambda d: d["er40"] >= 0.25,           # 40-day path reasonably straight
    "no_pin": lambda d: d["range5"] >= 0.02,            # 5-day range at least 2% (not a buyout pin)
    "tight_flag": lambda d: d["flag_atr"] <= 3.0,        # since the 10-day high, range within 3 ATR
    "near_high": lambda d: d["flag_depth"] >= -0.15,     # within 15% of the 10-day high
}


# Tuned from the bins (§ 2): the three properties that step up R inside Top 20 RS, each a plain read
# of Bonde's HTF idea in our terms. Thresholds are the step points in the bins, chosen openly
# (working agreement § 9), and checked by leave-one-out, halves and years below.
TUNED = {
    "big_leg": lambda d: d["leg40"] >= 1.9,          # 40-day high >= 1.9x the 40-day low: a 90%+ first leg
    "rested": lambda d: d["since_hi10"] >= 3,         # 3+ sessions since the 10-day high: a flag, not the vertical day
    "straight": lambda d: d["er40"] >= 0.3,           # efficiency ratio >= 0.3: a clean path, not a messy chart
}
EVENT_GAP = lambda d: d["spike40"] >= 0.6  # noqa: E731  one day made 60%+ of the 40-day move (ABVX-like)


def tuned_report(T: pd.DataFrame, out: list[str]) -> dict:
    P = lambda *a: out.append(" ".join(str(x) for x in a))  # noqa: E731
    U, FB = uar(T), flag(T)
    res = {}
    P("\n== 7. Tuned triage (big leg, rested, straight path) — points, leave-one-out, years ==")
    for lst in ("rs20", "stack", "sb40u", "sbp40u", "sbp10u"):
        d = U[U[f"in_{lst}"]].copy()
        pts = triage_points(d, TUNED)
        P(f"-- {lst}")
        for k in range(len(TUNED) + 1):
            P(line(f"  points = {k}", d[pts == k]))
        for k in TUNED:
            rest = {kk: ff for kk, ff in TUNED.items() if kk != k}
            P(line(f"  without {k} (other two pass)", d[triage_points(d, rest) == len(rest)]))
        lr = TUNED["big_leg"](d) & TUNED["rested"](d)
        P(line("  big leg & rested", d[lr]))
        P(line("  big leg & rested, no event gap", d[lr & ~EVENT_GAP(d).fillna(False)]))
        P(line("  big leg & rested, event gap", d[lr & EVENT_GAP(d).fillna(False)]))
        P(line("  big leg & rested, stop >= 0.1 ATR", d[lr & (d["stop_atr"] >= 0.1)]))
        P(line("  big leg & rested, exit close < 21EMA", d[lr], "r_e21"))
        for mk in ("my_up", "both"):
            P(line(f"  big leg & rested [{mk}]", d[lr & d[f"t_{mk}"]]))
        y = d[lr].groupby("year")["r_s50"].agg(["mean", "size"])
        P("  by year (leg & rested): " + " ".join(f"{int(i)}:{r['mean']:+.2f}({int(r['size'])})" for i, r in y.iterrows()))
        g = d[lr].groupby("sym")["r_s50"].sum().sort_values(ascending=False)
        if len(g):
            P(f"  best stocks (leg & rested): {', '.join(f'{s} {g[s]:+.0f}' for s in g.index[:6])}; "
              f"top 5 share {g.iloc[:5].sum() / g.sum() * 100:.0f}% of {g.sum():.0f}R")
        if lst == "rs20":
            st = d["in_stack"]; lg = TUNED["big_leg"](d)
            P(line("  stack & big leg", d[st & lg])); P(line("  stack & no big leg", d[st & ~lg]))
            P(line("  big leg & not stack", d[lg & ~st]))
        fb = FB[FB[f"in_{lst}"]]
        flr = TUNED["big_leg"](fb) & TUNED["rested"](fb)
        P(line("  flag BO, big leg & rested (stop = flag low)", fb[flr]))
        P(line("  flag BO, big leg & rested & flag <= 3 ATR", fb[flr & (fb["flag_atr"] <= 3)]))
        res[lst] = {"leg_rested": amr.ev(d.loc[lr, "r_s50"].to_numpy(float), d.loc[lr, "year"].to_numpy())}
    # keep the N names a day with the biggest leg, among the rested ones (score at p)
    P("\n== 8. Keep the N names a day with the biggest 40-day leg (rested only), U&R, s50 ==")
    Fe = G["Fe"]
    rested = (Fe["since_hi10"] >= 3)
    cols = {s: i for i, s in enumerate(G["cols"])}
    for lst in ("rs20", "stack", "sbp40u"):
        for n in (1, 2, 5):
            km = cleanest_per_day(G["Lf"][lst] & rested.fillna(False), Fe["leg40"], n).to_numpy()
            d = U[U[f"in_{lst}"]]
            ci = d["sym"].map(cols).to_numpy(); pj = d["j"].to_numpy() - 1
            P(line(f"{lst}: rested, top {n} by leg40", d[km[pj, ci]]))
    return res


def cleanest_per_day(lst: pd.DataFrame, score: pd.DataFrame, n: int) -> pd.DataFrame:
    """PURE. Inside a list (sessions x tickers bool), the n names with the highest score per session."""
    return aps.top_n_per_row(score, lst, n).fillna(False).astype(bool)


def clean_score(Fe: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Cleanliness as a sum of within-day percentiles: straighter path, tighter 5-day range, nearer
    the 20-day high, smaller one-day share of the move. Higher = cleaner. Ranked at p."""
    def pct(X, asc=True):
        return X.rank(axis=1, pct=True, ascending=asc)
    return (pct(Fe["er40"]) + pct(Fe["flag_atr"], asc=False) + pct(Fe["flag_depth"])
            + pct(Fe["spike_share"].fillna(0), asc=False) + pct(Fe["spike40"].fillna(0), asc=False))


def report(T: pd.DataFrame, out: list[str]) -> dict:
    res: dict = {}
    U, FB = uar(T), flag(T)
    P = lambda *a: out.append(" ".join(str(x) for x in a))  # noqa: E731
    P("== 1. Lists x entries x exits (any market) ==")
    for lst in LISTS:
        u, fb = U[U[f"in_{lst}"]], FB[FB[f"in_{lst}"]]
        for ex in EXITS:
            P(line(f"{lst} / U&R / {ex}", u, f"r_{ex}"))
        P(line(f"{lst} / flag BO, stop = flag low / s50", fb))
        P(line(f"{lst} / flag BO, stop <= 1 ATR / s50", fb[fb["stop_atr"] <= 1]))
        P(line(f"{lst} / flag BO / e10", fb, "r_e10"))
        P(f"   flag BO stop ATR median {fb['stop_atr'].median():.2f}, % of price {fb['stop_pct'].median():.1f}")
    P("\n== 2. Feature bins (U&R, s50 exit) — rule 17 b ==")
    for lst in ("rs20", "stack", "sb40u", "sbp10u"):
        d = U[U[f"in_{lst}"]]
        P(f"\n-- {lst} --")
        for f in FEATURES:
            out.extend(bins(d, f))
    P("\n== 3. Winners (10R+) vs stop-outs, medians — rule 17 a ==")
    for lst in ("rs20", "stack", "sbp10u"):
        P(f"-- {lst}"); out.extend(winners_vs_losers(U[U[f"in_{lst}"]]))
    P("\n== 4. Triage points (one per item), U&R, s50 ==")
    for lst in LISTS:
        d = U[U[f"in_{lst}"]].copy()
        d["pts"] = triage_points(d, ITEMS)
        P(f"-- {lst}")
        for k in range(0, len(ITEMS) + 1):
            P(line(f"  points = {k}", d[d["pts"] == k]))
        P(line("  all items pass", d[d["pts"] == len(ITEMS)]))
        P(line("  fails any", d[d["pts"] < len(ITEMS)]))
        for k, fn in ITEMS.items():   # leave-one-out
            rest = {kk: ff for kk, ff in ITEMS.items() if kk != k}
            pts = triage_points(d, rest)
            P(line(f"  all but {k}", d[pts == len(rest)]))
            P(line(f"  only {k} fails", d[(pts == len(rest)) & ~fn(d).fillna(False)]))
        res[lst] = {"all": amr.ev(d["r_s50"].to_numpy(float), d["year"].to_numpy()),
                    "pass": amr.ev(d.loc[d["pts"] == len(ITEMS), "r_s50"].to_numpy(float), d.loc[d["pts"] == len(ITEMS), "year"].to_numpy())}
    P("\n== 5. Gated vs ungated: does the triage do the extension gate's job? (U&R, s50) ==")
    for lst in ("sb20u", "sb40u", "sbp10u", "sbp40u"):
        d = U[U[f"in_{lst}"]].copy(); d["pts"] = triage_points(d, ITEMS)
        P(line(f"{lst} gated (<= 4 ATR over SMA50 etc.)", d[d["gate"]]))
        P(line(f"{lst} not gated", d[~d["gate"]]))
        P(line(f"{lst} triage pass, any gate", d[d["pts"] == len(ITEMS)]))
        P(line(f"{lst} triage pass & gated", d[(d["pts"] == len(ITEMS)) & d["gate"]]))
        P(line(f"{lst} ungated & > 4 ATR over SMA50", d[d["ext50_atr"] > 4]))
    return res


def cleanest_report(T: pd.DataFrame, out: list[str]) -> dict:
    """Keep the 1-2 cleanest names per day of each list (score at p), then trade them."""
    P = lambda *a: out.append(" ".join(str(x) for x in a))  # noqa: E731
    score = clean_score(G["Fe"])
    U, FB = uar(T), flag(T)
    res = {}
    P("\n== 6. Keep the N cleanest names per day of each list (cleanliness score at p) ==")
    for lst in LISTS:
        for n in (1, 2, 5):
            keep = cleanest_per_day(G["Lf"][lst], score, n)
            km = keep.to_numpy(); cols = {s: i for i, s in enumerate(G["cols"])}
            def sel(d, km=km, cols=cols):
                ci = d["sym"].map(cols).to_numpy(); pj = d["j"].to_numpy() - 1
                return d[km[pj, ci]]
            u, fb = sel(U[U[f"in_{lst}"]]), sel(FB[FB[f"in_{lst}"]])
            P(line(f"{lst} cleanest {n} / U&R / s50", u))
            P(line(f"{lst} cleanest {n} / flag BO / s50", fb))
            res[f"{lst}_clean{n}"] = amr.ev(u["r_s50"].to_numpy(float), u["year"].to_numpy())
        # the dirtiest (bottom of the score) as the mirror
        keep = cleanest_per_day(G["Lf"][lst], -score, 2)
        km = keep.to_numpy(); cols = {s: i for i, s in enumerate(G["cols"])}
        d = U[U[f"in_{lst}"]]
        ci = d["sym"].map(cols).to_numpy(); pj = d["j"].to_numpy() - 1
        P(line(f"{lst} messiest 2 / U&R / s50", d[km[pj, ci]]))
    return res


def video(cache: Path, out: list[str]) -> None:
    """Bonde's own examples from the video (6 of 9 tickers have Yahoo bars), features at VIDEO_DATE."""
    from analyze_radar_tails import ohlc_from_chart
    from theme_radar import fetch_one
    rows = []
    for s, why in VIDEO.items():
        cd = Path("/tmp/bars10y") if (Path("/tmp/bars10y") / f"{s}.json").exists() else cache
        d = ohlc_from_chart(fetch_one(s, rng="10y" if cd.name == "bars10y" else "2y", cache_dir=cd) or {})
        if d is None or not len(d):
            out.append(f"{s}: no bars"); continue
        O, H, L, C, V = (d[[c]].rename(columns={c: s}) for c in ("open", "high", "low", "close", "volume"))
        A = aps.atr(H, L, C)
        fe = features(O, H, L, C, V, A)
        row = {"sym": s, "bonde": why, "close": round(float(C.loc[VIDEO_DATE, s]), 2)}
        for n in (10, 20, 40, 120):
            row[f"c/sma{n}"] = round(float(amr.mom_avg(C, n).loc[VIDEO_DATE, s]), 2)
        for k, v in fe.items():
            row[k] = round(float(v.loc[VIDEO_DATE, s]), 3)
        row["ext50_atr"] = round(float(((C - C.rolling(50).mean()) / A).loc[VIDEO_DATE, s]), 2)
        row["items_pass"] = ",".join(k for k, fn in ITEMS.items() if bool(fn(pd.DataFrame([row])).iloc[0]))
        rows.append(row)
    df = pd.DataFrame(rows).set_index("sym")
    out.append(f"\n== Video examples, features at the {VIDEO_DATE} close ==")
    out.append(df.T.to_string())


def print_today() -> None:
    """The newest session's Top 20 RS (after the gate) with the tuned triage facts."""
    p = len(G["C"]) - 1
    names = [s for s in G["cols"] if G["Lf"]["rs20"][s].iloc[p]]
    print(f"Top 20 RS after the gate, {G['C'].index[p].date()} close:")
    for s in sorted(names, key=lambda s: -G["Fe"]["leg40"][s].iloc[p]):
        f = {k: G["Fe"][k][s].iloc[p] for k in ("leg40", "since_hi10", "spike40", "er40")}
        ok = f["leg40"] >= 1.9 and f["since_hi10"] >= 3 and not (f["spike40"] >= 0.6)
        print(f"  {s:6s} leg40 {f['leg40']:.2f} since_hi10 {f['since_hi10']:.0f} spike40 {f['spike40']:.2f} "
              f"er40 {f['er40']:.2f} C/SMA40 rank {G['rank40'][s].iloc[p]:.0f}{'  <- big leg, rested, no event gap' if ok else ''}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars-cache", type=Path, default=Path("/tmp/bars10y"))
    ap.add_argument("--out", type=Path, default=Path("knowledge/stockbee"))
    ap.add_argument("--trades-in", type=Path)
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--video", action="store_true", help="only print the video examples' features")
    ap.add_argument("--video-cache", type=Path, default=Path("/tmp/bars_video"))
    ap.add_argument("--today", action="store_true", help="print the newest session's Top 20 RS with the triage facts")
    args = ap.parse_args(argv)
    out: list[str] = []
    if args.video:
        video(args.video_cache, out)
        print("\n".join(out))
        return 0
    args.out.mkdir(parents=True, exist_ok=True)
    build(args.bars_cache)
    if args.today:
        print_today()
        return 0
    if args.trades_in:
        T = pd.read_pickle(args.trades_in)
    else:
        T = trade_table(args.procs)
        T.to_pickle(args.out / "triage_trades.pkl")
    out.append(f"trades {len(T):,}  span {G['C'].index[aps.WARMUP].date()}..{G['C'].index[-1].date()}")
    res = report(T, out)
    res["clean"] = cleanest_report(T, out)
    res["tuned"] = tuned_report(T, out)
    print("\n".join(out))
    (args.out / "triage_results.json").write_text(json.dumps(res, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
