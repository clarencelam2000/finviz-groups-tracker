"""sim_portfolio.py — account sim of the leader-break U&R entries (leader-greens next/portfolio, 2026-12-24).

Trades: for every 15% leader break (opt1/events_15b.parquet), the first E5 fill within 40 sessions: a dip under the
prior day's low that trades back to it (L < prior low and H >= prior low), filled at the prior low ("p" fill, as in
code/addon_opt1_fills.py); stop 0.1 ATR under the fill day's low (OWNER rule); exits: 50SMA close (main), 60-session time
exit, 3-ATR chandelier on closes (ours). Built by ../score/build_states.py -> ../score/trades_e5_15.parquet.

Account rules. OWNER: risk less than 0.5% of account per trade, at most, never 1% -> 0.5% is the cap; 0.25% and 0.4% run too.
Everything else is OURS: start $100k on 2018-01-02, to 2026-12-18; risk sized on the prior close's equity; slippage
0.02 ATR a side (buy +0.02 ATR, sell -0.02 ATR); position value <= 25% of equity; gross exposure <= 100% (no margin;
200% margin variant, 6%/yr interest on borrowed cash); open-risk cap 5% of equity (3% / 8% variants) where open risk =
sum of the initial risk ($ from fill to stop) of open positions ("init", main) or the brief's literal reading,
mark-to-market distance from the prior close to the stop ("mtm", variant); a trade that would break a cap is trimmed to
fit and skipped if what fits is < 1% of equity in value or < 0.05% in risk; one position per ticker; same-day signals
ranked by green-flag count then RS on the prior close. Capacity is checked against positions open at the start of the
day (exits on the day free capacity the next day). Uninvested cash earns nothing. Marked to market at every close.
Known flatterers: survivorship (today's names only); the entry day cannot stop out on daily bars and the stop is placed
from the full day's low (the study's review found this daily read ~15-30% above an hourly walk); and SHARES ARE SIZED ON
THAT STOP, which is known only at the fill day's close (review, 2026-12-24): sized on an entry-knowable width the 0.5%
accounts keep a small part of their CAGR (../sizing/review_checks.py, knowledge/leader-next-2026-12.md § 1).
One position per ticker (ours) differs from how the owner trades (he adds on re-triggers, rule 6); the signals it skips
are counted as skipped_already_held.
Review fix (2026-12-24): after an open-risk trim, today's open risk now counts the trimmed risk (it counted the untrimmed);
all 55 published rows are unchanged by it.
Rerun: python3 -I sim_portfolio.py   (needs ../score/trades_e5_15.parquet; ../score/score_at_break.parquet optional)
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/portfolio/sim_portfolio.py ...`;
data is read from and written to $LG_ROOT/next/portfolio/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big
scratch files under $LG_SCRATCH, default /home/claude). Short `python3 -I X.py` lines above name the same script. Full
order and inputs: knowledge/leader-next-2026-12.md § Rerun.
"""
import os as _os
from pathlib import Path as _Path
# Paths (repo copy, 2026-12-24): data lives under LG_ROOT (default: the session folder); code is imported from the
# repo (scripts/leader_greens = the session's code/; this folder = the study's own scripts). Scratch = big local files.
LG = _Path(_os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
SCRATCH = _Path(_os.environ.get("LG_SCRATCH", "/home/claude"))
_HERE = _Path(__file__).resolve().parent
CODE = _HERE.parents[1]  # repo scripts/leader_greens
REPO = CODE.parents[1]
import json
import sys
from pathlib import Path

sys.path.insert(0, str(CODE))
import numpy as np
import pandas as pd

import lg_core as g
g.PANEL = LG / "panel"; sys.path.append(str(REPO / "scripts"))  # repo copy: follow LG_ROOT

HERE = Path(f"{LG}/next/portfolio")
OUTP = Path(_os.environ.get("PORTFOLIO_OUT", str(HERE)))  # outputs (default: next/portfolio/)
SC = Path(f"{LG}/next/score")
O1 = g.PANEL.parent / "opt1"
SLIP = g.SLIP_ATR


def run(T, C, dates, risk=0.005, exit_="s50", gross=1.0, heat=0.05, heat_mode="init", pos_cap=0.25, start="2018-01-02",
        margin_rate=0.06):
    d0 = int(np.searchsorted(dates, np.datetime64(start)))
    T = T[(T.k >= d0)].copy()
    T = T.sort_values(["k", "rank1", "rank2"], ascending=[True, False, False])
    by_day = {k: grp for k, grp in T.groupby("k")}
    cash = 100000.0
    eq_prev = cash
    pos = {}  # j -> dict
    n = len(dates)
    curve, taken, skipped, trimmed, closed, dup = [], 0, 0, 0, [], 0
    for d in range(d0, n):
        # entries (capacity vs positions open at the start of the day, marked at the prior close)
        if d in by_day:
            gross_now = sum(p["sh"] * C[d - 1, j] for j, p in pos.items())
            if heat_mode == "init":
                heat_now = sum(p["risk_d"] for p in pos.values())
            else:
                heat_now = sum(p["sh"] * max(0.0, C[d - 1, j] - p["stop"]) for j, p in pos.items())
            for tr in by_day[d].itertuples(index=False):
                j = int(tr.j)
                if j in pos:
                    dup += 1
                    continue
                a = tr.atr
                buy = tr.entry + SLIP * a
                rps = buy - (tr.stop - SLIP * a)
                if not (rps > 0 and np.isfinite(rps)):
                    continue
                sh = risk * eq_prev / rps
                cut = False
                if sh * buy > pos_cap * eq_prev:
                    sh = pos_cap * eq_prev / buy  # 25% value cap (ours): not counted as a capacity trim
                room_v = gross * eq_prev - gross_now
                if sh * buy > room_v:
                    sh, cut = max(0.0, room_v) / buy, True
                room_r = heat * eq_prev - heat_now
                r_new = sh * rps if heat_mode == "init" else sh * max(0.0, C[d - 1, j] - tr.stop)
                if r_new > room_r:
                    f = max(0.0, room_r) / r_new if r_new > 0 else 0
                    sh, cut = sh * f, True
                    r_new = r_new * f  # review fix 2026-12-24: count the trimmed risk in today's open risk (was the untrimmed)
                if sh * buy < 0.01 * eq_prev or sh * rps < 0.0005 * eq_prev:
                    skipped += 1
                    continue
                taken += 1
                trimmed += int(cut)
                cash -= sh * buy
                xi, xpx = int(getattr(tr, f"xi_{exit_}")), float(getattr(tr, f"xpx_{exit_}"))
                pos[j] = dict(sh=sh, buy=buy, stop=tr.stop, risk_d=sh * rps, xi=xi, xpx=xpx, a=a, k=d,
                              ticker=tr.ticker, why=getattr(tr, f"why_{exit_}"), risk_frac=sh * rps / eq_prev)
                gross_now += sh * buy
                heat_now += r_new
        # exits
        for j in [j for j, p in pos.items() if p["xi"] == d]:
            p = pos.pop(j)
            if p["why"] == "open":
                pos[j] = p  # still open at the data's end: keep marking
                p["xi"] = -1
                continue
            sell = p["xpx"] - SLIP * p["a"]
            cash += p["sh"] * sell
            closed.append(dict(ticker=p["ticker"], k=p["k"], xi=d, pnl=p["sh"] * (sell - p["buy"]),
                               R=(sell - p["buy"]) / ((p["buy"] - p["stop"]) + SLIP * p["a"]), risk_frac=p["risk_frac"],
                               why=p["why"]))
        if cash < 0:
            cash -= -cash * margin_rate / 252
        mv = sum(p["sh"] * C[d, j] for j, p in pos.items())
        eq = cash + mv
        heat_init = sum(p["risk_d"] for p in pos.values()) / eq
        heat_mtm = sum(p["sh"] * max(0.0, C[d, j] - p["stop"]) for j, p in pos.items()) / eq
        curve.append((dates[d], eq, mv / eq, heat_init, heat_mtm, len(pos)))
        eq_prev = eq
    for j, p in pos.items():  # open at the end
        closed.append(dict(ticker=p["ticker"], k=p["k"], xi=n - 1, pnl=p["sh"] * (C[n - 1, j] - SLIP * p["a"] - p["buy"]),
                           R=np.nan, risk_frac=p["risk_frac"], open=True, why="open"))
    cv = pd.DataFrame(curve, columns=["date", "equity", "exposure", "open_risk_init", "open_risk_mtm", "n_pos"]).set_index("date")
    return cv, pd.DataFrame(closed), dict(taken=taken, skipped=skipped, trimmed=trimmed, dup=dup)


def stats(cv, tr, cnt):
    e = cv.equity
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    cagr = (e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1
    dd = e / e.cummax() - 1
    r = e.pct_change().dropna()
    m = e.resample("ME").last().pct_change().dropna()
    yr = e.resample("YE").last()
    yr = pd.concat([pd.Series([e.iloc[0]], index=[e.index[0]]), yr]).pct_change().dropna()
    pnl = tr.sort_values("xi").pnl.to_numpy() if len(tr) else np.array([])
    streak = best = 0
    for x in pnl:
        streak = streak + 1 if x <= 0 else 0
        best = max(best, streak)
    tot = pnl.sum() if len(pnl) else np.nan
    srt = np.sort(pnl)[::-1]
    down = r[r < 0]
    return dict(final_equity=round(e.iloc[-1]), CAGR=cagr, maxDD=dd.min(), worst_month=m.min(), pct_months_pos=(m > 0).mean(),
                sharpe=r.mean() / r.std() * np.sqrt(252), sortino=r.mean() / down.std() * np.sqrt(252) if len(down) else np.nan,
                worst_losing_streak_trades=best, trades_taken=cnt["taken"], skipped_capacity=cnt["skipped"], skipped_already_held=cnt["dup"],
                trimmed_capacity=cnt["trimmed"], avg_exposure=cv.exposure.mean(), max_exposure=cv.exposure.max(),
                avg_open_risk_init=cv.open_risk_init.mean(), max_open_risk_init=cv.open_risk_init.max(),
                avg_open_risk_mtm=cv.open_risk_mtm.mean(), avg_pos=cv.n_pos.mean(), max_pos=int(cv.n_pos.max()),
                total_pnl=tot, top5_share=srt[:5].sum() / tot if tot else np.nan, top10_share=srt[:10].sum() / tot if tot else np.nan,
                gain_ex_top10=(tot - srt[:10].sum()), win_rate=(pnl > 0).mean() if len(pnl) else np.nan,
                avg_risk_taken=tr.risk_frac.mean() if len(tr) else np.nan,
                by_year={str(k.year): round(v, 4) for k, v in yr.items()})


def main():
    F = g.load()
    Cdf = F["C"]
    C = Cdf.to_numpy(float)
    dates = Cdf.index.values
    T = pd.read_parquet(SC / "trades_e5_15.parquet")
    E = pd.read_parquet(O1 / "events_15b.parquet")
    gr = ((E.d_s200_pct > 10).astype(int) + (E.ret126 >= 30) + (E.vol_ratio < 2) + (E.g_peer_med_rs >= 75)).to_numpy()
    T["greens4"] = gr[T.ev.to_numpy()]
    T["rank1"] = T["greens4"]
    T["rank2"] = T["rs_prev"]
    sets = {"all_breaks": T, "greens3plus": T[T.greens4 >= 3], "greens4": T[T.greens4 == 4]}
    sp = SC / "score_at_break.parquet"
    if sp.exists():
        S = pd.read_parquet(sp)  # columns ev, score: Task A's leader-health score at the break
        T2 = T.merge(S[["ev", "score"]], on="ev", how="left")
        T2["rank1"] = T2["score"]
        sets["LH3"] = T2[T2["score"] == 3]
        sets["LH2plus"] = T2[T2["score"] >= 2]
    # QQQ buy and hold
    qq = Cdf["QQQ"].loc["2018-01-02":]
    qcv = pd.DataFrame(dict(equity=qq / qq.iloc[0] * 1e5))  # noqa: F841 (repo lint; kept as run)
    qyrs = (qq.index[-1] - qq.index[0]).days / 365.25
    res = {"QQQ_buy_hold": dict(CAGR=(qq.iloc[-1] / qq.iloc[0]) ** (1 / qyrs) - 1, maxDD=(qq / qq.cummax() - 1).min(),
                                worst_month=qq.resample("ME").last().pct_change().min(),
                                sharpe=qq.pct_change().mean() / qq.pct_change().std() * np.sqrt(252))}
    runs = []
    for nm in sets:
        runs.append((nm, {}))
    base_set = "greens3plus"
    for kw in (dict(risk=0.0025), dict(risk=0.004), dict(exit_="t60"), dict(exit_="tr3"), dict(gross=2.0),
               dict(heat=0.03), dict(heat=0.08), dict(heat_mode="mtm"), dict(heat_mode="mtm", heat=0.08), dict(pos_cap=0.10)):
        for nm in ("all_breaks", base_set, "greens4") + (("LH3", "LH2plus") if "LH3" in sets else ()):
            runs.append((nm, kw))
    rows = []
    OUTP.mkdir(parents=True, exist_ok=True)
    (OUTP / "curves").mkdir(exist_ok=True)
    for nm, kw in runs:
        tag = nm + ("" if not kw else "__" + "_".join(f"{k}{v}" for k, v in kw.items()))
        cv, tr, cnt = run(sets[nm], C, dates, **kw)
        s = stats(cv, tr, cnt)
        s.update(variant=tag, set=nm, **{k: str(v) for k, v in kw.items()})
        rows.append(s)
        cv.to_csv(OUTP / "curves" / f"equity_{tag}.csv")
        tr.to_csv(OUTP / "curves" / f"trades_{tag}.csv", index=False)
        print(tag, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items() if k not in ("by_year",)}, flush=True)
    out = pd.DataFrame(rows)
    out.drop(columns=["by_year"]).to_csv(OUTP / "portfolio_results.csv", index=False)
    json.dump(dict(results=rows, benchmark=res), open(OUTP / "portfolio_results.json", "w"), indent=1, default=float)
    print(res)


if __name__ == "__main__":
    main()
