"""sim_sizing.py — dynamic risk per trade (0.2%..0.5%, and a 0.1% floor variant) vs flat risk, on three trade lists
(leader-greens next/sizing, 2026-12-24).

OWNER rule: risk less than 0.5% of the account per trade, at most, never 1% -> 0.5% is the ceiling of every rule.
OWNER idea under test (his words): "not every trade needs to be 0.5% risk, maybe some can be 0.2% or 0.3% ... based on RS
score, different features, checks that we have championed in Lab tab, market conditions, last ten trades, last twenty
trades, current week batting avg, which type of entries are working better".
Every rule, threshold, mapping, split and test below is OURS.

Families (each rule gives a tier 0..1 at entry; risk = lo + tier*(hi-lo), lo = 0.2% main / 0.1% variant, hi = 0.5%):
  signal   green count, LH score at the break and at the prior close, RS rating, RS rank, stop width in ATR,
           #1 RS in the industry (+ top 10 RS), SPY-linked (60d corr >= 0.5), Lab checklist / tiebreaks / M40 / rested
           leg / market segment (Lab set only)
  market   QQQ over its 200SMA, the Lab's QQQ overheat twin, leaders above their 50SMA, liquid names above their 50SMA,
           VIX level (both directions)
  stream   the set's own last 10/20 closed signals (every signal, not only those taken): mean R / win rate (both directions)
  journal  the account's own closed trades (dynamic): last 10/20/50/100 win rate or mean R, this week's batting average,
           equity vs its 20-day high and its all-time high, losing streak (press-when-hot AND press-when-cold)
  etype    (Lab set) which entry type (prior low, 9/10/21EMA, 50SMA) has made the most R over its last 20/50 closed signals
  learned  walk-forward LightGBM by year (trained on signals closed before the test year) for P(R >= 3), mapped to tiers
           by the training predictions' terciles / quintiles
  combo    the 2018-21 winners of signal + market + stream (static mean of tiers), and + the journal winner
Selection: each rule's setting (threshold x direction x floor) is chosen on 2018-21 MAR (CAGR / max DD) of the slice of the
full run; 2022-26 is reported untouched. Checks: matched-risk flat (flat risk at the rule's average asked risk,
interpolated on the flat frontier 0.1..0.5%), shuffle test (the rule's own tiers permuted across signals, 200 times),
drop the 3 best trades the account itself took (by $ P&L; the rule's run and the flat 0.5% run each drop their own top 3;
fixed 2026-12-24 after review: the first run dropped the list's 3 best signals by R, which the Lab account never took, so
on lab30 it was a no-op), years, trade-order and month-block Monte Carlo of 30% / 50% drawdowns, R-weighted vs
count-weighted expectancy, and how much risk the rule put on the 10R+ winners.

Rerun: python3 -I prep_sizing.py && python3 -I sim_sizing.py     (~15 min a list with 200 shuffles; SETS=... picks lists;
N_SHUF=0 skips the shuffles (~2-3 min for all three lists); SIZING_OUT=<dir> writes outputs there instead of next/sizing/)
Outputs (suffix _<sets>; tables.py merges them): results_all (every run), chosen (the 2018-21 pick per rule, with the
shuffle, drop-top-3 and Monte Carlo checks; there is no separate robustness file), shuffle, years, summary,
curves/equity_<set>__<run>.csv
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/sizing/sim_sizing.py ...`; data
is read from and written to $LG_ROOT/next/sizing/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big scratch
files under $LG_SCRATCH, default /home/claude). Short `python3 -I X.py` lines above name the same script. Full order
and inputs: knowledge/leader-next-2026-12.md § Rerun.
"""
import os as _os
from pathlib import Path as _Path
# Paths (repo copy, 2026-12-24): data lives under LG_ROOT (default: the session folder); code is imported from the
# repo (scripts/leader_greens = the session's code/; this folder = the study's own scripts). Scratch = big local files.
LG = _Path(_os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
SCRATCH = _Path(_os.environ.get("LG_SCRATCH", "/home/claude"))
_HERE = _Path(__file__).resolve().parent
CODE = _HERE.parents[1]  # repo scripts/leader_greens
REPO = CODE.parents[1]
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(CODE))
sys.path.insert(0, str(_HERE))
import numpy as np
import pandas as pd

import lg_core as g
g.PANEL = LG / "panel"; sys.path.append(str(REPO / "scripts"))  # repo copy: follow LG_ROOT
import sizing_lib as S

HERE = Path(f"{LG}/next/sizing")
OUT = Path(_os.environ.get("SIZING_OUT", str(HERE)))  # outputs (inputs always from HERE)
H1 = ("2018-01-01", "2021-12-31")
H2 = ("2022-01-01", "2026-12-31")
FLATS = (0.001, 0.0015, 0.002, 0.0025, 0.003, 0.0035, 0.004, 0.0045, 0.005)
MAPS = {"f20": (0.002, 0.005), "f10": (0.001, 0.005)}
N_SHUF = int(__import__("os").environ.get("N_SHUF", 200))
SETS = tuple(__import__("os").environ.get("SETS", "brk_all,brk_g3,lab30").split(","))


# ------------------------------------------------------------------ rule catalogue
def b(x):
    return np.asarray(x, float)


def tier3(x, lo_max, mid_val):
    x = np.asarray(x, float)
    return np.where(x <= lo_max, 0.0, np.where(x == mid_val, 0.5, 1.0))


def static_rules(X, name):
    """(family, rule, setting, tier array), tier 1 = more risk. Directions: '+' as written, the 'inv' twin added later."""
    R = []
    brk = name.startswith("brk")
    if brk:
        if name == "brk_all":
            R += [("signal", "greens", ">=3", b(X.greens4 >= 3)), ("signal", "greens", "=4", b(X.greens4 == 4)),
                  ("signal", "greens", "3tier", tier3(X.greens4, 2, 3))]
        else:
            R += [("signal", "greens", "=4", b(X.greens4 == 4))]
        R += [("signal", "LH_break", ">=2", b(X.LH_brk >= 2)), ("signal", "LH_break", ">=3", b(X.LH_brk >= 3)),
              ("signal", "LH_break", "3tier", tier3(X.LH_brk, 1, 2))]
    R += [("signal", "LH_prior_close", ">=2", b(X.LH_p >= 2)), ("signal", "LH_prior_close", ">=3", b(X.LH_p >= 3)),
          ("signal", "LH_prior_close", "3tier", tier3(X.LH_p, 1, 2))]
    for th in ((90, 95, 98) if brk else (97, 98, 99)):
        R.append(("signal", "RS_rating", f">={th}", b(X.rs_p >= th)))
    for th in (10, 20, 30):
        R.append(("signal", "RS_rank", f"<={th}", b(X.rs_rank <= th)))
    for th in (0.3, 0.5, 0.7):
        R.append(("signal", "stop_width", f"<={th}ATR", b(X.stop_atr <= th)))
    R.append(("signal", "stop_width", "3tier", np.where(X.stop_atr <= 0.3, 1.0, np.where(X.stop_atr <= 0.6, 0.5, 0.0))))
    R += [("signal", "industry_1", "#1", b(X.ind_rank == 1)), ("signal", "industry_1", "#1&rank<=10", b((X.ind_rank == 1) & (X.rs_rank <= 10)))]
    R += [("signal", "spy_linked", "corr>=0.5", b(X.corr60 >= 0.5)), ("signal", "spy_linked", "corr>=0.3", b(X.corr60 >= 0.3))]
    if name == "lab30":
        R += [("signal", "lab_checklist", "pts>=6", b(X.pts >= 6)), ("signal", "lab_checklist", "pts>=5", b(X.pts >= 5)),
              ("signal", "lab_checklist", "3tier", np.where(X.pts >= 6, 1.0, np.where(X.pts == 5, 0.5, 0.0))),
              ("signal", "lab_checklist", "6/6+tb>=2", b((X.pts >= 6) & (X.tb >= 2))),
              ("signal", "lab_tiebreaks", "tb>=2", b(X.tb >= 2)), ("signal", "lab_m40", "m40<=20", b(X.m40 <= 20)),
              ("signal", "lab_rested", "rested", b((X.leg >= 1.9) & (X.rest >= 3) & ~(X.spk >= 0.6))),
              ("market", "lab_segment", "both", b(X.mkt == 0))]
    R += [("market", "QQQ_200", "above", b(X.q200 == 1)), ("market", "QQQ_twin", "not_overheat", b(X.twin == 0))]
    for th in (50, 65, 80):
        R.append(("market", "leaders_above50", f">={th}", b(X.lead_above50 >= th)))
    for th in (40, 50, 60):
        R.append(("market", "liquid_above50", f">={th}", b(X.liq_above50 >= th)))
    for th in (15, 20, 25):
        R.append(("market", "VIX", f"<={th}", b(X.vix <= th)))
    for n in (10, 20):
        for th in (0.0, 0.5):
            R.append(("stream", f"stream_mR{n}", f">{th}", np.where(X[f"str_mR{n}"].isna(), 0.5, b(X[f"str_mR{n}"] > th))))
        for th in (0.1, 0.2):
            R.append(("stream", f"stream_win{n}", f">={th}", np.where(X[f"str_win{n}"].isna(), 0.5, b(X[f"str_win{n}"] >= th))))
    if name == "lab30":
        for n in (20, 50):
            R.append(("etype", "etype_best", f"N{n}", np.where(X[f"et_best{n}"].isna(), 0.5, X[f"et_best{n}"])))
            R.append(("etype", "etype_own>0", f"N{n}", np.where(X[f"et_mR{n}"].isna(), 0.5, b(X[f"et_mR{n}"] > 0))))
            R.append(("etype", "etype_rank", f"N{n}", np.where(X[f"et_rank{n}"].isna(), 0.5, X[f"et_rank{n}"])))
    out = []
    for fam, rule, st, t in R:
        t = np.where(np.isfinite(t), t, 0.5)
        out.append((fam, rule, st, "+", t))
        out.append((fam, rule, st, "inv", 1 - t))
    return out


def dyn_rules():
    """Journal rules: tier from the account's own closed trades / equity, known at the prior close."""
    D = []

    def lastn(n, kind, th):
        def f(ctx, d, i, T):
            x = ctx.last_closed(n)
            if x is None:
                return 0.5
            v = (x > 0).mean() if kind == "win" else x.mean()
            return 1.0 if v >= th else 0.0
        return f

    for n, kind, ths in ((10, "win", (0.1, 0.2, 0.3)), (20, "win", (0.15, 0.25)), (10, "mR", (0.0,)), (20, "mR", (0.0, 0.5)),
                         (50, "mR", (0.0,)), (100, "mR", (0.0,))):
        for th in ths:
            D.append(("journal", f"last{n}_{kind}", f">={th}", lastn(n, kind, th)))

    def week(ctx, d, i, T):
        w = ctx.week_wins(d)
        if not w:
            return 0.5
        return 1.0 if np.mean(np.array(w) > 0) >= 0.5 else 0.0
    D.append(("journal", "week_batting", ">=50%", week))

    def ddn(n, x):
        def f(ctx, d, i, T):
            return 1.0 if ctx.dd_from(n) > -x else 0.0
        return f
    for x in (0.03, 0.05, 0.08):
        D.append(("journal", "dd_vs_20d_high", f">-{x}", ddn(20, x)))
    for x in (0.10, 0.20):
        D.append(("journal", "dd_vs_peak", f">-{x}", ddn(None, x)))

    def streak(nl):
        def f(ctx, d, i, T):
            return 1.0 if ctx.consec_losses() < nl else 0.0
        return f
    for nl in (5, 8, 12):
        D.append(("journal", "losing_streak", f"<{nl}", streak(nl)))
    out = []
    for fam, rule, st, f in D:
        out.append((fam, rule, st, "+", f))
        out.append((fam, rule, st, "inv", (lambda f_: (lambda ctx, d, i, T: 1 - f_(ctx, d, i, T)))(f)))
    return out


def etype_stream(X):
    """Lab set: per entry type, mean R of its last N signals closed by the prior close; best type flag and rank tier."""
    types = sorted(X.etype.unique())
    k = X.k.to_numpy()
    for n in (20, 50):
        means = {}
        for t in types:
            Y = X[X.etype == t].sort_values("xi")
            xs, Rs = Y.xi.to_numpy(), Y.R.to_numpy()
            c = np.searchsorted(xs, k - 1, side="right")
            m = np.full(len(X), np.nan)
            ok = c >= n
            cs = np.concatenate([[0], np.cumsum(Rs)])
            m[ok] = (cs[c[ok]] - cs[c[ok] - n]) / n
            means[t] = m
        M = pd.DataFrame(means, index=X.index)
        own = np.array([M.at[i, t] for i, t in zip(X.index, X.etype)])
        best = M.max(axis=1)
        X[f"et_mR{n}"] = own
        X[f"et_best{n}"] = np.where(np.isfinite(own), (own >= best - 1e-12).astype(float), np.nan)
        rk = M.rank(axis=1, ascending=True, pct=True)
        X[f"et_rank{n}"] = np.where(np.isfinite(own), np.array([rk.at[i, t] for i, t in zip(X.index, X.etype)]), np.nan)
    return X


def learned_tiers(X, name, target_r=3.0, q=3, exclude=()):
    """Walk-forward by year: LightGBM on entry-time facts, trained on signals whose exit came before the test year."""
    import lightgbm as lgb
    drop = {"k", "j", "ticker", "entry", "stop", "atr", "R", "xi", "xpx", "why", "etype", "date", "year", "su"}
    feats = [c for c in X.columns if c not in drop and pd.api.types.is_numeric_dtype(X[c])]
    feats = [c for c in feats if not c.startswith("tier") and c not in exclude and not c.startswith("lgbm")]
    Xf = X[feats].astype(float)
    if name == "lab30":
        Xf["etype_code"] = X.etype.astype("category").cat.codes
    y = (X.R >= target_r).astype(int).to_numpy()
    xd = pd.DatetimeIndex(X.date)
    exit_year = X.year.to_numpy()  # placeholder, replaced below  # noqa: F841 (repo lint; kept as run)
    tiers = np.full(len(X), 0.5)
    preds = np.full(len(X), np.nan)
    for yr in range(2019, 2027):
        tr = (X.xi_date < pd.Timestamp(f"{yr}-01-01")).to_numpy()
        te = (xd.year == yr)
        if tr.sum() < 300 or te.sum() == 0:
            continue
        m = lgb.LGBMClassifier(n_estimators=200, learning_rate=0.03, num_leaves=7, min_child_samples=40, subsample=0.8,
                               subsample_freq=1, colsample_bytree=0.7, reg_lambda=5.0, verbose=-1, n_jobs=1)
        m.fit(Xf[tr], y[tr])
        p_tr = m.predict_proba(Xf[tr])[:, 1]
        p_te = m.predict_proba(Xf[te])[:, 1]
        cuts = np.quantile(p_tr, np.linspace(0, 1, q + 1)[1:-1])
        tiers[te] = np.searchsorted(cuts, p_te) / (q - 1)
        preds[te] = p_te
    return tiers, preds


# ------------------------------------------------------------------ evaluation helpers
def slice_stats(cv, a, b_):
    return S.curve_stats(cv.equity.loc[a:b_])


def one(T, C, dates, lohi, dyn=None, tier=None, tag=""):
    T = T.copy()
    if tier is not None:
        T["tier"] = tier
    lo, hi = lohi
    cv, tr, cnt, asg = S.run(T, C, dates, lo=lo, hi=hi, dyn=dyn)
    full = S.curve_stats(cv.equity)
    h1, h2 = slice_stats(cv, *H1), slice_stats(cv, *H2)
    ts = S.trade_stats(tr, T, asg, lo, hi)
    row = dict(full)
    row.update({f"h1_{k}": v for k, v in h1.items() if k in ("CAGR", "maxDD", "MAR", "sharpe")})
    row.update({f"h2_{k}": v for k, v in h2.items() if k in ("CAGR", "maxDD", "MAR", "sharpe", "worst_12m")})
    row.update(ts)
    row.update(cnt)
    row["avg_exposure"] = cv.exposure.mean()
    row["capbound_share"] = cnt["capbound"] / max(1, cnt["taken"])
    yr = cv.equity.resample("YE").last()
    yr = pd.concat([pd.Series([cv.equity.iloc[0]], index=[cv.equity.index[0]]), yr]).pct_change().dropna()
    return row, cv, tr, asg, {str(k.year): v for k, v in yr.items()}


def top3_taken(tr):
    """Signal labels of the 3 trades the account took that made the most $ (open-at-end positions count at their mark)."""
    return tr.nlargest(3, "pnl").idx.to_numpy()


def flat_interp(F, risk, col):
    xs = np.array([f for f, _ in F])
    ys = np.array([r[col] for _, r in F])
    return float(np.interp(risk, xs, ys))


def main():
    t0 = time.time()
    Fr = g.load()
    C = Fr["C"].to_numpy(float)
    dates = Fr["C"].index.values
    allrows, chosen_rows, shuf_rows, rob_rows, yr_rows = [], [], [], [], []  # noqa: F841 (repo lint; kept as run)
    summary = {}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "curves").mkdir(exist_ok=True)
    for name in SETS:
        X = pd.read_parquet(HERE / f"trades_{name}.parquet")
        if name.startswith("brk"):
            X["rank1"], X["rank2"] = X.greens4, X.rs_prev
        else:
            X["rank1"], X["rank2"] = -X.rk1, X.rs_prev
            X = etype_stream(X)
        X["xi_date"] = pd.DatetimeIndex(dates[np.minimum(X.xi.to_numpy(), len(dates) - 1)])
        X["tier"] = 1.0
        # ---- flat frontier
        flats = []
        for f in FLATS:
            row, cv, tr, asg, yrs = one(X, C, dates, (f, f), tier=np.ones(len(X)))
            row.update(set=name, family="flat", rule="flat", setting=f"{f*100:.2f}%", direction="", map="flat", avg_asked=f)
            flats.append((f, row))
            allrows.append(row)
            yr_rows.append(dict(set=name, run=f"flat_{f*100:.2f}", **yrs))
            if f in (0.005, 0.0025, 0.002, 0.004):
                cv.to_csv(OUT / "curves" / f"equity_{name}__flat_{f*100:.2f}.csv")
        flat05 = dict(flats)[0.005]
        # drop-top-3 baseline: the flat 0.5% account without the 3 best trades IT took (by $ P&L)
        _, _, tr05, _, _ = one(X, C, dates, (0.005, 0.005), tier=np.ones(len(X)))
        top3_flat = top3_taken(tr05)
        fl3, *_ = one(X.drop(index=top3_flat), C, dates, (0.005, 0.005), tier=np.ones(len(X) - len(top3_flat)))
        # ---- candidate rules
        cands = []
        for fam, rule, st, dr, t in static_rules(X, name):
            for mk, lohi in MAPS.items():
                cands.append((fam, rule, st, dr, mk, lohi, None, t))
        for fam, rule, st, dr, f in dyn_rules():
            for mk, lohi in MAPS.items():
                cands.append((fam, rule, st, dr, mk, lohi, f, None))
        lt3, preds = learned_tiers(X, name, 3.0, 3)
        lt5, _ = learned_tiers(X, name, 3.0, 5)
        ns3, preds_ns = learned_tiers(X, name, 3.0, 3, exclude=("stop_atr",))
        ns5, _ = learned_tiers(X, name, 3.0, 5, exclude=("stop_atr",))
        X["lgbm_p3"], X["lgbm_p3_nostop"] = preds, preds_ns
        for rl, pairs in (("lgbm_P(R>=3)", (("terciles", lt3), ("quintiles", lt5))),
                          ("lgbm_P(R>=3)_no_stop_width", (("terciles", ns3), ("quintiles", ns5)))):
            for st, t in pairs:
                for mk, lohi in MAPS.items():
                    cands.append(("learned", rl, st, "+", mk, lohi, None, t))
                    cands.append(("learned", rl, st, "inv", mk, lohi, None, 1 - t))
        res = {}
        for c in cands:
            fam, rule, st, dr, mk, lohi, f, t = c
            row, cv, tr, asg, yrs = one(X, C, dates, lohi, dyn=f, tier=t if t is not None else np.ones(len(X)))
            row.update(set=name, family=fam, rule=rule, setting=st, direction=dr, map=mk, avg_asked=row.get("avg_risk_asked"))
            row["flat_matched_MAR"] = flat_interp(flats, row["avg_asked"], "MAR")
            row["flat_matched_CAGR"] = flat_interp(flats, row["avg_asked"], "CAGR")
            row["flat_matched_h2_MAR"] = flat_interp(flats, row["avg_asked"], "h2_MAR")
            allrows.append(row)
            res[(fam, rule, st, dr, mk)] = (row, c, asg, yrs, cv)
        print(name, "runs", len(res), f"{time.time()-t0:.0f}s", flush=True)
        # ---- pick per rule on 2018-21 MAR (ties: Sharpe)
        picks = {}
        for key, (row, c, asg, yrs, cv) in res.items():
            rk = (key[0], key[1])
            sc = (np.nan_to_num(row.get("h1_MAR", -9), nan=-9), np.nan_to_num(row.get("h1_sharpe", -9), nan=-9))
            if rk not in picks or sc > picks[rk][0]:
                picks[rk] = (sc, key)
        # combos from the static winners of signal / market / stream (+ journal)
        def best_of(fam, static_only=True, skip=()):
            cand = [(v[0], v[1]) for (f_, r_), v in picks.items() if f_ == fam and r_ not in skip]  # noqa: B023 (repo lint; kept as run)
            cand = [x for x in cand if (res[x[1]][1][7] is not None) or not static_only]  # noqa: B023 (repo lint; kept as run)
            return max(cand)[1] if cand else None
        sig_k, mkt_k, str_k, jr_k = best_of("signal"), best_of("market"), best_of("stream"), best_of("journal", False)
        sig_ns = best_of("signal", skip=("stop_width",))
        comp = [k for k in (sig_k, mkt_k, str_k) if k is not None]
        comp_ns = [k for k in (sig_ns, mkt_k, str_k) if k is not None]
        tstat = np.mean([res[k][1][7] for k in comp], axis=0)
        combo_c = []
        for mk, lohi in MAPS.items():
            combo_c.append(("combo", "signal+market+stream", "mean of tiers", "+", mk, lohi, None, tstat))
            if jr_k is not None:
                fj = res[jr_k][1][6]
                combo_c.append(("combo", "signal+market+stream+journal", "mean of tiers", "+", mk, lohi,
                                (lambda fj_: (lambda ctx, d, i, T: 0.75 * T.at[i, "tier"] + 0.25 * fj_(ctx, d, i, T)))(fj), tstat))
            combo_c.append(("combo", "signal+market", "mean of tiers", "+", mk, lohi, None,
                            np.mean([res[k][1][7] for k in (sig_k, mkt_k) if k is not None], axis=0)))
            combo_c.append(("combo", "signal(no stop width)+market+stream", "mean of tiers", "+", mk, lohi, None,
                            np.mean([res[k][1][7] for k in comp_ns], axis=0)))
        for c in combo_c:
            fam, rule, st, dr, mk, lohi, f, t = c
            row, cv, tr, asg, yrs = one(X, C, dates, lohi, dyn=f, tier=t)
            row.update(set=name, family=fam, rule=rule, setting=st, direction=dr, map=mk, avg_asked=row.get("avg_risk_asked"))
            row["flat_matched_MAR"] = flat_interp(flats, row["avg_asked"], "MAR")
            row["flat_matched_CAGR"] = flat_interp(flats, row["avg_asked"], "CAGR")
            row["flat_matched_h2_MAR"] = flat_interp(flats, row["avg_asked"], "h2_MAR")
            allrows.append(row)
            key = (fam, rule, st, dr, mk)
            res[key] = (row, c, asg, yrs, cv)
            sc = (np.nan_to_num(row.get("h1_MAR", -9), nan=-9), np.nan_to_num(row.get("h1_sharpe", -9), nan=-9))
            if (fam, rule) not in picks or sc > picks[(fam, rule)][0]:
                picks[(fam, rule)] = (sc, key)
        summary[name] = dict(components=dict(signal=sig_k, signal_no_stop=sig_ns, market=mkt_k, stream=str_k, journal=jr_k))
        # ---- robustness on each pick
        rng = np.random.default_rng(11)
        for (fam, rule), (sc, key) in picks.items():
            row, c, asg, yrs, cv = res[key]
            _, _, st, dr, mk, lohi, f, t = c
            tag = f"{fam}__{rule}__{st}__{dr}__{mk}".replace("/", "_").replace(" ", "_").replace(">", "gt").replace("<", "lt").replace("=", "")
            cv.to_csv(OUT / "curves" / f"equity_{name}__{tag}.csv")
            ch = dict(row)
            ch["tag"] = tag
            # shuffle: the rule's own tiers permuted across signals
            a = asg.reindex(X.index).to_numpy()
            fill = np.isnan(a)
            base_t = a.copy()
            if fill.any():
                base_t[fill] = rng.choice(a[~fill], size=fill.sum()) if (~fill).any() else 0.5
            sh = []
            for s_ in range(N_SHUF):
                perm = rng.permutation(base_t)
                r2, *_ = one(X, C, dates, lohi, tier=perm)
                sh.append((r2["MAR"], r2["CAGR"], r2["sharpe"], r2.get("h2_MAR", np.nan), r2["maxDD"]))
            sh = np.array(sh).reshape(-1, 5)
            if not len(sh):  # N_SHUF=0: no shuffle test this run
                sh = np.full((1, 5), np.nan)
            ch["shuffle_MAR_mean"] = np.nanmean(sh[:, 0])
            ch["shuffle_MAR_pctile"] = (sh[:, 0] < row["MAR"]).mean()
            ch["shuffle_CAGR_pctile"] = (sh[:, 1] < row["CAGR"]).mean()
            ch["shuffle_sharpe_pctile"] = (sh[:, 2] < row["sharpe"]).mean()
            ch["shuffle_h2MAR_pctile"] = (sh[:, 3] < row.get("h2_MAR", np.nan)).mean()
            ch["shuffle_maxDD_pctile_shallower"] = (sh[:, 4] < row["maxDD"]).mean()
            shuf_rows.append(dict(set=name, tag=tag, **{f"q{q}_MAR": np.nanpercentile(sh[:, 0], q) for q in (5, 50, 95)},
                                  actual_MAR=row["MAR"]))
            _, cv2, tr2, _, _ = one(X, C, dates, lohi, dyn=f, tier=t if t is not None else np.ones(len(X)))
            # drop the 3 best trades this account took (by $ P&L); the flat 0.5% baseline drops its own top 3
            top3 = top3_taken(tr2)
            Xd = X.drop(index=top3)
            r3, *_ = one(Xd, C, dates, lohi, dyn=f, tier=(pd.Series(t, index=X.index).drop(index=top3).to_numpy() if t is not None else np.ones(len(Xd))))
            ch.update(dropTop3_CAGR=r3["CAGR"], dropTop3_MAR=r3["MAR"], dropTop3_flat05_CAGR=fl3["CAGR"], dropTop3_flat05_MAR=fl3["MAR"],
                      dropTop3_tickers=" ".join(tr2.set_index("idx").loc[top3, "ticker"].astype(str)))
            # Monte Carlo
            ch.update(S.mc_ruin(tr2, cv2, n=1000, seed=3))
            ch["vs_flat05_MAR"] = row["MAR"] - flat05["MAR"]
            ch["vs_flat05_CAGR"] = row["CAGR"] - flat05["CAGR"]
            ch["vs_matched_MAR"] = row["MAR"] - row.get("flat_matched_MAR", np.nan)
            ch["vs_matched_h2_MAR"] = row.get("h2_MAR", np.nan) - row.get("flat_matched_h2_MAR", np.nan)
            chosen_rows.append(ch)
            yr_rows.append(dict(set=name, run=tag, **yrs))
        # MC for the flats too
        for f in (0.005, 0.004, 0.0025, 0.002):
            _, cv2, tr2, _, _ = one(X, C, dates, (f, f), tier=np.ones(len(X)))
            r = dict(dict(flats)[f])
            r.update(S.mc_ruin(tr2, cv2, n=1000, seed=3))
            r["tag"] = f"flat_{f*100:.2f}"
            top3 = top3_taken(tr2)
            r3, *_ = one(X.drop(index=top3), C, dates, (f, f), tier=np.ones(len(X) - len(top3)))
            r.update(dropTop3_CAGR=r3["CAGR"], dropTop3_MAR=r3["MAR"])
            chosen_rows.append(r)
        X[["k", "j", "ticker", "date", "R", "lgbm_p3", "lgbm_p3_nostop"]].to_parquet(OUT / f"lgbm_preds_{name}.parquet")
        print(name, "done", f"{time.time()-t0:.0f}s", flush=True)
    sfx = "_" + "+".join(SETS)
    A = pd.DataFrame(allrows)
    A.to_csv(OUT / f"results_all{sfx}.csv", index=False)
    Ch = pd.DataFrame(chosen_rows)
    Ch.to_csv(OUT / f"chosen{sfx}.csv", index=False)
    pd.DataFrame(shuf_rows).to_csv(OUT / f"shuffle{sfx}.csv", index=False)
    pd.DataFrame(yr_rows).to_csv(OUT / f"years{sfx}.csv", index=False)
    json.dump(summary, open(OUT / f"summary{sfx}.json", "w"), indent=1, default=str)
    print("done", f"{time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
