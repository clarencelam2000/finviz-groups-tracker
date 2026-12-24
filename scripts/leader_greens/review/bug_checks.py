"""Reviewer checks on option 1: censoring of nh120, and an implementable version of the E5 "p" fill + stop.
Uses the study's events_15b.parquet (replicated separately) and the panel via lg_core (sim2 for later days)."""
import sys
sys.path.insert(0, "/mnt/project-files/leader-greens/review/replication/code")
import numpy as np
import pandas as pd
import lg_core as g

E = pd.read_parquet("/mnt/project-files/leader-greens/opt1/events_15b.parquet")
E["year"] = pd.to_datetime(E.date).dt.year
G = pd.DataFrame({"G1": E.d_s200_pct > 10, "G2": E.ret126 >= 30, "G3": E.vol_ratio < 2, "G4": E.g_peer_med_rs >= 75})
E["g4"] = G.sum(axis=1)
out = []
# 1) censoring: nh120 counts hits even when < 120 sessions remain
strict = E[E.fwd_avail >= 120]
out.append("nh120 by flags, study convention vs strict (fwd_avail >= 120):")
out.append(pd.DataFrame({"study_n": E.groupby("g4").nh120.count(), "study": E.groupby("g4").nh120.mean(),
                         "strict_n": strict.groupby("g4").nh120.count(), "strict": strict.groupby("g4").nh120.mean()}).round(3).to_string())
out.append(f"base nh120 study {E.nh120.mean():.3f} strict {strict.nh120.mean():.3f}")

# 2) E5 implementable stop
D = g.base(g.load())
C, H, L, O, A = (D[k].to_numpy(float) for k in ("C", "H", "L", "O", "A"))
s50 = D["s50"].to_numpy(float)
M = "E5_R_st_01atr_daylow_x_s50"
rows = []
for _, e in E.iterrows():
    if not np.isfinite(e.E5_lag):
        rows.append({}); continue
    j, k = int(e.j), int(e.t + e.E5_lag)
    lvl = L[k - 1, j]
    a = A[k, j]
    opened_above = O[k, j] >= lvl
    depth = (lvl - L[k, j]) / a                     # undercut below the fill level, ATR
    r = dict(opened_above=opened_above, depth_atr=depth, closed_above=C[k, j] > lvl)
    # implementable: limit order resting at lvl; for opened_above fills the low prints AFTER the fill, so the stop
    # must be fixed at fill. Use a fixed X-ATR stop under the level; stopped the same day if the low reaches it.
    for X in (0.5, 1.0):
        stop = lvl - X * a
        risk = X * a + 2 * g.SLIP_ATR * a
        if L[k, j] <= stop:
            rr = (stop - lvl - 2 * g.SLIP_ATR * a) / risk
        else:
            st2 = max(stop, L[k, j] - g.STOP_BUF_ATR * a)
            # run the rest of the trade with sim2 from bar k, with st2 as stop, but R on the fixed risk
            R2, _, _ = g.sim2(k, lvl, st2, H[:, j], L[:, j], C[:, j], O[:, j], A[:, j], exit_ma=s50[:, j])
            risk2 = lvl - st2 + 2 * g.SLIP_ATR * a
            rr = R2 * risk2 / risk if np.isfinite(R2) else np.nan
        r[f"R_fix{X}"] = rr
    rows.append(r)
X = pd.DataFrame(rows, index=E.index)
E = pd.concat([E, X], axis=1)
F = E[E[M].notna()].copy()
out.append(f"\nE5 fills {len(F)}; opened above the level (low prints after the fill) {F.opened_above.mean():.1%}; "
           f"closed back above {F.closed_above.mean():.1%}")
out.append("E5 R as published, by opened_above:\n" + F.groupby("opened_above")[M].agg(["size", "mean"]).round(3).to_string())
# implementable mixed rule: opened_above -> fixed stop; gap-under -> study rule (low before fill, optimistic)
for X in (0.5, 1.0):
    F[f"R_impl{X}"] = np.where(F.opened_above, F[f"R_fix{X}"], F[M])
sel3 = F[F.g4 >= 3]
tight = sel3[sel3.E5_stop_atr_main <= 0.5]
out.append(f"\nclaim: 3+ flags & stop<=0.5 ATR: n {len(tight)} R {tight[M].mean():+.3f} "
           f"halves {tight[tight.year<=2021][M].mean():+.3f} / {tight[tight.year>2021][M].mean():+.3f} "
           f"10R+ {(tight[M]>=10).mean():.3f} years+ {(tight.groupby('year')[M].mean()>0).sum()}/{tight.year.nunique()}")
# implementable equivalent of the filter: the trader can't skip the day after seeing the low; with a fixed 0.5 ATR
# stop under the level, every 3+ flag fill counts; deeper undercuts are same-day losers.
for X in (0.5, 1.0):
    col = f"R_impl{X}"
    out.append(f"implementable, 3+ flags, fixed {X} ATR stop on fills that opened above (all fills kept): n {sel3[col].notna().sum()} "
               f"R {sel3[col].mean():+.3f} halves {sel3[sel3.year<=2021][col].mean():+.3f} / {sel3[sel3.year>2021][col].mean():+.3f}")
out.append("E5 R by flags: published vs implementable(0.5):\n" +
           F.groupby("g4")[[M, "R_impl0.5", "R_impl1.0"]].mean().round(3).to_string())
out.append(f"all E5: published {F[M].mean():+.3f}, implementable 0.5 {F['R_impl0.5'].mean():+.3f}, 1.0 {F['R_impl1.0'].mean():+.3f}")
# how the stop<=0.5 filter splits by opened_above
out.append("3+ flags, stop<=0.5 by opened_above:\n" + tight.groupby("opened_above")[M].agg(["size", "mean"]).round(3).to_string())
# 3) end-of-data: trades still open
out.append(f"\nE5 main trades open at data end: {(E.E5_why_main=='open').sum() if 'why_main' in E else 'n/a'}")
for col in [c for c in E.columns if c.startswith("E5_why_main")]:
    out.append(f"{col}: " + E[col].value_counts().to_string().replace("\n", "; "))
txt = "\n".join(out)
print(txt)
open("/mnt/project-files/leader-greens/review/replication/indep/bug_checks.txt", "w").write(txt)
E.to_parquet("/mnt/project-files/leader-greens/review/replication/indep/e15b_checked.parquet")
