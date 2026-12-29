"""switch_state.py (VARS-SWITCH, 2026-12-29): the on / fading / off line for the big-company VARS edge, and whether its fade is a market read.
Owner (2026-12-29): "Build it ... ensure the app has all of it" and, of the edge fading since mid-2026, "that stuff deserves more attention
and deep dive? ... Track it? And can it be a top finder or market condition datapoint?". Every rule, cut and line here is OURS.

The state, read at the close of a weekly row t from regime.py's table (regime_weekly.csv, no look-ahead), used from the next session:
  mega_ok   mega-cap leadership (cap-weighted minus equal-weighted 126-session return, liquid $1B+) is not in the low third of its own past
  fast_ok   the edge's fast record (trail63: top minus bottom third of the $5B+ RS 90+ lists formed 126..64 sessions ago, on their next
            63 sessions vs QQQ) is above 0
  on = both, fading = one, off = neither.
1. What the state did for the thing it gates: the 12-name sleeve (bigcap_account.py) bought only while on (or on/fading), else all QQQ;
   the top third's breaks and undercuts (R) by state, before 2024 and since; the top-minus-bottom weekly gap by state.
2. Market read: QQQ after each state (next open to 21/63/126 sessions, dividends in, and the worst drop within 126 sessions); all liquid
   RS 90+ $5B+ names' 126-session return vs QQQ; every break and undercut of RS 90+ $1B+ names in R (his setups, not just the top third).
3. Top finder: fade events (fast record falls to 0 or under after reaching +10 in the last 26 weeks; one event per 26 weeks) and what QQQ did
   next, against every week; and for each QQQ fall of 15%+ from a high since 2004, the state and fast record at that high.
Rerun after regime.py:  EL=/tmp/el VOUT=/tmp/vars python3 -I switch_state.py   (~1 min) -> $VOUT/switch_*.csv"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from core import *  # noqa: F403
import variants as V
from account_engine import run, stats

FAST_ON = 0.0      # trail63 above this = the edge's fast record still pays
MEGA_LOW = 1 / 3   # mega's own-past percentile under this = low third
FADE_PEAK = 10.0   # a fade event needs the fast record at +10 or more within FADE_LOOK weekly rows
FADE_LOOK = 26
DROP = 0.15        # a QQQ fall of 15%+ from its high counts as a top for part 3

F = pd.read_csv(VOUT / "regime_weekly.csv", index_col=0)


def states(F):
    mega_ok = F.p_mega >= MEGA_LOW
    fast_ok = F.trail63 > FAST_ON
    known = F.p_mega.notna() & F.trail63.notna()
    s = np.where(mega_ok & fast_ok, "on", np.where(mega_ok | fast_ok, "fading", "off"))
    return pd.Series(np.where(known, s, ""), index=F.index)


if __name__ == "__main__":
    F["state"] = states(F)
    st = F.state.reindex(range(T)).ffill().shift(1).fillna("").to_numpy()   # a row's state is used from the next session
    liq, RS = np.asarray(feat("liq")), np.asarray(feat("RS"))
    days = np.asarray(V.get("days_126")) * 126
    c = close()
    mcap = np.asarray(raw("SHR")) * c / 1e9
    bench = np.isin(np.array(names), ["SPY", "QQQ", "IWM"])
    lead = liq & (RS >= 90) & ~bench[None, :]
    big = lead & (mcap >= 5)
    r9 = pd.DataFrame(np.where(big, days, np.nan)).rank(axis=1, pct=True).to_numpy()
    top, low = big & (r9 > 2 / 3), big & (r9 <= 1 / 3)
    C0 = np.asarray(raw("C"))
    last = np.array([np.max(np.where(np.isfinite(C0[:, j]))[0], initial=-1) for j in range(N)], np.int64)
    TRF = np.asarray(raw("TR"), np.float64)
    Cc = np.nan_to_num(pd.DataFrame(C0 * TRF).ffill().to_numpy())
    Oo, Hh, Ll = (np.nan_to_num(np.where(np.isfinite(raw(k)), np.asarray(raw(k), np.float64) * TRF, Cc)) for k in ("O", "H", "L"))
    qj = IX["QQQ"]
    q_o, q_c = Oo[:, qj].copy(), Cc[:, qj].copy()
    Mm = pd.read_pickle(EL / "wide_meta.pkl")
    rf = pd.Series(Mm["rf"], index=Mm["dates"]).reindex(dates).ffill().to_numpy()
    rfd = np.where(rf > .5, rf / 100, rf)
    ex = ~(RS >= 80) | ~(days >= 60)
    D, qe = dates[t0:], q_c[t0:]
    R_pl, R_ur = np.asarray(w("R_pl_s50")), np.asarray(w("R_ur_s50"))
    E2 = (yrs <= 2023)[:, None]
    E3 = (yrs >= 2024)[:, None]

    # 1. the gated sleeve and the entries by state
    rows = []
    for lab, on in (("always", np.ones(T, bool)), ("on only", st == "on"), ("on or fading", np.isin(st, ["on", "fading"])),
                    ("on, half the names when fading", None)):
        if on is None:   # fading: a 6-name sleeve; off: none
            el = top & np.isin(st, ["on", "fading"])[:, None]
            k = np.where(st == "on", 12, 6)
            e1, *_ = run(Oo, Hh, Ll, Cc, q_o, q_c, rfd, True, top & (st == "on")[:, None], days.astype(np.float64), ex, last, t0, T, .025, 12, .2, 0., 1, 0, -1)
            e2, *_ = run(Oo, Hh, Ll, Cc, q_o, q_c, rfd, True, el, days.astype(np.float64), ex, last, t0, T, .025, 6, .2, 0., 1, 0, -1)
            e = (e1 + e2) / 2     # half the account in each: the 12-name book while on, a 6-name book while on or fading
            s = stats(e, D, qe)
            rows.append(dict(rule=lab, on_share=np.isin(st[t0:], ["on", "fading"]).mean() * 100, cagr=s["cagr"], dd=s["dd"], excess=s["excess"],
                             yrs_ahead=s["yrs_ahead"], c03_23=s["2003-23"], c24_26=s["2024-26"], c03_14=s["2003-14"], c15_23=s["2015-23"]))
            continue
        e, x, nh, mx, lg, tu = run(Oo, Hh, Ll, Cc, q_o, q_c, rfd, True, top & on[:, None], days.astype(np.float64), ex, last, t0, T, .025, 12, .2, 0., 1, 0, -1)
        s = stats(e, D, qe)
        rows.append(dict(rule=lab, on_share=on[t0:].mean() * 100, cagr=s["cagr"], dd=s["dd"], excess=s["excess"], yrs_ahead=s["yrs_ahead"],
                         c03_23=s["2003-23"], c24_26=s["2024-26"], c03_14=s["2003-14"], c15_23=s["2015-23"], trades=int((lg[:, 5] < 3).sum())))
    s = stats(q_c[t0:] / q_c[t0], D, qe)
    rows.append(dict(rule="QQQ", cagr=s["cagr"], dd=s["dd"], c03_23=s["2003-23"], c24_26=s["2024-26"], c03_14=s["2003-14"], c15_23=s["2015-23"]))
    A = pd.DataFrame(rows)
    A.round(2).to_csv(VOUT / "switch_sleeve.csv", index=False)
    print(A.round(2).to_string(), flush=True)

    rows = []
    for state in ("on", "fading", "off"):
        sm = (st == state)[:, None]
        sm[:t0] = False
        wk = F[F.state == state]
        for era, em in (("2003-23", E2), ("2024-26", E3), ("all", np.ones_like(E2))):
            r = dict(state=state, era=era, share_of_sessions=(st[t0:] == state).mean() * 100 if era == "all" else np.nan)
            for setup, R in (("break", R_pl), ("undercut", R_ur)):
                a, b = top & sm & em & np.isfinite(R), low & sm & em & np.isfinite(R)
                r |= {f"{setup}_top": R[a].mean(), f"{setup}_bottom": R[b].mean(), f"{setup}_n": int(a.sum())}
            yy = wk.year <= 2023 if era == "2003-23" else (wk.year >= 2024 if era == "2024-26" else wk.year > 0)
            r["weekly_gap_126"] = wk[yy].gap.mean()
            rows.append(r)
    B = pd.DataFrame(rows)
    B.round(3).to_csv(VOUT / "switch_entries.csv", index=False)
    print(B.round(2).to_string(), flush=True)

    # 2. market read: QQQ and everyone's setups after each state
    gi = F.index.to_numpy()
    ok = (gi + 127 < T) & (gi >= t0)
    out = []
    for t in gi[ok]:
        e0 = q_o[t + 1]
        out.append(dict(t=t, q21=q_c[t + 21] / e0 - 1, q63=q_c[t + 63] / e0 - 1, q126=q_c[t + 126] / e0 - 1,
                        dd126=q_c[t + 1:t + 127].min() / e0 - 1))
    Q = pd.DataFrame(out).set_index("t").join(F[["state", "trail63", "p_mega", "year"]])
    Q.loc[:, ["q21", "q63", "q126", "dd126"]] *= 100
    x126 = np.asarray(w("x126"))
    Q["leaders_vs_qqq126"] = [np.nanmean(x126[t, big[t] & np.isfinite(x126[t])]) * 100 if big[t].sum() else np.nan for t in Q.index]
    rows = []
    for state in ("all", "on", "fading", "off"):
        d = Q if state == "all" else Q[Q.state == state]
        for era, m in (("all", d.year > 0), ("2003-23", d.year <= 2023), ("2024-26", d.year >= 2024)):
            dd = d[m]
            rows.append(dict(state=state, era=era, weeks=len(dd), qqq_21=dd.q21.mean(), qqq_63=dd.q63.mean(), qqq_126=dd.q126.mean(),
                             qqq_126_up=(dd.q126 > 0).mean() * 100, worst_drop_126=dd.dd126.mean(), fell_10pct=(dd.dd126 <= -10).mean() * 100,
                             fell_20pct=(dd.dd126 <= -20).mean() * 100, leaders_vs_qqq_126=dd.leaders_vs_qqq126.mean()))
    all_lead = lead & np.isfinite(R_pl)
    for state in ("on", "fading", "off"):
        sm = (st == state)[:, None]
        sm[:t0] = False
        for era, em in (("all", np.ones_like(E2)), ("2003-23", E2), ("2024-26", E3)):
            r = [x for x in rows if x["state"] == state and x["era"] == era][0]
            r["all_rs90_breaks_R"] = R_pl[all_lead & sm & em].mean()
            r["all_rs90_undercuts_R"] = R_ur[lead & np.isfinite(R_ur) & sm & em].mean()
    r = [x for x in rows if x["state"] == "all" and x["era"] == "all"][0]
    r["all_rs90_breaks_R"] = R_pl[all_lead & (np.arange(T) >= t0)[:, None]].mean()
    r["all_rs90_undercuts_R"] = R_ur[lead & np.isfinite(R_ur) & (np.arange(T) >= t0)[:, None]].mean()
    MR = pd.DataFrame(rows)
    MR.round(2).to_csv(VOUT / "switch_market.csv", index=False)
    print(MR.round(2).to_string(), flush=True)
    # the fast record itself as a dial: QQQ and leaders by its fifths of own past
    Q["p_fast"] = F.p_trail63.reindex(Q.index)
    Q["fifth"] = pd.cut(Q.p_fast, [0, .2, .4, .6, .8, 1.001], labels=["1 lowest", "2", "3", "4", "5 highest"], include_lowest=True)
    DIAL = Q.groupby("fifth", observed=True).agg(weeks=("q126", "size"), qqq_63=("q63", "mean"), qqq_126=("q126", "mean"), worst_drop_126=("dd126", "mean"),
                                                 fell_10pct=("dd126", lambda s: (s <= -10).mean() * 100), leaders_vs_qqq_126=("leaders_vs_qqq126", "mean"))
    DIAL.round(2).to_csv(VOUT / "switch_dial.csv")
    print(DIAL.round(2).to_string(), flush=True)

    # 3. top finder
    tr = F.trail63
    ev, lastev = [], -10 ** 9
    for i in range(1, len(F)):
        t = F.index[i]
        if tr.iloc[i] <= 0 < tr.iloc[i - 1] and tr.iloc[max(0, i - FADE_LOOK):i].max() >= FADE_PEAK and i - lastev >= FADE_LOOK:
            ev.append(t)
            lastev = i
    rows = []
    for t in ev:
        r = dict(date=dates[t].date(), fast_peak=tr.loc[:t].iloc[-FADE_LOOK:].max(), p_mega=F.p_mega.get(t), state=F.state.get(t))
        if t in Q.index:
            r |= Q.loc[t, ["q21", "q63", "q126", "dd126", "leaders_vs_qqq126"]].to_dict()
        rows.append(r)
    EV = pd.DataFrame(rows)
    EV.round(2).to_csv(VOUT / "switch_fade_events.csv", index=False)
    print(EV.round(1).to_string(), flush=True)
    done = EV.dropna(subset=["q126"]) if "q126" in EV else EV
    print(f"fade events {len(EV)}, with 126 sessions after: {len(done)}; QQQ next 126 {done.q126.mean():+.1f}% vs all weeks {Q.q126.mean():+.1f}%; "
          f"worst drop {done.dd126.mean():.1f}% vs {Q.dd126.mean():.1f}%; fell 10%+ {(done.dd126 <= -10).mean() * 100:.0f}% vs {(Q.dd126 <= -10).mean() * 100:.0f}%", flush=True)
    # every QQQ fall of 15%+ from a closing high since 2004: the read at the high
    tops, i = [], t0 + 252
    while i < T:
        peak_i = i
        j = i + 1
        while j < T and q_c[j] >= q_c[peak_i]:          # walk to the next new high
            peak_i = j
            j += 1
        k = j
        while k < T and q_c[k] < q_c[peak_i]:            # the stretch under that high
            k += 1
        seg = q_c[peak_i:k]
        if len(seg) and seg.min() <= q_c[peak_i] * (1 - DROP):
            low_i = peak_i + int(np.argmin(seg))
            h = F.loc[:peak_i]
            tops.append(dict(high=dates[peak_i].date(), low=dates[low_i].date(), fall=(q_c[low_i] / q_c[peak_i] - 1) * 100,
                             state_at_high=h.state.iloc[-1], fast_at_high=h.trail63.iloc[-1], fast_13w_before=h.trail63.iloc[-14] if len(h) > 14 else np.nan,
                             fast_peak_26w=h.trail63.iloc[-26:].max(), p_mega_at_high=h.p_mega.iloc[-1]))
        i = max(k, peak_i + 1)
    TP = pd.DataFrame(tops)
    TP.round(2).to_csv(VOUT / "switch_tops.csv", index=False)
    print(TP.round(2).to_string(), flush=True)
    F[["state", "trail63", "p_trail63", "mega", "p_mega", "gap", "year"]].to_csv(VOUT / "switch_weekly.csv")
    print("latest rows:\n", F[["state", "trail63", "p_trail63", "mega", "p_mega"]].tail(12).assign(date=lambda x: dates[x.index].date).round(2).to_string(), flush=True)
