import pandas as pd
M = pd.read_pickle("r5_mgmt.pkl"); M = M[M.both]
for lab, d in (("6/6 tb>=2", M[(M.pts == 6) & (M.tb >= 2)]), ("6/6", M[M.pts == 6])):
    for c in ("m_s50", "m_e21", "m_e21>s50@5R"):
        g = d.groupby("year")[c].agg(["mean", "count"]).round(2)
        print(lab, c, " ".join(f"{y}:{r['mean']:+.2f}({int(r['count'])})" for y, r in g.iterrows()),
              f"| 2022-26 {d[d.year > 2021][c].mean():+.2f} | ex2020 {d[d.year != 2020][c].mean():+.2f}")
