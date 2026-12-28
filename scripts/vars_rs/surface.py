"""surface.py (step 2): every variant scored the same way against the app's RS. One row a variant -> $VOUT/surface.csv

A. as the list: the 30 strongest liquid names each night, traded the next day (three entries, two exits), and held for h sessions
B. as a sort inside RS 90+: top third minus bottom third of each night's RS 90+ names (is it picking the winners among leaders?)
C. rank correlation with RS and with ATR%, overlap with the RS Top 30, weekly rank correlation with the next 63 sessions' excess return
Rerun: python3 -I surface.py          (~3 min on 4 cores), then: python3 -I surface.py second"""
import sys
from multiprocessing import get_context
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from core import *  # noqa: F403

Rk = ["R_pl_s50", "R_pl_t60", "R_1a_s50", "R_1a_t60", "R_ur_s50", "R_ur_t60"]
Fk = ["x21", "x63", "x126", "x252", "dbl", "dn30"]
LB = (10, 21, 50, 63, 126, 189, 252)
KEYS = (["rs"] + [f"roc_{n}" for n in LB] + [f"sum_{n}_a14" for n in LB] + [f"sum_50_a{a}" for a in (10, 20, 50)] + [f"sum_126_a{a}" for a in (10, 20, 50)]
        + ["sumlag_50", "sumlag_126"] + [f"{f}_{n}" for f in ("pct", "ratio", "rationow", "sharpe", "resid", "residsh", "indsum") for n in (21, 50, 126, 252)]
        + [f"{f}_{n}" for f in ("days", "downdays") for n in (21, 50, 126)] + ["rate_sum", "rate_sharpe", "rate_residsh"]
        + ["mix_rs+sum-50", "mix_rs+rate-sum", "mix_rs+sharpe-126", "mix_rs+pct-50"] + [f"slope_{n}" for n in (21, 50, 126)] + ["chg5_50", "chg10_50", "chg21_50"]
        + ["offhigh_63", "offhigh_252", "atrp_0", "calm_0"])

# second pass, around what stood out in the first: the day count and VARS in percent, against their unadjusted twins
KEYS2 = ([f"{f}_{n}" for f in ("days", "plaindays", "updays", "qdays", "idays") for n in (84, 126, 189, 252)] + ["days_63", "days_105", "days_150", "plaindays_63", "plaindays_50"]
         + ["daysatr_126_a10", "daysatr_126_a20", "daysatr_126_a50", "margin_10_126", "margin_25_126", "margin_50_126", "updaysvs_126", "downdays_252"]
         + ["pct_84", "pct_105", "pct_150", "pct_189", "resid_105", "resid_150", "resid_189", "roc_84", "roc_105", "roc_150"]
         + ["mix_rs+days-126", "mix_pct-126+days-126", "mix_rs+pct-126", "mix_days-126+calm-0"])


def corr_rows(a, b):
    """mean over rows of the rank correlation (a, b already ranks; NaN where out)"""
    ok = np.isfinite(a) & np.isfinite(b)
    n = ok.sum(1)
    a, b = np.where(ok, a, 0).astype(float), np.where(ok, b, 0).astype(float)
    ma, mb = a.sum(1) / np.maximum(n, 1), b.sum(1) / np.maximum(n, 1)
    c = (a * b).sum(1) / np.maximum(n, 1) - ma * mb
    v = ((a * a).sum(1) / np.maximum(n, 1) - ma ** 2) * ((b * b).sum(1) / np.maximum(n, 1) - mb ** 2)
    r = np.where((n >= 20) & (v > 0), c / np.sqrt(np.where(v > 0, v, 1)), np.nan)
    return r


def nw(x, lag):
    x = x[np.isfinite(x)] if x.ndim == 1 else x
    e = x - x.mean()
    s = (e * e).mean() + 2 * sum((1 - k / (lag + 1)) * (e[k:] * e[:-k]).mean() for k in range(1, lag + 1))
    return x.mean() / np.sqrt(s / len(x))


def one(k):
    import variants as v
    liq = np.asarray(feat("liq"))
    S = v.get(k).astype(np.float32)
    S = np.where(np.isfinite(S), S, np.nan)
    RSr, RS = w("rk_rs"), np.asarray(feat("RS"))
    r = pct_rank(S, liq & np.isfinite(RSr))
    n = np.isfinite(r).sum(1)
    top = r > 1 - 30 / np.maximum(n, 1)[:, None] - 1e-6
    lead = liq & (RS >= 90)
    r9 = pct_rank(S, lead)
    hi, lo = r9 > 2 / 3, r9 <= 1 / 3
    grid = np.arange(t0, T - 2, 5)
    q = dict(key=k)
    rt = np.asarray(RSr)
    q["corr_rs"] = np.nanmean(corr_rows(r[grid], rt[grid]))
    q["corr_atrp"] = np.nanmean(corr_rows(r[grid], np.asarray(w("rk_atrp"))[grid]))
    r9a = pct_rank(np.asarray(w("rk_atrp"))[grid], lead[grid])
    q["corr_atrp_in90"] = np.nanmean(corr_rows(r9[grid], r9a))
    trs = np.asarray(w("top_rs"))
    q["overlap_top30"] = (top & trs)[t0:].sum() / max(top[t0:].sum(), 1) * 100
    q["top_atrp"] = np.nanmedian(np.where(top[grid], v.atrp()[grid], np.nan))
    X = np.asarray(w("x63"))[grid]
    fr, f9 = pct_rank(X, liq[grid]), pct_rank(X, lead[grid])
    ic, i9 = corr_rows(r[grid], fr), corr_rows(r9[grid], f9)
    q["ic63"], q["ic63_t"], q["ic63_in90"], q["ic63_in90_t"] = np.nanmean(ic), nw(ic, 13), np.nanmean(i9), nw(i9, 13)
    for kk in Rk + Fk:
        Y = np.asarray(w(kk))
        Y = np.where(np.isfinite(Y) & (np.abs(Y) < 1e4), Y, np.nan)
        m = 100 if kk in Fk else 1
        for nm, mask in (("top", top), ("hi90", hi), ("lo90", lo)):
            mm = mask.copy()
            mm[:t0] = False
            y = Y[mm]
            q[f"{nm}_{kk}"] = np.nanmean(y) * m
            if nm == "top" and kk in ("R_pl_s50", "R_ur_s50", "x63"):
                q[f"n_{kk}"] = int(np.isfinite(y).sum())
            if kk in ("R_pl_s50", "R_1a_s50", "R_ur_s50", "x63", "dbl"):
                yy = np.broadcast_to(yrs[:, None], Y.shape)[mm]
                for e, (a, b) in ERAS.items():
                    q[f"{nm}_{kk}_{e}"] = np.nanmean(y[(yy >= a) & (yy <= b)]) * m
            if kk in ("x126", "R_ur_s50", "R_pl_s50") and nm != "lo90":
                g = np.nansum(np.where(mm, Y, np.nan), 1)
                c = np.isfinite(np.where(mm, Y, np.nan)).sum(1)
                lo_ = np.where(lo & (np.arange(T) >= t0)[:, None], Y, np.nan)
                for yy_ in range(2003, 2027):
                    m_ = yrs == yy_
                    q[f"y_{nm}_{kk}_{yy_}"] = (g[m_].sum() / max(c[m_].sum(), 1) - (np.nanmean(lo_[m_]) if nm == "hi90" else 0)) * m
        q[f"d90_{kk}"] = q[f"hi90_{kk}"] - q[f"lo90_{kk}"]
    v._c.clear()
    print(k, end=" ", flush=True)
    return q


if __name__ == "__main__":
    import variants as v
    liq = np.asarray(feat("liq"))
    r = pct_rank(np.nan_to_num(v.get("rs"), nan=np.nan), liq)
    np.save(WK / "rk_rs.npy", r)
    np.save(WK / "top_rs.npy", r > 1 - 30 / np.maximum(np.isfinite(r).sum(1), 1)[:, None] - 1e-6)
    np.save(WK / "rk_atrp.npy", pct_rank(v.atrp(), liq))
    v._c.clear()
    keys = KEYS2 if sys.argv[1:] == ["second"] else sys.argv[1:] or KEYS
    with get_context("spawn").Pool(4) as p:
        R = pd.DataFrame(p.map(one, keys, chunksize=1))
    if sys.argv[1:] in ([], ["second"]):
        f = "surface2.csv" if sys.argv[1:] else "surface.csv"
        yc = [c for c in R if c.startswith("y_")]
        R[["key"] + yc].to_csv(VOUT / f.replace(".csv", "_years.csv"), index=False)
        R = R.drop(columns=yc)
        R.to_csv(VOUT / f, index=False)
    print()
    tab(R[["key", "corr_rs", "corr_atrp", "corr_atrp_in90", "overlap_top30", "top_atrp", "ic63", "ic63_in90"] + [f"top_{x}" for x in Rk + Fk]])
