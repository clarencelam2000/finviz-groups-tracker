from r4lib import *
B = T[T.base & T.both & (T.rs_rank <= 30)]
TB = {"rs99": B.rs >= 99, "stop3": B.stop_pct >= 3.4, "young": B.tt_streak < 47, "brtt_up": B.br_tt_chg10 > 0.5,
      "br50_up": B.br_above50_chg10 > 1, "ext50_lt": B.days_above50 < 69}
for s in (6, 5):
    print(f"--- score {s}")
    S = B[B.pts == s]
    for k, m in TB.items():
        show(f"{k} yes", positions(S[m[S.index]])); show(f"{k} no", positions(S[~m[S.index]]))
B = B.copy(); B["tb"] = sum(TB[k].astype(int) for k in ("rs99", "stop3", "young", "brtt_up"))
print("--- composite pts + tb (4 tiebreaks)")
for s in (5, 6):
    for t in range(5):
        d = B[(B.pts == s) & (B.tb == t)]
        if len(d) > 15: show(f"pts {s} tb {t}", positions(d))
for t in range(5):
    show(f"pts>=5 tb>={t}", positions(B[(B.pts >= 5) & (B.tb >= t)]))
