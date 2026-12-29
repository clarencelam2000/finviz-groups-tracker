"""bigcap_entries.py (VARS-BIGCAP-ACCOUNT, 2026-12-28): the same big-company VARS days thirds THROUGH ENTRIES (working agreement rule 10).
Every night a name is RS 90+ above the floor, its next-day setups (build_outcomes.py arrays, all OURS except the stops marked OWNER):
  pl  prior-day-high break, stop = the prior day's low (OWNER's stop option), out at a close under the 50-day
  ur  undercut and rally of the prior day's low, bought at the close, stop 0.1 ATR under that day's low (OWNER), out under the 50-day
  1a  prior-day-high break, stop 1 ATR under the fill, 50-day exit (a wider stop, ours)
EV notes per third (eval_harness.distribution): n, mean R, win %, avg win / loss, 5R+ and 10R+ share, halves, years positive.
Rerun: EL=/tmp/el VOUT=/tmp/vars python3 -I bigcap_entries.py   (~1 min) -> $VOUT/bigcap_entries.csv, bigcap_entries_years.csv"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from core import *  # noqa: F403
import variants as V

liq, RS = np.asarray(feat("liq")), np.asarray(feat("RS"))
days = np.asarray(V.get("days_126")) * 126
mcap = np.asarray(raw("SHR")) * close() / 1e9
bench = np.isin(np.array(names), ["SPY", "QQQ", "IWM"])
rows, yrows = [], []
for fl in (1, 5, 10):
    big = liq & (RS >= 90) & (mcap >= fl) & ~bench[None, :]
    r9 = pd.DataFrame(np.where(big, days, np.nan)).rank(axis=1, pct=True).to_numpy()   # any number of names, as followups.py
    for setup in ("pl", "ur", "1a"):
        R = np.asarray(w(f"R_{setup}_s50"))
        for lab, m in (("top third", r9 > 2 / 3), ("middle third", (r9 > 1 / 3) & (r9 <= 2 / 3)), ("low third", r9 <= 1 / 3), ("all RS 90+", big)):
            mm = big & m & np.isfinite(R)
            mm[:t0] = False
            ti, ji = np.nonzero(mm)
            r = R[ti, ji].astype(float)
            y = yrs[ti]
            yy = pd.Series(r).groupby(y).mean()
            win = r[r > 0]
            los = r[r <= 0]
            rows.append(dict(floor=f"${fl}B+", setup=setup, third=lab, n=len(r), R=r.mean(), win=(r > 0).mean() * 100, avg_win=win.mean(), avg_loss=los.mean(),
                             r5=(r >= 5).mean() * 100, r10=(r >= 10).mean() * 100, h1=r[y <= 2014].mean(), h2=r[y >= 2015].mean(), to2017=r[y <= 2017].mean(), r03_23=r[y <= 2023].mean(), r15_23=r[(y >= 2015) & (y <= 2023)].mean(), r24_26=r[y >= 2024].mean(),
                             yrs_pos=f"{int((yy > 0).sum())}/{len(yy)}", no2020=r[y != 2020].mean(), best3_out=np.sort(r)[:-3].mean(), worst3_out=np.sort(r)[3:].mean()))
            if setup == "pl" and fl in (5, 10):
                yrows.append(pd.Series(yy, name=f"${fl}B+ {lab}"))
D = pd.DataFrame(rows)
D.to_csv(VOUT / "bigcap_entries.csv", index=False)
pd.concat(yrows, axis=1).round(2).to_csv(VOUT / "bigcap_entries_years.csv")
print(D.round(3).to_string())
print(pd.concat(yrows, axis=1).round(2).to_string())
