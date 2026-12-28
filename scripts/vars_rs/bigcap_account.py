"""bigcap_account.py (VARS-BIGCAP-ACCOUNT, 2026-12-28): does the big-company VARS days edge make money as an ACCOUNT, not only as a sort?
Every list, slice size, stop, exit and cutoff here is OURS. The owner's own rules used: under 0.5% of the account at risk a trade; no
50% single positions (gap risk; we report the largest position each account ever held).

Lists (read at the close, bought at the next open; dated $1B+ panel with delisted names, scripts/early_leaders_hold/):
  floor       the company was worth $5B+ (or $10B+) THAT day, by dated share counts x split-adjusted close
  lead        liquid (as core.py) and RS 90+ that night
  VARS days   days_126 x 126: of the last 126 sessions, on how many the stock's move in its own ATRs beat SPY's in SPY's ATRs (variants.py)
  top third   VARS days in the top third among that night's lead names above the floor (the cut in followups.py, row "RS 90+, $10B+ floor")
Account ("QQQ base + slices"): the whole account sits in QQQ (dividends in); each new name gets a slice of `w` of the account, paid for by
selling QQQ at the open, up to `k` names. A position is sold at the next open when its exit rule fires at a close, or intraday at a stop
`stop` under the entry (filled at the open when the open is already under it). Sale money goes back into QQQ at the close.
Costs: 15 bp a side on stocks, 2 bp a side on QQQ. Prices with dividends (TR factor). A name that stops trading is sold at its last close.
Risk per trade = w x stop: 2.5% slice x 20% stop = 0.5% (OWNER's cap). Gaps through a stop can lose more; `over055` counts trades that lost
more than 0.55% of the account.
Rerun (after the VARS study's build_outcomes.py and finalists.py, see knowledge/vars-rs-2026-12.md):
  EL=/tmp/el VOUT=/tmp/vars python3 -I bigcap_account.py        (~2 min) -> $VOUT/bigcap_accounts.csv, bigcap_years.csv, bigcap_trades.csv
  EL=/tmp/el VOUT=/tmp/vars python3 -I bigcap_account.py sweep  (~3 min) -> $VOUT/bigcap_sweep.csv  (neighbours of the sleeve's settings)
Check figure: 'QQQ alone' CAGR 2003-26 prints 15.4 (with dividends)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from core import *  # noqa: F403
import variants as V

COST, QCOST = 0.0015, 0.0002


@njit(cache=True)
def run(O, H, L, C, q_o, q_c, rf, base_q, elig, key, exitm, last, a0, a1, w, k, stop, cap, step, minhold, seed):
    """daily account. elig/exitm/key are read at the close of i-1 and acted on at the open of i.
    seed >= 0: pick at random among eligible names instead of by key (luck runs)."""
    if seed >= 0:
        np.random.seed(seed)
    t, m = C.shape
    sh = np.zeros(m)
    held = np.zeros(m, np.bool_)
    ent_i = np.zeros(m, np.int64)
    ent_v = np.zeros(m)
    ent_e = np.zeros(m)
    stp = np.zeros(m)
    qs = 1.0 / q_c[a0 - 1] if base_q else 0.0
    cash = 0.0 if base_q else 1.0
    E = np.ones(a1 - a0)
    X = np.zeros(a1 - a0)
    NH = np.zeros(a1 - a0)
    MX = np.zeros(a1 - a0)
    log = np.zeros((200000, 7))
    nl = 0
    turn = 0.0
    for i in range(a0, a1):
        # value at the open
        vo = cash + qs * q_o[i]
        for j in range(m):
            if held[j]:
                px = O[i, j] if (i <= last[j] and O[i, j] > 0) else C[min(i - 1, last[j]), j]
                vo += sh[j] * px
        # exits decided last night (or the name stopped trading)
        for j in range(m):
            if not held[j]:
                continue
            gone = i > last[j]
            if gone or (exitm[i - 1, j] and i - ent_i[j] >= minhold):
                px = C[last[j], j] if gone else (O[i, j] if O[i, j] > 0 else C[i - 1, j])
                v = sh[j] * px * (1 - COST)
                cash += v
                turn += v / vo
                log[nl, 0] = j; log[nl, 1] = ent_i[j]; log[nl, 2] = i; log[nl, 3] = v / ent_v[j] - 1; log[nl, 4] = (v - ent_v[j]) / ent_e[j]; log[nl, 5] = 1; log[nl, 6] = q_o[i] / q_o[ent_i[j]] - 1
                nl += 1
                held[j] = False
                sh[j] = 0.0
        # buys
        if (i - a0) % step == 0:
            nh = 0
            for j in range(m):
                if held[j]:
                    nh += 1
            room = k - nh
            if room > 0:
                cand = np.empty(m, np.int64)
                sc = np.empty(m)
                nc = 0
                for j in range(m):
                    if (not held[j]) and elig[i - 1, j] and i <= last[j] and O[i, j] > 0 and np.isfinite(key[i - 1, j]):
                        cand[nc] = j
                        sc[nc] = np.random.random() if seed >= 0 else -key[i - 1, j]
                        nc += 1
                o = np.argsort(sc[:nc])
                for z in range(min(room, nc)):
                    j = cand[o[z]]
                    amt = w * vo
                    avail = cash + qs * q_o[i] * (1 - QCOST) if base_q else cash
                    if avail < amt * 0.5:
                        break
                    amt = min(amt, avail)
                    if base_q:
                        need = amt - cash
                        if need > 0:
                            qs -= need / (q_o[i] * (1 - QCOST))
                            cash += need
                    cash -= amt
                    sh[j] = amt * (1 - COST) / O[i, j]
                    held[j] = True
                    ent_i[j] = i
                    ent_v[j] = amt
                    ent_e[j] = vo
                    stp[j] = O[i, j] * (1 - stop) if stop > 0 else -1.0
                    turn += amt / vo
        # stops inside the day
        for j in range(m):
            if held[j] and stop > 0 and i <= last[j] and L[i, j] > 0 and L[i, j] <= stp[j]:
                px = min(O[i, j], stp[j]) if (i > ent_i[j] and O[i, j] > 0) else stp[j]
                v = sh[j] * px * (1 - COST)
                cash += v
                turn += v / vo
                log[nl, 0] = j; log[nl, 1] = ent_i[j]; log[nl, 2] = i; log[nl, 3] = v / ent_v[j] - 1; log[nl, 4] = (v - ent_v[j]) / ent_e[j]; log[nl, 5] = 2; log[nl, 6] = q_c[i] / q_o[ent_i[j]] - 1
                nl += 1
                held[j] = False
                sh[j] = 0.0
        # close: idle money back into QQQ (or earns the T-bill rate)
        if base_q and cash > 0:
            qs += cash * (1 - QCOST) / q_c[i]
            cash = 0.0
        elif not base_q:
            cash *= 1 + rf[i] / 252
        v = cash + qs * q_c[i]
        ps = 0.0
        mx = 0.0
        nh = 0
        for j in range(m):
            if held[j]:
                pv = sh[j] * C[min(i, last[j]), j]
                ps += pv
                v += pv
                nh += 1
        for j in range(m):
            if held[j]:
                f = sh[j] * C[min(i, last[j]), j] / v
                if f > mx:
                    mx = f
                # trim a position that grew past the cap back to the cap at the close (0 = never)
                if cap > 0 and f > cap:
                    cut = (f - cap) * v / C[min(i, last[j]), j]
                    sh[j] -= cut
                    got = cut * C[min(i, last[j]), j] * (1 - COST)
                    if base_q:
                        qs += got * (1 - QCOST) / q_c[i]
                    else:
                        cash += got
                    turn += got / v
                    log[nl, 0] = j; log[nl, 1] = ent_i[j]; log[nl, 2] = i; log[nl, 3] = 0; log[nl, 4] = 0; log[nl, 5] = 3
                    nl += 1
        E[i - a0] = v
        X[i - a0] = ps / v
        NH[i - a0] = nh
        MX[i - a0] = mx
    return E, X, NH, MX, log[:nl], turn


def stats(e, d, qe=None):
    r = np.r_[0, e[1:] / e[:-1] - 1]
    y = d.year.to_numpy()

    def cg(mask):
        rr = r[mask]
        return (np.prod(1 + rr) ** (252 / max(mask.sum(), 1)) - 1) * 100

    eq = np.cumprod(1 + r)
    dd = (eq / np.maximum.accumulate(eq) - 1).min() * 100
    o = dict(cagr=cg(y > 0), dd=dd, mar=cg(y > 0) / -dd, sharpe=r.mean() / r.std() * 252 ** .5)
    for a, b in ((2003, 2012), (2013, 2017), (2018, 2021), (2022, 2026), (2003, 2014), (2015, 2026)):
        o[f"{a}-{str(b)[2:]}"] = cg((y >= a) & (y <= b))
    o["no2020"] = cg(y != 2020)
    o["2003-23"] = cg(y <= 2023)
    o["2024-26"] = cg(y >= 2024)
    o["2015-23"] = cg((y >= 2015) & (y <= 2023))
    o["2018-26"] = cg(y >= 2018)
    if qe is not None:
        qr = np.r_[0, qe[1:] / qe[:-1] - 1]
        ya = pd.DataFrame(dict(y=y, a=r, q=qr)).groupby("y").agg(lambda s: np.prod(1 + s) - 1)
        o["yrs_ahead"] = f"{int((ya.a > ya.q).sum())}/{len(ya)}"
        o["excess"] = o["cagr"] - cg_q(qe, y)
    return o


def cg_q(qe, y):
    r = np.r_[0, qe[1:] / qe[:-1] - 1]
    return (np.prod(1 + r) ** (252 / len(r)) - 1) * 100


if __name__ == "__main__":
    F = np.asarray(raw("TR"), np.float64)
    C0 = np.asarray(raw("C"), np.float64)
    last = np.array([np.max(np.where(np.isfinite(C0[:, j]))[0], initial=-1) for j in range(N)], np.int64)
    C = pd.DataFrame(C0 * F).ffill().to_numpy()
    O = np.where(np.isfinite(raw("O")), np.asarray(raw("O"), np.float64) * F, C)
    H = np.where(np.isfinite(raw("H")), np.asarray(raw("H"), np.float64) * F, C)
    L = np.where(np.isfinite(raw("L")), np.asarray(raw("L"), np.float64) * F, C)
    O, H, L, C = (np.nan_to_num(x, nan=0.0) for x in (O, H, L, C))
    qj = IX["QQQ"]
    q_o, q_c = O[:, qj].copy(), C[:, qj].copy()
    M = pd.read_pickle(EL / "wide_meta.pkl")
    rf = pd.Series(M["rf"], index=M["dates"]).reindex(dates).ffill().fillna(0).to_numpy()
    rf = np.where(rf > .5, rf / 100, rf)
    liq, RS = np.asarray(feat("liq")), np.asarray(feat("RS"))
    days = np.asarray(V.get("days_126")) * 126
    cs = close()
    mcap = np.asarray(raw("SHR")) * cs / 1e9
    a0, a1 = t0, T
    D = dates[a0:a1]
    qe = q_c[a0:a1]
    bench = np.isin(np.array(names), ["SPY", "QQQ", "IWM"])
    lead = liq & (RS >= 90) & ~bench[None, :]

    def third(mask, s=days):
        """rank of VARS days among the names in mask that night (0-1), any number of names (as followups.py)"""
        return pd.DataFrame(np.where(mask, s, np.nan)).rank(axis=1, pct=True).to_numpy()

    rows, logs, curves = [], {}, {"QQQ alone": qe / qe[0]}
    rows.append(dict(account="QQQ alone", floor="-", **stats(qe, D)))
    spe = C[a0:a1, IX["SPY"]]
    rows.append(dict(account="SPY alone", floor="-", **stats(spe, D, qe)))

    def go(label, floor, elig, key, exitm, w=.025, k=40, stop=.20, cap=0., step=1, minhold=0, base_q=True, seed=-1, keep=True):
        e, x, nh, mx, lg, tu = run(O, H, L, C, q_o, q_c, rf, base_q, elig, key.astype(np.float64), exitm, last, a0, a1, w, k, stop, cap, step, minhold, seed)
        s = stats(e, D, qe)
        tr = lg[lg[:, 5] < 3]
        s.update(trades=len(tr), trades_yr=len(tr) / (len(D) / 252), turnover=tu / (len(D) / 252) * 100, in_stocks=x.mean() * 100, names=nh.mean(),
                 biggest=mx.max() * 100, win=(tr[:, 3] > 0).mean() * 100 if len(tr) else np.nan, avg_trade=tr[:, 3].mean() * 100 if len(tr) else np.nan,
                 over055=(tr[:, 4] < -0.0055).mean() * 100 if len(tr) else np.nan, worst_trade_acct=tr[:, 4].min() * 100 if len(tr) else np.nan,
                 med_hold=np.median(tr[:, 2] - tr[:, 1]) if len(tr) else np.nan,
                 trade_vs_qqq=(tr[:, 3] - tr[:, 6]).mean() * 100 if len(tr) else np.nan, risk_per_trade=w * stop * 100 if stop > 0 else w * 100)
        if keep:
            rows.append(dict(account=label, floor=floor, w=w, k=k, stop=stop, **s))
            logs[(label, floor)] = lg
            curves[f"{label} | {floor}"] = e
            print(f"{floor:>5} {label:<58} {s['cagr']:6.1f} dd {s['dd']:6.1f} mar {s['mar']:.2f} vsQQQ {s['excess']:+5.1f} yrs {s['yrs_ahead']} "
                  f"tr-q {s['trade_vs_qqq']:+5.1f} no2020 {s['no2020']:5.1f} 03-14 {s['2003-14']:5.1f} 15-26 {s['2015-26']:5.1f} in {s['in_stocks']:4.0f}% n {s['names']:4.1f} big {s['biggest']:4.0f}% >0.55% {s['over055']:4.1f}", flush=True)
        return s, e

    print("QQQ alone", stats(qe, D))
    ex_rs80 = ~(RS >= 80)                            # left the leaders
    ex_v60 = ~(days >= 60)                           # VARS days under 60 of 126 (the red flag line)
    ex_s50 = np.asarray(cs < np.asarray(w("s50")))   # close under the 50-day
    never = np.zeros_like(liq)
    qup = q_c > pd.Series(q_c).rolling(200).mean().to_numpy()
    if len(sys.argv) > 1 and sys.argv[1] == "sweep":
        # neighbours of the sleeve's settings: exit lines and sleeve size, one notch either side (all OURS)
        out = []
        for fl in (5, 10):
            big = lead & (mcap >= fl)
            r9 = third(big)
            for cut in (0.5, 2 / 3, 0.8):
                top = big & (r9 > cut)
                for vx in (55, 60, 64):
                    for rx in (70, 80, 85):
                        for kk in (6, 8, 10, 12, 16):
                            s_, _ = go("sweep", f"${fl}B+", top, days, ~(RS >= rx) | ~(days >= vx), k=kk, keep=False)
                            out.append(dict(floor=fl, top_cut=round(cut, 2), vars_exit=vx, rs_exit=rx, k=kk, **{x: s_[x] for x in ("cagr", "dd", "mar", "excess", "yrs_ahead", "2003-14", "2015-26", "2003-23", "2024-26", "no2020", "trade_vs_qqq")}))
        S = pd.DataFrame(out)
        S.to_csv(VOUT / "bigcap_sweep.csv", index=False)
        print(S.groupby(["floor"]).excess.describe().round(2).to_string())
        print(S.groupby(["floor", "top_cut"]).excess.median().round(2).to_string())
        print(S.groupby(["floor", "k"]).excess.median().round(2).to_string())
        print(S.groupby(["floor", "vars_exit"]).excess.median().round(2).to_string())
        print(S.groupby(["floor", "rs_exit"]).excess.median().round(2).to_string())
        print("share of settings ahead of QQQ", (S.excess > 0).mean().round(2), "both halves ahead", ((S["2003-14"] > 13.22) & (S["2015-26"] > 17.95)).mean().round(2),
              "ahead 2003-23", (S["2003-23"] > 15.04).mean().round(2), "median 2003-23", S["2003-23"].median().round(2))
        sys.exit()
    for fl in (5, 10):
        big = lead & (mcap >= fl)
        r9 = third(big)
        top = big & (r9 > 2 / 3)
        low = big & (r9 <= 1 / 3)
        F_ = f"${fl}B+"
        keyd, keyrs = days, RS.astype(np.float64)
        # entry lists x exits, 2.5% slices / 20% stop (0.5% risk)
        go("top third VARS days; out: RS<80 or VARS days<60", F_, top, keyd, ex_rs80 | ex_v60)
        go("top third VARS days; out: RS<80", F_, top, keyd, ex_rs80)
        go("top third VARS days; out: VARS days<60", F_, top, keyd, ex_v60)
        go("top third VARS days; out: close under 50-day", F_, top, keyd, ex_s50)
        go("top third VARS days; out: leaves the top third", F_, top, keyd, ~top)
        go("VARS days 64+; out: RS<80 or VARS days<60", F_, big & (days >= 64), keyd, ex_rs80 | ex_v60)
        go("all RS 90+ by RS (control); out: RS<80", F_, big, keyrs, ex_rs80)
        go("RS 90+ with VARS days 60+, by RS; out: RS<80 or VARS days<60 (VARS as the trim)", F_, big & (days >= 60), keyrs, ex_rs80 | ex_v60)
        go("RS 90+ with VARS days 60+, by RS; out: RS<80", F_, big & (days >= 60), keyrs, ex_rs80)
        # the finding's own shape: buy the top third, hold a fixed 126 / 252 sessions (re-buy if still in the top third)
        go("top third; hold 126 sessions", F_, top, keyd, ~never, minhold=126)
        go("top third; hold 252 sessions", F_, top, keyd, ~never, minhold=252)
        go("low third; hold 126 sessions (control)", F_, low, -keyd, ~never, minhold=126)
        go("all RS 90+ by RS; hold 126 sessions (control)", F_, big, keyrs, ~never, minhold=126)
        go("top third; out RS<80 or VARS<60, held at least 21 sessions", F_, top, keyd, ex_rs80 | ex_v60, minhold=21)
        # small sleeves: QQQ stays the larger part
        for kk in (8, 12, 20):
            go(f"top third, out RS<80 or VARS<60; 2.5% slices, at most {kk} names", F_, top, keyd, ex_rs80 | ex_v60, k=kk)
        go("top third, out RS<80 or VARS<60; only while QQQ over its 200-day", F_, top & qup[:, None], keyd, ex_rs80 | ex_v60)
        go("low third VARS days (control); out: RS<80", F_, low, -keyd, ex_rs80)
        # THE SLEEVE: QQQ base, 2.5% slices, 20% stop (0.5% risk), out RS<80 or VARS days<60; controls at the same size
        ex = ex_rs80 | ex_v60
        for kk in (8, 12):
            sl = f"SLEEVE {kk} names"
            go(f"SLEEVE top third by VARS days, {kk} names", F_, top, keyd, ex, k=kk)
            go(f"SLEEVE top third by RS, {kk} names", F_, top, keyrs, ex, k=kk)
            go(f"SLEEVE all RS 90+ by RS, {kk} names (control)", F_, big, keyrs, ex_rs80, k=kk)
            go(f"SLEEVE all RS 90+ by RS, VARS trim, {kk} names", F_, big & (days >= 60), keyrs, ex, k=kk)
            go(f"SLEEVE low third, {kk} names (control)", F_, low, -keyd, ex_rs80, k=kk)
            go(f"SLEEVE top third, hold 126 sessions, {kk} names", F_, top, keyd, ~never, k=kk, minhold=126)
            go(f"SLEEVE top third by VARS days, {kk} names, no stop", F_, top, keyd, ex, k=kk, stop=0.)
            LS = pd.DataFrame([go("rand", F_, big, keyd, ex, k=kk, seed=s_, keep=False)[0] for s_ in range(60)])
            real = [r_ for r_ in rows if r_["account"] == f"SLEEVE top third by VARS days, {kk} names" and r_["floor"] == F_][0]
            rows.append(dict(account=f"SLEEVE random RS 90+ names, same rules, {kk} names (60 runs: median)", floor=F_, cagr=LS.cagr.median(), dd=LS.dd.median(), mar=LS.mar.median(),
                             excess=LS.excess.median(), no2020=LS.no2020.median(), **{k_: LS[k_].median() for k_ in ("2003-14", "2015-26", "2003-23", "2015-23", "2024-26")},
                             luck_share=(LS.cagr >= real["cagr"]).mean() * 100, luck_share_03_23=(LS["2003-23"] >= real["2003-23"]).mean() * 100, rand_p95=LS.cagr.quantile(.95), rand_best=LS.cagr.max()))
            print(F_, sl, "random median", round(LS.cagr.median(), 2), "p95", round(LS.cagr.quantile(.95), 2), "best", round(LS.cagr.max(), 2), "share >= real", (LS.cagr >= real["cagr"]).mean(), flush=True)
        # sizes (risk per trade = slice x stop)
        for wv, sv in ((.05, .10), (.05, .20), (.10, .05), (.10, .20), (.05, 0.), (.025, 0.)):
            go(f"top third, out RS<80 or VARS<60; slice {wv:.1%} stop {sv:.0%}", F_, top, keyd, ex_rs80 | ex_v60, w=wv, stop=sv, k=int(1 / wv))
        go("top third, out RS<80 or VARS<60; slice 5% stop 10%, trim at 15%", F_, top, keyd, ex_rs80 | ex_v60, w=.05, stop=.10, k=20, cap=.15)
        go("top third, out RS<80 or VARS<60; T-bill base (no QQQ)", F_, top, keyd, ex_rs80 | ex_v60, base_q=False)
        go("top third, out RS<80 or VARS<60; weekly buys", F_, top, keyd, ex_rs80 | ex_v60, step=5)
        go("all RS 90+ by RS; T-bill base (control)", F_, big, keyrs, ex_rs80, base_q=False)
        go("top third; hold 126 sessions; T-bill base", F_, top, keyd, ~never, minhold=126, base_q=False)
        # luck: same entry and exit rules, names picked at random among all lead names above the floor
        L5 = [go("rand", F_, big, keyd, ex_rs80 | ex_v60, seed=s_, keep=False)[0] for s_ in range(40)]
        LL = pd.DataFrame(L5)
        real = [r_ for r_ in rows if r_["account"].startswith("top third VARS days; out: RS<80 or VARS") and r_["floor"] == F_][0]
        rows.append(dict(account="random RS 90+ names, same rules (40 runs: median)", floor=F_, cagr=LL.cagr.median(), dd=LL.dd.median(), mar=LL.mar.median(),
                         excess=LL.excess.median(), no2020=LL.no2020.median(), **{k_: LL[k_].median() for k_ in ("2003-14", "2015-26", "2003-23", "2015-23", "2024-26")},
                         luck_share=(LL.cagr >= real["cagr"]).mean() * 100, luck_share_03_23=(LL["2003-23"] >= real["2003-23"]).mean() * 100, rand_p95=LL.cagr.quantile(.95)))
        print(F_, "random median", round(LL.cagr.median(), 2), "p95", round(LL.cagr.quantile(.95), 2), "share >= real", (LL.cagr >= real["cagr"]).mean())
    R = pd.DataFrame(rows)
    R.to_csv(VOUT / "bigcap_accounts.csv", index=False)
    # by year: the main accounts against QQQ
    Y = {}
    for nm, e in curves.items():
        if nm == "QQQ alone" or nm.startswith("SLEEVE"):
            s_ = pd.Series(e, index=D)
            ye = s_.groupby(D.year).last()
            Y[nm] = (ye / ye.shift().fillna(s_.iloc[0]) - 1) * 100
    pd.DataFrame(Y).round(1).to_csv(VOUT / "bigcap_years.csv")
    print(pd.DataFrame(Y).round(1).to_string())
    # trades of the main account, with tickers
    rows = []
    for (lab, fl), lg in logs.items():
        if lab.startswith("SLEEVE top third by VARS days"):
            for j, a, b, ret, acct, why, qq in lg:
                if why < 3:
                    rows.append(dict(account=lab, floor=fl, ticker=names[int(j)], entry=dates[int(a)].date(), exit=dates[int(b)].date(), ret=ret * 100, qqq=qq * 100, acct=acct * 100, how="rule" if why == 1 else "stop"))
    TT = pd.DataFrame(rows)
    TT.to_csv(VOUT / "bigcap_trades.csv", index=False)
    print(TT.sort_values("ret").tail(15).to_string())
