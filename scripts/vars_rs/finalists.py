"""finalists.py (step 3): saves the versions the rest of the study uses, so later steps read them instead of recomputing.
fin_{key}.npy raw score, rk_{key}.npy rank among liquid names, r9_{key}.npy rank among that night's RS 90+ names.
Rerun: python3 -I finalists.py   (~1 min)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import variants as v
from core import *  # noqa: F403

FIN = dict(rs="rs", roc126="roc_126", js50="sum_50_a14", v126="sum_126_a14", v189="sum_189_a14", pct126="pct_126", days126="days_126", plain126="plaindays_126",
           js_slope="slope_50", chg21="chg21_50", atrp="atrp_0", rate="rate_sum", offhigh="offhigh_252")
if __name__ == "__main__":
    liq, RS = np.asarray(feat("liq")), np.asarray(feat("RS"))
    lead = liq & (RS >= 90)
    np.save(WK / "lead.npy", lead)
    for k, s in FIN.items():
        X = v.get(s).astype(np.float32)
        X = np.where(np.isfinite(X), X, np.nan)
        np.save(WK / f"fin_{k}.npy", X)
        np.save(WK / f"rk_{k}.npy", pct_rank(X, liq))
        np.save(WK / f"r9_{k}.npy", pct_rank(X, lead))
        print(k, end=" ", flush=True)
