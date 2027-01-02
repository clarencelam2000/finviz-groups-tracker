# ruff: noqa  (research script copied as run; see knowledge/vol-forecast-2027-01.md / knowledge/investigations/rules-audit-2027-01-02.md)
"""Rereads asked for by the repo's study rules (audit 2027-01-02, knowledge/investigations/rules-audit-2027-01-02.md).

Each 2027-01 study (entry risk, same bet, bottom confirmation, vol forecast) is read again on the list the owner trades:
the app's Top 30 by RS, 2018-26, through its own entries (pdh = prior-day-high break, uar = U&R of the prior low,
u21 = 21EMA U&R), with the app's current exits (r_eng_no2c) and the 50-day close exit (r_s50a). EV notes come from
scripts/eval_harness.distribution. Every input is read at the PRIOR session's close (rule 21: pdh fills intraday).

Inputs (PF = the channel folder that holds the frozen copies; set PF and REPO below):
  REPO/knowledge/entries_exits/top30_trades.csv.gz       saved Top 30 trades (in the repo)
  PF/data/sec_8k_item202_dates.csv                       = knowledge/entry_risk/sec_8k_item202_dates.csv.gz (gunzip)
  PF/data/us_daily_ohlcv_2008_2026.parquet               yfinance panel, 2,153 stocks listed today, sha256 0c21d48a8178be64...
  PF/studies/bottom_confirm/data/rows.parquet            built by scripts/bottom_confirm/build.py (sha256 645e4f2c...)
  PF/studies/bottom_confirm/raw/extra_yahoo.pkl          yfinance QQQ/SPY/indexes, auto_adjust=True, pulled 2027-01-01 (23461503...)
  PF/studies/timesfm_stocks/rows.parquet                 TimesFM forecasts, 147 stocks + 15 ETFs, scripts/vol_forecast/timesfm_study.py (c076353c...)
Sections: A report due within 15 days on Top 30 trades; B Nasdaq 100 bounce off a pullback low as a gate;
C same-group trades stop out / win together; D 60-day ATR% quintiles and TimesFM vol IC by year; E step-2 R floor.
Run: PYTHONPATH=scripts python3 scripts/rules_audit/top30_rereads.py   (about 30 seconds) -> results.json
Check figures: A.all.due.mean 0.1096 (n 4,211) vs A.all.not_due.mean 0.2302; C["won|0.5"].lift 1.449; B.uar["0-1"].mean -0.4337.
"""
import json, os, numpy as np, pandas as pd
from eval_harness import distribution
PF = os.environ.get("PF", "/mnt/project-files"); REPO = os.environ.get("REPO", os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
T = pd.read_csv(f"{REPO}/knowledge/entries_exits/top30_trades.csv.gz", parse_dates=["date"])
T["year"] = T.date.dt.year
APP, S50 = "r_eng_no2c", "r_s50a"
def ev(d, col=APP):
    if len(d) < 5: return {"n": len(d)}
    x = distribution(d[col].values, years=d.year.values, dates=d.date.values)
    keep = ["n", "mean", "median", "win", "avg_win", "avg_loss", "share_5r", "share_10r", "h1", "h2", "years_pos", "worst_year", "streak"]
    o = {k: (round(float(x[k]), 4) if isinstance(x.get(k), (int, float, np.floating, np.integer)) else x.get(k)) for k in keep if k in x}
    o["share_le_-1.5R"] = round(float((d[col] <= -1.5).mean()), 4)
    o["years"] = int(d.year.nunique())
    return o
out = {}
# prior session date for every trade (from the trade file's own calendar + panel)
P = pd.read_parquet(f"{PF}/data/us_daily_ohlcv_2008_2026.parquet")
cal = pd.DatetimeIndex(sorted(P.index.get_level_values(1).unique())) if isinstance(P.index, pd.MultiIndex) else None
if cal is None:
    P = P.set_index(["tk", "Date"]).sort_index(); cal = pd.DatetimeIndex(sorted(P.index.get_level_values(1).unique()))
pos = {d: i for i, d in enumerate(cal)}
cal = cal.astype("datetime64[ns]"); pos = {d: i for i, d in enumerate(cal)}
T["prev"] = [cal[pos[d] - 1] if d in pos and pos[d] > 0 else pd.NaT for d in T.date]
T["prev"] = pd.to_datetime(T.prev).astype("datetime64[ns]"); T["date"] = T.date.astype("datetime64[ns]")

# ---------- A. Step 2 on the Top 30: report due within 15 calendar days of the prior close ----------
E = pd.read_csv(f"{PF}/data/sec_8k_item202_dates.csv", parse_dates=["date"])
have = set(E.tk)
E["date"] = E.date.astype("datetime64[ns]"); E = E.sort_values("date")
T = T.sort_values("prev")
m = pd.merge_asof(T.dropna(subset=["prev"]).rename(columns={"prev": "k"}), E.rename(columns={"tk": "sym", "date": "next_filing"}).assign(k=lambda x: x.next_filing),
                  on="k", by="sym", direction="forward", allow_exact_matches=False)
m["days"] = (m.next_filing - m.k).dt.days
A = m[m.sym.isin(have)].copy()
A["filed_on_entry_day"] = A.next_filing.eq(A.date)   # the report came out before or at the fill: its gap is behind the trade
A["due"] = A.days.le(15) & ~A.filed_on_entry_day
A["due_bin"] = pd.cut(A.days.fillna(999), [0, 5, 10, 15, 30, 60, 9999], labels=["1-5", "6-10", "11-15", "16-30", "31-60", "61+/none"])
outA = {"coverage": {"trades": len(m), "with_dates": len(A), "no_sec_dates": int(len(m) - len(A)), "after_last_filing": int(A.next_filing.isna().sum()), "filed_on_entry_day": int(A.filed_on_entry_day.sum())}, "filed_on_entry_day": ev(A[A.filed_on_entry_day])}
A = A[~A.filed_on_entry_day].copy()
for kind in ["all", "pdh", "uar", "u21"]:
    d = A if kind == "all" else A[A.kind == kind]
    outA[kind] = {"due_1.5R_losses_mean_R": round(float(d[d.due & (d[APP] <= -1.5)][APP].mean()), 3), "not_due_1.5R_losses_mean_R": round(float(d[~d.due & (d[APP] <= -1.5)][APP].mean()), 3), "due": ev(d[d.due]), "not_due": ev(d[~d.due]), "due_s50": ev(d[d.due], S50), "not_due_s50": ev(d[~d.due], S50),
                  "by_days": {str(b): ev(g) for b, g in d.groupby("due_bin", observed=True)}}
# stop-width table (rule 7)
A["sw"] = pd.cut(A.stop_atr, [0, .05, .1, .25, .5, 1, 99], labels=["0-0.05", "0.05-0.1", "0.1-0.25", "0.25-0.5", "0.5-1", "1+"])
outA["stop_width"] = {str(b): {"due": ev(g[g.due]), "not_due": ev(g[~g.due])} for b, g in A.groupby("sw", observed=True)}
outA["check_stop_ge_0.1"] = {"due": ev(A[A.due & (A.stop_atr >= .1)]), "not_due": ev(A[~A.due & (A.stop_atr >= .1)])}
# tape: QQQ above / below its 200-day at the prior close
X = pd.read_pickle(f"{PF}/studies/bottom_confirm/raw/extra_yahoo.pkl")
q = X["Close"]["QQQ"].dropna() if "Close" in X.columns.get_level_values(0) else X.xs("QQQ", axis=1, level=-1)["Close"].dropna()
q.index = pd.to_datetime(q.index).tz_localize(None)
up = (q > q.rolling(200).mean()).reindex(cal).ffill()
A["tape_up"] = A.k.map(up)
outA["tape"] = {f"qqq_{'above' if t else 'below'}_200": {"due": ev(g[g.due]), "not_due": ev(g[~g.due])} for t, g in A.groupby("tape_up")}
outA["by_year"] = {int(y): {"due": ev(g[g.due]), "not_due": ev(g[~g.due])} for y, g in A.groupby("year")}
out["A_earnings_top30"] = outA

# ---------- B. Bottom confirmation as a gate on the Top 30 ----------
B0 = pd.read_parquet(f"{PF}/studies/bottom_confirm/data/rows.parquet")
nd = B0[B0.mkt == "^NDX"][["date", "low_id", "j", "bounce_atr"]].copy(); nd["date"] = pd.to_datetime(nd.date)
nd = nd.sort_values("j").drop_duplicates("date", keep="last").set_index("date")
T2 = T.dropna(subset=["prev"]).copy()
T2["after_low"] = T2.prev.isin(nd.index)
T2["bounce"] = T2.prev.map(nd.bounce_atr); T2["low_id"] = T2.prev.map(nd.low_id)
T2["bb"] = np.where(T2.after_low, pd.cut(T2.bounce, [-1, 1, 2, 3, 4, 99], labels=["0-1", "1-2", "2-3", "3-4", "4+"]).astype(str), "not 1-15 sessions after a Nasdaq 100 pullback low")
outB = {}
for kind in ["all", "pdh", "uar", "u21"]:
    d = T2 if kind == "all" else T2[T2.kind == kind]
    outB[kind] = {"list": ev(d), **{b: ev(g) for b, g in d.groupby("bb")}, "s50": {b: ev(g, S50) for b, g in d.groupby("bb")}}
# by stretch (each pullback low is one stretch): share of lows whose trades beat the list
L = T2[T2.after_low]
base = T2[APP].mean()
def stretches(Ld, base):
    st = Ld.groupby(["low_id", "bb"])[APP].agg(["mean", "size"]).reset_index()
    return {b: {"stretches": int(len(g)), "ahead_of_list": int((g["mean"] > base).sum()), "list_mean": round(float(base), 3),
                "mean_of_stretch_means": round(float(g["mean"].mean()), 3),
                "trim_best3_worst3": round(float(g.sort_values("mean").iloc[3:-3]["mean"].mean()), 3) if len(g) > 8 else None}
            for b, g in st.groupby("bb")}
outB["by_stretch"] = stretches(L, base)                                    # all kinds vs the whole list's mean
outB["by_stretch_kind"] = {k: stretches(L[L.kind == k], T2[T2.kind == k][APP].mean()) for k in ["pdh", "uar", "u21"]}
outB["by_year"] = {int(y): {b: ev(g) for b, g in d.groupby("bb")} for y, d in T2.groupby("year")}
out["B_bottom_gate_top30"] = outB

# ---------- C. Same-bet on the Top 30: do same-group trades stop out together? ----------
C = P["Close"].unstack(0) if isinstance(P.index, pd.MultiIndex) else None
lr = np.log(C).diff()
spy = None
try:
    spy = np.log(X["Close"]["SPY"] if ("Close", "SPY") in X.columns else pd.read_pickle(f"{PF}/studies/bottom_confirm/data/yahoo_adj.pkl")["Close"]["SPY"]).diff()
except Exception:
    spy = np.log(pd.read_pickle(f"{PF}/studies/bottom_confirm/data/yahoo_adj.pkl")["Close"]["SPY"]).diff()
spy.index = pd.to_datetime(spy.index).tz_localize(None); spy = spy.reindex(lr.index)
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import squareform
rows = []
T3 = T.dropna(subset=["prev"]).copy(); T3["lost"] = T3[APP] <= -0.9; T3["won"] = T3[APP] >= 2
KIND_ORDER = {"pdh": 0, "uar": 1, "u21": 2}   # one trade per stock a day: a stock with two entries that day keeps pdh, then uar, then u21
for d, g in T3.groupby("date"):
    g = g.assign(_k=g.kind.map(KIND_ORDER)).sort_values(["sym", "_k"]).drop_duplicates("sym")
    syms = [s for s in g.sym if s in lr.columns]
    if len(syms) < 4 or g.prev.iloc[0] not in lr.index: continue
    i = lr.index.get_loc(g.prev.iloc[0])
    if i < 61: continue
    w = lr[syms].iloc[i - 59:i + 1]; sp = spy.iloc[i - 59:i + 1]
    ok = w.notna().sum() >= 55; syms = [s for s in syms if ok[s]]
    if len(syms) < 4: continue
    w = w[syms]; b = w.apply(lambda c: np.cov(c.fillna(0), sp.fillna(0))[0, 1] / np.var(sp.fillna(0), ddof=1))
    res = w - np.outer(sp.fillna(0), b)
    cr = np.nan_to_num(res.corr().values, nan=0); np.fill_diagonal(cr, 1)
    gi = g.set_index("sym")
    for ev_name in ("lost", "won"):
      lost = gi.loc[syms, ev_name].values
      for cut in (0.4, 0.5, 0.6):
        Z = linkage(squareform(1 - cr, checks=False), "average"); lab = fcluster(Z, 1 - cut, "distance")
        same = lab[:, None] == lab[None, :]; np.fill_diagonal(same, False); diff = ~same; np.fill_diagonal(diff, False)
        Aa = lost[:, None]; Bb = lost[None, :]
        rows.append(dict(event=ev_name, date=d, cut=cut, n=len(syms), s_num=(Aa & Bb & same).sum(), s_den=(Aa & same).sum(), d_num=(Aa & Bb & diff).sum(), d_den=(Aa & diff).sum()))
R3 = pd.DataFrame(rows)
def lift(g):
    S = g[["s_num", "s_den", "d_num", "d_den"]].sum(); return float((S.s_num / S.s_den) / (S.d_num / S.d_den)), float(S.s_num / S.s_den), float(S.d_num / S.d_den)
outC = {}
rng = np.random.default_rng(0)
for (evn, cut), g in R3.groupby(["event", "cut"]):
    l, ps, pd_ = lift(g); wk = g.date.dt.strftime("%G-%V"); W = g.groupby(wk)[["s_num", "s_den", "d_num", "d_den"]].sum().values
    bs = [((s[0] / s[1]) / (s[2] / s[3])) for s in (W[rng.integers(0, len(W), len(W))].sum(0) for _ in range(1000)) if s[1] > 0 and s[3] > 0 and s[2] > 0]
    yrs = {int(y): round(lift(h)[0], 3) for y, h in g.groupby(g.date.dt.year) if h.s_den.sum() > 20}
    halves = {"2018-21": round(lift(g[g.date.dt.year <= 2021])[0], 3), "2022-26": round(lift(g[g.date.dt.year >= 2022])[0], 3)}
    outC[f"{evn}|{cut}"] = dict(dates=int(g.date.nunique()), avg_names=round(float(g.n.mean()), 1), p_same=round(ps, 3), p_diff=round(pd_, 3), lift=round(l, 3),
                          range95=[round(float(x), 3) for x in np.percentile(bs, [2.5, 97.5])], halves=halves, by_year=yrs)
out["C_same_bet_top30"] = outC

# ---------- D. Vol forecast as a feature on the Top 30 (ATR60% at the prior close) ----------
H, Lw = P["High"].unstack(0), P["Low"].unstack(0)
pc = C.shift(1); tr = np.maximum(H - Lw, np.maximum((H - pc).abs(), (Lw - pc).abs()))
atr60p = (tr.rolling(60).mean() / C)
T4 = T.dropna(subset=["prev"]).copy()
T4["atr60p"] = [atr60p.at[p, s] if (s in atr60p.columns and p in atr60p.index) else np.nan for p, s in zip(T4.prev, T4.sym)]
T4 = T4.dropna(subset=["atr60p"])
# fifths cut on the PRIOR calendar year's trades (no look-ahead); 2018 uses its own cuts (no earlier trades)
cuts = {y: g.atr60p.quantile([.2, .4, .6, .8]).values for y, g in T4.groupby("year")}
T4["q"] = [int(np.searchsorted(cuts.get(y - 1, cuts[y]), v, side="right")) + 1 for y, v in zip(T4.year, T4.atr60p)]
outD = {"coverage": len(T4)}
for kind in ["all", "pdh", "uar", "u21"]:
    d = T4 if kind == "all" else T4[T4.kind == kind]
    outD[kind] = {f"Q{int(k)}": ev(g) for k, g in d.groupby("q")}
    outD[kind]["cuts_atr60_pct_by_year"] = {int(y): [round(float(x), 4) for x in c] for y, c in cuts.items()}
# TimesFM band and trailing vol vs next-20-day vol: rank IC by year and halves (147 stocks)
from eval_harness import rank_ic, ic_summary
V = pd.read_parquet(f"{PF}/studies/timesfm_stocks/rows.parquet"); V = V[~V.tk.str.match(r"^(SPY|QQQ|IWM|SMH|XL[A-Z]{1,2})$")]   # all 15 ETFs out (XLRE, XLC included)
V["date"] = pd.to_datetime(V.date)
icd = {}
for f in ["pband20", "vol20"]:
    ic = rank_ic(V.dropna(subset=[f, "fvol20"]), f, "fvol20", min_n=30)
    icd[f] = {"all": ic_summary(ic, 6), "by_year": {int(y): round(float(s.mean()), 3) for y, s in ic.groupby(pd.to_datetime(ic.index).year)},
              "2018-21": round(float(ic[pd.to_datetime(ic.index).year <= 2021].mean()), 3), "2022-26": round(float(ic[pd.to_datetime(ic.index).year >= 2022].mean()), 3)}
outD["ic_vs_next20_vol"] = icd
out["D_vol_feature_top30"] = outD

# ---------- E. Step 2 on its own panel: what the 0.2-ATR floor dropped ----------
S2 = pd.read_parquet(f"{PF}/studies/step2_landmine/rows.parquet")
trig = S2[S2.trig == True]
out["E_step2_floor"] = {"triggered": int(len(trig)), "dropped_by_floor": int(trig.E.isna().sum()), "share": round(float(trig.E.isna().mean()), 5)}
def clean(o):
    if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, list): return [clean(v) for v in o]
    if isinstance(o, float) and not np.isfinite(o): return None
    return o
out = clean(json.loads(json.dumps(out, default=str)))
json.dump(out, open(os.environ.get("OUT", f"{REPO}/knowledge/rules_audit/top30_rereads.json"), "w"), indent=1, allow_nan=False)
print(json.dumps({k: (v if k != "B_bottom_gate_top30" else {kk: v[kk] for kk in ["all", "by_stretch"]}) for k, v in out.items() if k in ["E_step2_floor", "C_same_bet_top30", "B_bottom_gate_top30"]}, indent=1, default=str)[:6000])
