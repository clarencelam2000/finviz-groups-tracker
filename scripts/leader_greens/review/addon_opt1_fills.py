"""addon_opt1_fills.py — honest-fill entries for option 1 (leader-greens, 2026-12-24).

Option 5's hourly check found the daily "close back above the prior low, filled at the prior low" U&R overstates R about 2x
(21% of undercut days never trade back to the level; 22% of fills stop out the same day). Its calibrated daily stand-in
("p"): every day that trades under AND over the level is a fill at the level. This adds, per event, the first such entry
within 40 sessions after the break:
  E5 = U&R of the prior-day low, p fill (L < prior low and H >= prior low), filled at the prior low
  E6 = prior-day-high break (H > prior high), filled at max(open, prior high)
Stop menu / exits from lg_core.r_menu. Writes events_{d}b.parquet (original columns + E5_/E6_).
Rerun: python3 -I addon_opt1_fills.py
"""
import sys

sys.path.insert(0, "/mnt/project-files/leader-greens/review/replication/code")
import pandas as pd
from pathlib import Path

import lg_core as g

O1 = Path("/mnt/project-files/leader-greens/review/replication/opt1")


def main():
    D = g.base(g.load())
    C, H, L, O, A = (D[k].to_numpy(float) for k in ("C", "H", "L", "O", "A"))
    s50, e21 = D["s50"].to_numpy(float), D["e21"].to_numpy(float)
    n = len(C)
    for d in (15, 10):
        E = pd.read_parquet(O1 / f"events_{d}.parquet")
        rows = []
        for t, j in zip(E.t.to_numpy(), E.j.to_numpy()):
            h, l, c, o, a = H[:, j], L[:, j], C[:, j], O[:, j], A[:, j]
            r, got = {}, {}
            for k in range(t + 1, min(n - 1, t + 40) + 1):
                if "E5" not in got and l[k] < l[k - 1] and h[k] >= l[k - 1]:
                    got["E5"] = (k, l[k - 1])
                if "E6" not in got and h[k] > h[k - 1]:
                    got["E6"] = (k, max(o[k], h[k - 1]))
                if len(got) == 2:
                    break
            for name in ("E5", "E6"):
                if name in got:
                    k, px = got[name]
                    m = g.r_menu(k, px, h, l, c, o, a, e21[:, j], s50[:, j])
                    r.update({f"{name}_{x}": v for x, v in m.items()})
                    r[f"{name}_lag"] = k - t
            rows.append(r)
        X = pd.DataFrame(rows, index=E.index)
        pd.concat([E, X], axis=1).to_parquet(O1 / f"events_{d}b.parquet")
        print(d, X.filter(like="R_st_01atr_daylow_x_s50").describe().T[["count", "mean", "50%"]], flush=True)


if __name__ == "__main__":
    main()
