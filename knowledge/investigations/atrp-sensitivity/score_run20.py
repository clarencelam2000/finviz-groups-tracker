"""ATRP-RUN20 (issue #458): does the 20-day-return runner lag hold up head-to-head and by tape?

Usage (repo root):  python3 .../score_run20.py $C 10     # $C = scratch dir used by fetch.py/build.py; hold 5 or 10
Reads $C/events.pkl (build.py) + the picks history (atr_ext_50, ATR, Price) + $C/yc/SPY.json.
Per rule, same dates and same forward windows: per-date mean of (pick fwd log return - mean of ALL picks
that day), shown as pp. Tape = SPY 10-session efficiency ratio (|net| / sum|daily|, as
scripts/analyze_signals.py EFFICIENCY_WINDOW) on the pick date, split at the median of covered dates.
Throwaway research script; no tests. Alpha-study rules: knowledge/alpha-study-working-agreement.md.
"""
import sys, json, numpy as np, pandas as pd
sys.path.insert(0, "scripts"); import picks_store
S = sys.argv[1]; H = int(sys.argv[2]); EFF_WIN = 10
pp = lambda x: (np.exp(x) - 1) * 100
df = pd.read_pickle(f"{S}/events.pkl")
p = picks_store.load_history_df("data/picks/history", usecols=["date", "ticker", "atr_ext_50", "ATR", "Price"])
for c in ("atr_ext_50", "ATR", "Price"): p[c] = pd.to_numeric(p[c], errors="coerce")
p = p.groupby(["date", "ticker"]).first().reset_index()
df = df.merge(p, on=["date", "ticker"], how="left")
df["atrp_pick"] = df.ATR / df.Price                       # ATR as fraction of price at pick
df["fwd_atr"] = df[f"lr{H}"] / df.atrp_pick               # forward log return in ATR units
df = df[df[f"lr{H}"].notna() & df.ret20.notna()].copy()    # identical events for every rule
df["sp"] = df[f"lr{H}"] - df.groupby("date")[f"lr{H}"].transform("mean")
df["pr"] = df.groupby("date").ret20.rank(pct=True)
# --- tape: SPY efficiency ratio on pick date
r = json.load(open(f"{S}/yc/SPY.json"))["chart"]["result"][0]
off = r["meta"].get("gmtoffset", 0)
sd = pd.to_datetime(pd.Series(r["timestamp"]) + off, unit="s").dt.strftime("%Y-%m-%d")
sc = pd.Series(r["indicators"]["quote"][0]["close"], index=sd.values).dropna()
sc = sc[~sc.index.duplicated(keep="last")]
ret = np.log(sc).diff()
eff = {}
for i in range(EFF_WIN, len(sc)):
    w = ret.iloc[i - EFF_WIN + 1:i + 1].to_numpy()
    eff[sc.index[i]] = abs(w.sum()) / np.abs(w).sum()
df["eff"] = df.date.map(eff); df = df[df.eff.notna()].copy()
dates = sorted(df.date.unique()); med = np.median([eff[d] for d in dates])
df["tape"] = np.where(df.eff >= med, "trend", "chop")
mid = dates[len(dates) // 2]
print(f"HOLD {H} sessions | {len(dates)} dates {dates[0]}..{dates[-1]} | {len(df)} events | SPY eff median {med:.3f} | "
      f"chop {df[df.tape=='chop'].date.nunique()} dates, trend {df[df.tape=='trend'].date.nunique()} dates | halves split at {mid}")
print(f"all-picks raw mean fwd: {pp(df[f'lr{H}'].mean()):.2f}% per event; per-date mean {pp(df.groupby('date')[f'lr{H}'].mean().mean()):.2f}% "
      f"(chop {pp(df[df.tape=='chop'].groupby('date')[f'lr{H}'].mean().mean()):.2f}, trend {pp(df[df.tape=='trend'].groupby('date')[f'lr{H}'].mean().mean()):.2f})")
def bd(m, sub=None):
    f = df[m] if sub is None else df[m & sub]
    return f.groupby("date").sp.mean()
def row(name, m):
    b = bd(m); o = {"rule": name, "picks/day": df[m].groupby("date").size().reindex(dates).fillna(0).mean(), "dates": len(b),
                    "all": pp(b.mean()), "%dates>0": 100 * (b > 0).mean()}
    for lab, sub in (("Jun-Aug", df.date < mid), ("Sep-Dec", df.date >= mid)):
        o[lab] = pp(bd(m, sub).mean())
    for t in ("chop", "trend"):
        bt = bd(m, df.tape == t); o[t] = pp(bt.mean()); o[t + "%>0"] = 100 * (bt > 0).mean()
    return o
pr = df.pr; ext = df.atr_ext_50
rules = [("all (baseline)", pr >= 0), ("top20_run20", pr >= .8), ("skip_top20_run20", pr < .8),
         ("top10_run20", pr >= .9), ("bottom50_run20", pr <= .5)]
rules += [(f"Q{q}_run20" + (" (low)" if q == 1 else " (high)" if q == 5 else ""), (pr > (q - 1) / 5) & (pr <= q / 5)) for q in range(1, 6)]
rules += [("top20_run20 & ext<2.5", (pr >= .8) & (ext < 2.5)), ("top20_run20 & ext>=2.5", (pr >= .8) & (ext >= 2.5))]
t = pd.DataFrame([row(n, m) for n, m in rules])
print("\n### Per-date excess vs same-day all-picks mean (pp); '%>0' = share of dates positive")
print(t.to_string(index=False, float_format=lambda x: f"{x:.2f}"))
print(f"(ext coverage {100*ext.notna().mean():.0f}% of events; ext rules use only rows with ext)")
# --- tail check
df["tailw"] = df.groupby("date")[f"lr{H}"].rank(pct=True) > .9
run = pr >= .8
print("\n### Tail winners (top 10% of picks that day by fwd return) vs top-20% 20d runners")
for lab, sub in (("all", df.tape.notna()), ("chop", df.tape == "chop"), ("trend", df.tape == "trend")):
    d = df[sub]; tw = d[d.tailw]; rr = run[sub]
    print(f"{lab}: tail winners {len(tw)}; share from runners {100*(rr[d.tailw]).mean():.1f}% vs runner share of pool {100*rr.mean():.1f}% "
          f"(share of runners that are tail winners {100*d[rr].tailw.mean():.1f}% vs rest {100*d[~rr].tailw.mean():.1f}%)")
    # also the losing tail
    bt = d.groupby("date")[f"lr{H}"].rank(pct=True) <= .1
    print(f"    worst-10% losers: share from runners {100*(rr[bt]).mean():.1f}%")
    print(f"    mean fwd %: runners {pp(d[rr][f'lr{H}'].mean()):.2f} vs rest {pp(d[~rr][f'lr{H}'].mean()):.2f}; "
          f"mean fwd in ATR: runners {d[rr].fwd_atr.mean():.2f} vs rest {d[~rr].fwd_atr.mean():.2f} "
          f"(median ATR: {d[rr].fwd_atr.median():.2f} vs {d[~rr].fwd_atr.median():.2f}); "
          f"p90 fwd % runners {pp(d[rr][f'lr{H}'].quantile(.9)):.1f} vs rest {pp(d[~rr][f'lr{H}'].quantile(.9)):.1f}")
