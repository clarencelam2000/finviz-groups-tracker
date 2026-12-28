"""ledger_rows.py (step 16): the setup-ledger rows of the study, with the shared EV notes (scripts/eval_harness.py distribution).
Rerun: python3 -I ledger_rows.py  (~20 s)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import *  # noqa: F403
from eval_harness import distribution


def show(lab, r, t):
    k = np.isfinite(r)
    r, t = r[k], t[k]
    q = distribution(r, years=yrs[t], dates=dates[t])
    h = [r[yrs[t] <= 2017].mean(), r[yrs[t] >= 2018].mean()]
    print(lab, "| n", len(r), "| mean", round(r.mean(), 3), "win", round(q["win"] * 100, 1), "avgW", round(q["avg_win"], 2), "avgL", round(q["avg_loss"], 2), "10R+ %", round(q["share_10r"] * 100, 2), "| 2003-17 / 2018-26", np.round(h, 2), "| years+", q["years_pos"])


if __name__ == "__main__":
    top = np.asarray(w("top_rs")).copy()
    top[:t0] = False
    n = np.isfinite(w("rk_pct126")).sum(1)
    tp = np.asarray(w("rk_pct126")) > 1 - 30 / np.maximum(n, 1)[:, None] - 1e-6
    tp[:t0] = False
    neg = np.asarray(w("fin_v126")) < 0
    lead = np.asarray(w("lead")).copy()
    lead[:t0] = False
    days = np.asarray(w("fin_days126"))
    for lab, m in (("RS Top 30", top), ("VARS % Top 30", tp), ("RS Top 30, VARS 126 under 0", top & neg), ("RS 90+, VARS days 47% or fewer", lead & (days <= .47)), ("RS 90+, VARS days over 47%", lead & (days > .47))):
        i, j = np.nonzero(m)
        for k in ("R_ur_s50", "R_pl_s50"):
            show(lab + " " + k, np.asarray(w(k)[i, j]).astype(float), i)
