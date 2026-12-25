"""playbook.py — the early-leaders playbook as a real account (EARLY-BASKET, 2026-12-25). Every rule and number here is OURS.

THE RULE ("washout basket")
  switch  ON on a night when (a) at some close in the last 126 sessions 35% or fewer of the $1B+ stocks were above their 200-day average, and
          (b) QQQ closes above its 200-day average.
  buy     while ON: names with 5-6 of the six early-leader points whose industry ranks in the top 40% by 200-day trend, next open, equal slots.
  hold    252 sessions, no stop, no trim. Then back to QQQ (park 1) or T-bills (park 0). OFF: no new buys, keep what is held.
Commands (each under ~2 min on 4 cores; run after build_wide_panel, patch_ended, signals wide, events wide, entries_wide wide):
  python3 -I playbook.py plain|sweep|variants|luck|robust|swing|dca|years|caught|now|haircut|states|othersw|refit|stress|risk        -> prints and $OUT/*.csv
"""
import os, sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from account import *
from episodes import episodes, switch
from concurrent.futures import ProcessPoolExecutor
OUT = Path(os.environ.get("OUT", "/mnt/project-files/early-leaders/out")); pd.set_option("display.width", 260); pd.set_option("display.max_columns", 60)
START = "2003-01-02"; COL = ["tag", "cagr_all", "dd_all", "sharpe_all", "alpha_all", "cagr_h1", "dd_h1", "sharpe_h1", "cagr_h2", "dd_h2", "sharpe_h2", "names", "gross", "trades"]


def setup():
    global W, m, grs, base, sg, wash, q200, q50, T0
    W = World("wide"); m = W.mk; grs = W.F("grs"); base = W.pts >= 5; q200 = (m.qqq > m.q200).to_numpy(); q50 = (m.qqq > m.q50).to_numpy(); wash = switch(W); sg = base & (grs >= .6); T0 = W.t(START)


def row(tag, r, **k):
    eq, ni, gr, tu, lg, t0, t1 = r; o = dict(k, tag=tag)
    for a, b, n in ((START, None, "all"), (START, "2018-01-01", "h1"), ("2018-01-01", None, "h2")):
        s = stats(eq, W.dates, t0, t1, W.rf, W.q, a, b); o |= {f"{x}_{n}": s[x] for x in ("cagr", "dd", "sharpe", "alpha", "beta", "worst12", "under", "ulcer")}
    return o | dict(names=ni[t0:].mean(), gross=gr[t0:].mean(), trades=len(lg))


def index(x): z = np.zeros(W.T); return (x / x[T0], z, z, 0, [], T0, W.T)
def rnd(s): return np.random.default_rng(s).random(W.C.shape).astype(np.float32)
def show(rows, name, cols=COL): d = pd.DataFrame(rows); d.to_csv(OUT / f"{name}.csv", index=False); print(name); print(d[[c for c in cols if c in d]].round(2).to_string(), flush=True); return d


def plain():
    iw = W.C[:, W.m["names"].index("IWM")].astype(float); R = [row("QQQ", index(W.q)), row("SPY", index(W.spy)), row("IWM", index(iw))]
    for n in (10, 20, 30, 50, 100):
        for h in (63, 126, 252): R.append(row(f"every flag, {n} slots, {h} sessions", W.run(nmax=n, hold=h)))
    R.append(row("every flag, 30 slots, 252, idle cash in QQQ", W.run(nmax=30, hold=252, park=1)))
    for s in range(3): R.append(row(f"random gate names s{s}, 100 slots, 126", W.run(sig=W.pts >= 0, key=rnd(s), nmax=100, hold=126)))
    for pk in (0, 1):
        for s in range(4): R.append(row(f"switch, random gate names s{s}, 20 slots, park{pk}", W.run(sig=W.pts >= 0, key=rnd(s), gate=wash, nmax=20, hold=252, park=pk)))
        for s in range(4): R.append(row(f"switch, random gate names in top-40% groups s{s}, park{pk}", W.run(sig=(W.pts >= 0) & (grs >= .6), key=rnd(s), gate=wash, nmax=20, hold=252, park=pk)))
        R.append(row(f"switch, RS 90+ names, 20 slots, park{pk}", W.run(gate=wash, sig=W.F("liq") & (W.F("RS") >= 90), key=W.F("RS"), nmax=20, hold=252, park=pk)))
        R.append(row(f"switch, list without the group filter, park{pk}", W.run(gate=wash, sig=base, nmax=20, hold=252, park=pk)))
        for n in (10, 15, 20, 30, 50): R.append(row(f"PLAYBOOK {n} slots, park{pk}", W.run(gate=wash, sig=sg, nmax=n, hold=252, park=pk)))
        R.append(row(f"PLAYBOOK 50 slots, 25% stop (0.5% of the account a name), park{pk}", W.run(gate=wash, sig=sg, nmax=50, stop=.25, hold=252, park=pk)))
    q0 = W.q.copy(); g = np.r_[0, q200[:-1]]; ret = np.r_[0, q0[1:] / q0[:-1] - 1]; rfd = np.r_[0, W.rf[:-1] / 252]; tm = np.cumprod(1 + np.where(g > 0, ret, rfd))
    for n in (10, 20, 30): W.q = tm; r = W.run(gate=wash, sig=sg, nmax=n, hold=252, park=1); W.q = q0; R.append(row(f"PLAYBOOK {n} slots, idle cash in QQQ only over its 200-day", r))
    R.append(row("QQQ over its 200-day, else T-bills", index(tm))); show(R, "plain")


def _sweep(part):
    setup(); jobs = [(th, w, tn, h, 20, g, 1) for th in (.2, .25, .3, .35, .4, .45, .5) for w in (63, 126, 189, 252) for tn in ("none", "q50", "q200") for h in (252,) for g in (0, .6)]
    jobs += [(.35, 126, "q200", h, n, g, pk) for h in (63, 126, 189, 230, 252, 275, 300, 378) for n in (10, 15, 20, 30, 50) for g in (0, .4, .5, .6, .7, .8) for pk in (0, 1)]; R = []
    for i, (th, w, tn, h, n, g, pk) in enumerate(jobs):
        if i % 4 != part: continue
        gt = (m.uni200.rolling(w).min() <= th).to_numpy() & dict(none=np.ones(W.T, bool), q50=q50, q200=q200)[tn]
        R.append(row("list", W.run(gate=gt, sig=base & (grs >= g) if g else base, nmax=n, hold=h, park=pk), th=th, w=w, turn=tn, hold=h, N=n, grp=g, park=pk, on=gt[T0:].mean()))
    return R


def sweep():
    with ProcessPoolExecutor(4) as ex: d = pd.DataFrame(sum(ex.map(_sweep, range(4)), []))
    d.to_csv(OUT / "washout_sweep.csv", index=False); c = ["cagr_all", "dd_all", "sharpe_all", "cagr_h1", "cagr_h2", "alpha_all", "gross", "on"]
    A = d.iloc[:][(d.hold == 252) & (d.N == 20) & (d.park == 1) & d.grp.isin([0, .6])].drop_duplicates(["th", "w", "turn", "grp"])
    for k in ("turn", "th", "w"): print(A.groupby(["grp", k])[c].mean().round(2).to_string())
    B = d[(d.th == .35) & (d.w == 126) & (d.turn == "q200")].drop_duplicates(["hold", "N", "grp", "park"])
    for k in ("hold", "N", "grp"): print(B[(B.grp >= .5) | (k == "grp")].groupby(["park", k])[c].mean().round(2).to_string())


def _variants(pk):
    setup(); F = W.F; R = []; B = dict(gate=wash, hold=252, nmax=20, park=pk); add = lambda t, sig=None, **k: R.append(row(t, W.run(sig=sg if sig is None else sig, **{**B, **k}), park=pk))
    add("BASE: 20 slots, hold 252, group top 40%"); add("no group filter", base); add("group 70-90th percentile (deciles 8-9)", base & (grs >= .7) & (grs < .9)); add("group top 10%", base & (grs >= .9)); add("group 60-90th", base & (grs >= .6) & (grs < .9))
    for k, g in ((2, 21), (4, 5), (4, 21), (6, 21)): add(f"{k} tranches {g} sessions apart", k=k, gap=g); add(f"{k} tranches {g} apart, add only if up", k=k, gap=g, up_only=1)
    for s in (.15, .2, .25, .3, .4): add(f"stop {s:.0%} under cost", stop=s)
    for tr in (.25, .35, .5): add(f"sell {tr:.0%} off the high, 252 cap", trail=tr); add(f"sell {tr:.0%} off the high, no time limit", trail=tr, hold=0)
    for n, w in ((50, 21), (100, 42), (200, 42), (200, 126), (200, 252)): add(f"sell a close under the {n}-day after {w} sessions, no time limit", hold=0, ma=n, ma_wait=w)
    for a, f in ((.3, .5), (.5, .33), (1., .33), (1., .5), (2., .33)): add(f"trim {f:.0%} at +{a:.0%}", trim_at=a, trim_frac=f)
    add("cut back monthly past 1.5x its slot", rebal=21); add("sell everything when the switch goes off", gate_exit=1)
    vol = F("vol"); add("size by 1/volatility", wt=np.nan_to_num(np.clip(3.5 / vol, .4, 1.6), nan=1).astype(np.float32)); add("size by volatility (wild = bigger)", wt=np.nan_to_num(np.clip(vol / 3.5, .4, 1.6), nan=1).astype(np.float32))
    add("calm half only (vol < 3.4)", sg & (vol < 3.4)); add("wild half only (vol >= 3.4)", sg & (vol >= 3.4))
    r21 = F("r21"); add("skip names up 30%+ in 21 sessions", sg & ~(r21 > 30)); add("skip names up 20%+ in 21 sessions", sg & ~(r21 > 20)); add("only names up 20%+ in 21 sessions", sg & (r21 > 20))
    rl = F("rsnew63").astype(bool); add("RS line at a 63-session high", sg & rl); add("RS line at a high before price", sg & F("rslead63").astype(bool)); add("RS line high in the last 21 sessions", sg & (pd.DataFrame(rl).rolling(21, min_periods=1).max().to_numpy() > 0))
    add("93%+ off the low", sg & (F("off") >= 93)); add("6 points", sg & (W.pts == 6)); add("4+ points", (W.pts >= 4) & (grs >= .6)); add("within 25% of the high", sg & (F("px_dd") >= -25))
    for nm, kk in (("logistic", W.z), ("RS", F("RS")), ("volatility", vol), ("off low", F("off")), ("group rank", np.nan_to_num(grs)), ("calm", -vol)): add(f"10 slots, best {nm} first", nmax=10, key=kk)
    for c in (5, 30, 50): add(f"cost {c} bp a side", cost=c)
    return R


def variants():
    with ProcessPoolExecutor(2) as ex:
        for pk, r in enumerate(ex.map(_variants, (0, 1))): show(r, f"variants_park{pk}")


def _luck(seed):
    setup(); g = np.random.default_rng(seed); R = []
    for n in (10, 15, 20, 30):
        for pk in (0, 1):
            for i in range(20): R.append(row("30% of names removed", W.run(gate=wash, sig=sg & ~(g.random(W.N) < .3)[None, :], nmax=n, hold=int(g.integers(231, 274)), park=pk, key=g.random(W.C.shape).astype(np.float32)), N=n, park=pk))
    return R


def luck():
    with ProcessPoolExecutor(3) as ex: d = pd.DataFrame(sum(ex.map(_luck, range(3)), []))
    d.to_csv(OUT / "luck.csv", index=False); print(d.groupby(["park", "N"])[["cagr_all", "cagr_h1", "cagr_h2", "dd_all", "sharpe_all"]].quantile([.05, .5, .95]).round(2).to_string()); q = row("QQQ", index(W.q)); print("QQQ", q["cagr_all"], "| share of runs ahead of QQQ:", d[d.park == 1].groupby("N").cagr_all.apply(lambda x: (x > q["cagr_all"]).mean()).round(3).to_dict(), "2003-17:", d[d.park == 1].groupby("N").cagr_h1.apply(lambda x: (x > q["cagr_h1"]).mean()).round(3).to_dict())


def robust():
    R = [row("QQQ", index(W.q))]; run = lambda **k: W.run(**{**dict(gate=wash, sig=sg, nmax=20, hold=252, park=1), **k}); R.append(row("BASE", run()))
    for d in (1, 5, 10, 21, 42, 63): s2 = np.zeros_like(sg); s2[d:] = sg[:-d]; g2 = np.zeros_like(wash); g2[d:] = wash[:-d]; R.append(row(f"everything bought {d} sessions late", run(gate=g2, sig=s2)))
    for off in range(5): s2 = sg.copy(); s2[np.arange(W.T) % 5 != off] = False; R.append(row(f"look once a week, day {off}", run(sig=s2)))
    for lab, a, b in (("2003", "2003-01-01", "2004-01-01"), ("2009", "2009-01-01", "2010-01-01"), ("2020", "2020-01-01", "2021-01-01"), ("2023-24", "2023-01-01", "2024-07-01"), ("2025", "2025-01-01", "2026-01-01"), ("2020 and 2025", None, None)):
        g2 = wash.copy(); yr = W.dates.year
        if a: g2[(W.dates >= a) & (W.dates < b)] = False
        else: g2[(yr == 2020) | (yr == 2025)] = False
        R.append(row(f"without the {lab} washout", run(gate=g2)))
    r = run(); L = pd.DataFrame(r[4], columns="j te tx inv out why E".split()); L["pl"] = (L.out - L.inv) / L.E; P = L.groupby("j").pl.sum(); 
    for lb, ex in (("best 3", P.nlargest(3).index), ("best 3 and worst 3", P.nlargest(3).index.union(P.nsmallest(3).index)), ("best 10", P.nlargest(10).index), ("best 10 and worst 10", P.nlargest(10).index.union(P.nsmallest(10).index))):
        s2 = sg.copy(); s2[:, ex.astype(int)] = False; R.append(row(f"without its {lb} names", run(sig=s2)))
    show(R, "robust")


def swing_cmp():
    on = np.full(W.C.shape, 999, np.int16); cur = np.full(W.N, 999, np.int16)
    for t in range(W.T):
        cur = np.minimum(cur + 1, 999)
        if wash[t]: cur[sg[t]] = 0
        on[t] = cur
    A = W.atr(); R = []
    for pk in (0, 1):
        for ml in (50, 200):
            for sk, sl in ((0, "prior-day low"), (1, "1 ATR"), (2, "7%"), (3, "0.1 ATR under the day low (flattering)")):
                for rk in (.0025, .005):
                    r = swing(W.O, W.H, W.L, W.C, A, on, W.z, W.last, W.g1, W.rf, W.q, W.ma(ml), T0, W.T, 20, sk, rk, .25, 1.0, pk, 5., .02, 0); x = r[4][:, 3]
                    R.append(row(f"swing: stop {sl}, exit under the {ml}-day, risk {rk:.2%}", (*r, T0, W.T), park=pk) | dict(R=x.mean(), win=(x > 0).mean() * 100, r10=(x >= 10).mean() * 100))
        for n in (10, 20, 30, 50): R.append(row(f"basket {n} slots, one year", W.run(gate=wash, sig=sg, nmax=n, hold=252, park=pk), park=pk))
    show(R, "swing_vs_basket", ["park"] + COL + ["R", "win", "r10"])


def dca():
    """$1 every fifth session. switch = into tonight's list while ON (QQQ otherwise), each lot back to QQQ after a year; all = into the list whenever it has names."""
    def go(kind, start, hold=252):
        v, cf_, T, on = 0., [], W.T - 1, []
        for t in range(W.t(start), T - 1, 5):
            e = t + 1; js = np.where((sg if kind != "all" else base)[t])[0] if kind == "all" or (kind == "switch" and wash[t]) else []; cf_.append(e)
            if not len(js): v += W.q[T] / W.q[e]; continue
            x = min(e + hold, T); a = (W.C[x, js] / W.O[e, js]).mean() * (1 - COST / 1e4) ** 2; v += a * W.q[T] / W.q[x]; on.append((a, W.q[x] / W.q[e]))
        y = np.array([(T - c) / 252 for c in cf_]); lo, hi = -.5, 1.
        for _ in range(80):
            r = (lo + hi) / 2; lo, hi = (lo, r) if ((1 + r) ** y).sum() > v else (r, hi)
        return dict(multiple=v / len(cf_), irr=r * 100, weeks=len(cf_), weeks_in_list=len(on), list_1y=(np.mean([a for a, _ in on]) - 1) * 100 if on else np.nan, qqq_1y=(np.mean([b for _, b in on]) - 1) * 100 if on else np.nan)
    show([dict(start=s, kind=k) | go(k, s) for s in ("2003-01-02", "2010-01-04", "2015-01-02", "2018-01-02", "2020-01-02", "2022-01-03") for k in ("switch", "all", "qqq")], "dca", ["start", "kind", "multiple", "irr", "weeks", "weeks_in_list", "list_1y", "qqq_1y"])


def years():
    names = W.m["names"]; Y = {}; f = lambda s: s.groupby(s.index.year).last().div(s.groupby(s.index.year).last().shift(1).fillna(s.iloc[0])).sub(1).mul(100)
    for n, pk in ((20, 1), (10, 1), (30, 1), (20, 0)):
        r = W.run(gate=wash, sig=sg, nmax=n, hold=252, park=pk); s = pd.Series(r[0], index=W.dates).iloc[T0 - 1:].copy(); s.iloc[0] = 1; Y[f"{n} slots, " + ("QQQ" if pk else "T-bills")] = f(s)
        if (n, pk) == (20, 1):
            L = pd.DataFrame(r[4], columns="j te tx inv out why E".split()); L["ticker"] = [names[int(j)] for j in L.j]; L["industry"] = [W.m["ind"][int(j)] for j in L.j]; L["buy"] = [W.dates[int(x)].date() for x in L.te]; L["sell"] = [W.dates[int(x)].date() for x in L.tx]
            L["ret"] = L.out / L.inv - 1; L["account_pct"] = (L.out - L.inv) / L.E * 100; L["qqq"] = [W.q[int(b)] / W.q[int(a)] - 1 for a, b in zip(L.te, L.tx)]; L["open"] = L.why == 0; L = L.sort_values("te")
            L[["ticker", "industry", "buy", "sell", "ret", "qqq", "account_pct", "open"]].to_csv(OUT / "holdings_20slots.csv", index=False)
            print("trades", len(L), "win", (L.ret > 0).mean().round(3), "mean", L.ret.mean().round(3), "median", L.ret.median().round(3), "beat QQQ", (L.ret > L.qqq).mean().round(3), "doubled", (L.ret >= 1).mean().round(3), "lost half", (L.ret <= -.5).mean().round(3), "biggest hit to the account %", L.account_pct.min().round(2)); print(L[L.open][["ticker", "buy", "ret"]].to_string())
            print(L.nlargest(12, "account_pct")[["ticker", "buy", "ret", "account_pct"]].round(2).to_string()); print(L.nsmallest(8, "account_pct")[["ticker", "buy", "ret", "account_pct"]].round(2).to_string())
    Y["QQQ"] = f(pd.Series(W.q, index=W.dates).iloc[T0 - 1:]); d = pd.DataFrame(Y).round(1); d.to_csv(OUT / "years.csv"); print(d.T.round(0).to_string())


def caught():
    liq = W.F("liq"); R = []
    for a, b in episodes(wash, T0):
        if a + 252 >= W.T: continue
        c = np.where(liq[a])[0]; r = W.C[a + 252, c] / W.C[a, c] - 1; k = c[np.argsort(-r)[:50]]; z = wash[a:b + 1, None]; f1 = (sg[a:b + 1] & z).any(0); f2 = (base[a:b + 1] & z).any(0)
        R.append(dict(on=W.dates[a].date(), liquid=len(c), cut_top50=np.sort(r)[-50] * 100, playbook_share=f1[c].mean() * 100, top50_in_playbook=f1[k].mean() * 100, list_share=f2[c].mean() * 100, top50_on_list=f2[k].mean() * 100))
    d = show(R, "caught", list(R[0])); print(d.iloc[:, 1:].mean().round(1).to_dict())


def now():
    x = m.assign(date=W.dates).set_index("date"); x["low126"] = x.uni200.rolling(126).min(); x["qqq_vs_200"] = (x.qqq / x.q200 - 1) * 100; x["on"] = wash; names = W.m["names"]
    print(x[["uni200", "low126", "qqq_vs_200", "n_flag", "on"]].iloc[-60::5].round(3).to_string()); print(x[["uni200", "low126", "qqq_vs_200", "n_flag", "on"]].tail(3).round(3)); t = W.T - 1
    print("lowest close of the last 126:", x.uni200.iloc[-126:].idxmin(), "list:", [names[j] for j in np.where(base[t])[0]], "in top-40% groups:", [names[j] for j in np.where(sg[t])[0]])


def haircut():
    """Missing (delisted before mid-2024) companies added back: bought ones earn the rest-of-gate average, failed ones lose everything, and the list is
    assumed to pick companies that went bankrupt within two years at 3x their share (all ours; SEC shares by the June before each washout; 2003 and 2008 use 2009's; never under the 2011-22 average failure share)."""
    e = pd.read_csv(OUT / "episodes.csv"); s = pd.read_csv(OUT / "sec_missing_by_year.csv").set_index("year"); R = []
    for x in e.itertuples():
        y = min(max(int(x.on[:4]) - (int(x.on[5:7]) < 7), 2009), 2025); mi, fa = s.missing[y] - s.still[y], s.failed_2y[y]; fa = max(fa, s.failed_2y.loc[2011:2022].mean()); f3 = min(3 * fa, mi); adj = (1 - mi) * x.list + (mi - f3) * x.rest_gate - f3 * 100
        R.append(dict(on=x.on, list=x.list, missing=mi * 100, failed_x3=f3 * 100, list_with_missing=adj, qqq=x.qqq, rest_gate=x.rest_gate))
    d = show(R, "haircut", list(R[0])); print(d.iloc[:, 1:].mean().round(1).to_dict(), "still ahead of QQQ:", int((d.list_with_missing > d.qqq).sum()), "of", len(d))


def states():
    E = pd.read_parquet(EL / "entries_wide.parquet"); E["on"] = wash[E.t]; E["flag"] = E.pts >= 5; E["era"] = np.where(E.yr < 2018, "2003-17", "2018-26"); E = E[E.pdh_bar >= 0]; c = [x for x in E if x.startswith("pdh_st")]
    for by in (["on", "flag"], ["on", "flag", "era"]): g = E.drop_duplicates(["j", "pdh_bar", "flag"]).groupby(by); d = g[c].mean().round(2).assign(n=g.size()); d.to_csv(OUT / f"entry_by_switch_{len(by)}.csv"); print(d.to_string())


def othersw():
    """the same washout read on other lists: S&P 500 and Nasdaq-100 with the members of each date (repo data/market/*_membership.csv; names gone before 2024 lack bars), and QQQ's own drop."""
    REPO = Path(os.environ.get("REPO", Path(__file__).resolve().parents[2])); pos = {n: i for i, n in enumerate(W.m["names"])}; ab = (W.F("x200") > 0); ok = np.isfinite(W.F("x200")); R = []; S = {}
    for nm in ("sp500", "ndx"):
        M = pd.read_csv(REPO / f"data/market/{nm}_membership.csv"); z = np.zeros(W.C.shape, bool)
        for t, a, b in zip(M.ticker, M.start_date, M.end_date):
            j = pos.get(str(t).replace(".", "-"))
            if j is not None: z[W.dates.searchsorted(pd.Timestamp(a)) if isinstance(a, str) else 0: W.dates.searchsorted(pd.Timestamp(b)) if isinstance(b, str) else W.T, j] = True
        S[nm] = pd.Series((z & ab & ok).sum(1) / np.maximum((z & ok).sum(1), 1)); print(nm, "names with bars, by year", pd.Series((z & ok).sum(1), index=W.dates).resample("4YE").last().tolist())
    dd = m.qqq / m.qqq.rolling(252).max() - 1
    for nm, x, ths in (("$1B+ stocks", m.uni200, (.25, .3, .35, .4, .45)), ("S&P 500", S["sp500"], (.25, .3, .35, .4, .45, .5)), ("Nasdaq-100", S["ndx"], (.2, .25, .3, .35, .4, .45)), ("QQQ off its 252-day high", dd, (-.25, -.2, -.15, -.12, -.1))):
        for th in ths: g = (x.rolling(126).min() <= th).to_numpy() & q200; R.append(row(f"{nm} <= {th}", W.run(gate=g, sig=sg, nmax=20, hold=252, park=1)) | dict(on=g[T0:].mean(), low_now=float(x.iloc[-126:].min())))
    show(R, "other_switches", COL + ["on", "low_now"])


def refit():
    """reviewer's test: choose the six cut-offs on one era only (edge1's own rule: the quantile with the best RS-bucket lift in future 2x leaders), trade the other."""
    F = W.F; f = dict(rs=F("RS"), vol=F("vol"), off=F("off"), rsl=F("rsl"), rise=F("rise"), peers=F("peers")); up = dict(rs=1, vol=1, off=1, rsl=0, rise=1, peers=1); gate = W.pts >= 0
    hi = pd.DataFrame(W.C).rolling(252, min_periods=200).max().to_numpy(); top = (f["rs"] >= 90) & (W.C >= hi); fw = lambda X, n: pd.DataFrame(X[::-1]).rolling(n, min_periods=1).max().to_numpy()[::-1]
    big = (fw(top.astype(np.float32), 64) > 0) & (fw(W.C, 253) >= 2 * W.C); g = np.arange(252, W.T - 253, 5); t, j = np.where(gate[g]); t = g[t]; D = pd.DataFrame({k: v[t, j] for k, v in f.items()}); D["y"] = big[t, j].astype(float); D["yr"] = W.dates.year[t]; D["b"] = pd.cut(D.rs, [39, 59, 74, 89], labels=False)
    live = dict(rs=70, vol=2.4889, off=60.9194, rsl=-19.7211, rise=36, peers=3); R = []
    def fit(tr):
        out = {}
        for k in f:
            best = (-1, 0)
            for q in ((.5, .6, .7, .8) if up[k] else (.5, .4, .3, .2)):
                c = float(np.nanquantile(tr[k], q)); h = tr[k] >= c if up[k] else tr[k] <= c; a = w = 0.
                for _, z in tr.groupby("b"):
                    hz = h.loc[z.index]; 
                    if hz.sum() < 50 or z.y.mean() == 0: continue
                    a += z.y[hz].mean() / z.y.mean() * z.y.sum(); w += z.y.sum()
                if w and a / w > best[0]: best = (a / w, c)
            out[k] = round(best[1], 2)
        return out
    cuts = {"live cuts (2018-25 radar names)": live, "cut-offs from 2003-16 only": fit(D[D.yr <= 2016]), "cut-offs from 2018-25 only": fit(D[D.yr >= 2018])}
    for nm, c in cuts.items():
        p = sum(((f[k] >= c[k]) if up[k] else (f[k] <= c[k])).astype(np.int8) for k in f); L = gate & (p >= 5) & (grs >= .6); r = big[t, j]; fl = (p[t, j] >= 5); e1 = D.yr.to_numpy() < 2018
        R.append(row(nm, W.run(gate=wash, sig=L, nmax=20, hold=252, park=1)) | dict(cuts=json.dumps(c), lead_flag=r[fl].mean() * 100, lead_rest=r[~fl].mean() * 100, lead_flag_h1=r[fl & e1].mean() * 100, lead_flag_h2=r[fl & ~e1].mean() * 100))
    simple = gate & (f["vol"] >= 2.4889) & (f["off"] >= 60.9194) & (grs >= .6); R.append(row("two inputs only: volatile + 61% off the low, top-40% group", W.run(gate=wash, sig=simple, nmax=20, hold=252, park=1)) | dict(cuts="", lead_flag=np.nan))
    d = show(R, "refit", COL + ["lead_flag", "lead_rest", "lead_flag_h1", "lead_flag_h2"]); [print(a, b) for a, b in zip(d.tag, d.cuts)]


def stress():
    """what would close the gap: failures injected into the holdings, QQQ with borrowed money at the same exposure, swing fills at the basket's costs and on the worst same-day order."""
    R = [row("QQQ", index(W.q)), row("PLAYBOOK 20 slots", W.run(gate=wash, sig=sg, nmax=20, hold=252, park=1))]; C0, O0 = W.C, W.O; rng = np.random.default_rng(5)
    for share in (.05, .10):
        z = []
        for s in range(6):
            C, O = C0.copy(), O0.copy(); r = W.run(gate=wash, sig=sg, nmax=20, hold=252, park=1); L = r[4]; cut = W.t("2024-06-01")
            for x in L:
                if x[1] < cut and rng.random() < share: j, a = int(x[0]), int(x[1]); k = a + int(rng.integers(40, 240)); C[k:, j] *= .2; O[k:, j] *= .2
            W.C, W.O = C, O; z.append(row(f"{share:.0%} of picks before mid-2024 lose 80%", W.run(gate=wash, sig=sg, nmax=20, hold=252, park=1))); W.C, W.O = C0, O0
        R.append({k: (np.mean([a[k] for a in z]) if k != "tag" else z[0][k]) for k in z[0]})
    r = W.run(gate=wash, sig=sg, nmax=20, hold=252, park=1); gr = r[2]; qr = np.r_[0, W.q[1:] / W.q[:-1] - 1]; fr = np.r_[0, W.rf[:-1] / 252]; lev = 1 + np.r_[0, gr[:-1]]; e = np.cumprod(1 + lev * qr - (lev - 1) * (fr + .005 / 252)); R.append(row("QQQ at 2x for the share the playbook holds in the list", index(e)))
    on = np.full(W.C.shape, 999, np.int16); cur = np.full(W.N, 999, np.int16)
    for t in range(W.T):
        cur = np.minimum(cur + 1, 999)
        if wash[t]: cur[sg[t]] = 0
        on[t] = cur
    for sk, sl in ((0, "prior-day low"), (1, "1 ATR"), (2, "7%")):
        for w in (0, 1): R.append(row(f"swing, stop {sl}, exit under the 50-day, risk 0.25%, 15 bp, " + ("worst" if w else "usual") + " same-day order", (*swing(W.O, W.H, W.L, W.C, W.atr(), on, W.z, W.last, W.g1, W.rf, W.q, W.ma(50), T0, W.T, 20, sk, .0025, .25, 1.0, 1, 15., .02, w), T0, W.T)))
    show(R, "stress")


def risk():
    """the basket inside the owner's risk rule (under 0.5% of the account lost on any one trade): slot size x stop width kept at or under 0.5%, and what the worst names cost."""
    R = []
    for n, sl in ((20, 0.), (20, .1), (30, .15), (40, .1), (50, .2), (50, .25), (60, .2), (60, .25), (80, .3), (100, .4), (100, .5), (200, 0.)):
        for pk in (1, 0):
            r = W.run(gate=wash, sig=sg, nmax=n, stop=sl, hold=252, park=pk); L = r[4]; hit = (L[:, 4] - L[:, 3]) / L[:, 6] * 100
            R.append(row(f"{n} slots, " + (f"{sl:.0%} stop" if sl else "no stop") + (", idle in QQQ" if pk else ", idle in T-bills"), r, planned=100 / n * (sl or 1), worst_hit=hit.min(), hits_over_half=int((hit < -.5).sum())))
    show(R, "risk", COL + ["planned", "worst_hit", "hits_over_half"])


if __name__ == "__main__":
    setup(); [dict(plain=plain, sweep=sweep, variants=variants, luck=luck, robust=robust, swing=swing_cmp, dca=dca, years=years, caught=caught, now=now, haircut=haircut, states=states, othersw=othersw, refit=refit, stress=stress, risk=risk)[a]() for a in sys.argv[1:]]
