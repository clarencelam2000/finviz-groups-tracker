"""review_checks.py — the checks a fresh review of PR #722 asked for on the account and sizing studies (leader-greens
next/sizing, 2026-12-24). Everything here is OURS (definitions, splits, cut points); the 0.5% risk cap and the 0.1 ATR
stop are the owner's.

1. FILL ORDER (look-ahead in stop-width sizing). E5 fills on any day whose range spans the prior low (L[k] < L[k-1] and
   H[k] >= L[k-1]), filled at the prior low; the stop is 0.1 ATR under that day's FULL low. Daily bars don't show whether
   the low came before or after the fill. Split: open < prior low (the day opened under the prior low, so the fill is a
   reclaim and at least the open's part of the undercut came before it) vs open >= prior low (the day opened at or above
   the prior low: the fill is the first touch on the way down and the whole undercut, so the stop width, came after it).
   Trade level: R by stop-width bucket in each group. Account: the stop-width rule (<= 0.7 ATR 0.5%, wider 0.1%) on the
   open<prior-low fills only, and on every fill with a LIVE-KNOWABLE width: prior low - (min(open, prior low) - 0.1 ATR).
2. ENTRY-KNOWABLE SHARE SIZING. Every account sizes shares on the real (hindsight) stop width. Rerun flat 0.5% with
   shares sized on a planned width known at the fill (fixed 0.5 ATR; fixed 1.0 ATR; max(0.5 ATR, live-knowable width));
   the trade still exits at its real stop, so realised risk can pass 0.5% (reported).
3. OWNER-QUESTION PATTERNS (from existing runs where possible): account by tape (QQQ over / under its 200SMA at the prior
   close) and the best-5-months share; dose curves of stop width, breadth and the Lab checklist from results_all.csv; his
   exact variant, a 3-tier 0.2 / 0.3 / 0.5% map, for stop width, breadth and the checklist; exit-reason mix and hold times
   of the 3+ green 0.5% account (from ../portfolio/sim_portfolio.py's trades).

Rerun (from the repo root, after prep_sizing.py and portfolio/sim_portfolio.py):
  python3 -I scripts/leader_greens/next/sizing/review_checks.py      (~1 min)
Writes $LG_ROOT/next/sizing/review/*.csv and prints review.md to stdout (saved as review/review.md).
"""
import os as _os
from pathlib import Path as _Path

LG = _Path(_os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
_HERE = _Path(__file__).resolve().parent
CODE = _HERE.parents[1]  # repo scripts/leader_greens
if not (CODE / "lg_core.py").exists():  # the channel copy (next/<study>/) imports from $LG_ROOT/code
    CODE = CODE / "code"
REPO = CODE.parents[1]
import sys

sys.path.insert(0, str(CODE))
sys.path.insert(0, str(_HERE))
sys.path.insert(0, str(_HERE.parent / "portfolio"))
import numpy as np
import pandas as pd

import lg_core as g
g.PANEL = LG / "panel"
import sim_portfolio as P  # noqa: E402
import sizing_lib as S  # noqa: E402

HERE = LG / "next" / "sizing"
OUT = HERE / "review"
H1 = ("2018-01-01", "2021-12-31")
H2 = ("2022-01-01", "2026-12-31")
FLATS = (0.001, 0.0015, 0.002, 0.0025, 0.003, 0.0035, 0.004, 0.0045, 0.005)
LINES = []


def say(s=""):
    LINES.append(s)
    print(s, flush=True)


def f(x, d=2):
    return "" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:.{d}f}"


def pc(x, d=1):
    return "" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x * 100:.{d}f}%"


def load_set(name, O):
    X = pd.read_parquet(HERE / f"trades_{name}.parquet")
    if name.startswith("brk"):
        X["rank1"], X["rank2"] = X.greens4, X.rs_prev
        X["open"] = O[X.k.to_numpy(), X.j.to_numpy()]
        X["open_below"] = X.open < X.entry  # entry = the prior day's low
        X["w_live"] = (X.entry - np.minimum(X.open, X.entry)) / X.atr + g.STOP_BUF_ATR
        X["w_live_floor05"] = np.maximum(X.w_live, 0.5)
    else:
        X["rank1"], X["rank2"] = -X.rk1, X.rs_prev
    return X


def acct(X, C, dates, lo, hi, tier, size_w_col=None, trim=False):
    Y = X.copy()
    Y["tier"] = tier
    cv, tr, cnt, _ = S.run(Y, C, dates, lo=lo, hi=hi, size_w_col=size_w_col, trim_at_close=trim)
    st = S.curve_stats(cv.equity)
    h1, h2 = S.curve_stats(cv.equity.loc[H1[0]:H1[1]]), S.curve_stats(cv.equity.loc[H2[0]:H2[1]])
    out = dict(CAGR=st["CAGR"], maxDD=st["maxDD"], MAR=st["MAR"], sharpe=st["sharpe"], h1_MAR=h1.get("MAR"),
               h2_MAR=h2.get("MAR"), taken=cnt["taken"], skipped=cnt["skipped"], dup=cnt["dup"],
               avg_asked=(lo + np.clip(np.nan_to_num(tier, nan=0.5), 0, 1) * (hi - lo))[X.k.to_numpy() >= 0].mean())
    c = tr[~tr.open]
    if len(c):
        out.update(avg_asked=c.asked.mean(), real_risk_mean=c.risk_true.mean(), real_risk_p95=c.risk_true.quantile(0.95),
                   real_risk_gt05=(c.risk_true > 0.0051).mean(), real_risk_gt1=(c.risk_true > 0.0101).mean(),
                   real_risk_max=c.risk_true.max())
    return out, cv, tr


def frontier(X, C, dates):
    F = []
    for r in FLATS:
        o, _, _ = acct(X, C, dates, r, r, np.ones(len(X)))
        F.append((r, o))
    return F


def matched(F, risk, col):
    return float(np.interp(risk, [a for a, _ in F], [o[col] if o[col] is not None else np.nan for _, o in F]))


def row_line(label, o, F=None):
    m = ""
    if F is not None:
        mm, mh = matched(F, o["avg_asked"], "MAR"), matched(F, o["avg_asked"], "h2_MAR")
        m = f" | {f(o['MAR'] - mm)} / {f(o['h2_MAR'] - mh)}"
        o["vs_matched_MAR"], o["vs_matched_h2_MAR"] = o["MAR"] - mm, o["h2_MAR"] - mh
    return (f"| {label} | {pc(o['CAGR'])} | {pc(o['maxDD'], 0)} | {f(o['MAR'])} | {f(o['h1_MAR'])} / {f(o['h2_MAR'])} | "
            f"{pc(o['avg_asked'], 2)}{m} | {o['taken']} |")


def bucket(w):
    return pd.cut(w, [0, 0.3, 0.5, 0.7, 99], labels=["<=0.3", "0.3-0.5", "0.5-0.7", ">0.7"])


def part1(sets, C, dates, rows):
    say("## 1. Fill order and the stop-width rule\n")
    say("E5 fills on any day whose range spans the prior low; the order of the low and the fill isn't visible on daily "
        "bars. Open < prior low: the day opened under it, so the fill is a reclaim and the open's part of the undercut came "
        "first. Open >= prior low: the fill is the first touch on the way down; the whole undercut (the stop width) came "
        "after it.\n")
    for name in ("brk_all", "brk_g3"):
        X = sets[name]
        X["wb"] = bucket(X.stop_atr)
        X["half"] = np.where(X.year <= 2021, "2017-21", "2022-26")
        say(f"### {name}: trade-level R by stop-width bucket (all years; owner stop, 50SMA exit)\n")
        say("| group | n | mean R | <=0.3 ATR | 0.3-0.5 | 0.5-0.7 | >0.7 | <=0.7 vs >0.7 | halves <=0.7 vs >0.7 (2017-21; 2022-26) |")
        say("|---|---|---|---|---|---|---|---|---|")
        for gname, Y in (("open < prior low", X[X.open_below]), ("open >= prior low", X[~X.open_below]), ("all", X)):
            b = Y.groupby("wb", observed=False).R.agg(["mean", "size"])
            t, w = Y[Y.stop_atr <= 0.7], Y[Y.stop_atr > 0.7]
            hv = []
            for h in ("2017-21", "2022-26"):
                hv.append(f"{f(t[t.half == h].R.mean())} vs {f(w[w.half == h].R.mean())}")
            cells = " | ".join(f"{f(b.loc[k, 'mean'])} ({int(b.loc[k, 'size'])})" for k in b.index)
            say(f"| {gname} | {len(Y)} | {f(Y.R.mean())} | {cells} | {f(t.R.mean())} ({len(t)}) vs {f(w.R.mean())} ({len(w)}) | "
                f"{'; '.join(hv)} |")
            for k in b.index:
                rows.append(dict(check="fill_order_trades", set=name, group=gname, bucket=str(k), n=int(b.loc[k, "size"]),
                                 mean_R=b.loc[k, "mean"]))
        Y = X[X.open_below]
        Y = Y.assign(lb=bucket(Y.w_live))
        b = Y.groupby("lb", observed=False).R.agg(["mean", "size"])
        say("\nOpen < prior low only, by the LIVE-KNOWABLE width (prior low - open + 0.1 ATR): " +
            "; ".join(f"{k} {f(b.loc[k, 'mean'])}R ({int(b.loc[k, 'size'])})" for k in b.index) +
            f". Share of fills that opened under the prior low: {pc(X.open_below.mean(), 0)}.\n")
    say("### Account: the stop-width rule (<= 0.7 ATR -> 0.5%, wider -> 0.1%) on honest inputs\n")
    say("| run | CAGR | max DD | MAR | MAR 2018-21 / 2022-26 | avg risk asked | vs matched flat (all / 2022-26) | taken |")
    say("|---|---|---|---|---|---|---|---|")
    for name in ("brk_all", "brk_g3"):
        X = sets[name]
        F = frontier(X, C, dates)
        o, _, _ = acct(X, C, dates, 0.005, 0.005, np.ones(len(X)))
        say(row_line(f"{name}: flat 0.5%", o))
        rows.append(dict(check="fill_order_acct", run=f"{name} flat 0.5%", **o))
        for f02 in (0.002, 0.001):
            o, _, _ = acct(X, C, dates, f02, f02, np.ones(len(X)))
            say(row_line(f"{name}: flat {f02 * 100:.1f}%", o))
        o, _, _ = acct(X, C, dates, 0.001, 0.005, (X.stop_atr <= 0.7).astype(float).to_numpy())
        say(row_line(f"{name}: rule on the full-day width (as published)", o, F))
        rows.append(dict(check="fill_order_acct", run=f"{name} rule hindsight width", **o))
        o, _, _ = acct(X, C, dates, 0.001, 0.005, (X.w_live <= 0.7).astype(float).to_numpy())
        say(row_line(f"{name}: rule on the live-knowable width (prior low - min(open, prior low) + 0.1 ATR)", o, F))
        rows.append(dict(check="fill_order_acct", run=f"{name} rule live-knowable width", **o))
        Y = X[X.open_below].copy()
        FY = frontier(Y, C, dates)
        o, _, _ = acct(Y, C, dates, 0.005, 0.005, np.ones(len(Y)))
        say(row_line(f"{name}, open < prior low fills only: flat 0.5%", o))
        rows.append(dict(check="fill_order_acct", run=f"{name} open<PL flat 0.5%", **o))
        o, _, _ = acct(Y, C, dates, 0.001, 0.005, (Y.stop_atr <= 0.7).astype(float).to_numpy())
        say(row_line(f"{name}, open < prior low fills only: rule on the full-day width", o, FY))
        rows.append(dict(check="fill_order_acct", run=f"{name} open<PL rule hindsight width", **o))
        o, _, _ = acct(Y, C, dates, 0.001, 0.005, (Y.w_live <= 0.7).astype(float).to_numpy())
        say(row_line(f"{name}, open < prior low fills only: rule on the live-knowable width", o, FY))
        rows.append(dict(check="fill_order_acct", run=f"{name} open<PL rule live-knowable width", **o))
    say("")


def part2(sets, C, dates, rows):
    say("## 2. Flat 0.5% accounts with shares sized on an entry-knowable width\n")
    say("The trade still exits at its real stop (0.1 ATR under the fill day's full low), so realised risk can pass 0.5%. "
        "The trimmed rows size at the fill on the planned width, then at the fill day's close (its low, so the stop, now "
        "known) sell any shares above 0.5% risk at that close; they never add.\n")
    say("| list | shares sized on | CAGR | max DD | MAR | Sharpe | taken | realised risk mean / p95 / max | trades > 0.5% / > 1% |")
    say("|---|---|---|---|---|---|---|---|---|")
    for name in ("brk_all", "brk_g3"):
        X = sets[name].copy()
        X["w05"], X["w10"], X["w025"] = 0.5, 1.0, 0.25
        for lab, col, trim in (("real stop (as published)", None, False), ("fixed 0.5 ATR", "w05", False),
                               ("fixed 1.0 ATR", "w10", False), ("max(0.5 ATR, live-knowable width)", "w_live_floor05", False),
                               ("fixed 0.5 ATR, trimmed to 0.5% at the fill day's close", "w05", True),
                               ("fixed 0.25 ATR, trimmed to 0.5% at the fill day's close", "w025", True)):
            o, _, _ = acct(X, C, dates, 0.005, 0.005, np.ones(len(X)), size_w_col=col, trim=trim)
            say(f"| {name} | {lab} | {pc(o['CAGR'])} | {pc(o['maxDD'], 0)} | {f(o['MAR'])} | {f(o['sharpe'])} | {o['taken']} | "
                f"{pc(o['real_risk_mean'], 2)} / {pc(o['real_risk_p95'], 2)} / {pc(o['real_risk_max'], 1)} | "
                f"{pc(o['real_risk_gt05'], 0)} / {pc(o['real_risk_gt1'], 0)} |")
            rows.append(dict(check="knowable_share_sizing", set=name, sized_on=lab, **o))
    say("")


def part3(sets, C, dates, rows, Cdf):
    say("## 3. Owner-question patterns\n")
    # --- tape and best-5-months share, from the published main accounts (../portfolio)
    T = pd.read_parquet(LG / "next" / "score" / "trades_e5_15.parquet")
    E = pd.read_parquet(LG / "opt1" / "events_15b.parquet")
    gr = ((E.d_s200_pct > 10).astype(int) + (E.ret126 >= 30) + (E.vol_ratio < 2) + (E.g_peer_med_rs >= 75)).to_numpy()
    T["greens4"] = gr[T.ev.to_numpy()]
    T["rank1"], T["rank2"] = T.greens4, T.rs_prev
    q = Cdf["QQQ"]
    up = (q > q.rolling(200).mean()).shift(1)
    say("### Account by tape (QQQ over / under its 200SMA at the prior close) and the best 5 months\n")
    say("| account | days up tape | ann. return up tape / down tape | QQQ up / down | best 5 months' share of the log gain | CAGR without the best 5 months |")
    say("|---|---|---|---|---|---|")
    accts = {}
    for nm, Y in (("all breaks 0.5%", T), ("3+ greens 0.5%", T[T.greens4 >= 3])):
        cv, tr, cnt = P.run(Y, C, dates)
        accts[nm] = (cv, tr, cnt, Y)
        r = np.log(cv.equity).diff().dropna()
        u = up.reindex(r.index).astype(bool)
        qr = np.log(q).diff().reindex(r.index)
        m = np.log(cv.equity.resample("ME").last()).diff().dropna()
        m = pd.concat([pd.Series([np.log(cv.equity.resample("ME").last().iloc[0] / 1e5)], index=[m.index[0] - pd.offsets.MonthEnd()]), m])
        tot = m.sum()
        b5 = m.nlargest(5).sum()
        yrs = (cv.index[-1] - cv.index[0]).days / 365.25
        ex = np.exp((tot - b5) / yrs) - 1
        say(f"| {nm} | {pc(u.mean(), 0)} | {pc(np.exp(r[u].mean() * 252) - 1)} / {pc(np.exp(r[~u].mean() * 252) - 1)} | "
            f"{pc(np.exp(qr[u].mean() * 252) - 1)} / {pc(np.exp(qr[~u].mean() * 252) - 1)} | {pc(b5 / tot, 0)} | {pc(ex)} |")
        rows.append(dict(check="tape", account=nm, share_up=u.mean(), ann_up=np.exp(r[u].mean() * 252) - 1,
                         ann_down=np.exp(r[~u].mean() * 252) - 1, best5_share=b5 / tot, cagr_ex_best5=ex))
    # --- exit mix and holds, 3+ greens account
    cv, tr, cnt, Y = accts["3+ greens 0.5%"]
    tr = tr.copy()
    tr["hold"] = tr.xi - tr.k
    say("\n### Exit reasons and hold times, 3+ greens 0.5% account (50SMA exit)\n")
    say("| exit | trades | share | mean hold (sessions) | median hold | win rate | share of $ P&L |")
    say("|---|---|---|---|---|---|---|")
    tot = tr.pnl.sum()
    for why, Z in tr.groupby("why"):
        say(f"| {why} | {len(Z)} | {pc(len(Z) / len(tr), 0)} | {f(Z.hold.mean(), 0)} | {f(Z.hold.median(), 0)} | "
            f"{pc((Z.pnl > 0).mean(), 0)} | {pc(Z.pnl.sum() / tot, 0)} |")
        rows.append(dict(check="exit_mix", why=why, n=len(Z), hold_mean=Z.hold.mean(), hold_median=Z.hold.median(),
                         win=(Z.pnl > 0).mean(), pnl_share=Z.pnl.sum() / tot))
    w, lz = tr[tr.pnl > 0], tr[tr.pnl <= 0]
    say(f"\nWinners: {len(w)}, mean hold {f(w.hold.mean(), 0)} sessions (median {f(w.hold.median(), 0)}); losers: {len(lz)}, "
        f"mean hold {f(lz.hold.mean(), 0)} (median {f(lz.hold.median(), 0)}). Same-day losses (stop the session after the fill): "
        f"{pc((tr.hold <= 1).mean(), 0)} of trades. 50SMA exits on the session after the fill (the stock already closed under "
        f"its 50SMA): {pc((tr[tr.why == 'ma'].hold <= 1).mean(), 0)} of them. Hold p90 {f(tr.hold.quantile(0.9), 0)} sessions; "
        f"the 10 best trades by $ held {f(tr.nlargest(10, 'pnl').hold.mean(), 0)} sessions on average "
        f"(min {f(tr.nlargest(10, 'pnl').hold.min(), 0)}).\n")
    # --- signals vs taken / skipped / already held
    say("### Signals vs trades (0.5% main accounts)\n")
    say("| account | signals from 2018 | taken | skipped for capacity | skipped, ticker already held | not sized (bad stop) |")
    say("|---|---|---|---|---|---|")
    d0 = int(np.searchsorted(dates, np.datetime64("2018-01-02")))
    for nm, (cv, tr, cnt, Y) in accts.items():
        n = int((Y.k >= d0).sum())
        say(f"| {nm} | {n} | {cnt['taken']} | {cnt['skipped']} | {cnt['dup']} | {n - cnt['taken'] - cnt['skipped'] - cnt['dup']} |")
    lab = sets["lab30"]
    o, _, _ = acct(lab, C, dates, 0.005, 0.005, np.ones(len(lab)))
    n = int((lab.k >= d0).sum())
    say(f"| Lab Top 30 0.5% | {n} | {o['taken']} | {o['skipped']} | {o['dup']} | {n - o['taken'] - o['skipped'] - o['dup']} |")
    say("")
    # --- dose curves from the published 855 runs
    A = pd.read_csv(HERE / "results_all.csv")
    say("### Dose curves (published runs, results_all.csv; '+' = more risk when the fact holds)\n")
    say("| list | rule | setting | dir | floor | CAGR | MAR | MAR 2018-21 / 2022-26 | vs matched flat (all / 2022-26) |")
    say("|---|---|---|---|---|---|---|---|---|")
    for s, rule in (("brk_all", "stop_width"), ("brk_g3", "stop_width"), ("lab30", "stop_width"), ("brk_all", "leaders_above50"),
                    ("brk_g3", "leaders_above50"), ("lab30", "leaders_above50"), ("lab30", "lab_checklist")):
        Z = A[(A.set == s) & (A.rule == rule)].sort_values(["direction", "map", "setting"])
        for _, r in Z.iterrows():
            say(f"| {s} | {rule} | {r.setting} | {r.direction} | {r['map']} | {pc(r.CAGR)} | {f(r.MAR)} | {f(r.h1_MAR)} / {f(r.h2_MAR)} | "
                f"{f(r.MAR - r.flat_matched_MAR)} / {f(r.h2_MAR - r.flat_matched_h2_MAR)} |")
    say("")
    # --- the owner's exact variant: 0.2 / 0.3 / 0.5%
    say("### His variant: a 3-tier 0.2 / 0.3 / 0.5% map (cut points ours, set after seeing the dose curves: in-sample)\n")
    say("| run | CAGR | max DD | MAR | MAR 2018-21 / 2022-26 | avg risk asked | vs matched flat (all / 2022-26) | taken |")
    say("|---|---|---|---|---|---|---|---|")

    def t3(hi_mask, mid_mask):
        return np.where(hi_mask, 1.0, np.where(mid_mask, 1 / 3, 0.0))
    for name in ("brk_all", "brk_g3", "lab30"):
        X = sets[name]
        F = frontier(X, C, dates)
        o, _, _ = acct(X, C, dates, 0.005, 0.005, np.ones(len(X)))
        say(row_line(f"{name}: flat 0.5%", o))
        runs = [("stop width <= 0.3 ATR 0.5%, <= 0.7 0.3%, wider 0.2% (full-day width)",
                 t3(X.stop_atr <= 0.3, X.stop_atr <= 0.7))]
        if name != "lab30":
            runs.append(("same on the live-knowable width", t3(X.w_live <= 0.3, X.w_live <= 0.7)))
        runs += [("leaders above 50SMA >= 65% 0.5%, 50-65% 0.3%, < 50% 0.2%", t3(X.lead_above50 >= 65, X.lead_above50 >= 50)),
                 ("same, inverted (weak breadth 0.5%)", t3(X.lead_above50 < 50, X.lead_above50 < 65))]
        if name == "lab30":
            runs.append(("checklist 6/6 0.5%, 5/6 0.3%, <= 4 0.2%", t3(X.pts >= 6, X.pts == 5)))
        for lab_, tier in runs:
            o, _, _ = acct(X, C, dates, 0.002, 0.005, tier)
            say(row_line(f"{name}: {lab_}", o, F))
            rows.append(dict(check="owner_3tier", set=name, run=lab_, **o))
    say("")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    Fr = g.load()
    Cdf = Fr["C"]
    C = Cdf.to_numpy(float)
    O = Fr["O"].to_numpy(float)
    dates = Cdf.index.values
    sets = {n: load_set(n, O) for n in ("brk_all", "brk_g3", "lab30")}
    rows = []
    say("# Review checks on the account and sizing studies (PR #722, 2026-12-24)\n")
    part1(sets, C, dates, rows)
    part2(sets, C, dates, rows)
    part3(sets, C, dates, rows, Cdf)
    pd.DataFrame(rows).to_csv(OUT / "review_checks.csv", index=False)
    (OUT / "review.md").write_text("\n".join(LINES) + "\n")


if __name__ == "__main__":
    main()
