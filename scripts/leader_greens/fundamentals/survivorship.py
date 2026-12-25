"""survivorship.py - clean growth on EVERY US stock, dead ones included (FUND-EARLY, 2026-12-25). All choices OURS.

The price panel holds only names that still trade. Two SEC sources cover the ones that died:
  * prices: each 13F report gives value and shares, so value / shares = the quarter-end price of any stock a fund held. Median over
    holders (at least 10) per CUSIP and quarter end. Splits: managers present in both quarters: when their median share count
    moved 30%+, that ratio is the split.
  * fundamentals: the frames API gives every company's sales and diluted shares per calendar quarter (one request a quarter and tag).
CUSIP -> company: current tickers through SEC's list, the rest by exact cleaned-up name (13F / fails-to-deliver name = SEC entity name).
Signal at quarter end Q uses quarters that ended at least 90 days earlier (filed by then in nearly every case). Held to Q+1.
A stock that stops being reported: last price kept (a buyout) unless it had lost 60%+ over its last year or traded under $3, then -80%
(ours, harsh on purpose). Universe: price $5+, 40+ holders, 13F-held value $300M+.
Output: surv_table.csv, surv_years.csv.
Rerun: python3 -I scripts/leader_greens/fundamentals/survivorship.py       (~5 min first time; needs fetch_ownership.py's files)
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_sec as s

TMP, FR = s.SCR / "own_red", s.SCR / "frames"
REV = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet", "RevenuesNetOfInterestExpense", "SalesRevenueGoodsNet", "SalesRevenueServicesNet"]
SHW = ["WeightedAverageNumberOfDilutedSharesOutstanding", "WeightedAverageNumberOfSharesOutstandingBasic"]


def frame(tag, unit, per):
    p = FR / f"{tag}_{per}.json"
    if not p.exists():
        b = s.get(f"{s.BASE}/api/xbrl/frames/us-gaap/{tag}/{unit}/{per}.json")
        p.write_bytes(b or b'{"data":[]}')
    return json.loads(p.read_text())["data"]


def fundamentals(y0=2014):
    """company x calendar quarter: sales (largest total tag) and diluted shares; Q4 = year minus three quarters."""
    FR.mkdir(exist_ok=True)
    qs = [(y, q) for y in range(y0, 2027) for q in range(1, 5) if (y, q) <= (2026, 3)]
    rows, names = [], {}
    for tags, unit, k in ((REV, "USD", "rev"), (SHW, "shares", "sh")):
        for tag in tags:
            for y, q in qs + [(y, 0) for y in range(y0, 2026)]:
                for x in frame(tag, unit, f"CY{y}Q{q}" if q else f"CY{y}"):
                    rows.append((k, tag, x["cik"], y, q, x["val"], x["end"]))
                    names[x["cik"]] = x["entityName"]
    d = pd.DataFrame(rows, columns=["k", "tag", "cik", "y", "q", "v", "end"])
    p = d.pivot_table(index=["k", "tag", "cik", "y"], columns="q", values="v", aggfunc="last")
    r = p.index.get_level_values("k") == "rev"
    p.loc[r, 4] = p.loc[r, 4].fillna(p.loc[r, 0] - p.loc[r, [1, 2, 3]].sum(axis=1, min_count=3))
    p.loc[~r, 4] = p.loc[~r, 4].fillna(p.loc[~r, 0])
    t = p[[1, 2, 3, 4]].stack().rename("v").reset_index()
    t["n"] = t.y * 4 + t.q - 1
    out = {}
    for k, g in t.groupby("k"):
        w = g.pivot_table(index=["tag", "cik"], columns="n", values="v")
        gr = (w / w.shift(4, axis=1) - 1) * 100
        gr = gr.where(w.shift(4, axis=1) > (1e6 if k == "rev" else 1e3))
        if k == "rev":  # the tag with the largest sales that quarter among tags with both quarters
            z = pd.concat([w.stack().rename("v"), gr.stack().rename("g")], axis=1).dropna().reset_index().sort_values("v")
        else:
            z = gr.stack().rename("g").reset_index()
            z["o"] = z.tag.map({a: -i for i, a in enumerate(SHW)})
            z = z.sort_values("o")
        out[k] = z.drop_duplicates(["cik", "n"], keep="last").set_index(["cik", "n"]).g
    return pd.concat(out, axis=1), names


SUF = re.compile(r"\b(INC|INCORPORATED|CORP|CORPORATION|CO|COMPANY|LTD|LIMITED|PLC|LP|LLC|NV|SA|AG|HOLDINGS|HOLDING|HLDGS|HLDG|HLDNGS|GROUP|GRP|THE|NEW|COM|CL|CLASS|A|B|C|DE|MD|NEV|DEL|TR|TRUST|INTL|INTERNATIONAL|SHS|ORD|STK|COMMON|STOCK|PAR|USD)\b")
AB = {"PHARMACEUTICALS": "PHARMA", "PHARMACEUTICAL": "PHARMA", "PHARMACEUTICA": "PHARMA", "THERAPEUTICS": "THERA", "TECHNOLOGIES": "TECH", "TECHNOLOGY": "TECH", "SYSTEMS": "SYS", "FINANCIAL": "FINL", "BANCORPORATION": "BANCORP",
      "COMMUNICATIONS": "COMM", "COMMUNICATION": "COMM", "ENTERTAINMENT": "ENTMT", "LABORATORIES": "LABS", "INDUSTRIES": "INDS", "SERVICES": "SVCS", "SOLUTIONS": "SOLNS", "AMERICAN": "AMER", "NATIONAL": "NATL", "ENERGY": "ENERGY",
      "PROPERTIES": "PPTYS", "PROPERTY": "PPTY", "RESOURCES": "RES", "MANAGEMENT": "MGMT", "SEMICONDUCTOR": "SEMI", "HEALTHCARE": "HEALTH"}


def key(x):
    x = re.sub(r"/[A-Z ]+/?$", " ", str(x).upper().replace("&", " AND "))
    x = re.sub(r"\(.*?\)|[^A-Z0-9 ]", " ", x)
    x = " ".join(AB.get(w, w) for w in SUF.sub(" ", x).split())
    return x


def share_growth(g, f):
    """the frames file shows each quarter as LAST filed, so a split in the year after it can sit on one side of the year-on-year pair.
    f = splits in that window; keep the reading (as filed, or with the split undone) nearer to no change. Falls over 40% and jumps over
    900% are treated as missing (nearly always a unit error, as build_fund.py)."""
    a, b = 1 + g / 100, (1 + g / 100) / f
    with np.errstate(all="ignore"):
        v = np.where((np.abs(f - 1) > 0.05) & (np.abs(np.log(b)) < np.abs(np.log(a))), b, a)
    v = (v - 1) * 100
    return np.where((v >= -40) & (v <= 900), v, np.nan)


def prices():
    """per CUSIP and quarter end: price, holders, value held, split factor from the quarter before; and the issuer name."""
    c = s.OUT / "own13f/all_prices.parquet"
    if c.exists():
        return pd.read_parquet(c)
    files, prev, rows = sorted(TMP.glob("*form13f.parquet")), None, []
    byq = {}
    for p in files:
        for q in pd.read_parquet(p, columns=["q"]).q.unique():
            byq.setdefault(pd.Timestamp(q), []).append(p)
    for q in sorted(x for x in byq if x.is_quarter_end and x >= pd.Timestamp("2016-12-31")):
        h = pd.concat([pd.read_parquet(p, columns=["cusip", "v", "sh", "CIK", "filed", "nm", "ACCESSION_NUMBER"], filters=[("q", "==", q)]) for p in byq[q]])
        h = h[(h.filed <= q + pd.Timedelta(days=60)) & (h.filed > q) & (h.sh > 0) & (h.v > 0)]
        h["CIK"] = h.CIK.astype("int64")
        h = h.sort_values(["filed", "ACCESSION_NUMBER"]).drop_duplicates(["CIK", "cusip"], keep="last")
        h["p"] = h.v / h.sh * np.where(h.filed < pd.Timestamp("2023-01-03"), 1000, 1)
        g = h.groupby("cusip").agg(p=("p", "median"), n=("CIK", "size"), sh=("sh", "sum"), nm=("nm", "first"))
        g = g[g.n >= 10]
        h = h[h.cusip.isin(g.index)][["CIK", "cusip", "sh"]]
        if prev is not None:
            m = h.merge(prev, on=["CIK", "cusip"], suffixes=("", "0"))
            g["f"] = (m.sh / m.sh0).groupby(m.cusip).median()
        else:
            g["f"] = np.nan
        prev = h
        rows.append(g.assign(q=q).reset_index())
        print(q.date(), len(g), flush=True)
    t = pd.concat(rows, ignore_index=True)
    t.to_parquet(c)
    return t


def main():
    F, names = fundamentals()
    t = prices()
    t = t.rename(columns={"n": "n_h"})
    t["val"] = t.p * t.sh
    # CUSIP -> CIK
    want = s.tickers()
    fx = pd.read_pickle(TMP / "fx_all.pkl") if (TMP / "fx_all.pkl").exists() else None
    if fx is None:
        import build_13f as b
        fx = b.cusip_symbols()
        fx.to_pickle(TMP / "fx_all.pkl")
    ent = {}
    for c, n in names.items():
        ent.setdefault(key(n), set()).add(c)
    live = pd.read_csv(s.OUT / "own13f/cusip_map.csv")
    live = live[live.keep].drop_duplicates("cusip")
    panel = set(live.cusip)
    cik = {r.cusip: want.get(s.norm(r.ticker)) for r in live.itertuples()}
    cand = pd.concat([t.sort_values("q")[["cusip", "nm"]].drop_duplicates("cusip", keep="last"), fx.rename(columns={"CUSIP": "cusip", "desc": "nm"})[["cusip", "nm"]]])
    for r in cand.itertuples():
        if cik.get(r.cusip) is None:
            e = ent.get(key(r.nm))
            if e and len(e) == 1:
                cik[r.cusip] = next(iter(e))
    t["cik"] = t.cusip.map(cik)
    t["in_panel"] = t.cusip.isin(panel)
    qs = sorted(t.q.unique())
    ix = {q: i for i, q in enumerate(qs)}
    t["i"] = t.q.map(ix)
    t = t.sort_values(["cusip", "i"])
    g = t.groupby("cusip")
    nxt, f1 = g.p.shift(-1), g.f.shift(-1)
    ok = g.i.shift(-1) == t.i + 1
    fac = f1.where((f1 > 1.3) | (f1 < 0.7), 1.0).fillna(1.0)
    t["r"] = (nxt * fac / t.p - 1).where(ok)
    p4 = g.p.shift(3)
    gone = ~ok & (t.i < len(qs) - 1)
    bad = (t.p < 3) | (t.p / p4 < 0.4)
    t.loc[gone, "r"] = np.where(bad[gone], -0.8, 0.0)
    t["r"] = t.r.clip(-1, 5)
    # an ETF / fund / preferred has no sales; keep companies with sales growth known
    n = pd.PeriodIndex(t.q, freq="Q")
    t["n"] = n.year * 4 + n.quarter - 1 - 1  # the quarter that ended ~90 days earlier
    x = F.rename(columns=lambda c: c)
    t0 = t
    big = t[(t.p >= 5) & (t.n_h >= 40) & (t["val"] >= 3e8)]
    print("priced stocks matched to a company by still-in-panel, share (the unmatched include funds and preferreds):", big.drop_duplicates("cusip").groupby("in_panel").cik.agg(lambda c: round(c.notna().mean() * 100, 1)).to_dict(), flush=True)
    t = t[t.cik.notna()].copy()
    t["cik"] = t.cik.astype(int)
    a = x.reindex(pd.MultiIndex.from_arrays([t.cik, t.n]))
    b1 = x.reindex(pd.MultiIndex.from_arrays([t.cik, t.n - 1]))
    # undo a split that sits on one side of the year-on-year share pair (share_growth): splits over the next five quarter ends
    lg = np.log(t.f.where((t.f > 1.3) | (t.f < 0.7), 1.0).fillna(1.0))
    ff = np.exp(sum(lg.groupby(t.cusip).shift(-h).fillna(0) for h in range(5)))
    t["g0"], t["g1"], t["shg"] = a.rev.to_numpy(), b1.rev.to_numpy(), share_growth(a.sh.to_numpy(), ff.to_numpy())
    u = t[(t.p >= 5) & (t["n_h"] >= 40) & (t["val"] >= 3e8) & t.g0.notna() & t.g1.notna() & t.shg.notna() & t.r.notna()].copy()
    u = u.sort_values("val").drop_duplicates(["cik", "q"], keep="last")
    u["C"] = (u.g0 >= 25) & (u.g1 >= 25) & (u.shg < 10)
    u["year"] = pd.DatetimeIndex(u.q).year + (pd.DatetimeIndex(u.q).quarter == 4)
    rows, yr = [], []
    for nm, m in (("every US stock", u.r.notna()), ("still trading (our panel)", u.in_panel), ("gone from our panel", ~u.in_panel)):
        for side, k in (("clean growth", u.C), ("rest", ~u.C)):
            d = u[m & k]
            z = d.groupby("q").r.mean()
            eq = (1 + z).prod() ** (4 / len(z)) * 100 - 100
            e1, e2 = z[z.index < "2021-12-01"], z[z.index >= "2021-12-01"]
            rows.append(dict(universe=nm, side=side, names_a_quarter=round(len(d) / u.q.nunique(), 1), a_year=eq, e1=(1 + e1).prod() ** (4 / len(e1)) * 100 - 100, e2=(1 + e2).prod() ** (4 / len(e2)) * 100 - 100,
                             quarter_mean=d.r.mean() * 100, quarter_median=d.r.median() * 100, fell_30=(d.r < -0.3).mean() * 100, vanished=(~d.index.isin(t.index[t.r.notna() & ok.reindex(t.index)])).mean() * 100))
            if nm != "gone from our panel":
                yr.append((1 + z).groupby(d.groupby("q").year.first()).prod().rename(f"{nm} | {side}") * 100 - 100)
    for nm, cu in (("QQQ", "46090E103"), ("SPY", "78462F103")):  # same quarters, same source, dividends left out for every line
        z = t0[(t0.cusip == cu) & t0.q.isin(u.q.unique())].set_index("q").r.dropna()
        e1, e2 = z[z.index < "2021-12-01"], z[z.index >= "2021-12-01"]
        rows.append(dict(universe=nm, side="index fund", names_a_quarter=1, a_year=(1 + z).prod() ** (4 / len(z)) * 100 - 100, e1=(1 + e1).prod() ** (4 / len(e1)) * 100 - 100, e2=(1 + e2).prod() ** (4 / len(e2)) * 100 - 100,
                         quarter_mean=z.mean() * 100, quarter_median=z.median() * 100, fell_30=(z < -0.3).mean() * 100))
        yr.append((1 + z).groupby(z.index.year + (z.index.quarter == 4)).prod().rename(nm) * 100 - 100)
    T, Yr = pd.DataFrame(rows).round(2), pd.concat(yr, axis=1).round(1)
    T.to_csv(s.OUT / "surv_table.csv", index=False)
    Yr.to_csv(s.OUT / "surv_years.csv")
    al = t[(t.p >= 5) & (t["val"] >= 3e8)]
    print("stock-quarters", len(u), "companies", u.cik.nunique(), "of which not in the panel", u[~u.in_panel].cik.nunique())
    print(al.groupby("in_panel").r.agg(["size", "mean"]))
    print(T.to_string(), "\n", Yr.T.to_string())


if __name__ == "__main__":
    main()
