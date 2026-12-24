"""portfolio_opt4.py — 0.5%-risk portfolio sim (owner: risks less than 0.5% of account per trade) for option 4 rules.
Ours: each trade risks 0.5% of current equity (realized), position size = 0.5% / stop distance (% of price); take trades in
date order while gross exposure (sum of open position sizes) stays <= 100% of equity; one trade per episode per rule.
Entry = trigger close (E0), owner stop 0.1 ATR under the trigger day's low, exit = close below the 50SMA (main read), plus
the 8% stop / 50SMA exit. P&L booked at exit. Writes tables/portfolio.csv.
Rerun: cd /mnt/project-files/leader-greens/opt4 && python3 -I portfolio_opt4.py
"""
import numpy as np
import pandas as pd

OUT = "/mnt/project-files/leader-greens/opt4/"
RISK = 0.005


def sim(d, rcol, stop_pct):
    d = d.dropna(subset=[rcol]).sort_values("t")
    eq, open_ = 1.0, []
    taken = skipped = 0
    curve = []
    for e in d.itertuples():
        t = e.t
        still = []
        for (xt, size, r, risk_amt) in open_:
            if xt <= t:
                eq += r * risk_amt
            else:
                still.append((xt, size, r, risk_amt))
        open_ = still
        sp = getattr(e, stop_pct)
        if not np.isfinite(sp) or sp <= 0:
            continue
        size = RISK / sp
        if sum(s for _, s, _, _ in open_) + size > 1.0:
            skipped += 1
            continue
        hold = getattr(e, "hold")
        open_.append((t + max(int(hold), 1), size, getattr(e, rcol), RISK * eq))
        taken += 1
        curve.append((t, eq))
    for (xt, size, r, risk_amt) in open_:
        eq += r * risk_amt
    c = pd.Series([v for _, v in curve] + [eq])
    mdd = float((c / c.cummax() - 1).min())
    return dict(taken=taken, skipped=skipped, final_equity=eq, mult=eq, max_dd_realized=mdd)


def main():
    df = pd.read_parquet(OUT + "events.parquet")
    df["date"] = pd.to_datetime(df.date)
    years = (df.date.max() - df.date.min()).days / 365.25
    df["stop_pct_main"] = df.E0_stop_atr_main * df.atrp / 100
    df["stop_pct_8"] = 0.08
    df["hold"] = df.E0_hold_main.fillna(5)
    rules = {
        "Trs80 strict d35": (df.trig == "Trs80") & (df.ex_leader == 1) & (df.ep_depth >= 35),
        "T200 strict d35": (df.trig == "T200") & (df.ex_leader == 1) & (df.ep_depth >= 35),
        "Thalf strict d35": (df.trig == "Thalf") & (df.ex_leader == 1) & (df.ep_depth >= 35),
        "Trs80 never d35": (df.trig == "Trs80") & (df.ex_broad == 0) & (df.ep_depth >= 35),
        "T200 never d35": (df.trig == "T200") & (df.ex_broad == 0) & (df.ep_depth >= 35),
        "first of T200/Trs80/Thalf strict d35 QQQ>200": df.trig.isin(["T200", "Trs80", "Thalf"]) & (df.ex_leader == 1)
        & (df.ep_depth >= 35) & (df.qqq_d200 > 0),
    }
    rows = []
    for name, m in rules.items():
        d = df[m].sort_values("t").drop_duplicates(["j", "pk_i", "attempt"]) if name.startswith("first") else df[m]
        for rcol, sp in (("E0_R_st_01atr_daylow_x_s50", "stop_pct_main"), ("E0_R_st_8pct_x_s50", "stop_pct_8")):
            dd = d.copy()
            if rcol == "E0_R_st_8pct_x_s50":
                dd["hold"] = dd.hold  # holding time of the main read used as a proxy (ours; the 8% variant holds longer)
            x = sim(dd, rcol, sp)
            x.update(rule=name, rcol=rcol, n_events=len(d), cagr=x["mult"] ** (1 / years) - 1,
                     sum_R=float(d[rcol].sum()), R_per_year=float(d[rcol].sum() / years))
            rows.append(x)
    t = pd.DataFrame(rows)
    t.to_csv(OUT + "tables/portfolio.csv", index=False)
    pd.set_option("display.width", 250)
    print(t.round(3).to_string())


if __name__ == "__main__":
    main()
