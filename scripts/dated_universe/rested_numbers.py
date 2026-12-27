"""rested_numbers.py — the rested leg's figures for the app, on this arm (DATED-UNIVERSE-RERUN; ours).
RESTED_HISTORY from the study's own trades (analyze_rested_leg_outcomes.py), RESTED_BO from analyze_rested_leg_entries.py's; the three entry facts on the card
(next open, buy stop over the trigger day's high, trades that never passed it) from the same trades and daily bars.
Rerun: python3 scripts/dated_universe/rested_numbers.py dated|today|liquid|early OUT    reads OUT/rest_<arm>/, writes OUT/rested_<arm>.json"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from patch import install

BIG_YEARS = (2020,)      # the year that made the result
SLIP = 0.02                   # ATR a side, the study's


def r2(x):
    return None if not np.isfinite(x) else round(float(x), 2)


def one_in(share):
    """PURE. A share as '1 in k' (0.105 -> '1 in 10')."""
    return f"1 in {round(1 / share)}" if share > 0 else "none"


def streak(r):
    """PURE. Longest run of losers in date order."""
    best = k = 0
    for x in r:
        k = k + 1 if x <= 0 else 0
        best = max(best, k)
    return best


def stop_over_high(en, sp, atr, r, hi0, o1, h1):
    """PURE. R of the same trades bought by a buy stop over the trigger day's high in the next session instead of at the close (nan = never traded over it)."""
    slip = SLIP * atr
    out = r * (en + slip - sp) + en + slip          # what the exit brought in, after its slippage
    fill = np.maximum(o1, hi0) + slip
    return np.where(h1 > hi0, (out - fill) / (fill - sp), np.nan)


def history(U, L):
    """PURE. RESTED_HISTORY. U = the list's undercuts (r), L = rested legs (r, hold, quiet, up, year, sym), both in date order."""
    q, hv, off = L[L.quiet & L.up], L[~L.quiet], L[~L.up]
    w = q.r > 0
    g, top = q.groupby("year").r, q.sort_values("r", ascending=False).drop_duplicates("sym").head(3)
    other = q[~q.year.isin(BIG_YEARS)]
    ys = range(int(U.year.min()), int(U.year.max()) + 1)
    lose = [y for y in ys if y in g.groups and g.mean()[y] < 0]
    s = np.sort(q.r.to_numpy())[::-1]
    return {"all": {"n": len(L), "r": r2(L.r.mean())}, "on": {"n": int(L.up.sum()), "r": r2(L[L.up].r.mean())}, "quietAny": {"n": int(L.quiet.sum()), "r": r2(L[L.quiet].r.mean())},
            "quiet": {"n": len(q), "r": r2(q.r.mean()), "win": round(float(w.mean() * 100)), "won": one_in(w.mean()), "bigN": round(float((q.r >= 10).mean() * 20)), "big": one_in((q.r >= 10).mean()),
                      "holdWeeks": round(float(q[q.r >= 10].hold.median()) / 5), "holdSessions": int(q[w].hold.median()), "rest": r2(s[max(1, len(s) // 10):].mean()),
                      "otherYearsR": r2(other.r.mean()), "otherYearsN": len(other), "losingYears": ", ".join(map(str, lose)), "yearsWithTrades": len(g), "longestLosingRun": streak(q.r),
                      "top": ", ".join(f"{t.sym} +{t.r:.0f}R" for t in top.itertuples()), "years": [[y, r2(g.mean()[y]) if y in g.groups else None, int(g.size().get(y, 0))] for y in ys]},
            "heavy": {"n": len(hv), "r": r2(hv.r.mean()), "rNoTop5": r2(np.sort(hv.r.to_numpy())[:-5].mean()), "big": one_in((hv.r >= 10).mean())},
            "off": {"n": len(off), "r": r2(off.r.mean())}, "list": {"n": len(U), "r": r2(U.r.mean())}}


def breakout(E, U):
    """PURE. RESTED_BO: E = the breakout trades (r, year, sym, up), U = the undercut entry on the same names (r)."""
    s = E.groupby("sym").r.sum().idxmax()
    other = E[~E.year.isin(BIG_YEARS)]
    off = E[~E.up]
    return {"n": len(E), "r": r2(E.r.mean()), "win": round(float((E.r > 0).mean() * 100)), "noTop": s, "rNoTop": r2(E[E.sym != s].r.mean()), "pullback": r2(U.r.mean()), "pullbackN": len(U),
            "otherYearsR": r2(other.r.mean()), "otherYearsN": len(other), "offN": len(off), "offR": r2(off.r.mean())}


def main(arm, out):
    P = install(arm, "pub")
    import analyze_momentum_rank_triage as tri
    d = Path(out) / f"rest_{arm}"
    U = tri.uar(pd.read_pickle(d / "triage_trades.pkl"))
    U = U[U.in_rs20 & U.r_s50.notna()].assign(r=lambda x: x.r_s50)
    T = pd.read_pickle(d / "rl_trades.pkl")
    L = T[(T.rank_rs <= 20) & T.r_s50.notna()].assign(r=lambda x: x.r_s50, hold=lambda x: x.hold_s50, quiet=lambda x: x.vdu_add <= .8, up=lambda x: x.qqq_s200 >= 1).sort_values(["date", "sym"])
    H = history(U, L)
    q = L[L.quiet & L.up]
    F = {k: P["F"][k] for k in ("open", "high", "low", "close")}
    i, c = F["close"].index.get_indexer(q.date), F["close"].columns.get_indexer(q.sym)
    X = {k: v.to_numpy() for k, v in F.items()}
    en = X["close"][i, c]
    sp = en * (1 - q.stop_pct.to_numpy() / 100)
    b = stop_over_high(en, sp, (en - sp) / q.stop_atr.to_numpy(), q.r.to_numpy(), X["high"][i, c], X["open"][i + 1, c], X["high"][i + 1, c])
    ok = np.isfinite(b)
    H["entry"] = {"close": r2(L.r.mean()), "open": r2(L.r_open.mean()), "over": {"n": int(ok.sum()), "r": r2(b[ok].mean()), "closeR": r2(q.r[ok].mean())}, "never": {"n": int((~ok).sum()), "r": r2(q.r[~ok].mean()), "win": round(float((q.r[~ok] > 0).mean() * 100))}}
    J = {"RESTED_HISTORY": H}
    if (d / "entries.pkl").exists():
        J["RESTED_BO"] = breakout(*entries(pd.read_pickle(d / "entries.pkl"), L))
    (Path(out) / f"rested_{arm}.json").write_text(json.dumps(J, indent=1) + "\n")
    print(json.dumps(J, indent=1))


def early(out):
    """The arm's trades of 2008 to 2017 only (its price file runs on to June 2018): {quiet | heavy | list: r, n}."""
    import analyze_momentum_rank_triage as tri
    d = Path(out) / "rest_dated_early"
    U, T = tri.uar(pd.read_pickle(d / "triage_trades.pkl")), pd.read_pickle(d / "rl_trades.pkl")
    f = lambda x: {"r": r2(x.r_s50.mean()), "n": len(x)}  # noqa: E731
    old = lambda x: x[x.r_s50.notna() & (pd.DatetimeIndex(x.date).year < 2018)]  # noqa: E731
    L = old(T[T.rank_rs <= 20])
    J = {"quiet": f(L[(L.vdu_add <= .8) & (L.qqq_s200 >= 1)]), "heavy": f(L[~(L.vdu_add <= .8)]), "list": f(old(U[U.in_rs20]))}
    (Path(out) / "rested_dated_early.json").write_text(json.dumps(J, indent=1) + "\n")
    print(J)


def entries(E, L):
    """The study's app card (its row 145): top 10 by RS, 9 and 21EMA rising, a buy stop over the prior day's high, stop that day's low, 50-day exit; and the undercuts of the same names."""
    import analyze_rested_leg_entries as rl
    up10 = lambda d: d[(d.rank_rs <= 10) & (d.e9_up > 0) & (d.e21_up > 0)]  # noqa: E731
    b, u = up10(rl.cell(E, "hi1_a1", "pdl", "s50", None)), up10(rl.cell(E, "uar", "dl", "s50", 1.0))
    return b.assign(r=b.R, up=b.qqq_on > 0), u.assign(r=u.R)


if __name__ == "__main__":
    early(sys.argv[2]) if sys.argv[1] == "early" else main(*sys.argv[1:3])
