"""build_fund.py - quarterly fundamentals exactly as each filing showed them (FUND-EARLY, 2026-12-25). All choices OURS.

One row per company and quarter = the first 10-Q / 10-K (or 20-F / 40-F / 6-K with XBRL) that reported it. Rules:
  * A row uses only facts filed on or before that filing's own date (`filed`). Growth compares the quarter with the
    year-ago quarter as shown in the same filing, so restatements, splits and discontinued units match on both sides.
  * Quarter values: the three-month fact; when a filing gives only year-to-date numbers (cash flow, the 10-K's fourth
    quarter) the quarter = this year-to-date minus the previous one with the same start.
  * Year-ago and earlier values: the latest figure filed by that day (normally the comparison column of the same filing).
  * Sales tag: among the tags with both quarters known, the one with the largest current value (totals beat parts). Banks, brokers and
    insurers (SIC 6000-6499): Revenues / RevenuesNetOfInterestExpense first; gross interest income is never sales (review fix).
  * Share count: diluted weighted average; when a company doesn't tag one, the filing's cover page count, splits undone. A
    "fall" of more than 40% in a year is a data break and is blanked (review fix).
  * Growth one / two / three quarters back = the figures the earlier filings showed at the time, never recomputed.
  * Usable from the first session AFTER `filed` (avail). `rel` = the results press release (8-K item 2.02) between the
    quarter's end and the filing: sales and margins were public then; kept as a second, earlier clock for a side test.
Output: $FUND_ROOT/quarters_sec.parquet (one row per ticker-quarter, fs_* features) + build_fund_coverage.csv.
Rerun:  python3 -I scripts/leader_greens/fundamentals/build_fund.py          # ~2 min on 4 cores
"""
import multiprocessing as mp
import os
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(os.environ.get("FUND_ROOT", "/mnt/project-files/fundamentals"))
FORMS = {"10-Q", "10-K", "10-KT", "10-QT", "20-F", "40-F", "6-K", "10-K405"}
DAY = np.timedelta64(1, "D")
FLOW = ["rev", "gp", "cogs", "op", "ni", "eps", "cfo", "capex", "rd", "sga", "sbc", "shw", "buyback"]
STOCK = ["shs", "defrev", "rpo", "inv", "ar", "assets", "eq", "cash", "debt"]
MAXQ = 9
NOT_SALES = {"InterestAndDividendIncomeOperating", "RevenueNotFromContractWithCustomer"}


class Book:
    """Facts known so far for one company: q[(k,tag)][end] = quarter value, ytd[(k,tag)][(start,end)], fy, st."""

    def __init__(self, fin=False):
        self.fin = fin
        self.q, self.ytd, self.fy, self.st, self.pr = {}, {}, {}, {}, {}

    def add(self, rows):
        for k, pr, tag, s, e, v in rows:
            key = (k, tag)
            self.pr[key] = pr
            if s is None:
                self.st.setdefault(key, {})[e] = v
                continue
            d = e - s
            if 75 <= d <= 105:
                self.q.setdefault(key, {})[e] = v
                self.ytd.setdefault(key, {})[(s, e)] = v
            elif 160 <= d <= 380:
                self.ytd.setdefault(key, {})[(s, e)] = v
                if d >= 340:
                    self.fy.setdefault(key, {})[e] = v

    def quarter(self, key, e, tol=12):
        """value of the quarter ending near day e (nearest within tol), direct or by differencing year-to-date facts."""
        d = self.q.get(key, {})
        best = min((x for x in d if abs(x - e) <= tol), key=lambda x: abs(x - e), default=None)
        if best is not None:
            return d[best]
        if key[0] in ("shw",):  # an average, not a sum: fall back to the longest period ending there
            c = [(x[1] - x[0], v) for x, v in self.ytd.get(key, {}).items() if abs(x[1] - e) <= tol]
            return min(c)[1] if c else np.nan
        y = self.ytd.get(key, {})
        for (s, x), v in y.items():
            if abs(x - e) <= tol and x - s > 105:
                for (s2, x2), v2 in y.items():
                    if abs(s2 - s) <= 5 and 75 <= x - x2 <= 105:
                        return v - v2
        return np.nan

    def keys(self, k, src):
        return sorted((x for x in src if x[0] == k), key=lambda x: self.pr[x])

    def flow(self, k, e, need=1):
        """(q0, q4, key): the tag with both this quarter and the year-ago one; sales: largest q0, others: first by priority."""
        c = []
        first = {"Revenues", "RevenuesNetOfInterestExpense"}
        for key in self.keys(k, set(self.q) | set(self.ytd)):
            if k == "rev" and key[1] in NOT_SALES:
                continue
            a, b = self.quarter(key, e), self.quarter(key, e - 364)
            if np.isfinite(a):
                c.append((np.isfinite(b), a if k == "rev" else -self.pr[key], a, b, key))
        if not c:
            return np.nan, np.nan, None
        if k == "rev" and self.fin and any(x[0] and x[4][1] in first for x in c):
            c = [x for x in c if x[4][1] in first]
        c.sort(key=lambda x: (x[0], x[1]), reverse=True)
        return c[0][2], c[0][3], c[0][4]

    def stock(self, k, e, tol=12):
        out = []
        for key in self.keys(k, self.st):
            d = self.st[key]
            b = min((x for x in d if abs(x - e) <= tol), key=lambda x: abs(x - e), default=None)
            if b is not None:
                out.append(d[b])
        return out[0] if out else np.nan

    def annual(self, k, e, tol=12):
        """(this fiscal year, the year before) for annual-only filers (20-F, 40-F)."""
        for key in self.keys(k, self.fy):
            d = self.fy[key]
            a = [v for x, v in d.items() if abs(x - e) <= tol]
            b = [v for x, v in d.items() if abs(x - (e - 365)) <= tol]
            if a and b:
                return a[-1], b[-1]
        return np.nan, np.nan


def pct(a, b):
    return (a / b - 1) * 100 if np.isfinite(a) and np.isfinite(b) and b > 0 else np.nan


def div(a, b):
    return a / b if np.isfinite(a) and np.isfinite(b) and b != 0 else np.nan


def one(args):
    cik, f, fin = args
    f = f.sort_values(["filed", "accn"], kind="stable")
    bk, rows, last_end = Book(fin), [], -10**9
    for (filed, accn), g in f.groupby(["filed", "accn"], sort=True, observed=True):
        bk.add(list(zip(g.k, g.pr, g.tag, [None if x == NAT else x for x in g.s], g.e, g.val)))
        form = g.form.iloc[0]
        if form not in FORMS:
            continue
        cur = g[(g.s != NAT) & g.k.isin(["rev", "ni", "eps", "cfo", "op"]) & (g.e >= filed - 200) & (g.e < filed)]
        if form in ("20-F", "40-F"):
            cur = g[(g.s != NAT) & g.k.isin(["rev", "ni", "eps"]) & (g.e >= filed - 400) & (g.e < filed)]
        if not len(cur):
            continue
        e = int(cur.e.max())
        if e <= last_end + 45:
            continue
        last_end = e
        r = dict(cik=cik, end=e, filed=filed, form=form)
        for k in FLOW:
            a, b, key = bk.flow(k, e)
            r[k + "0"], r[k + "4"] = a, b
            if k == "rev":
                r["rev_tag"] = key[1] if key else None
            if k in ("rev", "gp", "op", "ni", "cfo", "capex", "rd", "sbc", "eps", "buyback", "cogs") and key:
                q = [a] + [bk.quarter(key, e - 91 * i, 20) for i in range(1, MAXQ)]
                for i in (1, 2, 3, 5, 6, 7, 8):
                    r[f"{k}{i}"] = q[i]
        for k in STOCK:
            r[k + "0"] = bk.stock(k, e)
            r[k + "4"] = bk.stock(k, e - 364, 20)
            r[k + "1"] = bk.stock(k, e - 91, 20)
        d = [(x, v) for key in bk.keys("shs", bk.st)[:1] for x, v in bk.st[key].items() if x >= e - 5]
        r["shs_cover"] = max(d)[1] if d else np.nan
        r["revA0"], r["revA1"] = bk.annual("rev", e)
        r["epsA0"], r["epsA1"] = bk.annual("eps", e)
        rows.append(r)
    return rows


NAT = -(2**31)


def features(q):
    """fs_* features from the per-filing table (one company per cik, sorted by quarter end)."""
    q = q.sort_values(["cik", "end"]).reset_index(drop=True)
    F = pd.DataFrame(index=q.index)
    by = q.cik

    def lag(x, n):
        """the value the filing n quarters earlier showed (only when that filing's quarter is ~n quarters back)."""
        ok = (q.end - q.end.groupby(by).shift(n)).between(91 * n - 25, 91 * n + 25)
        return x.groupby(by).shift(n).where(ok)

    for k in ("rev", "op", "ni", "cfo", "capex", "rd", "sbc", "gp", "cogs"):  # a tag change (2018 sales rule) leaves holes further back:
        for n in range(1, 9):  # fill them with what the older filings showed at the time
            old = lag(q[f"{k}0"], n) if n < 5 else lag(q[f"{k}4"], n - 4)
            q[f"{k}{n}"] = q[f"{k}{n}"].fillna(old)
    gr = lambda a, b: ((a / b - 1) * 100).where(b > 0)  # noqa: E731
    ttm = lambda k: q[f"{k}0"] + q[f"{k}1"] + q[f"{k}2"] + q[f"{k}3"]  # noqa: E731
    ttm4 = lambda k: q[f"{k}4"] + q[f"{k}5"] + q[f"{k}6"] + q[f"{k}7"]  # noqa: E731
    rev, rev4 = q.rev0.where(q.rev0 > 0), q.rev4.where(q.rev4 > 0)
    big = rev4 >= 1e6  # a year-ago quarter under $1M gives meaningless growth (ours)
    g = gr(rev, rev4).where(big)
    ann = gr(q.revA0, q.revA1).where(q.revA1 >= 4e6)
    F["fs_rev_g0"] = g.clip(-100, 1000)
    F["fs_rev_g_any"] = g.fillna(ann).clip(-100, 1000)
    F["fs_rev_g1"], F["fs_rev_g2"], F["fs_rev_g3"] = (lag(F.fs_rev_g0, n) for n in (1, 2, 3))
    F["fs_rev_acc1"] = F.fs_rev_g0 - F.fs_rev_g1
    F["fs_rev_acc2"] = F.fs_rev_g1 - F.fs_rev_g2
    F["fs_rev_acc_4q"] = F.fs_rev_g0 - lag(F.fs_rev_g0, 4)
    a1, a2, a3 = F.fs_rev_acc1 > 0, F.fs_rev_acc2 > 0, (F.fs_rev_g2 - F.fs_rev_g3) > 0
    F["fs_rev_acc_n"] = (a1.astype(int) + (a1 & a2) + (a1 & a2 & a3)).where(F.fs_rev_acc1.notna())
    F["fs_rev_ttm_g"] = gr(ttm("rev"), ttm4("rev")).clip(-100, 1000)
    F["fs_rev_2y_cagr"] = ((rev / q.rev8.where(q.rev8 >= 1e6)) ** 0.5 * 100 - 100).clip(-100, 500)
    F["fs_rev_seq_xs"] = ((rev / q.rev1.where(q.rev1 > 0)) / (rev4 / q.rev5.where(q.rev5 > 0)) * 100 - 100).clip(-100, 300)
    prev_max = q[["rev1", "rev2", "rev3", "rev4", "rev5", "rev6", "rev7", "rev8"]].max(axis=1)
    F["fs_rev_record"] = (rev / prev_max.where(prev_max > 0) * 100 - 100).clip(-100, 500)
    G = pd.concat([lag(F.fs_rev_g0, n) if n else F.fs_rev_g0 for n in range(8)], axis=1)
    F["fs_rev_g_min4"] = G.iloc[:, :4].min(axis=1).where(G.iloc[:, :4].notna().sum(axis=1) == 4)
    F["fs_rev_g_std6"] = G.iloc[:, :6].std(axis=1).where(G.iloc[:, :6].notna().sum(axis=1) >= 5)
    F["fs_rev_smooth"] = G.iloc[:, :6].mean(axis=1) / (F.fs_rev_g_std6 + 5)  # growth per point of wobble (ours)
    F["fs_rev_pos_n8"] = (G > 0).sum(axis=1).where(G.notna().sum(axis=1) >= 6)
    F["fs_rev_vs_own"] = F.fs_rev_g0 - G.iloc[:, 1:5].mean(axis=1)
    F["fs_rev_turn"] = ((F.fs_rev_g0 > 0) & (F.fs_rev_g1 <= 0)).astype(float).where(F.fs_rev_g1.notna())
    F["fs_rev_ttm_m"] = ttm("rev") / 1e6
    # margins
    gp0, gp4, gp1 = (q[f"gp{i}"].fillna(q[f"rev{i}"] - q[f"cogs{i}"]) for i in (0, 4, 1))
    gm = (gp0 / rev * 100).clip(-100, 100)
    F["fs_gm"] = gm
    F["fs_gm_chg"] = (gm - (gp4 / rev4 * 100).clip(-100, 100)).clip(-60, 60)
    F["fs_gm_chg_acc"] = F.fs_gm_chg - lag(F.fs_gm_chg, 1)
    F["fs_gm_seq"] = (gm - (gp1 / q.rev1.where(q.rev1 > 0) * 100).clip(-100, 100)).clip(-60, 60)
    om = (q.op0 / rev * 100).clip(-300, 100)
    F["fs_om"] = om
    F["fs_om_chg"] = (om - (q.op4 / rev4 * 100).clip(-300, 100)).clip(-150, 150)
    F["fs_om_chg_acc"] = F.fs_om_chg - lag(F.fs_om_chg, 1)
    F["fs_om_inc"] = ((q.op0 - q.op4) / (rev - rev4).where(rev > rev4 * 1.02) * 100).clip(-300, 300)
    F["fs_op_turn"] = ((q.op0 > 0) & (q.op4 <= 0)).astype(float).where(q.op0.notna() & q.op4.notna())
    nm = (q.ni0 / rev * 100).clip(-300, 100)
    F["fs_nm"] = nm
    F["fs_nm_chg"] = (nm - (q.ni4 / rev4 * 100).clip(-300, 100)).clip(-150, 150)
    F["fs_ni_turn"] = ((q.ni0 > 0) & (q.ni4 <= 0)).astype(float).where(q.ni0.notna() & q.ni4.notna())
    F["fs_loss"] = (q.ni0 <= 0).astype(float).where(q.ni0.notna())
    neg = pd.concat([lag(F.fs_loss, n) for n in range(1, 5)], axis=1)
    F["fs_first_profit"] = ((q.ni0 > 0) & (neg.sum(axis=1) == 4)).astype(float).where(neg.notna().all(axis=1))
    F["fs_ni_g"] = gr(q.ni0, q.ni4).clip(-500, 1000)
    F["fs_eps_g0"] = gr(q.eps0, q.eps4).clip(-500, 1000)
    F["fs_eps_acc1"] = F.fs_eps_g0 - lag(F.fs_eps_g0, 1)
    F["fs_op_g"] = gr(q.op0, q.op4).clip(-500, 1000)
    # cash
    cfo, cap, rt = ttm("cfo"), ttm("capex").fillna(0), ttm("rev").where(lambda x: x > 0)
    cfo_4 = ttm4("cfo")
    F["fs_cfo_m"] = (cfo / rt * 100).clip(-300, 100)
    F["fs_cfo_m_chg"] = (F.fs_cfo_m - (cfo_4 / ttm4("rev").where(lambda x: x > 0) * 100).clip(-300, 100)).clip(-150, 150)
    F["fs_fcf_m"] = ((cfo - cap) / rt * 100).clip(-300, 100)
    F["fs_fcf_turn"] = (((cfo - cap) > 0) & ((cfo_4 - ttm4("capex").fillna(0)) <= 0)).astype(float).where(cfo.notna() & cfo_4.notna())
    F["fs_cfo_over_ni"] = ((cfo - ttm("ni")) / q.assets0.where(q.assets0 > 0) * 100).clip(-100, 100)
    F["fs_rule40"] = F.fs_rev_ttm_g + F.fs_fcf_m
    F["fs_capex_rev"] = (cap / rt * 100).clip(0, 200)
    F["fs_capex_g"] = gr(ttm("capex"), ttm4("capex")).clip(-100, 500)
    # spend, dilution
    F["fs_rd_rev"] = (ttm("rd") / rt * 100).clip(0, 300)
    F["fs_rd_g"] = gr(q.rd0, q.rd4).clip(-100, 500)
    F["fs_sbc_rev"] = (ttm("sbc") / rt * 100).clip(0, 200)
    cov = gr(q.shs_cover, lag(q.shs_cover, 4) * q.split4)
    F["fs_sh_g"] = gr(q.shw0, q.shw4).fillna(cov).clip(-60, 300)
    F["fs_sh_g"] = F.fs_sh_g.where(F.fs_sh_g > -40)
    F["fs_sh_seq"] = lag(F.fs_sh_g, 1).rsub(F.fs_sh_g)
    F["fs_buyback_rev"] = (ttm("buyback") / rt * 100).clip(0, 200)
    # demand ahead of sales
    F["fs_defrev_g"] = gr(q.defrev0, q.defrev4).clip(-100, 500)
    F["fs_defrev_lead"] = F.fs_defrev_g - F.fs_rev_g0
    F["fs_rpo_g"] = gr(q.rpo0, q.rpo4).clip(-100, 500)
    F["fs_rpo_lead"] = F.fs_rpo_g - F.fs_rev_g0
    F["fs_rpo_seq"] = gr(q.rpo0, q.rpo1).clip(-100, 300)
    F["fs_inv_lead"] = gr(q.inv0, q.inv4).clip(-100, 500) - F.fs_rev_g0
    F["fs_ar_lead"] = gr(q.ar0, q.ar4).clip(-100, 500) - F.fs_rev_g0
    # balance sheet, quality
    A = q.assets0.where(q.assets0 > 0)
    F["fs_gp_assets"] = ((gp0 + q.gp1.fillna(q.rev1 - q.cogs1) + q.gp2.fillna(q.rev2 - q.cogs2) + q.gp3.fillna(q.rev3 - q.cogs3)) / A * 100).clip(-100, 300)
    F["fs_roa"] = (ttm("ni") / A * 100).clip(-200, 100)
    F["fs_roe"] = (ttm("ni") / q.eq0.where(q.eq0 > 0) * 100).clip(-300, 300)
    F["fs_assets_g"] = gr(q.assets0, q.assets4).clip(-80, 500)
    F["fs_cash_a"] = (q.cash0 / A * 100).clip(0, 100)
    F["fs_debt_a"] = (q.debt0.fillna(0) / A * 100).clip(0, 200)
    F["fs_nq"] = q.groupby("cik").cumcount() + 1
    F["fs_lag_days"] = q.filed - q.end
    # simple flags used as rules (thresholds ours; IBD's published screen uses 25% too)
    F["fs_ge25"] = (g >= 25).astype(float).where(g.notna())
    F["fs_ge25_acc"] = ((g >= 25) & (F.fs_rev_acc1 > 0)).astype(float).where(F.fs_rev_acc1.notna())
    F["fs_ge25_2q"] = ((g >= 25) & (F.fs_rev_g1 >= 25)).astype(float).where(F.fs_rev_g1.notna())
    F["fs_acc_margin"] = ((F.fs_rev_acc1 > 0) & (F.fs_om_chg > 0)).astype(float).where(F.fs_rev_acc1.notna() & F.fs_om_chg.notna())
    F["fs_has"] = g.notna().astype(float)
    keep = ["cik", "end", "filed", "form", "rev_tag", "rev0", "rev4", "shw0", "shs_cover", "ni0", "eps0"]
    q["rev_ttm"] = ttm("rev").fillna(q.revA0)
    q["ni_ttm"], q["fcf_ttm"] = ttm("ni"), cfo - cap
    return pd.concat([q[keep + ["rev_ttm", "ni_ttm", "fcf_ttm"]], F.astype("float32")], axis=1)


def release_dates(q):
    """first 8-K with item 2.02 (results) filed after the quarter's end and on or before the 10-Q / 10-K."""
    fl = pd.read_parquet(OUT / "filings.parquet", columns=["cik", "form", "filingDate", "acceptanceDateTime", "items"])
    r = fl[(fl.form == "8-K") & fl["items"].fillna("").str.contains("2.02", regex=False)].copy()
    r["rel"] = pd.to_datetime(r.filingDate).astype("datetime64[ns]")
    r = r.sort_values("rel")
    x = q[["cik", "end", "filed"]].copy()
    x["_i"] = np.arange(len(x))
    x["e10"] = (x.end + pd.Timedelta(days=5)).astype("datetime64[ns]")
    m = pd.merge_asof(x.sort_values("e10"), r[["cik", "rel"]], left_on="e10", right_on="rel", by="cik", direction="forward")
    m["rel"] = m.rel.where(m.rel <= m.filed)
    return m.sort_values("_i").rel.to_numpy()


def main():
    f = pd.concat([pd.read_parquet(p) for p in sorted((OUT / "facts").glob("part_*.parquet"))], ignore_index=True)
    for c in ("k", "tag", "form", "accn"):
        f[c] = f[c].astype(str)
    ep = np.datetime64("1970-01-01")
    day = lambda s: ((pd.to_datetime(s).to_numpy("datetime64[D]") - ep) / DAY)  # noqa: E731
    f["e"], f["filed"] = day(f.end).astype(int), day(f.filed).astype(int)
    s = day(f.start)
    f["s"] = np.where(np.isfinite(s), s, NAT).astype(int)
    f = f[(f.e <= f.filed) & (f.e >= f.filed - 1300)]
    m = pd.read_csv(OUT / "cik_map.csv")[["ticker", "cik", "sic", "sic_desc"]]
    fin = set(m.cik[m.sic.between(6000, 6499)])
    jobs = [(c, g[["k", "pr", "tag", "s", "e", "val", "accn", "form", "filed"]], c in fin) for c, g in f.groupby("cik")]
    with mp.Pool(4) as p:
        rows = [r for x in p.imap_unordered(one, jobs, chunksize=20) for r in x]
    q = pd.DataFrame(rows)
    for k in ["rev", "gp", "op", "ni", "cfo", "capex", "rd", "sbc", "eps", "buyback", "cogs"]:
        for i in range(9):
            if f"{k}{i}" not in q:
                q[f"{k}{i}"] = np.nan
    # split ratio between the year-ago filing and this one, for cover-page counts
    sp = pd.read_csv(OUT / "splits.csv", parse_dates=["date"]).merge(m, on="ticker").drop_duplicates(["cik", "date"])
    q["split4"] = 1.0
    for r in sp.itertuples():
        d = (r.date - pd.Timestamp("1970-01-01")).days
        q.loc[(q.cik == r.cik) & (q.filed >= d) & (q.filed - 365 < d), "split4"] *= r.ratio
    t = features(q)
    for c in ("end", "filed"):
        t[c] = pd.to_datetime(t[c], unit="D").astype("datetime64[ns]")
    t["rel"] = release_dates(t)
    t = m.merge(t, on="cik")
    t.to_parquet(OUT / "quarters_sec.parquet")
    y = t[t.filed >= "2016-01-01"].groupby(t.filed.dt.year).agg(rows=("cik", "size"), tickers=("ticker", "nunique"), sales_growth=("fs_rev_g0", lambda x: x.notna().mean()),
        accel=("fs_rev_acc1", lambda x: x.notna().mean()), gross_margin=("fs_gm", lambda x: x.notna().mean()), op_margin=("fs_om", lambda x: x.notna().mean()),
        cash_flow=("fs_cfo_m", lambda x: x.notna().mean()), shares=("fs_sh_g", lambda x: x.notna().mean()), rd=("fs_rd_rev", lambda x: x.notna().mean()),
        backlog=("fs_rpo_g", lambda x: x.notna().mean()), lag_days=("fs_lag_days", "median"), has_release=("rel", lambda x: x.notna().mean())).round(3)
    y.to_csv(OUT / "build_fund_coverage.csv")
    print(len(t), t.ticker.nunique(), "\n", y.to_string())


if __name__ == "__main__":
    main()
