"""health.py (step 8): the leader pullback health check (leader-greens option 1: RS 90+ at a 252-session closing high, then a close 15% under its
best close within 126 sessions) on the dated universe. Does VARS at the break add to, or replace, the four green flags?
 flags (published): G1 10%+ above the 200-day, G2 6-month return 30%+, G3 break-day volume under 2x its 50-day average, G4 industry peers' median RS 75+.
Outcomes: nh120 new closing high above the old peak within 120 sessions; final no new high in 250; rs90_63; half120 half the drop won back is not used.
Rerun: python3 -I health.py  (~1 min) -> $VOUT/health_*.csv"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import variants as v
from ev import *  # noqa: F403


@njit(cache=True)
def events(C, RS, liq, hi, depth, within):
    out = []
    t, n = C.shape
    for j in range(n):
        qi, pk, pki, fired = -1, np.nan, -1, True
        for i in range(t):
            c = C[i, j]
            if not np.isfinite(c):
                continue
            if liq[i, j] and RS[i, j] >= 90 and np.isfinite(hi[i, j]) and c >= hi[i, j]:
                qi, fired = i, False
                if not (np.isfinite(pk) and pk > c and pki > qi - within):
                    pk, pki = c, i
            if qi < 0:
                continue
            if np.isfinite(pk) and c > pk:
                pk, pki = c, i
            if not fired and i - qi <= within and c <= pk * (1 - depth) and liq[i, j]:
                out.append((i, j, pki, pk))
                fired = True
    return out


if __name__ == "__main__":
    c, RS, liq = v.C(), np.asarray(feat("RS")), np.asarray(feat("liq"))
    ev = pd.DataFrame(events(c, RS, liq, roll(c, 252, "max", 252), .15, 126), columns=["t", "j", "pki", "pk"])
    ev = ev[(ev.t >= t0)].reset_index(drop=True)
    d = add(rows(ev.t, ev.j), days="fin_days126", js="fin_js50", v126="fin_v126", v189="fin_v189", pct="fin_pct126", offhigh="fin_offhigh", plain="fin_plain126", chg21="fin_chg21", rkdays="rk_days126", rkpct="rk_pct126", atrp="fin_atrp")
    d["days_pk"] = np.asarray(w("fin_days126")[ev.pki, ev.j])
    fut = [c[a + 1:a + 251, b] for a, b in zip(ev.t, ev.j)]
    d["nh120"] = [np.nan if a + 120 >= T else 100. * (np.nanmax(f[:120]) > p) for a, f, p in zip(ev.t, fut, ev.pk)]
    d["final"] = [np.nan if a + 250 >= T else 100. * (np.nanmax(f) <= p) for a, f, p in zip(ev.t, fut, ev.pk)]
    d["rs90_63"] = [np.nan if a + 63 >= T else 100. * (RS[a + 63, b] >= 90) for a, b in zip(ev.t, ev.j)]
    s200, V = roll(c, 200), np.asarray(raw("V"))
    v50 = roll(np.nan_to_num(V), 50)
    r126 = v.roc(126)
    cod = codes
    med = np.array([np.nanmedian(np.where(liq[a, k := np.flatnonzero((cod == cod[b]) & (np.arange(N) != b))], RS[a, k], np.nan)) if cod[b] >= 0 and liq[a, cod == cod[b]].sum() >= 4 else np.nan for a, b in zip(ev.t, ev.j)])
    d["green"] = ((c[ev.t, ev.j] > 1.1 * s200[ev.t, ev.j]).astype(int) + (r126[ev.t, ev.j] >= .30) + (V[ev.t, ev.j] < 2 * v50[ev.t, ev.j]) + (med >= 75))
    d["R_ur1"] = first_entry(d, "R_ur_s50", 40)
    d["R_pl1"] = first_entry(d, "R_pl_s50", 40)
    d["R_1a1"] = first_entry(d, "R_1a_s50", 40)
    O = ["nh120", "final", "rs90_63", "dbl", "x126", "x252", "dn30", "R_ur1", "R_pl1", "R_1a1"]
    print("events", len(d), d[O].mean().round(2).to_dict())
    print("\nby green flags"); tab(d.groupby("green")[O].mean().assign(n=d.groupby("green").size()))
    print("\nAUC for a new high in 120 / a double / still RS 90 at 63, whole sample and new-high AUC by era")
    q = []
    for k in ("green", "days", "days_pk", "plain", "js", "v126", "v189", "pct", "offhigh", "chg21", "rkdays", "rkpct", "atrp"):
        q.append(dict(measure=k, nh120=auc(d[k], d.nh120), dbl=auc(d[k], d.dbl), rs90=auc(d[k], d.rs90_63), not_dn30=1 - auc(d[k], d.dn30), **{e: auc(g[k], g.nh120) for e, g in d.groupby("era", observed=True)}))
    tab(q, 3)
    pd.DataFrame(q).to_csv(VOUT / "health_auc.csv", index=False)
    print("\nfifths by VARS days at the break")
    b = pd.qcut(d.days, 5, labels=False, duplicates="drop")
    tab(d.groupby(b)[O + ["days"]].mean().assign(n=d.groupby(b).size()))
    print("fifths by VARS % (rank) at the break")
    b = pd.qcut(d.rkpct, 5, labels=False, duplicates="drop")
    tab(d.groupby(b)[O].mean().assign(n=d.groupby(b).size()))
    print("\nflags x VARS (days 50%+ and VARS % rank 80+ = both on)")
    x = (d.days >= .50).astype(int) + (d.rkpct >= .8)
    f = d.groupby([d.green.clip(lower=1), x])[O].mean().assign(n=d.groupby([d.green.clip(lower=1), x]).size())
    tab(f)
    f.to_csv(VOUT / "health_stack.csv")
    m34 = d[d.green >= 3]
    on = x[m34.index] == 2
    print("3-4 flags: both VARS on vs not, by era"); tab(pd.DataFrame({(e, z): g[on.loc[g.index] == z][O].mean() for e, g in m34.groupby("era", observed=True) for z in (True, False)}).T)
    print(ahead(m34, on, O, flip=("dn30", "final")))
