"""walkforward.py (step 13): was the pick luck? Each year from 2010 the version of VARS (any of the ~115 tried, controls out) that had done best on
all earlier years is used for that year. Two uses: the sort inside RS 90+ (next 126 sessions, high third minus low third) and the Top 30 list.
Also: how many of all versions were ahead at all, and where the headline versions rank.
Rerun: python3 -I walkforward.py  (seconds; needs surface_years.csv and surface2_years.csv from surface.py)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from core import *  # noqa: F403

R = pd.concat([pd.read_csv(VOUT / f) for f in ("surface_years.csv", "surface2_years.csv")]).drop_duplicates("key").set_index("key")
CTRL = ("atrp", "calm", "roc", "rs", "plaindays", "updays_")
V = R[~R.index.str.startswith(CTRL)]
for lab, pre, gap in (("sort inside RS 90+, next 126 sessions vs QQQ, high minus low third", "y_hi90_x126_", 252), ("Top 30 list, next 126 sessions vs QQQ", "y_top_x126_", 252), ("Top 30 list, undercut and rally R", "y_top_R_ur_s50_", 252)):
    D = R[[f"{pre}{y}" for y in range(2003, 2027)]]
    D.columns = range(2003, 2027)
    if "x126" in pre:
        D = D.drop(columns=2026)       # half the year has no 126-session outcome yet
    X = D.loc[V.index]
    pick, got = {}, {}
    for y in [c for c in D.columns if c >= 2010]:
        k = X[[c for c in X if c < y - 0]].iloc[:, :-1].mean(axis=1).idxmax()   # the last finished year is left out: its outcomes run into this one
        pick[y], got[y] = k, X.loc[k, y]
    g = pd.Series(got)
    print("\n" + lab)
    print("  picked:", pd.Series(pick).value_counts().to_dict())
    print(f"  walk-forward average a year {g.mean():.2f}, ahead in {(g > 0).sum()} of {len(g)} years")
    for k in ("rs", "roc_126", "sum_50_a14", "sum_189_a14", "pct_126", "days_126", "plaindays_126"):
        z = D.loc[k, g.index]
        print(f"  {k:14s} {z.mean():6.2f}  ahead in {(z > 0).sum()}/{len(z)}  walk-forward beat it in {(g > z).sum()}/{len(z)}")
    m = X.mean(axis=1).sort_values(ascending=False)
    print(f"  all {len(m)} versions: {(m > 0).sum()} above zero, middle one {m.median():.2f}; best five {m.head(5).round(2).to_dict()}; days_126 is number {list(m.index).index('days_126') + 1}, pct_126 number {list(m.index).index('pct_126') + 1}")
