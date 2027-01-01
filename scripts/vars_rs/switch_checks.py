"""switch_checks.py (VARS-SWITCH, 2026-12-29): the tables behind three claims in knowledge/vars-switch-2026-12.md (second reader's ask).
  switch_parity.csv     the nightly code (scripts/vars_switch.py mega / fast) on the study panel at six dates vs the study's weekly row
  switch_now.json       the nightly block on the panel's last close (state, reads, tonight's $5B+ top third)
  switch_off_years.csv  every break and undercut of RS 90+ $1B+ names by year and state (the off state by year)
  switch_fifths.csv     the weekly top-minus-bottom gap by fifth of mega's own-past percentile (and of its raw value), by era (owner 12-29:
                        "Can we correlate or monotonical testing or quintile testing ... with how much our switch being on or how strong")
  switch_years.csv      by year: mega's mean, the gap, share of weeks in mega's high third, and their rank correlation inside the year
Rerun after switch_state.py:  EL=/tmp/el VOUT=/tmp/vars python3 -I switch_checks.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import *  # noqa: F403
import switch_state as S
import vars_switch as VS

RSf, c, h, l, v, shr = (np.asarray(feat("RS")), *(np.asarray(raw(k)) for k in ("C", "H", "L", "V", "SHR")))
F = pd.read_csv(VOUT / "regime_weekly.csv", index_col=0)


def window(t, back=510):
    a, ix = t - back, dates[t - back:t + 1]
    cols = [j for j in range(N) if np.isfinite(c[t, j]) and names[j] not in ("SPY", "QQQ", "IWM")]
    nm = [names[j] for j in cols]
    mk = lambda X: pd.DataFrame(X[a:t + 1][:, cols], index=ix, columns=nm)
    sj = IX["SPY"]
    bench = pd.DataFrame({"close": c[a:t + 1, sj], "high": h[a:t + 1, sj], "low": l[a:t + 1, sj]}, index=ix)
    mc = {n: float(shr[t, j] * c[t, j] / 1e6) for n, j in zip(nm, cols) if np.isfinite(shr[t, j])}
    return mk(c), mk(h), mk(l), mk(v), mk(RSf), bench, mc, ix[-1]


if __name__ == "__main__":
    rows = []
    for t in [6530, 6400, 6250, 6000, 5500, 4800]:   # study grid rows: the read on the same session
        C, H, L, V_, rs, bench, mc, d = window(t)
        m, f = VS.mega(C, V_, mc, d), VS.fast(C, H, L, V_, rs, mc, bench, d)
        rows.append(dict(date=d.date(), mega_nightly=m and round(m[0], 2), mega_study=round(F.mega[t], 2), fast_nightly=f and round(f[0], 2),
                         fast_study=round(F.trail63[t], 2), lists=f and f[1]))
    P = pd.DataFrame(rows)
    P.to_csv(VOUT / "switch_parity.csv", index=False)
    print(P.to_string(), flush=True)
    C, H, L, V_, rs, bench, mc, d = window(T - 1, 500)
    b = VS.block(C, H, L, V_, rs, mc, bench, d, VS.load_history())
    b["top"] = [k for k, x in b.pop("big").items() if x == 3]
    (VOUT / "switch_now.json").write_text(json.dumps(b, indent=1) + "\n")
    print(b, flush=True)
    F["state"] = S.states(F)
    st = F.state.reindex(range(T)).ffill().shift(1).fillna("").to_numpy()
    liq = np.asarray(feat("liq"))
    bench_ = np.isin(np.array(names), ["SPY", "QQQ", "IWM"])
    lead = liq & (RSf >= 90) & ~bench_[None, :]
    R, U = np.asarray(w("R_pl_s50")), np.asarray(w("R_ur_s50"))
    rows = []
    for y in range(2003, 2027):
        for s_ in ("on", "fading", "off"):
            m = ((st == s_) & (yrs == y))[:, None] & lead
            rows.append(dict(year=y, state=s_, breaks=int((m & np.isfinite(R)).sum()), break_R=R[m & np.isfinite(R)].mean(),
                             undercuts=int((m & np.isfinite(U)).sum()), undercut_R=U[m & np.isfinite(U)].mean()))
    Y = pd.DataFrame(rows)
    Y.round(3).to_csv(VOUT / "switch_off_years.csv", index=False)
    o = Y[(Y.state == "off") & (Y.breaks > 0)]
    print(f"off: {int(o.breaks.sum())} breaks in {len(o)} years, positive in {(o.break_R > 0).sum()}; 2021 {int(o[o.year == 2021].breaks.sum())}", flush=True)

    # 4. is mega a dial or a floor? fifths by era, and year by year
    d = F.dropna(subset=["gap", "p_mega"]).copy()
    d["fifth"] = pd.cut(d.p_mega, [0, .2, .4, .6, .8, 1.001], labels=[1, 2, 3, 4, 5], include_lowest=True)
    d["raw_fifth"] = pd.qcut(d.mega, 5, labels=[1, 2, 3, 4, 5])
    rows = []
    for era, m in (("2003-26", d.year > 0), ("2003-14", d.year <= 2014), ("2015-23", (d.year >= 2015) & (d.year <= 2023)), ("2003-23", d.year <= 2023), ("2024-26", d.year >= 2024)):
        x = d[m]
        for k in ("fifth", "raw_fifth"):
            g = x.groupby(k, observed=True).gap.agg(["mean", "size"])
            rows.append(dict(era=era, cut=k, **{f"f{i}": g["mean"].get(i, np.nan) for i in range(1, 6)}, **{f"n{i}": g["size"].get(i, 0) for i in range(1, 6)},
                             rank_corr=x.p_mega.rank().corr(x.gap.rank()) if k == "fifth" else x.mega.rank().corr(x.gap.rank())))
    Q5 = pd.DataFrame(rows)
    Q5.round(2).to_csv(VOUT / "switch_fifths.csv", index=False)
    print(Q5.round(2).to_string(), flush=True)
    G = F.dropna(subset=["gap"])
    Yr = G.groupby("year").agg(mega=("mega", "mean"), gap=("gap", "mean"), weeks_mega_high=("p_mega", lambda s: (s >= 2 / 3).mean() * 100))
    Yr["rank_corr_in_year"] = [G[G.year == y].dropna(subset=["mega"]).pipe(lambda x: x.mega.rank().corr(x.gap.rank())) for y in Yr.index]
    Yr.round(2).to_csv(VOUT / "switch_years.csv")
    print(Yr.round(2).to_string(), f"\nyears mega > 0: {(Yr.mega > 0).sum()} of {len(Yr)}; year-level corr {Yr.mega.corr(Yr.gap):.2f}, before 2024 {Yr[Yr.index <= 2023].mega.corr(Yr[Yr.index <= 2023].gap):.2f}", flush=True)
