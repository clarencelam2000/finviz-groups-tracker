"""states.py (step 6): VARS the way Jeff Sun and the indicator's page use it: lookback 50, SMA 20, ATR 14 against SPY, read as four states.
 up/up   above 0 and above its average (strong, still gaining)     up/dn  above 0, under its average (strong, fading)
 dn/dn   under 0 and under its average                             dn/up  under 0, above its average (weak, improving)
Read on RS 90+ names, the RS Top 30 and every liquid name; plus longer lookbacks and "price at a 63-session high, VARS line not".
Rerun: python3 -I states.py  (~1 min) -> $VOUT/states.csv"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import variants as v
from ev import *  # noqa: F403

if __name__ == "__main__":
    liq = np.asarray(feat("liq")).copy()
    liq[:t0] = False
    lead = np.asarray(w("lead")) & liq
    top = np.asarray(w("top_rs")) & liq
    c = v.C()
    ln = v.line()
    hi_px = c >= roll(c, 63, "max")
    hi_ln = ln >= roll(ln, 63, "max")
    res = []
    for L in (50, 126, 189):
        s = np.asarray(w({50: "fin_js50", 126: "fin_v126", 189: "fin_v189"}[L]))
        sl = s - roll(s, 20)
        st = np.where(np.isfinite(sl), np.where(s > 0, np.where(sl > 0, 0, 1), np.where(sl > 0, 3, 2)), -1)
        for nm, m in (("every liquid name", liq), ("RS 90+", lead), ("RS Top 30", top)):
            for z, lab in enumerate(("up/up", "up/dn", "dn/dn", "dn/up")):
                t, j = np.nonzero(m & (st == z))
                d = rows(t, j)
                r = dict(lookback=L, list=nm, state=lab, n=len(d), **d[OUT].mean())
                for e, g in d.groupby("era", observed=True):
                    r[f"R_pl_{e}"] = g.R_pl_s50.mean()
                    r[f"x63_{e}"] = g.x63.mean()
                res.append(r)
    R = pd.DataFrame(res)
    R.to_csv(VOUT / "states.csv", index=False)
    tab(R)
    print("\nprice at a 63-session closing high, RS 90+: is the VARS line at one too?")
    q = []
    for lab, m in (("both at a high", lead & hi_px & hi_ln), ("price only", lead & hi_px & ~hi_ln), ("VARS line first, price not yet", lead & ~hi_px & hi_ln), ("neither", lead & ~hi_px & ~hi_ln)):
        d = rows(*np.nonzero(m))
        q.append(dict(what=lab, n=len(d), **d[OUT].mean(), **{f"x126_{e}": g.x126.mean() for e, g in d.groupby("era", observed=True)}, **{f"R_ur_{e}": g.R_ur_s50.mean() for e, g in d.groupby("era", observed=True)}))
    tab(q)
    pd.DataFrame(q).to_csv(VOUT / "states_line_high.csv", index=False)
