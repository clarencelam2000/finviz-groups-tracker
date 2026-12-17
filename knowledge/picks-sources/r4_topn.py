from r4lib import *
B = T[T.base & T.both]
print("trade-level vs position-level, base rule, both market")
for lo, hi in ((1, 20), (1, 30), (1, 40), (1, 50), (1, 75), (1, 100), (21, 30), (31, 40), (41, 50), (51, 75), (76, 100)):
    d = B[(B.rs_rank >= lo) & (B.rs_rank <= hi)]
    show(f"rank {lo}-{hi} trades", d); show(f"rank {lo}-{hi} positions", positions(d))
print("\ncheck pass rate by rank bin (share passing rs98):")
for lo, hi in ((1, 20), (21, 30), (31, 40), (41, 50), (51, 75), (76, 100)):
    d = B[(B.rs_rank >= lo) & (B.rs_rank <= hi)]; print(lo, hi, round((d.rs >= 98).mean() * 100), "% rs>=98, median rs", d.rs.median())
print("\nchecklist score (positions) top20 vs top50 vs top100, both market")
for N in (20, 30, 50, 100):
    d = B[B.rs_rank <= N]
    for s in (3, 4, 5, 6):
        show(f"top{N} score={s} positions", positions(d[d.pts == s]))
    show(f"top{N} score>=5 positions", positions(d[d.pts >= 5]))
