# ruff: noqa  (research script; plan and pass bars: knowledge/investigations/dated-rereads-2027-01.md)
"""dated_rereads.py — rule 20 rerun of three Top 30 reads on the dated $1B+ panel (2027-01-02, ours).

Reads (plan and bars fixed first in knowledge/investigations/dated-rereads-2027-01.md):
  a) U&R of the prior low when the Nasdaq 100 sits under 1 ATR above a fresh pullback low (audit bucket "0-1")
  b) same-bet winner clustering (audit section C, unchanged method)
  c) report-week cost (8-K 2.02 within 15 days of the prior close) and the size line
List (ours): each session the 30 highest 2*r63+r126+r189+r252 among liquid members at the close (ties by 50-day $vol),
  members by the repo's gate (signals.py load("wide")): dated mcap >= floor, else $20M+ 50-day $vol where no share count.
  Liquid = 50-day $vol >= $20M and raw close >= $5. Rebuilt per floor ($1B / $5B / $10B) and once more on members that
  are also in today's survivor file (the survivorship check on the same bars).
  LIST=app (default): the app's own Top 30 rule (analyze_entries_exits --app-list) on dated members; LIST=composite: the
  first run, 30 highest composite scores (kept as run, it did not match the saved file's trade counts).
  13 five-letter tickers ending in D that copy a base ticker (ACCHD = ACCH) are left out.
Trades: on the list at the prior close, then
  pdh: high > prior high, fill max(open, prior high), stop prior-day low (a same-day touch of the stop = -1R at the stop);
  uar: low < prior low and close > prior low, fill the close, stop that day's low.
Exit: stop (gap below -> open), else the first close under the 50-day SMA from the next session, 250 sessions at most;
  a name that ends exits at its last close. R = (exit - fill) / (fill - stop), no floor, no cap.
Inputs:
  EL=/tmp/el   wide_{O,H,L,C,V,RAW,SHR}.npy + wide_meta.pkl from scripts/early_leaders_hold/build_wide_panel.py
               (defeatbeta/yahoo-finance-data, downloaded 2027-01-02)
  PF=/mnt/project-files   PF/studies/bottom_confirm/data/rows.parquet (^NDX bounce rows, as the audit)
                          PF/data/us_daily_ohlcv_2008_2026.parquet (only its symbol list: today's survivor names)
  knowledge/entry_risk/sec_8k_item202_dates.csv.gz (the SEC dates, in the repo)
Rerun:  EL=/tmp/el PF=/mnt/project-files python3 -I scripts/rules_audit/dated_rereads.py
  -> knowledge/rules_audit/dated_rereads.json (check figure printed at the end)
"""
import os, sys, json
from pathlib import Path
import numpy as np, pandas as pd

EL = Path(os.environ.get("EL", "/tmp/el")); PF = os.environ.get("PF", "/mnt/project-files")
REPO = Path(os.environ.get("REPO", Path(__file__).resolve().parents[2])); OUT = REPO / "knowledge/rules_audit/dated_rereads.json"
START, MAXH = "2018-01-02", 250

m = pd.read_pickle(EL / "wide_meta.pkl"); dates = pd.DatetimeIndex(m["dates"]); names = list(m["names"]); T, N = len(dates), len(names)
ld = lambda k: np.load(EL / f"wide_{k}.npy")
Oraw, Hraw, Lraw, Craw = (ld(k) for k in "OHLC")
C = pd.DataFrame(Craw).ffill(limit=5).to_numpy(np.float32); V = np.nan_to_num(ld("V"))
raw = pd.DataFrame(ld("RAW")).ffill(limit=5).to_numpy(np.float32); mcap = ld("SHR") * C
roll = lambda X, n: pd.DataFrame(X).rolling(n, min_periods=n).mean().to_numpy(np.float32)
dv = roll(C * V, 50); s50 = roll(C, 50)
bench = np.isin(names, ["SPY", "QQQ", "IWM"])
dupD = np.array([len(x) == 5 and x.endswith("D") and x[:-1] in set(names) for x in names])   # ACCHD = ACCH: one company twice (ours, 13 names)
bench = bench | dupD
pc = np.vstack([C[:1], C[:-1]]); tr = np.maximum(Hraw - Lraw, np.maximum(abs(Hraw - pc), abs(Lraw - pc)))
ATR = pd.DataFrame(tr).ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().to_numpy(np.float32)
S = np.zeros_like(C)
for w, k in zip((63, 126, 189, 252), (2, 1, 1, 1)):
    r = np.full_like(C, np.nan); r[w:] = C[w:] / C[:-w] - 1; S = S + k * r
lastbar = np.array([np.max(np.where(np.isfinite(Craw[:, j]))[0], initial=-1) for j in range(N)])
surv_names = set(pd.read_parquet(f"{PF}/data/us_daily_ohlcv_2008_2026.parquet", columns=["Close"]).index.get_level_values(0).unique())
surv = np.isin(names, list(surv_names))
t0 = dates.searchsorted(pd.Timestamp(START))


def members(floor):
    return np.where(np.isfinite(mcap), mcap >= floor, dv >= 20e6) & np.isfinite(C) & ~bench


LIST = os.environ.get("LIST", "app")   # "app" (default) or "composite" (the first run, kept as run)
sys.path.insert(0, str(REPO / "scripts"))
dv20 = roll(C * V, 20) / 1e6; hi252 = pd.DataFrame(C).rolling(252, min_periods=252).max().to_numpy(np.float32)
ext = (C - s50) / ATR; h52 = (C / hi252 - 1) * 100


def app_list(floor, survivors_only=False):
    """The app's list on dated members (as analyze_entries_exits.build --app-list): RS rating = rs_score ranked among
    that day's members (theme_radar.rs_score weights), pre = close over the 50-day, 20-day $vol >= $15M, within 20% of
    the 52-week closing high; top 30 by rating + 0.5 x $vol percentile; now = on & the Focus gate (0 < ext <= 4 ATR);
    eligible = now (the saved Top 30 file's pdh and uar); RECENT=1 adds the `recent` list (on it in the last 25 closes)."""
    from theme_radar import rs_score
    mem = members(floor) & np.isfinite(C)
    if survivors_only: mem = mem & surv[None, :]
    sc = rs_score(pd.DataFrame(C)).where(pd.DataFrame(mem))   # returns over the full price history, ranked among that day's members
    rs = (sc.rank(axis=1, pct=True) * 99).clip(lower=1).round().to_numpy()
    dvp = pd.DataFrame(np.where(mem, dv20, np.nan)).rank(axis=1, pct=True).to_numpy()
    pre = mem & (C > s50) & (dv20 >= 15) & (h52 >= -20) & np.isfinite(rs)
    key = np.where(pre, rs + 0.5 * np.nan_to_num(dvp), -np.inf)
    on = np.zeros_like(pre)
    for t in range(t0 - 30, T):
        k = np.where(pre[t])[0]
        if len(k): on[t, k[np.argsort(-key[t, k], kind="stable")[:30]]] = True
    now = on & (ext > 0) & (ext <= 4)
    recent = pd.DataFrame(on).rolling(25, min_periods=1).max().to_numpy().astype(bool) & (dv20 >= 15) & (ext <= 4)
    return (now | recent) if os.environ.get("RECENT") == "1" else now


def trades(floor, survivors_only=False):
    uni = members(floor) & (dv >= 20e6) & (raw >= 5)
    if survivors_only: uni = uni & surv[None, :]
    EL_ = app_list(floor, survivors_only) if LIST == "app" else None
    rows = []
    for t in range(t0 - 1, T - 1):
        if LIST == "app":
            o = np.where(EL_[t])[0]
        else:
            ok = np.where(uni[t] & np.isfinite(S[t]))[0]
            if len(ok) < 30: continue
            o = ok[np.lexsort((-dv[t, ok], -S[t, ok]))][:30]
        e = t + 1
        for j in o:
            h0, l0, h1, l1, o1, c1 = Hraw[t, j], Lraw[t, j], Hraw[e, j], Lraw[e, j], Oraw[e, j], Craw[e, j]
            if not np.all(np.isfinite([h0, l0, h1, l1, o1, c1])): continue
            if h1 > h0:
                fill = max(o1, h0); stop = l0
                if fill > stop: rows.append((e, j, "pdh", fill, stop))
            if l1 < l0 and c1 > l0 and c1 > l1:
                rows.append((e, j, "uar", c1, l1))
    D = pd.DataFrame(rows, columns=["e", "j", "kind", "fill", "stop"])
    R = np.empty(len(D)); XD = np.empty(len(D), np.int64)
    for i, (e, j, kind, fill, stop) in enumerate(D.itertuples(index=False)):
        risk = fill - stop; end = min(T - 1, e + MAXH, lastbar[j]); x = None
        if kind == "pdh" and Lraw[e, j] <= stop: x, xd = stop, e
        if x is None:
            k = np.arange(e + 1, end + 1)
            if len(k):
                oo, ll, cc, ss = Oraw[k, j], Lraw[k, j], Craw[k, j], s50[k, j]
                gap = oo <= stop; hit = ll <= stop; below = cc < ss
                f = np.where(gap | hit | below)[0]
                if len(f):
                    q = f[0]; xd = k[q]
                    x = oo[q] if gap[q] else (stop if hit[q] else cc[q])
            if x is None: x, xd = C[end, j], end
        R[i] = (x - fill) / risk; XD[i] = xd
    D["R"] = R; D["xd"] = XD
    D["date"] = dates[D.e]; D["prev"] = dates[D.e - 1]; D["sym"] = np.array(names)[D.j]; D["year"] = D.date.dt.year
    D["stop_atr"] = (D.fill - D.stop) / ATR[D.e - 1, D.j]; D["surv"] = surv[D.j]
    return D[np.isfinite(D.R)].reset_index(drop=True)


def ev(x):
    x = pd.Series(x).dropna()
    if len(x) < 5: return {"n": int(len(x))}
    return {"n": int(len(x)), "mean": round(float(x.mean()), 4), "median": round(float(x.median()), 4), "win": round(float((x > 0).mean()), 4),
            "avg_win": round(float(x[x > 0].mean()), 3), "avg_loss": round(float(x[x <= 0].mean()), 3),
            "share_5r": round(float((x >= 5).mean()), 4), "share_le_-1.5R": round(float((x <= -1.5).mean()), 4)}


def halves(d): return {"2018-21": ev(d[d.year <= 2021].R), "2022-26": ev(d[d.year >= 2022].R)}


# ---- a) fresh-low U&R ----
B0 = pd.read_parquet(f"{PF}/studies/bottom_confirm/data/rows.parquet")
nd = B0[B0.mkt == "^NDX"][["date", "low_id", "j", "bounce_atr"]].copy(); nd["date"] = pd.to_datetime(nd.date)
nd = nd.sort_values("j").drop_duplicates("date", keep="last").set_index("date")


def read_a(D):
    U = D[D.kind == "uar"].copy()
    U["after_low"] = U.prev.isin(nd.index); U["bounce"] = U.prev.map(nd.bounce_atr); U["low_id"] = U.prev.map(nd.low_id)
    U["bb"] = np.where(U.after_low, pd.cut(U.bounce, [-1, 1, 2, 3, 4, 99], labels=["0-1", "1-2", "2-3", "3-4", "4+"]).astype(str), "other")
    base = U.R.mean(); cut = U[U.bb == "0-1"]
    st = cut.groupby("low_id").R.mean()
    o = {"uar_list": ev(U.R), "uar_list_halves": halves(U), "by_bucket": {b: ev(g.R) for b, g in U.groupby("bb")},
         "cut_halves": halves(cut), "gap_R": round(float(cut.R.mean() - base), 4),
         "stretches": {"n": int(len(st)), "ahead_of_uar_list": int((st > base).sum()), "mean_of_means": round(float(st.mean()), 4)},
         "cut_by_year": {int(y): round(float(g.R.mean()), 3) for y, g in cut.groupby("year")},
         "cut_stop_ge_0.1": ev(cut[cut.stop_atr >= .1].R), "uar_stop_ge_0.1": ev(U[U.stop_atr >= .1].R),
         "cut_surv_vs_gone": {"survivor_names": ev(cut[cut.surv].R), "not_in_survivor_file": ev(cut[~cut.surv].R)}}
    hv = o["cut_halves"]; uh = o["uar_list_halves"]
    o["bars"] = {"gap_ge_0.3": o["gap_R"] <= -0.3, "n_ge_200": len(cut) >= 200,
                 "both_halves_behind": all(hv[h].get("mean", 9) < uh[h].get("mean", -9) for h in hv),
                 "under_half_stretches_ahead": o["stretches"]["ahead_of_uar_list"] < o["stretches"]["n"] / 2}
    return o


# ---- b) same-bet winners ----
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import squareform
LR = np.full_like(C, np.nan, dtype=np.float64); LR[1:] = np.log(C[1:].astype(float) / C[:-1])
spy = LR[:, names.index("SPY")]


def read_b(D, cut=0.5):
    D = D.assign(_k=D.kind.map({"pdh": 0, "uar": 1})).sort_values(["e", "j", "_k"]).drop_duplicates(["e", "j"])
    rows = []
    for e, g in D.groupby("e"):
        i = e - 1
        if len(g) < 4 or i < 61: continue
        js = g.j.to_numpy(); w = LR[i - 59:i + 1][:, js]; sp = np.nan_to_num(spy[i - 59:i + 1])
        ok = np.isfinite(w).sum(0) >= 55; js = js[ok]; w = w[:, ok]; gg = g[ok]
        if len(js) < 4: continue
        w0 = np.nan_to_num(w); b = np.array([np.cov(w0[:, c], sp)[0, 1] for c in range(w0.shape[1])]) / np.var(sp, ddof=1)
        res = pd.DataFrame(w - np.outer(sp, b)); cr = np.nan_to_num(res.corr().values, nan=0); np.fill_diagonal(cr, 1)
        lab = fcluster(linkage(squareform(1 - cr, checks=False), "average"), 1 - cut, "distance")
        same = lab[:, None] == lab[None, :]; np.fill_diagonal(same, False); diff = ~same; np.fill_diagonal(diff, False)
        for evn, flag in (("won", gg.R.to_numpy() >= 2), ("lost", gg.R.to_numpy() <= -0.9)):
            a = flag[:, None]; bb = flag[None, :]
            rows.append(dict(event=evn, date=dates[e], s_num=(a & bb & same).sum(), s_den=(a & same).sum(), d_num=(a & bb & diff).sum(), d_den=(a & diff).sum()))
    R3 = pd.DataFrame(rows); out = {}
    lift = lambda s: float((s.s_num / s.s_den) / (s.d_num / s.d_den)) if s.s_den and s.d_den and s.d_num else float("nan")
    rng = np.random.default_rng(0)
    for evn, g in R3.groupby("event"):
        Sg = g[["s_num", "s_den", "d_num", "d_den"]].sum(); W = g.groupby(g.date.dt.strftime("%G-%V"))[["s_num", "s_den", "d_num", "d_den"]].sum().values
        bs = [((s[0] / s[1]) / (s[2] / s[3])) for s in (W[rng.integers(0, len(W), len(W))].sum(0) for _ in range(1000)) if s[1] > 0 and s[3] > 0 and s[2] > 0]
        out[evn] = {"dates": int(g.date.nunique()), "pairs_same": int(Sg.s_den), "hits_same": int(Sg.s_num), "pairs_diff": int(Sg.d_den), "p_same": round(float(Sg.s_num / Sg.s_den), 4), "p_diff": round(float(Sg.d_num / Sg.d_den), 4), "lift": round(lift(Sg), 3),
                    "range95": [round(float(x), 3) for x in np.percentile(bs, [2.5, 97.5])],
                    "halves": {h: round(lift(g[(g.date.dt.year <= 2021) == (h == "2018-21")][["s_num", "s_den", "d_num", "d_den"]].sum()), 3) for h in ("2018-21", "2022-26")},
                    "by_year": {int(y): round(lift(h[["s_num", "s_den", "d_num", "d_den"]].sum()), 3) for y, h in g.groupby(g.date.dt.year) if h.s_den.sum() > 20}}
    return out


# ---- c) report week ----
E = pd.read_csv(REPO / "knowledge/entry_risk/sec_8k_item202_dates.csv.gz", parse_dates=["date"]); have = set(E.tk)
E = E.rename(columns={"tk": "sym", "date": "next_filing"}).assign(k=lambda x: x.next_filing.astype("datetime64[ns]")).sort_values("k")


def read_c(D):
    X = D.assign(k=D.prev.astype("datetime64[ns]")).sort_values("k")
    mm = pd.merge_asof(X, E, on="k", by="sym", direction="forward", allow_exact_matches=False)
    mm["days"] = (mm.next_filing - mm.k).dt.days; A = mm[mm.sym.isin(have)].copy()
    A["entry_day"] = A.next_filing.le(A.date)   # filed after the prior close and by the entry day (a weekend or holiday filing included): out at the fill
    A["due"] = A.days.le(15) & ~A.entry_day
    o = {"coverage": {"trades": int(len(mm)), "with_sec_dates": int(len(A)), "with_sec_dates_not_survivor": int((~A.surv).sum()), "filed_by_entry_day": int(A.entry_day.sum()), "after_last_filing_counted_not_due": int(A.next_filing.isna().sum())}}
    A = A[~A.entry_day]
    for kind in ("all", "pdh", "uar"):
        d = A if kind == "all" else A[A.kind == kind]
        o[kind] = {"due": ev(d[d.due].R), "not_due": ev(d[~d.due].R),
                   "due_1.5R_loss_mean": round(float(d[d.due & (d.R <= -1.5)].R.mean()), 3), "not_due_1.5R_loss_mean": round(float(d[~d.due & (d.R <= -1.5)].R.mean()), 3),
                   "due_halves": halves(d[d.due]), "not_due_halves": halves(d[~d.due])}
    a = o["all"]; ratio = a["due"]["share_le_-1.5R"] / a["not_due"]["share_le_-1.5R"]
    o["loss_rate_ratio"] = round(float(ratio), 3); o["size_for_0.5pct"] = round(float(-0.5 / a["due_1.5R_loss_mean"] / 0.5), 3) if a["due_1.5R_loss_mean"] < 0 else None
    o["bars"] = {"loss_rate_ratio_ge_1.5": ratio >= 1.5, "avg_1.5R_loss_in_-2.5_to_-3.5": -3.5 <= a["due_1.5R_loss_mean"] <= -2.5}
    return o


if __name__ == "__main__":
    which = sys.argv[1:] or ["a", "b", "c"]
    allres = json.loads(OUT.read_text()) if OUT.exists() else {}
    res = allres.get(f"{LIST}_list", {})
    runs = {"dated_1B": (1e9, False), "dated_5B": (5e9, False), "dated_10B": (10e9, False), "survivor_names_1B": (1e9, True)}
    for key, (fl, so) in runs.items():
        D = trades(fl, so); res.setdefault(key, {})["trades"] = {"n": int(len(D)), "by_kind": {k: ev(g.R) for k, g in D.groupby("kind")}, "not_in_survivor_file": int((~D.surv).sum())}
        if "a" in which: res[key]["a_fresh_low_uar"] = read_a(D)
        if "b" in which and key in ("dated_1B", "dated_5B", "survivor_names_1B"): res[key]["b_same_bet"] = read_b(D)
        if "c" in which: res[key]["c_report_week"] = read_c(D)
        print(key, json.dumps({k: v for k, v in res[key].items() if k != "trades"}, default=str)[:1500], flush=True)
    clean = lambda o: {k: clean(v) for k, v in o.items()} if isinstance(o, dict) else ([clean(v) for v in o] if isinstance(o, list) else (None if isinstance(o, float) and not np.isfinite(o) else (bool(o) if isinstance(o, np.bool_) else o)))
    allres[f"{LIST}_list"] = res
    OUT.parent.mkdir(exist_ok=True); OUT.write_text(json.dumps(clean(allres), indent=1, default=str, allow_nan=False))
    print("check figure:", LIST, "dated_1B a gap_R", res["dated_1B"].get("a_fresh_low_uar", {}).get("gap_R"))
