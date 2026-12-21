"""analyze_rested_leg_price_vs_r.py — why rested-leg labels rise in price but the trades on them earn little R.

Research only (RESTED-PRICE-VS-R, 2026-12-21). Study doc: knowledge/rested-leg-price-vs-r-2026-12.md.

Owner ask (2026-12-21), on the 2024–2026 examples pages: "the median price appreciation after each signal is
pretty positive, and the win rate is decent as well, but the R doesn't really reflect that … take a deeper look
as to why … really look at the features."

The page's numbers measure two different things:
  - price: close of the FIRST label day → close 5 / 20 / 60 sessions later, one row per setup (label episode);
  - R: the ledger's U&R trades taken while the label was on (any U&R, EMA9 & EMA21 rising, stop = that day's low
    ≤ 1 ATR, exit on the first close below the 50SMA, 0.02 ATR slippage a side, max hold 120).
This script joins the two and splits the gap into its parts:
  A. Setups with no trade at all (their price move never reaches R), setups with trades.
  B. Per trade: the stock's close 20 sessions after the entry vs the R the trade made, so a trade stopped out
     while the stock still rose is counted ("right stock, stopped first").
  C. Where the stops sit: stop width in ATR and %, how often it's hit and how soon, by width.
  D. The same entries with other stops (a check, not a replacement: working-agreement rule 7 keeps the day's-low
     stop as the main read): entry − 1 / 1.5 / 2 ATR, and the low of the rest (lowest low since the 10-day high).
     Same exit rule, same slippage. R uses each variant's own risk.
  E. Features (owner-question pattern 17): trades that were stopped while the stock rose vs trades that held,
     and 10R+ winners vs stop-outs, each feature's median and quintile R.
Everything is reported for 2024, 2025, 2026 (the pages) and for all years.

Rerun (bars from the cache; nothing is fetched):
    tar xzf /mnt/project-files/stockbee/cache/bars10y.tar.gz -C /tmp
    python3 scripts/analyze_momentum_rank_triage.py --bars-cache /tmp/bars10y --out knowledge/stockbee   # triage_trades.pkl
    python3 scripts/analyze_rested_leg_features.py --bars-cache /tmp/bars10y --out knowledge/rested_leg   # rl_trades.pkl
    python3 scripts/analyze_rested_leg_price_vs_r.py --bars-cache /tmp/bars10y \
        --triage knowledge/stockbee/triage_trades.pkl --label knowledge/rested_leg/rl_trades.pkl \
        --json knowledge/rested_leg/price_vs_r.json > knowledge/rested_leg/price_vs_r_out.txt
Check figures: the page's summaries — 2024 tr_lab 77 trades +0.66R, 2025 104 +6.03R, 2026 92 +0.61R.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_momentum_rank_triage as tri  # noqa: E402
import eval_harness as eh  # noqa: E402
from analyze_radar_stages import SLIPPAGE_ATR, exit_trade, next_below  # noqa: E402

YEARS = (2024, 2025, 2026)
GAP = 5            # as rested_leg_examples.GAP: sessions off before a new setup starts
FWD = 20
WIDE_STOPS = (1.0, 1.5, 2.0)
SHOW_FEATS = ("stop_atr", "stop_pct", "ext50_atr", "ext10_atr", "vol_dry", "vdu_add", "rvol", "clv", "gap_open", "range5",
              "tight5", "off_hi20", "since_hi10", "leg40", "flag_depth", "flag_atr", "atr_pct", "rank_rs", "spike40", "qqq_s200")


def episodes(lab: pd.DataFrame) -> pd.DataFrame:
    idx = lab.index
    rows = []
    for s in lab.columns[lab.any()]:
        pos = np.flatnonzero(lab[s].to_numpy())
        grp = [[pos[0]]]
        for p in pos[1:]:
            if p - grp[-1][-1] > GAP:
                grp.append([p])
            else:
                grp[-1].append(p)
        for g in grp:
            rows.append({"sym": s, "i0": g[0], "i1": g[-1], "start": idx[g[0]], "days": len(g)})
    return pd.DataFrame(rows)


def sim_stop(j, entry, stop, o, l, c, nb, slip):
    px, k = exit_trade(j, entry, stop, o, l, c, nb)
    if np.isnan(px):
        return np.nan, 0
    return (px - slip - (entry + slip)) / (entry + slip - stop), k - j


def fmt(lab: str, d: dict) -> str:
    if not d or d.get("n", 0) == 0:
        return f"  {lab:<44} n 0"
    h = f"  halves {d['h1']:+.2f} / {d['h2']:+.2f}" if "h1" in d and d["h1"] == d["h1"] and d["h2"] == d["h2"] else ""
    return (f"  {lab:<44} n {d['n']:>4}  {d['mean']:+.2f}R  median {d['median']:+.2f}  win {d['win'] * 100:4.1f}%  "
            f"avg win {d['avg_win']:5.1f}  avg loss {d['avg_loss']:+.2f}  10R+ {d.get('share_10r', 0) * 100:4.1f}%{h}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars-cache", type=Path, default=Path("/tmp/bars10y"))
    ap.add_argument("--triage", type=Path, default=Path("knowledge/stockbee/triage_trades.pkl"))
    ap.add_argument("--label", type=Path, default=Path("knowledge/rested_leg/rl_trades.pkl"))
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    tri.build(a.bars_cache)
    g = tri.G
    F, C, A, Fe = g["F"], g["C"], g["A"], g["Fe"]
    O, L = F["open"].to_numpy(float), F["low"].to_numpy(float)
    Cn, An = C.to_numpy(float), A.to_numpy(float)
    idx = C.index
    cols = {s: i for i, s in enumerate(C.columns)}
    S50 = g["S50"].to_numpy(float)
    lab = (g["Lf"]["rs20"] & (Fe["leg40"] >= 1.9) & (Fe["since_hi10"] >= 3) & ~(Fe["spike40"] >= 0.6)).fillna(False)
    T = pd.read_pickle(a.triage)
    U = tri.uar(T)
    U = U[U["in_rs20"]]
    lr = tri.TUNED["big_leg"](U) & tri.TUNED["rested"](U) & ~tri.EVENT_GAP(U).fillna(False)
    UT = U[lr].copy()
    RL = pd.read_pickle(a.label)
    keep = [c for c in ("sym", "j", "why_s50", "vdu_add", "rvol", "clv", "gap_open", "rank_rs", "qqq_s200", "atr_pct") if c in RL.columns]
    UT = UT.merge(RL[keep].drop_duplicates(["sym", "j"]), on=["sym", "j"], how="left")
    UT["col"] = UT["sym"].map(cols)
    out: list[str] = []
    res: dict = {}

    # ── A. setups and their trades ──
    E = episodes(lab)
    E["year"] = E["start"].dt.year
    E["c0"] = [Cn[r.i0, cols[r.sym]] for r in E.itertuples()]
    for n in (5, FWD, 60):
        E[f"f{n}"] = [Cn[r.i0 + n, cols[r.sym]] / r.c0 - 1 if r.i0 + n < len(idx) else np.nan for r in E.itertuples()]
    tr_by = []
    for r in E.itertuples():
        last = min(len(idx) - 1, r.i1 + 1)
        m = UT[(UT["sym"] == r.sym) & (UT["j"] >= r.i0) & (UT["j"] <= last)]
        tr_by.append(m)
    E["n_tr"] = [len(m) for m in tr_by]
    E["r_sum"] = [m["r_s50"].sum() for m in tr_by]
    E["first_j"] = [m["j"].min() if len(m) else np.nan for m in tr_by]
    E["to_entry"] = [Cn[int(r.first_j), cols[r.sym]] / r.c0 - 1 if r.n_tr else np.nan for r in E.itertuples()]
    E["wait"] = E["first_j"] - E["i0"]
    out.append("== A. Setups (label episodes, Top 20 RS) and the trades taken on them ==")
    out.append("   price = first label day's close to the close 20 sessions later; trades = the ledger's U&R trades while labelled")
    res["A"] = {}
    for yl, m in [(str(y), E["year"] == y) for y in YEARS] + [("all years", E["year"] > 0)]:
        e = E[m]
        t = e["n_tr"] > 0
        f20 = e["f20"].dropna()
        row = {"setups": len(e), "f20_median": float(f20.median()), "f20_up": float((f20 > 0).mean()),
               "with_trade": int(t.sum()), "no_trade": int((~t).sum()),
               "f20_median_with": float(e.loc[t, "f20"].median()), "f20_median_without": float(e.loc[~t, "f20"].median()),
               "trades": int(e["n_tr"].sum()), "r_per_trade": float(e["r_sum"].sum() / max(1, e["n_tr"].sum())),
               "wait_median": float(e.loc[t, "wait"].median()), "to_entry_median": float(e.loc[t, "to_entry"].median())}
        res["A"][yl] = row
        out.append(f"  {yl:<9} {row['setups']:>4} setups, 20d median {row['f20_median'] * 100:+.1f}% ({row['f20_up'] * 100:.0f}% up) | "
                   f"{row['with_trade']} with a trade (20d median {row['f20_median_with'] * 100:+.1f}%), {row['no_trade']} without "
                   f"({row['f20_median_without'] * 100:+.1f}%) | {row['trades']} trades {row['r_per_trade']:+.2f}R | "
                   f"first trade {row['wait_median']:.0f} sessions after the label day, price {row['to_entry_median'] * 100:+.1f}% by then")

    # ── B. per trade: the stock vs the trade ──
    j, c = UT["j"].to_numpy(int), UT["col"].to_numpy(int)
    ok20 = j + FWD < len(idx)
    UT["stk20"] = np.where(ok20, Cn[np.minimum(j + FWD, len(idx) - 1), c] / Cn[j, c] - 1, np.nan)
    UT["stk20_atr"] = np.where(ok20, (Cn[np.minimum(j + FWD, len(idx) - 1), c] - Cn[j, c]) / An[j - 1, c], np.nan)
    UT["stopped"] = UT["why_s50"].eq("stop") if "why_s50" in UT else UT["r_s50"] <= -0.9
    UT["quick"] = UT["stopped"] & (UT["hold_s50"] <= 5)
    out.append("")
    out.append("== B. Each trade: what the stock did vs what the trade made ==")
    res["B"] = {}
    for yl, m in [(str(y), UT["year"] == y) for y in YEARS] + [("all years", UT["year"] > 0)]:
        d = UT[m & UT["stk20"].notna()]
        st = d["stopped"]
        row = {"trades": len(d), "stock_up20": float((d["stk20"] > 0).mean()), "trade_won": float((d["r_s50"] > 0).mean()),
               "stopped": float(st.mean()), "stopped_in_5": float(d["quick"].mean()),
               "stopped_then_stock_up20": float((st & (d["stk20"] > 0)).mean()),
               "stopped_then_up_med_pct": float(d.loc[st & (d["stk20"] > 0), "stk20"].median()) if (st & (d["stk20"] > 0)).any() else float("nan"),
               "stk20_median": float(d["stk20"].median()), "r_mean": float(d["r_s50"].mean()), "r_median": float(d["r_s50"].median()),
               "stop_atr_med": float(d["stop_atr"].median()), "stop_pct_med": float(d["stop_pct"].median())}
        res["B"][yl] = row
        out.append(f"  {yl:<9} {row['trades']:>4} trades: stock up 20 sessions after entry {row['stock_up20'] * 100:.0f}%, trade won {row['trade_won'] * 100:.0f}% | "
                   f"stopped {row['stopped'] * 100:.0f}% ({row['stopped_in_5'] * 100:.0f}% within 5 sessions); stopped yet stock up 20 sessions later "
                   f"{row['stopped_then_stock_up20'] * 100:.0f}% of trades (median +{row['stopped_then_up_med_pct'] * 100:.1f}%) | "
                   f"stop median {row['stop_atr_med']:.2f} ATR = {row['stop_pct_med']:.1f}% of price | R mean {row['r_mean']:+.2f}, median {row['r_median']:+.2f}")

    # ── C. stop width: working-agreement rule 7's bins, full EV notes per bin, and the >= 0.1 ATR check run ──
    out.append("")
    out.append("== C. Stop width (all years; rule 7 bins): how often the day's-low stop is hit, and what the stock did anyway ==")
    bins = [0, 0.05, 0.1, 0.25, 0.5, 1.0, np.inf]
    UT["sbin"] = pd.cut(UT["stop_atr"], bins, right=False)
    res["C"] = []
    d_all = UT[UT["stk20"].notna()]
    rose = d_all["stk20"] > 0
    for b, d in UT.groupby("sbin", observed=True):
        dd = d[d["stk20"].notna()]
        st = dd["stopped"]
        e = eh.distribution(d["r_s50"], years=d["year"], dates=d["date"])
        row = {"bin": str(b), "n": len(d), "stopped": float(st.mean()), "stopped_in_5": float(dd["quick"].mean()),
               "stopped_then_up": float((st & (dd["stk20"] > 0)).mean()), "stock_up20": float((dd["stk20"] > 0).mean()), "ev": e}
        res["C"].append(row)
        out.append(fmt(f"stop {b}", e) + f" | stopped {row['stopped'] * 100:.0f}% ({row['stopped_in_5'] * 100:.0f}% within 5), "
                   f"stock up 20d later {row['stock_up20'] * 100:.0f}%, stopped yet up {row['stopped_then_up'] * 100:.0f}%")
    chk = UT[UT["stop_atr"] >= 0.1]
    res["C_check_ge_0.1"] = eh.distribution(chk["r_s50"], years=chk["year"], dates=chk["date"])
    out.append(fmt("check run: stops >= 0.1 ATR", res["C_check_ge_0.1"]))
    res["C_stopped_share_of_risers"] = {yl: float((d_all.loc[m & rose, "stopped"]).mean())
                                        for yl, m in [(str(y), d_all["year"] == y) for y in YEARS] + [("all years", d_all["year"] > 0)]}
    out.append("  of the trades whose stock was higher 20 sessions after entry, share stopped first: " + ", ".join(
        f"{k} {v * 100:.0f}%" for k, v in res["C_stopped_share_of_risers"].items()))
    # winners per year and the biggest trade's weight
    res["winners"] = {}
    for y in YEARS:
        d = UT[UT["year"] == y]
        w = d[d["r_s50"] > 0]
        top = d.nlargest(1, "r_s50")
        res["winners"][str(y)] = {"n": len(d), "winners": len(w), "avg_win": float(w["r_s50"].mean()) if len(w) else float("nan"),
                                  "top": f"{top.iloc[0]['sym']} {top.iloc[0]['r_s50']:+.0f}R", "top_per_trade": float(top.iloc[0]["r_s50"] / len(d)),
                                  "r_without_top": float(d.drop(top.index)["r_s50"].mean())}
        v = res["winners"][str(y)]
        out.append(f"  {y}: {v['winners']} winners of {v['n']} trades, average winner {v['avg_win']:.1f}R; biggest {v['top']} "
                   f"(worth {v['top_per_trade']:+.2f}R a trade; without it {v['r_without_top']:+.2f}R)")

    # ── D. other stops on the same entries ──
    out.append("")
    out.append("== D. Same entries, other stops (a check: rule 7 keeps the day's low as the main read) ==")
    nb_cache: dict[int, np.ndarray] = {}
    hi10 = Fe["since_hi10"].to_numpy(float)
    variants = {"day's low (main)": None, **{f"entry − {k:g} ATR": k for k in WIDE_STOPS}, "low of the rest": "rest"}
    R = {k: np.full(len(UT), np.nan) for k in variants}
    for t_i, r in enumerate(UT.itertuples()):
        jj, cc = int(r.j), int(r.col)
        e_, a_ = Cn[jj, cc], An[jj - 1, cc]
        slip = SLIPPAGE_ATR * a_
        for nm, v in variants.items():
            if v is None:
                stp = L[jj, cc]
            elif v == "rest":
                k = int(np.nan_to_num(hi10[jj - 1, cc]))
                stp = np.nanmin(L[max(0, jj - k):jj + 1, cc])
            else:
                stp = e_ - v * a_
            if not stp < e_:
                continue
            if cc not in nb_cache:
                nb_cache[cc] = next_below(Cn[:, cc], S50[:, cc])
            R[nm][t_i] = sim_stop(jj, e_, stp, O[:, cc], L[:, cc], Cn[:, cc], nb_cache[cc], slip)[0]
    res["D"] = {}
    for yl, m in [(str(y), UT["year"] == y) for y in YEARS] + [("all years", UT["year"] > 0)]:
        out.append(f"  -- {yl} --")
        for nm in variants:
            x = R[nm][m.to_numpy()]
            ok = np.isfinite(x)
            dd = eh.distribution(x[ok], years=UT["year"].to_numpy()[m.to_numpy()][ok], dates=UT["date"].to_numpy()[m.to_numpy()][ok])
            res["D"].setdefault(yl, {})[nm] = dd
            out.append(fmt(nm, dd))
    main_ok = np.isfinite(R["day's low (main)"])
    chk = float(np.nanmean(np.abs(R["day's low (main)"][main_ok] - UT["r_s50"].to_numpy()[main_ok])))
    out.append(f"  (check: the main variant reproduces the ledger's R to a mean gap of {chk:.3f}R)")

    # ── E. features ──
    out.append("")
    out.append("== E. Features: stopped while the stock rose vs held; 10R+ winners vs stop-outs (all years, medians) ==")
    d = UT[UT["stk20"].notna()]
    g1 = d[d["stopped"] & (d["stk20"] > 0)]
    g2 = d[~d["stopped"]]
    w10 = d[d["r_s50"] >= 10]
    so = d[d["stopped"]]
    res["E"] = {}
    out.append(f"  {'feature':<12} {'stopped, rose':>14} {'held':>10} {'10R+':>10} {'stop-outs':>10}   quintile R/trade Q1..Q5 (all trades)")
    for f in SHOW_FEATS:
        if f not in d.columns:
            continue
        x = d[[f, "r_s50", "date"]].dropna()
        try:
            q = pd.qcut(x[f], 5, labels=False, duplicates="drop")
            qr = [float(x.loc[q == k, "r_s50"].mean()) for k in sorted(q.unique())]
        except ValueError:
            qr = []
        med = lambda s, f=f: float(s[f].median()) if s[f].notna().any() else float("nan")  # noqa: E731
        res["E"][f] = {"stopped_rose": med(g1), "held": med(g2), "win10": med(w10), "stopouts": med(so), "quintile_r": qr,
                       "shape": eh.monotonic(qr) if len(qr) >= 3 else "—"}
        out.append(f"  {f:<12} {med(g1):>14.2f} {med(g2):>10.2f} {med(w10):>10.2f} {med(so):>10.2f}   "
                   + " ".join(f"{v:+.2f}" for v in qr) + f"  ({res['E'][f]['shape']})")
    out.append(f"  groups: stopped while the stock rose n {len(g1)}, held n {len(g2)}, 10R+ n {len(w10)}, stop-outs n {len(so)}")
    print("\n".join(out))
    if a.json:
        a.json.write_text(json.dumps(res, indent=1, default=lambda v: None if v != v else float(v)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
