"""delisted/coverage.py — how often companies of each size leave, why, and how many had no bars in our price file at the time
DELISTED-CHECK (2026-12-28, knowledge/investigations/delisted-coverage-2026-12-28.md). Files go to $OUT (default /tmp/delisted). Put the
defeatbeta/yahoo-finance-data files (Hugging Face, data/US) there first: prices.parquet (stock_prices), filings.parquet (stock_sec_filing).
Rerun, in order: form25.py ; public_float.py ; submissions.py ; coverage.py ; price_check.py ; ticker_reuse.py"""
import os
from pathlib import Path
OUT = Path(os.environ.get("OUT", "/tmp/delisted"))
OUT.mkdir(parents=True, exist_ok=True)
import json,pandas as pd
D = pd.Timestamp
DAY = pd.Timedelta(days=1)


def left(d, still=()):
    """(date, "bought" | "bankrupt" | "other") when the company left with a Form 25, else None: a Form 25 also covers one bond, a preferred share
    or an exchange move, so a company that kept reporting hasn't left. `still` = (first, last bar) of its symbols: trading on for 60+ days
    under the same symbol is a new company number, not an exit."""
    lp = D(d["last_per"]) if d["last_per"] else None
    near = lambda L, x, a, b: any(-a <= (D(q) - x).days <= b for q in L)
    for x in map(D, d["f25"]):
        if lp is not None and not (x - 130 * DAY <= lp <= x + 130 * DAY or lp < x <= lp + 400 * DAY):
            continue
        if lp is not None and lp >= D("2026-08-01") and not near(d["f15"], x, 30, 200):
            continue
        if any(a < x - 30 * DAY and b > x + 60 * DAY for a, b in still):
            continue
        return x, "bankrupt" if near(d["bk"], x, 400, 200) else "bought" if near(d["mg"], x, 200, 60) or near(d["mf"], x, 500, 60) else "other"
    return None


def main():
    import pyarrow.parquet as pq
    F=json.load(open(OUT / "float.json"));S={c:d for c,d in json.load(open(OUT / "sub.json")).items() if d};A=json.load(open(OUT / "assets.json"))
    f=pq.read_table(OUT / "filings.parquet",columns=["symbol","cik"]).to_pandas().drop_duplicates()
    sym=f.assign(cik=f.cik.astype(int).astype(str)).groupby("cik").symbol.agg(set).to_dict()
    b=pq.read_table(OUT / "prices.parquet",columns=["symbol","report_date"]).to_pandas();b["d"]=pd.to_datetime(b.report_date);b=b.sort_values(["symbol","d"])
    # a 45+ day hole starts a new stretch: usually another company on an old symbol (ticker_reuse.py)
    b["k"]=(b.groupby("symbol").d.diff()>45*DAY).groupby(b.symbol).cumsum();sp={}
    for (s,_),lo,hi in b.groupby(["symbol","k"]).d.agg(["min","max"]).itertuples(): sp.setdefault(s,[]).append((lo,hi))
    bars=lambda c:[x for s in sym.get(c,set())|set(S.get(c,{}).get("pre",[]))|set(S.get(c,{}).get("tick") or []) for x in sp.get(s,[])]
    V={}
    for y in F:
        for c,v in F[y].items():
            # wrong units: more than 100x the most assets it ever reported, or $300B+ with no assets on file
            if 0<v[1]<5e12 and v[1]<=(100*A[c] if A.get(c) else 3e11): V.setdefault(c,{})[int(y)]=v[1]
    mx={c:max(d.values())/1e9 for c,d in V.items()}
    G={c:dict(name=d["name"],date=g[0],out=g[1]) for c,d in S.items() if mx.get(c,0)>=1 and (g:=left(d,bars(c)))}
    O=pd.DataFrame(G).T;O.index.name="cik"
    O["infile"]=[any(lo<x-30*DAY and hi>x-30*DAY for lo,hi in bars(c)) for c,x in O.date.items()];O["maxb"]=[round(mx[c],1) for c in O.index]
    O.sort_values("date").to_csv(OUT / "gone.csv");rows=[];miss={}
    for t in(1,2,5,10):
        for y in range(2017,2026):
            j=D(f"{y}-07-01")
            # size = this year's value, or last year's when the company was gone before it filed again
            P={c for c,d in V.items() if d.get(y,d.get(y-1,0))>=t*1e9 and not (c in O.index and O.date[c]<j) and (y in d or c in O.index)}
            z=O[O.index.isin(P)];w=z[z.date<D(f"{y+1}-07-01")];w3=z[z.date<D(f"{y+3}-07-01")]
            m=[c for c in P if not any(lo<=j+190*DAY and hi>=j for lo,hi in bars(c))];miss[t,y]=m;n=len(P)/100
            rows.append((t,y,len(P),len(w)/n,(w.out=="bankrupt").sum(),(w3.out=="bankrupt").sum(),(w.out=="bought").sum(),(w.out=="other").sum(),len(m)/n,sum(c in O.index for c in m)/n))
    R=pd.DataFrame(rows,columns="floor year n gone_1y% bankrupt_1y bankrupt_3y bought_1y other_1y no_bars% no_bars_left%".split());print(R.round(1).to_string(index=False))
    g=R[R.year.between(2017,2024)].groupby("floor").sum(numeric_only=True);k=g.bankrupt_1y+g.bought_1y+g.other_1y
    print(pd.DataFrame({"gone a year %":k/g.n*100,"bankrupt within 1y %":g.bankrupt_1y/g.n*100,"bought share":g.bought_1y/k*100}).round(2))
    for t in(1,5,10): x=O[O.maxb>=t];print(f"ever ${t}B+ and gone",len(x),x.out.value_counts().to_dict(),"bars in file",int(x.infile.sum()))
    print(O[(O.maxb>=5)&(O.out!="bought")].sort_values("date").to_string())
    names={c:v[0] for y in F for c,v in F[y].items()};k=[c for c in miss[5,2018] if c not in O.index]
    print("$5B+ 2018, no bars, no exit found:",len(k),"; ".join(names[c] for c in k)[:3500]);R.round(2).to_csv(OUT / "coverage.csv",index=False)


if __name__ == "__main__":
    main()
