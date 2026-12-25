"""build_13f.py - fund ownership by filing date from Form 13F (FUND-EARLY, 2026-12-25). All choices OURS.

Step 1 (reduce): each zip -> long share positions (SH, no puts/calls) summed per manager x CUSIP, joined to the filing's
  date and quarter. CUSIP -> radar ticker from SEC's fails-to-deliver files (dated CUSIP + symbol lists), kept only when the
  issuer names agree or the price implied by the positions matches ours (map_cusips).
Step 2 (snapshots): for each report quarter Q the picture "as of" 49 days after the quarter (past the 45-day deadline, which can slide to day 48;
  ours). Only filings with FILING_DATE <= that day count; each manager's last full holdings report for Q filed by then is used
  (amendments that only add holdings are ignored). Values before 2023 were in $ thousands: we use shares, not values,
  except for a position's share of the manager's own book, where the unit cancels.
Features (fh_*): holders, change against the previous quarter and a year ago, among managers present in both quarters
  (so a growing 13F population doesn't read as buying): new buyers, sellers, adders minus cutters; shares held change;
  top-weight holders (1%+ and 3%+ of the book); concentrated managers (<= 60 names); and the "leader finders" - managers
  whose earlier new buys most often became big leaders, scored only on buys whose outcome was already known.
Outputs: $FUND_ROOT/own13f/q/<quarter>.parquet (manager x ticker), own_quarters.parquet, cusip_map.csv, manager_names.csv, managers_raw.csv.
Rerun:  python3 -I scripts/leader_greens/fundamentals/build_13f.py           # ~6 min
"""
import csv
import multiprocessing as mp
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_sec as s

OUT = s.OUT / "own13f"
RAW = s.SCR / "own"
TMP = s.SCR / "own_red"


def member(z, name):
    return z.open(next(n for n in z.namelist() if n.upper().endswith(name)))


def reduce_zip(p):
    dst = TMP / (p.stem + ".parquet")
    if dst.exists():
        return p.name, -1
    with zipfile.ZipFile(p) as z:
        sub = pd.read_csv(member(z, "SUBMISSION.TSV"), sep="\t", dtype=str)
        cov = pd.read_csv(member(z, "COVERPAGE.TSV"), sep="\t", dtype=str, quoting=csv.QUOTE_NONE, on_bad_lines="skip",
                          usecols=["ACCESSION_NUMBER", "ISAMENDMENT", "AMENDMENTTYPE", "FILINGMANAGER_NAME"])
        parts = []
        for c in pd.read_csv(member(z, "INFOTABLE.TSV"), sep="\t", dtype=str, quoting=csv.QUOTE_NONE, on_bad_lines="skip", chunksize=1_000_000,
                             usecols=["ACCESSION_NUMBER", "CUSIP", "NAMEOFISSUER", "VALUE", "SSHPRNAMT", "SSHPRNAMTTYPE", "PUTCALL"]):
            c = c[(c.SSHPRNAMTTYPE == "SH") & c.PUTCALL.isna()]
            c = c.assign(v=pd.to_numeric(c.VALUE, errors="coerce"), sh=pd.to_numeric(c.SSHPRNAMT, errors="coerce"),
                         cusip=c.CUSIP.str.upper().str.strip().str.zfill(9))
            parts.append(c.groupby(["ACCESSION_NUMBER", "cusip"], as_index=False).agg(v=("v", "sum"), sh=("sh", "sum"), nm=("NAMEOFISSUER", "first")))
    h = pd.concat(parts).groupby(["ACCESSION_NUMBER", "cusip"], as_index=False).agg(v=("v", "sum"), sh=("sh", "sum"), nm=("nm", "first"))
    f = sub.merge(cov, on="ACCESSION_NUMBER", how="left")
    f = f[f.SUBMISSIONTYPE.isin(["13F-HR", "13F-HR/A"])]
    f["filed"] = pd.to_datetime(f.FILING_DATE, format="%d-%b-%Y")
    f["q"] = pd.to_datetime(f.PERIODOFREPORT, format="%d-%b-%Y")
    f["restate"] = f.AMENDMENTTYPE.fillna("").str.upper().str.contains("RESTATEMENT")
    f = f[(f.SUBMISSIONTYPE == "13F-HR") | f.restate]
    bk = h.groupby("ACCESSION_NUMBER").agg(book=("v", "sum"), n_names=("cusip", "size"))
    h = h.merge(f[["ACCESSION_NUMBER", "CIK", "filed", "q", "SUBMISSIONTYPE", "FILINGMANAGER_NAME"]], on="ACCESSION_NUMBER").merge(bk, on="ACCESSION_NUMBER")
    h.to_parquet(dst)
    return p.name, len(h)


def cusip_symbols():
    """CUSIP -> symbol with first/last month seen, from the fails-to-deliver files."""
    out = []
    for p in sorted((RAW / "ftd").glob("*.zip")):
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                t = pd.read_csv(z.open(n), sep="|", dtype=str, encoding="latin1", quoting=csv.QUOTE_NONE, on_bad_lines="skip")
                t.columns = [c.strip().upper() for c in t.columns]
                t = t[["CUSIP", "SYMBOL", "DESCRIPTION"]].dropna().drop_duplicates(["CUSIP", "SYMBOL"])
                out.append(t.assign(m=p.stem[8:14]))
    t = pd.concat(out)
    return t.groupby(["CUSIP", "SYMBOL"], as_index=False).agg(first=("m", "min"), last=("m", "max"), n=("m", "size"), desc=("DESCRIPTION", "last"))


def map_cusips(pq):
    """CUSIP -> radar ticker. Candidates by symbol; checked by implied price (value / shares against our close, undoing
    splits) on the quarter ends both sides have (pq = median implied price per CUSIP and quarter): median ratio within 3% on at least 2 quarters or half of them (ours)."""
    C = pd.read_parquet(s.LG / "panel/c.parquet")
    want = {s.norm(t): t for t in C.columns}
    fx = cusip_symbols_cached().copy()
    fx["ticker"] = fx.SYMBOL.map(lambda x: want.get(s.norm(x)))
    cand = fx.dropna(subset=["ticker"])
    sp = pd.read_csv(s.OUT / "splits.csv", parse_dates=["date"])
    rows = []
    spl = {t: g for t, g in sp.groupby("ticker")}
    for r in cand.itertuples():
        g = pq[pq.cusip == r.CUSIP]
        ok, tot = 0, 0
        for x in g.itertuples():
            i = C.index.searchsorted(x.q, "right") - 1
            if i < 0:
                continue
            c = C[r.ticker].iloc[max(0, i - 3):i + 1].dropna()
            if not len(c):
                continue
            f = spl.get(r.ticker)
            k = f.ratio[f.date > x.q].prod() if f is not None else 1.0
            tot += 1
            ok += abs(x.p / (c.iloc[-1] * k) - 1) < 0.03 or abs(x.p / 1000 / (c.iloc[-1] * k) - 1) < 0.03 or abs(x.p * 1000 / (c.iloc[-1] * k) - 1) < 0.03
        rows.append(dict(cusip=r.CUSIP, ticker=r.ticker, symbol=r.SYMBOL, desc=r.desc, first=r.first, last=r.last, n_months=r.n, q_ok=ok, q_tot=tot))
    m = pd.DataFrame(rows)
    m["keep"] = (m.q_tot > 0) & ((m.q_ok >= 2) | (m.q_ok >= 0.5 * m.q_tot)) & (m.q_ok >= 0.3 * m.q_tot)
    m = m.sort_values(["keep", "q_ok"], ascending=False)
    m.to_csv(OUT / "cusip_map.csv", index=False)
    return m[m.keep].drop_duplicates("cusip").set_index("cusip").ticker


def holdings():
    """writes one slim file per quarter (manager, ticker, shares, share of the manager's book, names held), using each manager's
    last full report filed by the snapshot day (quarter end + SNAP days). Returns the sorted quarter list."""
    cusips = set(cusip_symbols_cached().CUSIP)
    px, names, parts = [], [], {}
    for p in sorted(TMP.glob("*form13f.parquet")):
        h = pd.read_parquet(p, columns=["cusip", "v", "sh", "CIK", "filed", "q", "FILINGMANAGER_NAME", "book", "n_names", "ACCESSION_NUMBER"],
                            filters=[("cusip", "in", cusips)])
        h = h[h.q.dt.is_quarter_end & (h.filed <= h.q + pd.Timedelta(days=SNAP)) & (h.filed > h.q) & (h.sh > 0)]
        names.append(h[["CIK", "FILINGMANAGER_NAME"]].drop_duplicates("CIK", keep="last"))
        h["CIK"] = h.CIK.astype("int64")
        u = h.v / h.sh * np.where(h.filed < "2023-01-03", 1000, 1)
        px.append(u.groupby([h.cusip, h.q]).agg(["median", "size"]).reset_index())
        for q, g in h.groupby("q"):
            f = TMP / f"slim_{q:%Y%m%d}_{p.stem}.parquet"
            g[["CIK", "cusip", "sh", "v", "book", "n_names", "filed", "ACCESSION_NUMBER"]].to_parquet(f)
            parts.setdefault(q, []).append(f)
        print("slim", p.stem, len(h), flush=True)
    t = pd.concat(px).sort_values("size", ascending=False).drop_duplicates(["cusip", "q"]).rename(columns={"median": "p"})
    m = map_cusips(t[["cusip", "q", "p"]])
    pd.concat(names).drop_duplicates("CIK", keep="last").to_csv(OUT / "manager_names.csv", index=False)
    sp = pd.read_csv(s.OUT / "splits.csv", parse_dates=["date"])
    (OUT / "q").mkdir(exist_ok=True)
    for q, fs in parts.items():
        h = pd.concat([pd.read_parquet(f) for f in fs])
        h["ticker"] = h.cusip.map(m)
        last = h.sort_values(["filed", "ACCESSION_NUMBER"]).drop_duplicates("CIK", keep="last").ACCESSION_NUMBER
        h = h[h.ACCESSION_NUMBER.isin(last) & h.ticker.notna()]
        h = h.groupby(["CIK", "ticker"], as_index=False).agg(sh=("sh", "sum"), v=("v", "sum"), book=("book", "first"), n_names=("n_names", "first"))
        h["w"] = (h.v / h.book * 100).astype("float32")
        f = sp[sp.date > q].groupby("ticker").ratio.prod()
        h["sh"] = h.sh * h.ticker.map(f).fillna(1.0)
        h[["CIK", "ticker", "sh", "w", "n_names"]].to_parquet(OUT / "q" / f"{q:%Y%m%d}.parquet")
        for x in fs:
            x.unlink()
    return sorted(parts)


def quarter(q):
    return pd.read_parquet(OUT / "q" / f"{q:%Y%m%d}.parquet")


def cusip_symbols_cached():
    p = TMP / "fx.pkl"
    if p.exists():
        return pd.read_pickle(p)
    want = {s.norm(t) for t in pd.read_parquet(s.LG / "panel/c.parquet").columns}
    fx = cusip_symbols()
    fx = fx[fx.SYMBOL.map(s.norm).isin(want)]
    fx.to_pickle(p)
    return fx


def outcomes(qs):
    """did the stock double from the first close after the snapshot within 252 sessions? (nan if not yet known)"""
    C = pd.read_parquet(s.LG / "panel/c.parquet")
    H = pd.read_parquet(s.LG / "panel/h.parquet").reindex_like(C)
    out = {}
    for q in qs:
        i = C.index.searchsorted(q + pd.Timedelta(days=SNAP), "right")
        if i + 252 < len(C):
            out[q] = (H.iloc[i + 1:i + 253].max() / C.iloc[i] >= 2).where(C.iloc[i].notna())
    return out


def features(qs):
    hit = outcomes(qs)
    p = None
    n_f, n_h = pd.Series(dtype=float), pd.Series(dtype=float)  # per manager: new buys scored, doubles
    base_n = base_h = 0.0
    scored = {}
    rows, mg = [], []
    for i, q in enumerate(qs):
        g = quarter(q)
        r = g.groupby("ticker").agg(fh_n=("CIK", "size"), sh=("sh", "sum"), fh_w1=("w", lambda x: (x >= 1).sum()), fh_w3=("w", lambda x: (x >= 3).sum()))
        conc = g[(g.n_names <= 60) & (g.n_names >= 8)]
        r["fh_conc"] = conc.groupby("ticker").size()
        if i >= 1 and (q - qs[i - 1]).days < 100:
            both = set(g.CIK) & set(p.CIK)
            a, b = g[g.CIK.isin(both)], p[p.CIK.isin(both)]
            m = a[["CIK", "ticker", "sh", "w", "n_names"]].merge(b[["CIK", "ticker", "sh", "w"]], on=["CIK", "ticker"], how="outer", suffixes=("", "_p"))
            m["new"], m["out"] = m.sh_p.isna(), m.sh.isna()
            m["add"], m["cut"] = m.sh > m.sh_p * 1.05, m.sh < m.sh_p * 0.95
            m["new_conc"] = m.new & (m.n_names <= 60) & (m.n_names >= 8)
            m["new_big"] = m.new & (m.w >= 1)
            k = m.groupby("ticker").agg(prev=("sh_p", "count"), new=("new", "sum"), out=("out", "sum"), add=("add", "sum"), cut=("cut", "sum"),
                                        s1=("sh", "sum"), s0=("sh_p", "sum"), new_conc=("new_conc", "sum"), new_big=("new_big", "sum"))
            pv = k.prev.where(k.prev >= 5)
            r["fh_net_new"] = (k.new - k.out) / pv * 100
            r["fh_new"] = k.new / pv * 100
            r["fh_add_net"] = (k["add"] - k.cut) / pv * 100
            r["fh_sh_chg"] = ((k.s1 / k.s0.where(k.s0 > 0) - 1) * 100).clip(-90, 500)
            r["fh_new_conc"], r["fh_new_big"] = k.new_conc, k.new_big
            # leader finders: skill known at this snapshot = new buys at least 5 quarters old
            for q0 in [x for x in scored if x is not None and (q - x).days >= 455 and not scored[x][1]]:
                f = scored[q0][0]
                n_f = n_f.add(f.groupby("CIK").size(), fill_value=0)
                n_h = n_h.add(f.groupby("CIK").hit.sum(), fill_value=0)
                base_n += len(f)
                base_h += f.hit.sum()
                scored[q0] = (f, True)
            nw = m[m.new][["CIK", "ticker"]]
            if q in hit:
                f = nw.assign(hit=nw.ticker.map(hit[q])).dropna()
                f["hit"] = f.hit.astype(float)
                scored[q] = (f, False)
            if base_n:
                sk = (n_h + K * base_h / base_n) / (n_f + K) / (base_h / base_n) - 1  # shrunk hit rate against the average manager
                x = nw.assign(k=nw.CIK.map(sk))
                r["fh_finder_new"] = x.groupby("ticker").k.mean()
                r["fh_finder_new_n"] = x[x.k >= 0.5].groupby("ticker").size()
                y = g.assign(k=g.CIK.map(sk))
                r["fh_finder_hold"] = y.groupby("ticker").k.mean()
                r["fh_finder_top"] = y[y.CIK.isin(sk[n_f >= 30].nlargest(100).index)].groupby("ticker").size()
                for col in ("fh_finder_new_n", "fh_finder_top"):
                    r[col] = r[col].fillna(0)
                if q in hit:
                    z = nw.assign(k=nw.CIK.map(sk), hit=nw.ticker.map(hit[q])).dropna()
                    z["hit"] = z.hit.astype(float)
                    z["d"] = pd.qcut(z.k.rank(method="first"), 5, labels=False) + 1
                    mg.append(z.groupby("d").hit.mean().rename(q))
        for c0 in ("fh_conc", "fh_new_conc", "fh_new_big"):
            if c0 in r:
                r[c0] = r[c0].fillna(0)
        rows.append(r.assign(q=q).reset_index())
        p = g
    t = pd.concat(rows, ignore_index=True).sort_values(["ticker", "q"])
    t["snap"] = t.q + pd.Timedelta(days=SNAP)
    b = t.groupby("ticker")
    ok = (t.q - b.q.shift(4)).dt.days.between(355, 375)
    t["fh_n_yoy"] = ((t.fh_n / b.fh_n.shift(4) - 1) * 100).where(ok).clip(-90, 1000)
    t["fh_w1_chg"] = (t.fh_w1 - b.fh_w1.shift(1))
    t["fh_net_new_acc"] = t.fh_net_new - b.fh_net_new.shift(1)
    t["fh_net_new_2q"] = t.fh_net_new + b.fh_net_new.shift(1)
    t["fh_up_n"] = ((t.fh_net_new > 0).astype(int) + ((t.fh_net_new > 0) & (b.fh_net_new.shift(1) > 0)) + ((t.fh_net_new > 0) & (b.fh_net_new.shift(1) > 0) & (b.fh_net_new.shift(2) > 0))).where(t.fh_net_new.notna())
    if mg:
        pd.concat(mg, axis=1).T.round(4).to_csv(OUT / "finder_persistence.csv")
    pd.DataFrame(dict(n=n_f, hits=n_h)).to_csv(OUT / "managers_raw.csv")
    return t


SNAP = 49   # days after the quarter's end: past the 45-day deadline even when it slides over a weekend and Presidents Day (ours)
K = 30      # shrinkage: a manager's record counts fully only well past 30 scored new buys (ours)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    zs = sorted((RAW / "13f").glob("*.zip"))
    with mp.Pool(3) as p:
        for n, k in p.imap_unordered(reduce_zip, zs):
            if k >= 0:
                print(n, k, flush=True)
    qs = holdings()
    print("quarters", len(qs), flush=True)
    t = features(qs)
    t.to_parquet(OUT / "own_quarters.parquet")
    print(t.groupby(t.q.dt.year).agg(n=("ticker", "nunique"), holders=("fh_n", "median"), net_new=("fh_net_new", "median")).round(1).to_string())


if __name__ == "__main__":
    main()
