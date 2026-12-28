"""accounts.py (step 11): one account, day by day, so a better average has to show up as money.
 hold:  30 equal names from each list, re-picked every 21 sessions (and as six staggered 126-session tranches), bought and sold at the next open,
        15 bp a side, dividends in. The start day of the 21-session clock is run 21 ways; the table gives the middle one and the range.
 swing: names on the list the night before, bought on the prior-day-high break at max(open, prior high), stop = the prior day's low (owner's option),
        out at a close under the 50-day (sold next open), 0.3% of the account risked a trade (OWNER: under 0.5%), 25% position cap, no margin,
        idle money in QQQ. Engine: scripts/early_leaders_hold/account.py swing(). A same-day stop is counted harshly (worst=1).
Rerun: python3 -I accounts.py hold ; python3 -I accounts.py swing  (~1 min each) -> $VOUT/accounts_*.csv"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from core import *  # noqa: F403


def lists():
    """name -> (sessions x names key, NaN = not on the list); higher = first in line"""
    lead = np.asarray(w("lead"))
    r = lambda k: np.asarray(w(k))  # noqa: E731
    on = lambda m, k: np.where(m, k, np.nan)  # noqa: E731
    wild = r("r9_atrp") > 2 / 3
    return {"RS Top 30": r("rk_rs"), "126-session return Top 30": r("rk_roc126"), "VARS 50 (JS) Top 30": r("rk_js50"), "VARS 189 Top 30": r("rk_v189"), "VARS % 126 Top 30": r("rk_pct126"),
            "RS 90+, by RS": on(lead, r("r9_rs")), "RS 90+, by VARS days": on(lead, r("r9_days126")), "RS 90+, by unadjusted days": on(lead, r("r9_plain126")), "RS 90+, by VARS %": on(lead, r("r9_pct126")),
            "RS 90+, by VARS days + VARS %": on(lead, r("r9_days126") + r("r9_pct126")), "RS 90+, fewest VARS days": on(lead, -r("r9_days126")),
            "wild RS 90+, by VARS days": on(lead & wild, r("r9_days126")), "wild RS 90+, fewest VARS days": on(lead & wild, -r("r9_days126")), "RS 90+, calmest": on(lead, -r("r9_atrp"))}


def st(e, a=None, b=None):
    e = e if a is None else e[(yrs[t0:t0 + len(e)] >= a) & (yrs[t0:t0 + len(e)] <= b)]
    r = e[1:] / e[:-1] - 1
    return dict(cagr=(e[-1] / e[0]) ** (252 / len(r)) * 100 - 100, dd=(e / np.maximum.accumulate(e) - 1).min() * 100, sharpe=r.mean() / r.std() * 252 ** .5)


@njit(cache=True)
def hold(O, C, K, last, a0, n, step, tr, cost):
    """tr tranches, each re-picked every step*tr sessions, one tranche every `step` sessions"""
    t, m = C.shape
    E = np.ones((tr, t - a0))
    names_n = 0
    turn = 0.
    for z in range(tr):
        h = np.full(n, -1, np.int64)
        sh = np.zeros(n)
        cash = 1.
        q = 0
        for i in range(a0, t):
            if (i - a0) >= z * step and (i - a0 - z * step) % (step * tr) == 0:
                v = cash
                for s in range(n):
                    if h[s] >= 0:
                        v += sh[s] * O[i, h[s]]
                k = K[i - 1]
                idx = np.flatnonzero(np.isfinite(k) & (last >= i) & (O[i] > 0))
                p = idx[np.argsort(-k[idx])][:n]
                old = np.zeros(m)
                for s in range(n):
                    if h[s] >= 0:
                        old[h[s]] = sh[s] * O[i, h[s]] / v
                w = 1. / n
                x = 0.
                for j in p:
                    x += abs(w - old[j])
                    old[j] = 0
                x += old.sum()
                v *= 1 - x * cost
                turn += x
                h[:] = -1
                for s in range(len(p)):
                    h[s] = p[s]
                    sh[s] = v / n / O[i, p[s]]
                cash = v * (1 - len(p) / n)
                q += len(p)
            v = cash
            for s in range(n):
                if h[s] >= 0:
                    v += sh[s] * C[i, h[s]]
            E[z, i - a0] = v
        names_n += q
    e = np.zeros(t - a0)
    for z in range(tr):
        e += E[z] / tr
    return e, turn / tr / ((t - a0) / 252)


if __name__ == "__main__":
    L = lists()
    if sys.argv[1] == "hold":
        F = np.asarray(raw("TR"))
        C0 = np.asarray(raw("C"))
        last = np.array([np.max(np.where(np.isfinite(C0[:, j]))[0], initial=-1) for j in range(N)])
        C = pd.DataFrame(C0 * F).ffill().to_numpy(np.float32)
        O = np.where(np.isfinite(raw("O")), np.asarray(raw("O")) * F, C).astype(np.float32)
        R = []
        for b in ("QQQ", "SPY"):
            e = C[t0:, IX[b]].astype(float)
            R.append(dict(list=b, **st(e), **{f"cagr_{k}": st(e, *v)["cagr"] for k, v in ERAS.items()}))
        for k, K in L.items():
            Z = []
            for off in range(0, 21, 3):
                e, tu = hold(O, C, K, last, t0 + off, 30, 21, 1, .0015)
                e = np.r_[np.ones(off), e]
                Z.append(dict(turnover=tu, **st(e), **{f"cagr_{q}": st(e, *v)["cagr"] for q, v in ERAS.items()}))
            Z = pd.DataFrame(Z)
            e, tu = hold(O, C, K, last, t0, 30, 21, 6, .0015)
            s6 = st(e)
            R.append(dict(list=k, **Z.median(), lo=Z.cagr.min(), hi=Z.cagr.max(), six_month_cagr=s6["cagr"], six_month_dd=s6["dd"], six_month_sharpe=s6["sharpe"]))
        R = pd.DataFrame(R)
        tab(R)
        R.to_csv(VOUT / "accounts_hold.csv", index=False)
    else:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "early_leaders_hold"))
        import account as ac
        W = ac.World("wide")
        T1 = W.T
        R = []
        for k, K in L.items():
            n = np.isfinite(K).sum(1)
            top = pct_rank(np.where(np.isfinite(K), K, np.nan).astype(np.float32), np.isfinite(K)) > 1 - 30 / np.maximum(n, 1)[:, None] - 1e-6
            on = np.where(top, 0, -1).astype(np.int64)
            for risk in (.003,):
                eq, _, gr, _, lg = ac.swing(W.O, W.H, W.L, W.C, W.atr(), on, np.nan_to_num(K, nan=-9).astype(np.float32), W.last, W.g1, W.rf, W.q, W.ma(50), t0, T1, 1, 0, risk, .25, 1., 1, 15., .02, 1)
                e = eq[t0 - 1:T1]
                R.append(dict(list=k, **st(e[1:]), **{f"cagr_{q}": st(e[1:], *v)["cagr"] for q, v in ERAS.items()}, trades=len(lg), R=lg[:, 3].mean(), win=(lg[:, 3] > 0).mean() * 100, in_stocks=gr[t0:].mean() * 100, worst_name=lg[:, 4].min() * 100))
        R = pd.DataFrame(R)
        tab(R)
        R.to_csv(VOUT / "accounts_swing.csv", index=False)
