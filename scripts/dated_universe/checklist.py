"""checklist.py — the six Top RS checks and their account on companies as they were (CHECKS-DATED; ours).
The Lab's own builder (scripts/lab_trades.py: list, checks, entries, 50-day exit) and the entry-proofs account (scripts/entry_proofs/account.py: 25% most in one
stock, no margin, 5% open risk, one position a stock), both unchanged. Only prices and members come from patch.py: each evening's $1B+ companies, renamed ones once.
Arm "today" is the check on the method: today's radar names on the same prices should land near the published +1.44R vs -0.06R and 20.8% a year.
Rerun (~3 min, 5 GB): python3 scripts/dated_universe/checklist.py dated|today pub|early|first [TRADES.pkl to keep the trades]      EL = the dated panel folder
       then: python3 scripts/dated_universe/checklist.py app      writes the app's three constants
Writes knowledge/dated_universe/checklist.json under the arm and window; `app` and `app_account` are what the app shows (tests/test_dated_checklist.py holds them equal)."""
import json
import os
import re
import sys
import types
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from patch import ROOT, install

OUT = Path(os.environ.get("CHECKLIST_OUT", ROOT / "knowledge" / "dated_universe" / "checklist.json"))
PATHS, SPLIT = 150, 2022
TO = {"pub": "2026-12-31", "early": "2017-12-31", "first": "2007-12-31"}        # the last entry; exits may run to the window's end
FROM = {"pub": "2018-01-02", "early": "2008-01-02", "first": "2003-01-02"}
r2 = lambda x: round(float(x), 2)  # noqa: E731
r1 = lambda x: round(float(x), 1)  # noqa: E731


def held_flat(F: dict) -> dict:
    """PURE. A company that stopped trading (bought out, delisted) stays at its last close with no volume, so its trades end there instead of dropping out."""
    last = F["close"].ffill()
    gone = F["close"].isna() & last.notna()
    return {k: x.mask(gone, 0. if k == "volume" else last) for k, x in F.items()}


def ladder(T: pd.DataFrame) -> dict:
    """PURE. The app's TOP_RS_CHECKS_HISTORY from the trades (pts = checks met of 6, r, year), plus the checks the study quotes."""
    m = T.pts >= 5
    hi, lo = T[m], T[~m]
    a, b = hi.groupby("year").r.mean(), lo.groupby("year").r.mean()
    w, best = hi.r > 0, np.sort(hi.r.to_numpy())
    y = lambda d, k: r2(d[k].r.mean()) if k.any() else None  # noqa: E731
    app = {"hi": {"n": len(hi), "r": r2(hi.r.mean()), "win": round(w.mean() * 100), "avgWin": r1(hi.r[w].mean()), "avgLoss": r1(-hi.r[~w].mean()), "r22": y(hi, hi.year >= SPLIT),
                  "noBest3": r2(best[:-3].mean()), "no2020": y(hi, hi.year != 2020)},
           "lo": {"n": len(lo), "r": r2(lo.r.mean()), "r22": y(lo, lo.year >= SPLIT), "no2020": y(lo, lo.year != 2020)},
           "yearsBetter": int((a > b).sum()), "years": len(a), "losingYears": ", ".join(map(str, a[a < 0].index))}
    return {"app": app, "count": {int(k): [len(g), r2(g.r.mean()), y(g, g.year != 2020)] for k, g in T.groupby("pts")},
            "by_year": [[int(k), r2(a[k]), r2(b.get(k, np.nan)), int((hi.year == k).sum())] for k in a.index], "noBest10": r2(best[:-10].mean())}


def account(T, C, dates, d0):
    """The published account on trades T; C = closes, sessions x names, T.cj = the column."""
    sys.path.insert(0, str(ROOT / "scripts" / "entry_proofs"))
    from numba import njit
    core = types.ModuleType("core")
    core.__dict__.update(np=np, pd=pd, njit=njit, W=None, dates=dates.values.astype("datetime64[D]"), C=np.ascontiguousarray(C.T))
    sys.modules["core"] = core
    import account as ac
    s22 = int(dates.searchsorted(pd.Timestamp(f"{SPLIT}-01-01")))
    ac.D0, ac.S22 = d0, (s22 if s22 < len(dates) else (d0 + len(dates)) // 2) - d0        # the halves: at 2022, or the middle of an older window
    X = pd.DataFrame({"k": T.j, "j": T.cj, "entry": T.entry, "stop": T.stop, "atr": T.atr, "xi": T.xi, "xpx": T.xpx, "why": np.where(T.why == 3, "open", "x"), "pts": T.pts})
    rules = {"rule": np.where(X.pts >= 5, .005, .001), "flat": np.full(len(X), .005)}
    rng = np.random.default_rng(7)
    res = {k: [] for k in (*rules, "only")}
    for _ in range(PATHS):
        keep = rng.random(len(X)) < .8
        o = np.lexsort((rng.random(len(X)), X.k.to_numpy()))
        for k, risk in rules.items():
            res[k].append(ac.go(X.iloc[o], risk[o], use=keep[o]))
        res["only"].append(ac.go(X.iloc[o], rules["flat"][o], use=keep[o] & (X.pts.to_numpy()[o] >= 5)))
    return {k: pd.DataFrame(v) for k, v in res.items()}, ac.cs


def to_app(J: dict, html: str) -> str:
    """PURE. docs/index.html with the three constants of the dated run."""
    d, e = J["dated_pub"], J["dated_early"]["app"]
    for name, v in (("TOP_RS_CHECKS_HISTORY", d["app"]), ("TOP_RS_CHECKS_ACCOUNT", d["app_account"]), ("TOP_RS_CHECKS_EARLY", {"hi": e["hi"]["r"], "n": e["hi"]["n"], "lo": e["lo"]["r"]})):
        html, n = re.subn(rf"const {name} = \{{.*?\}};\n", lambda _: f"const {name} = {json.dumps(v, separators=(',', ':'))};\n", html, flags=re.S)  # noqa: B023
        assert n == 1, name
    return html


def main(arm, window, keep=None):
    P = install(arm, window)
    import lab_trades as lt
    from theme_radar import load_baskets
    F, ix = held_flat(P["F"]), P["ix"]
    lt.build(load_baskets()["industry"], F, ix["SPY"], ix["QQQ"].ffill())
    T = lt.trade_table(2)
    dates = F["close"].index
    d0 = int(dates.searchsorted(pd.Timestamp(FROM[window])))
    T = T[(T.rk1 <= 30) & T.r.notna() & (T.j >= d0) & (T.j < dates.searchsorted(pd.Timestamp(TO[window]), "right"))].reset_index(drop=True)
    G = lt.G
    at = pd.Series(range(len(G["cols"])), index=G["cols"])
    c, k = at[T.sym].to_numpy(), T.j.to_numpy()
    T["year"], T["cj"], T["entry"], T["stop"], T["atr"] = dates.year.to_numpy()[k], c, G["F"]["close"][k, c], G["F"]["low"][k, c], G["A"][k - 1, c]
    T["xi"], T["xpx"] = k + T.hold.to_numpy(int), T.r * (T.entry + .02 * T.atr - T.stop) + T.entry + .04 * T.atr
    if keep:
        T.assign(date=dates[k]).to_pickle(keep)
    R, cs = account(T, F["close"].to_numpy(), dates, d0)
    q = cs(ix["QQQ"].close.ffill().to_numpy()[d0:])
    med = lambda n, x: float(R[n][x].median())  # noqa: E731
    out = ladder(T)
    out["app_account"] = {"cagr": [r1(med("rule", "CAGR")), r1(med("flat", "CAGR")), r1(q[0])], "dd": [round(med("rule", "DD")), round(med("flat", "DD")), round(q[1])],
                          "beat": r2((R["rule"].MAR > R["flat"].MAR).mean()), "paths": PATHS}
    out["only56"] = {"cagr": r1(med("only", "CAGR")), "dd": round(med("only", "DD")), "halves": [r1(med("only", "C1")), r1(med("only", "C2"))]}
    out["best"] = [[r.sym, int(r.year), r1(r.r)] for r in T[T.pts >= 5].nlargest(5, "r").itertuples()]
    J = json.loads(OUT.read_text()) if OUT.exists() else {}
    J[f"{arm}_{window}"] = out
    OUT.write_text(json.dumps(J, indent=1, sort_keys=True) + "\n")
    print(json.dumps(out))


if __name__ == "__main__":
    if sys.argv[1] == "app":
        page = ROOT / "docs" / "index.html"
        page.write_text(to_app(json.loads(OUT.read_text()), page.read_text()))
    else:
        main(*sys.argv[1:4])
