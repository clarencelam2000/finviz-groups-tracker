import numpy as np, pandas as pd
from r4lib import show
M = pd.read_pickle("r5_mgmt.pkl"); M = M[M.both].copy(); M["exit_j"] = M.j + M.hold
d0 = M.date.values
# map j (bar index) -> date via the rows (same calendar for all symbols)
jd = dict(zip(M.j, M.date)); 
col = "m_e21>s50@5R"
def gate(sig, N, thr=0.0, rcol=col):
    """sig = trades whose results drive the gate; gate on = mean R of last N trades closed before entry > thr."""
    s = sig.sort_values("exit_j"); ex = s.exit_j.to_numpy(); rv = s[rcol].to_numpy(); cs = np.r_[0, np.cumsum(rv)]
    def on(j):
        k = np.searchsorted(ex, j, side="left")  # trades closed strictly before j
        if k < N: return True
        return (cs[k] - cs[k - N]) / N > thr
    return on
for lab, tgt in (("6/6 tb>=2", M[(M.pts == 6) & (M.tb >= 2)]), ("6/6", M[M.pts == 6]), ("score>=5", M)):
    print("===", lab); show("  no gate", tgt, col)
    for src_lab, src in (("own list", tgt), ("score>=5 list", M)):
        for N in (10, 20, 50):
            g = gate(src, N); m = np.array([g(j) for j in tgt.j])
            e = show(f"  gate {src_lab} last {N} > 0  (on {m.mean()*100:.0f}%)", tgt[m], col)
            print(f"      ex2020 {tgt[m & (tgt.year != 2020).to_numpy()][col].mean():+.2f}  skipped trades R {tgt[~m][col].mean():+.2f}")
