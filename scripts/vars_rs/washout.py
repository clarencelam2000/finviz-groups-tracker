"""washout.py (step 14): the early-leaders washout basket (scripts/early_leaders_hold, the best way found to hold the list) with VARS deciding which
flagged names get the slots. Same switch, 252-session hold, idle money in QQQ, 15 bp a side. Compared with the basket's own order.
Rerun: python3 -I washout.py  (~40 s) -> $VOUT/washout.csv"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "early_leaders_hold"))
import account as ac
from core import *  # noqa: F403
from episodes import switch

W = ac.World("wide")
grs = W.F("grs")
gate = switch(W)
sg = (W.pts >= 5) & (grs >= .6)
days, pct = np.asarray(w("rk_days126")), np.asarray(w("rk_pct126"))
R = []


def go(lab, sig, key, n=20, stop=0.):
    r = W.run(sig=sig, key=None if key is None else np.nan_to_num(key, nan=-9.).astype(np.float32), gate=gate, nmax=n, hold=252, park=1, stop=stop)
    s = ac.stats(r[0], W.dates, r[5], r[6], W.rf, W.q)
    L = r[4]
    x = L[:, 4] / L[:, 3] - 1
    R.append(dict(what=lab, slots=n, stop=stop, cagr=s["cagr"], dd=s["dd"], sharpe=s["sharpe"], names=len(L), avg_name=x.mean() * 100, median_name=np.median(x) * 100, doubled=(x >= 1).mean() * 100, lost30=(x <= -.3).mean() * 100))


for n, st_ in ((20, 0.), (60, .2)):
    go("basket's own order", sg, None, n, st_)
    go("VARS days, most first", sg, days, n, st_)
    go("VARS days, fewest first", sg, -days, n, st_)
    go("VARS %, highest first", sg, pct, n, st_)
    go("only VARS days in the top half of all stocks", sg & (days >= .5), None, n, st_)
    go("only VARS days in the bottom half", sg & (days < .5), None, n, st_)
    g = np.random.default_rng(3)
    for z in range(3):
        go(f"random order {z}", sg, g.random(sg.shape), n, st_)
q = W.q[W.t("2003-01-02"):]
print("QQQ", round((q[-1] / q[0]) ** (252 / len(q)) * 100 - 100, 2))
tab(R)
pd.DataFrame(R).to_csv(VOUT / "washout.csv", index=False)
