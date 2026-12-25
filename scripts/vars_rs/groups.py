"""groups.py (step 10): which industries lead next? Weekly rank correlation and top-minus-bottom fifth of industries by each measure, against the
average next return of the industry's liquid members (minus the average industry). Industries with 5+ liquid members that night (today's Yahoo labels).
The app ranks groups by the slope of the group index's 200-day average (`slope200`).
Rerun: python3 -I groups.py  (~1 min) -> $VOUT/groups.csv"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import variants as v
from ev import *  # noqa: F403
from surface import corr_rows, nw

if __name__ == "__main__":
    liq = np.asarray(feat("liq"))
    grid = np.arange(t0, T - 2, 5)
    G = len(labels)

    def by_group(X, fn):
        o = np.full((len(grid), G), np.nan)
        Y = np.where(liq[grid], np.asarray(X[grid], float), np.nan)
        Y = np.where(np.abs(Y) < 1e4, Y, np.nan)
        for g in range(G):
            y = Y[:, codes == g]
            ok = np.isfinite(y).sum(1) >= 5
            if ok.any():
                o[ok, g] = fn(y[ok], axis=1)
        return o
    c, u = v.C(), v.units(14, 0, False)
    ret = np.vstack([np.full((1, N), np.nan), c[1:] / c[:-1] - 1])
    gi_u, gi_r = np.full((T, G), np.nan), np.full((T, G), np.nan)
    lag = np.vstack([np.zeros((1, N), bool), liq[:-1]])
    for g in range(G):
        k = codes == g
        a, b = np.where(lag[:, k], u[:, k], np.nan), np.where(lag[:, k], ret[:, k], np.nan)
        ok = np.isfinite(b).sum(1) >= 5
        gi_u[ok, g], gi_r[ok, g] = np.nanmean(a[ok], 1), np.nanmedian(b[ok], 1)
    spu = u[:, [IX["SPY"]]]
    rs = lambda X, n: pd.DataFrame(X).rolling(n, min_periods=int(n * .9)).sum().to_numpy()[grid]  # noqa: E731
    idx_sd = pd.DataFrame(gi_r).rolling(63, min_periods=50).std().to_numpy()
    sp_sd = pd.DataFrame(ret[:, [IX["SPY"]]]).rolling(63).std().to_numpy()
    gz = gi_r / idx_sd - ret[:, [IX["SPY"]]] / sp_sd
    F = dict(slope200=by_group(feat("grs"), np.nanmean), median_RS=by_group(w("rk_rs"), np.nanmedian), index_ret126=rs(np.log1p(gi_r), 126), index_ret252=rs(np.log1p(gi_r), 252),
             median_VARS50_js=by_group(w("fin_js50"), np.nanmedian), median_VARS126=by_group(w("fin_v126"), np.nanmedian), median_VARS189=by_group(w("fin_v189"), np.nanmedian), median_VARSpct126=by_group(w("fin_pct126"), np.nanmedian),
             member_units126=rs(gi_u - spu, 126), index_VARS50=rs(gz, 50), index_VARS126=rs(gz, 126), index_VARS252=rs(gz, 252), index_days126=rs(np.where(np.isfinite(gz), gz > 0, np.nan), 126), median_days126=by_group(w("fin_days126"), np.nanmedian),
             chg21=by_group(w("fin_chg21"), np.nanmedian))
    gy = yrs[grid]
    R = []
    Y = {h: by_group(w(f"x{h}"), np.nanmean) * 100 for h in (21, 63, 126)}
    Y = {h: y - np.nanmean(y, 1, keepdims=True) for h, y in Y.items()}
    dbl = by_group(w("dbl"), np.nanmean) * 100
    for k, X in F.items():
        X = np.where(np.isfinite(F["slope200"]) & np.isfinite(X), X, np.nan).astype(np.float32)
        ok = np.isfinite(X)
        r = pct_rank(X, ok)
        q = dict(measure=k)
        for h in (21, 63, 126):
            ic = corr_rows(r, pct_rank(Y[h].astype(np.float32), ok & np.isfinite(Y[h])))
            f = np.isfinite(ic)
            q[f"ic{h}"], q[f"t{h}"] = ic[f].mean(), nw(ic[f], h // 5 + 1)
            q[f"top5th_{h}"], q[f"bot5th_{h}"] = np.nanmean(Y[h][r > .8]), np.nanmean(Y[h][r <= .2])
            if h in (63, 126):
                for e, (a, b) in ERAS.items():
                    m = f & (gy >= a) & (gy <= b)
                    q[f"ic{h}_{e}"] = ic[m].mean()
        q["top5th_dbl"] = np.nanmean(dbl[r > .8])
        q["corr_slope"] = np.nanmean(corr_rows(r, pct_rank(np.where(ok, F["slope200"], np.nan).astype(np.float32), ok)))
        R.append(q)
    R = pd.DataFrame(R)
    tab(R, 3)
    R.to_csv(VOUT / "groups.csv", index=False)
