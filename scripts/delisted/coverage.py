"""delisted/coverage.py — how often companies of each size leave, why, and how many our price file lacks. Needs tickers.json (company_tickers.json of huggingface defeatbeta/yahoo-finance-data, data/US)
DELISTED-CHECK (2026-12-28, knowledge/investigations/delisted-coverage-2026-12-28.md). Files go to $OUT (default /tmp/delisted).
Rerun, in order: form25.py (~2 min) ; public_float.py ; submissions.py (~3 min) ; coverage.py ; price_check.py"""
import os
from pathlib import Path
OUT = Path(os.environ.get("OUT", "/tmp/delisted"))
OUT.mkdir(parents=True, exist_ok=True)
import json,statistics as st,pandas as pd
def left(d):
    """(date, "bought" | "bankrupt" | "other") when the company's filings stop around a Form 25, else None: a Form 25 also covers one bond, a
    preferred share or an exchange move, so a company that kept reporting hasn't left. "bought" includes a move to a new company number."""
    D=pd.Timestamp;lp=D(d["last_per"]) if d["last_per"] else None
    if lp is not None and lp>=D("2026-08-01") and not d["f15"]: return None
    g=[x for x in map(D,d["f25"]) if lp is None or x-pd.Timedelta(days=130)<=lp<=x+pd.Timedelta(days=130) or lp<x<=lp+pd.Timedelta(days=400)]
    if not g: return None
    x=g[0];near=lambda L,a,b:any(-a<=(D(q)-x).days<=b for q in L)
    return x,"bankrupt" if near(d["bk"],900,200) else "bought" if near(d["mg"],200,60) or near(d["mf"],500,60) else "other"


def main():
    F=json.load(open(OUT / "float.json"));S=json.load(open(OUT / "sub.json"));T=json.load(open(OUT / "tickers.json"))
    have={str(v["cik_str"]) for v in T.values() if v["cik_str"]};D=pd.Timestamp
    G={}
    for c,d in S.items():
        g=left(d)
        if g: G[c]=dict(name=d["name"],date=g[0],out=g[1])
    O=pd.DataFrame(G).T;O.index.name="cik";O["infile"]=[c in have for c in O.index];mx={}
    for y in F:
        for c,v in F[y].items():
            if v[1]<5e12: mx[c]=max(mx.get(c,0),v[1])
    O["maxb"]=[round(mx[c]/1e9,1) for c in O.index];O.to_csv(OUT / "gone.csv")
    V={}
    for y in F:
        for c,v in F[y].items(): V.setdefault(c,{})[int(y)]=v[1]
    # drop unit errors: a value 20x+ the median of the company's own years
    for c,d in V.items():
        m=st.median(d.values())
        for y in list(d):
            if d[y]>=5e12 or (len(d)>1 and d[y]>20*max(m,1)) or (len(d)==1 and d[y]>3e11): del d[y]
    rows=[]
    for t in(1,2,5,10):
        for y in range(2017,2026):
            # size = this June's value, or last June's when the company was gone before it filed again
            A={c for c,d in V.items() if d.get(y,d.get(y-1,0))>=t*1e9 and not (c in O.index and O.date[c]<D(f"{y}-07-01")) and (y in d or c in O.index)}
            z=O[O.index.isin(A)];w=z[z.date<D(f"{y+1}-07-01")];w3=z[z.date<D(f"{y+3}-07-01")]
            rows.append((t,y,len(A),len(w)/len(A)*100,(w.out=="bankrupt").sum(),(w3.out=="bankrupt").sum(),(w.out=="bought").sum(),(w.out=="other").sum(),sum(c not in have for c in A)/len(A)*100))
    R=pd.DataFrame(rows,columns="floor year n gone_1y% bankrupt_1y bankrupt_3y bought_1y other_1y missing_from_file%".split());print(R.round(1).to_string(index=False))
    q=R[R.year.between(2017,2024)];g=q.groupby("floor").sum(numeric_only=True)
    print(pd.DataFrame({"gone a year %":(g.bankrupt_1y+g.bought_1y+g.other_1y)/g.n*100,"bankrupt within 1y %":g.bankrupt_1y/g.n*100,"bought share of gone":g.bought_1y/(g.bankrupt_1y+g.bought_1y+g.other_1y)*100}).round(2))
    mx={c:max(d.values())/1e9 for c,d in V.items() if d}
    for t in(1,5,10):
        x=O[[mx.get(c,0)>=t for c in O.index]];print("ever $%dB+ and gone 2017-26:"%t,len(x),x.out.value_counts().to_dict(),"in file",int(x.infile.sum()))
    x=O[[mx.get(c,0)>=5 for c in O.index]];print(x[x.out!="bought"].assign(m=[round(mx[c],1) for c in x[x.out!="bought"].index]).sort_values("date")[["name","date","out","infile","m"]].to_string())
    R.round(2).to_csv(OUT / "coverage.csv",index=False)


if __name__ == "__main__":
    main()
