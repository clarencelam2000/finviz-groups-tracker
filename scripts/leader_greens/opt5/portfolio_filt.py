"""portfolio_filt.py — same sim as portfolio_opt5.py, with a stop-width filter (ours): take a trade only when its
stop is at most MAXS ATR under the fill. Also reports the realised-only drawdown.
portfolio_opt5.py — account-level sim of the best entry x stop x exit combos (option 5). All choices OURS except the
risk per trade: 0.5% of account at most (owner rule: "less than 0.5%... never 1%").

Rules (ours): start $100k, risk 0.5% of yesterday's marked-to-market equity per trade, equal risk; shares = risk / (fill -
stop + slippage); a position is capped at POS_CAP of equity (so a 0.1-ATR stop cannot become a 300% position); gross
exposure <= 100% of equity (no margin); at most MAX_OPEN open trades; one open trade per ticker; when more signals than
slots, best RS score first (rank at the prior close). Fills, stops and exits as in the event table (slippage included).
Reported: CAGR, max drawdown (daily, marked to market), worst month, trades/month, avg open trades, days full,
realised R per trade measured against the full 0.5% risk ("account R": below the event R when the position cap binds).
Rerun: python3 -I /mnt/project-files/leader-greens/opt5/portfolio_opt5.py
"""
import sys

sys.path.insert(0, "/mnt/project-files/leader-greens/code")
from pathlib import Path

import numpy as np
import pandas as pd

import lg_core as g

OUT = Path("/mnt/project-files/leader-greens/opt5")
RISK = 0.005
COMBOS = [  # (label, entry, variant, list, max stop ATR)
    ("U&R prior low (p), owner stop <=0.5 ATR, 50SMA", "URPDLp", "st_01atr_daylow_x_s50", "top30", 0.5),
    ("U&R prior low (p), owner stop <=0.5 ATR, hold 60", "URPDLp", "st_01atr_daylow_x_t60", "top30", 0.5),
    ("U&R prior low (p), owner stop <=0.35 ATR, 50SMA", "URPDLp", "st_01atr_daylow_x_s50", "top30", 0.35),
    ("U&R prior low (pS worst), owner stop <=0.5 ATR, 50SMA", "URPDLpS", "st_01atr_daylow_x_s50", "top30", 0.5),
    ("U&R 21EMA (p), owner stop <=0.5 ATR, 50SMA", "UR21p", "st_01atr_daylow_x_s50", "top30", 0.5),
    ("PDH break, owner stop <=0.5 ATR, 50SMA", "PDH", "st_01atr_daylow_x_s50", "top30", 0.5),
    ("Control: any close, owner stop <=0.5 ATR, 50SMA", "ANY", "st_01atr_daylow_x_s50", "top30", 0.5),
]


def stop_of(v):
    for s in g.STOPS:
        if v.startswith(s + "_"):
            return s


def run(E, C, dates, entry, variant, lst, max_open, pos_cap, maxs=99):
    sub = E[(E.entry == entry) & E[lst] & np.isfinite(E["R_" + variant])].copy()
    sub = sub[sub["stopatr_" + stop_of(variant)] <= maxs]
    if lst == "rs90":
        sub = sub.sort_values("rs_prev", ascending=False)
    sub = sub.sort_values(["t", "rank_prev"], kind="stable")
    st = stop_of(variant)
    a = sub.atr.to_numpy(float)
    risk_ps = sub["stopatr_" + st].to_numpy(float) * a + 2 * g.SLIP_ATR * a
    sub["risk_ps"] = risk_ps
    sub["exit_t"] = sub.t + sub["hold_" + variant].astype(int)
    by_t = {t: grp for t, grp in sub.groupby("t")}
    n = C.shape[0]
    eq_real = 100000.0
    open_ = []  # dicts
    eq_curve = np.full(n, np.nan)
    real_curve = np.full(n, np.nan)
    trades = []
    t0 = int(sub.t.min())
    prev_eq = eq_real
    full_days = 0
    capped = 0
    n_in = 0
    open_counts = []
    for k in range(t0, n):
        # new entries (filled during day k)
        if k in by_t:
            held = {o["j"] for o in open_}
            gross = sum(o["sh"] * o["fill"] for o in open_)
            for r in by_t[k].itertuples():
                if len(open_) >= max_open:
                    break
                if r.j in held:
                    continue
                sh = RISK * prev_eq / r.risk_ps
                capped += sh * r.fill > pos_cap * prev_eq
                n_in += 1
                sh = min(sh, pos_cap * prev_eq / r.fill)
                if gross + sh * r.fill > prev_eq:
                    continue
                o = dict(j=r.j, sh=sh, fill=r.fill, R=getattr(r, "R_" + variant), risk_ps=r.risk_ps, exit_t=r.exit_t, t=k)
                open_.append(o)
                held.add(r.j)
                gross += sh * r.fill
        # exits at day k
        keep = []
        for o in open_:
            if o["exit_t"] <= k:
                pnl = o["sh"] * o["R"] * o["risk_ps"]
                eq_real += pnl
                trades.append((o["t"], k, o["R"], pnl, pnl / (RISK * prev_eq)))
            else:
                keep.append(o)
        open_ = keep
        mtm = sum(o["sh"] * (C[k, o["j"]] - o["fill"]) for o in open_ if np.isfinite(C[k, o["j"]]))
        eq = eq_real + mtm
        eq_curve[k] = eq
        real_curve[k] = eq_real
        prev_eq = eq
        open_counts.append(len(open_))
        full_days += len(open_) >= max_open
    s = pd.Series(eq_curve, index=dates).dropna()
    yrs = (s.index[-1] - s.index[0]).days / 365.25
    cagr = (s.iloc[-1] / s.iloc[0]) ** (1 / yrs) - 1
    dd = (s / s.cummax() - 1).min()
    rc = pd.Series(real_curve, index=dates).dropna()
    dd_real = (rc / rc.cummax() - 1).min()
    mon = s.resample("ME").last().pct_change().dropna()
    T = pd.DataFrame(trades, columns=["t", "x", "R", "pnl", "acctR"])
    yr = s.resample("YE").last().pct_change()
    yr.iloc[0] = s.resample("YE").last().iloc[0] / s.iloc[0] - 1
    return dict(trades=len(T), trades_per_month=len(T) / (yrs * 12), cagr=cagr * 100, max_dd=dd * 100, max_dd_realised=dd_real * 100, worst_month=mon.min() * 100,
                best_month=mon.max() * 100, months_pos=(mon > 0).mean(), mar=cagr / abs(dd) if dd < 0 else np.nan,
                avg_open=np.mean(open_counts), cap_bind_share=capped / max(n_in, 1), days_full=full_days / max(len(open_counts), 1),
                event_R_mean=T.R.mean(), acct_R_mean=T.acctR.mean(), win=(T.R > 0).mean(),
                years_pos=int((yr > 0).sum()), years=len(yr), final_x=s.iloc[-1] / s.iloc[0],
                **{f"y{d.year}": v * 100 for d, v in yr.items()})


def main():
    E = pd.read_parquet(OUT / "events.parquet")
    D = g.load()
    C = D["C"].to_numpy(float)
    dates = D["C"].index
    rows = []
    for lab, ent, var, lst, mx in COMBOS:
        for mo in (10, 20):
            for pc in (0.20, 0.50):
                r = run(E, C, dates, ent, var, lst, mo, pc, mx)
                r.update(combo=lab, entry=ent, variant=var, list=lst, max_open=mo, pos_cap=pc, max_stop_atr=mx)
                rows.append(r)
                print(lab, mo, pc, {k: round(r[k], 2) for k in ("trades", "cagr", "max_dd", "worst_month", "acct_R_mean", "event_R_mean", "cap_bind_share", "max_dd_realised")}, flush=True)
    P = pd.DataFrame(rows)
    P.to_csv(OUT / "portfolio_filt.csv", index=False)


if __name__ == "__main__":
    main()
