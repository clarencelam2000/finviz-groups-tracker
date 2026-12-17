import sys
import r5_hill as H
from r4lib import *
A = H.A; A["cap"] = A.r.clip(upper=20); A["cap_e21"] = A.r_e21.clip(upper=20)
H.MIN_N = int(sys.argv[1]) if len(sys.argv) > 1 else 150
def score(d, col):
    if len(d) < H.MIN_N: return -9
    if d.sym.value_counts(normalize=True).iloc[0] > 0.08: return -9
    c = "cap" if col == "r" else "cap_e21"
    g = d.groupby("year")[c].agg(["sum","count"])
    if (g["count"] >= 5).sum() < H.MIN_YRS: return -9
    g = g.drop(g["sum"].idxmax())
    return g["sum"].sum() / g["count"].sum()
H.score = score
def report(lab, d, col):
    show(lab, d, col); show(lab + " cap20", d, "cap" if col == "r" else "cap_e21")
    print("   top names:", d.sym.value_counts().head(6).to_dict())
if __name__ == "__main__":
    for mk, pool in (("both", A[A.both]), ("any", A)):
        print("=== market", mk, "min n", H.MIN_N)
        b = H.climb(pool); print("BEST", round(b[0], 2), b[1], b[3]); report("  in-sample", b[2], b[3])
