# ruff: noqa  (research script copied as run; see knowledge/vol-forecast-2027-01.md / knowledge/investigations/rules-audit-2027-01-02.md)
# Our own market model, pretrained from scratch: a small causal transformer over daily bars,
# with an Inkling-style looped variant (middle layers reused). Train < 2023, validate 2023, test 2024-2026.
import os, sys, json, time, math, numpy as np, pandas as pd, torch, torch.nn as nn, torch.nn.functional as F
from scipy.stats import spearmanr
OUT="/content/mi"; dev="cuda"
def log(*a): print(*a,flush=True); open(f"{OUT}/train_log.txt","a").write(" ".join(map(str,a))+"\n")
CFG=json.loads(sys.argv[1]) if len(sys.argv)>1 else {}
D=CFG.get("d",256); NL=CFG.get("layers",6); LOOP=CFG.get("loop",None); STEPS=CFG.get("steps",6000); BS=CFG.get("bs",64); L=256; H=20; NAME=CFG.get("name","plain6"); SEED=CFG.get("seed",0); torch.manual_seed(SEED); np.random.seed(SEED)
# ---------- features ----------
pn=pd.read_parquet(f"{OUT}/panel.parquet")
TR_END=pd.Timestamp("2023-01-01"); VA_END=pd.Timestamp("2024-01-01")
series={}
for tk,x in pn.groupby(level=0):
    x=x.droplevel(0).sort_index(); c=np.log(x.Close.values); r=np.diff(c,prepend=np.nan)
    v60=pd.Series(r).rolling(60).std().values
    gap=np.log(x.Open.values)-np.r_[np.nan,c[:-1]]; rng=np.log(x.High.values/x.Low.values)
    lv=np.log(x.Volume.values+1); lvs=lv-pd.Series(lv).rolling(60).mean().values
    f=np.stack([r/v60,gap/v60,rng/v60,lvs,np.log(v60)],1)
    f[:,:3]=np.clip(f[:,:3],-10,10); f[:,3]=np.clip(f[:,3],-5,5)
    rs=pd.Series(r); fs=rs[::-1].rolling(H).sum()[::-1].shift(-1).values; fv=rs[::-1].rolling(H).std()[::-1].shift(-1).values
    y=np.stack([fs/(v60*math.sqrt(H)),np.log(fv)-np.log(v60)],1)
    ok=np.isfinite(f).all(1)&(np.arange(len(f))>=61)
    series[tk]=dict(dates=x.index.values,f=f.astype(np.float32),y=y.astype(np.float32),ok=ok,v60=v60,lr=np.r_[np.nan,np.diff(c)])
_lv=np.concatenate([s["f"][s["ok"]&(s["dates"]<np.datetime64(TR_END)),4] for s in series.values()]); _lv=_lv[np.isfinite(_lv)]; lvmu=_lv.mean(); lvsd=_lv.std()
for s in series.values():
    s["f"][:,4]=np.clip((s["f"][:,4]-lvmu)/lvsd,-5,5); s["f"][~np.isfinite(s["f"])]=0.0
    s["y"][~np.isfinite(s["y"])]=np.nan; s["y"]=np.clip(s["y"],-8,8)  # training-loss stability only; evals use raw realized targets
# training index: windows whose every target window closes before TR_END
tr=[]
for tk,s in series.items():
    d=s["dates"]; lim=np.searchsorted(d,np.datetime64(TR_END))-H-1
    first=np.argmax(s["ok"])
    if lim-first>L: tr.append((tk,first,lim))
log(NAME,"tickers",len(series),"train tickers",len(tr))
def batch():
    X=np.zeros((BS,L,5),np.float32); Y=np.zeros((BS,L,2),np.float32)
    for b in range(BS):
        tk,a,z=tr[np.random.randint(len(tr))]; e=np.random.randint(a+L,z+1); s=series[tk]
        X[b]=s["f"][e-L:e]; Y[b]=s["y"][e-L:e]
    X=np.nan_to_num(X); M=np.isfinite(Y).all(-1); Y=np.nan_to_num(Y)
    return torch.tensor(X,device=dev),torch.tensor(Y,device=dev),torch.tensor(M,device=dev)
# ---------- model ----------
class Block(nn.Module):
    def __init__(s,d,h=8):
        super().__init__(); s.n1=nn.LayerNorm(d); s.qkv=nn.Linear(d,3*d); s.o=nn.Linear(d,d); s.n2=nn.LayerNorm(d); s.ff=nn.Sequential(nn.Linear(d,4*d),nn.GELU(),nn.Linear(4*d,d)); s.h=h
    def forward(s,x):
        B,T,C=x.shape; q,k,v=s.qkv(s.n1(x)).view(B,T,3,s.h,C//s.h).permute(2,0,3,1,4)
        a=F.scaled_dot_product_attention(q,k,v,is_causal=True).transpose(1,2).reshape(B,T,C)
        x=x+s.o(a); return x+s.ff(s.n2(x))
class Net(nn.Module):
    def __init__(s):
        super().__init__(); s.inp=nn.Linear(5,D); s.pos=nn.Parameter(torch.zeros(1,L,D)); s.blocks=nn.ModuleList([Block(D) for _ in range(NL)]); s.nf=nn.LayerNorm(D); s.head=nn.Linear(D,2)
        # schedule of layer applications; loop=[start,end,reps] reuses blocks[start:end] reps times (Inkling-style)
        sch=list(range(NL))
        if LOOP: a,b,rp=LOOP; sch=list(range(a))+list(range(a,b))*rp+list(range(b,NL))
        s.sch=sch
    def forward(s,x):
        h=s.inp(x)+s.pos
        for i in s.sch: h=s.blocks[i](h)
        return s.head(s.nf(h))
net=Net().to(dev); npar=sum(p.numel() for p in net.parameters()); log(NAME,"params",npar,"layer applications",len(net.sch))
opt=torch.optim.AdamW(net.parameters(),lr=3e-4,weight_decay=0.05); sc=torch.cuda.amp.GradScaler()
t0=time.time()
for st in range(STEPS):
    lr=3e-4*min(1,(st+1)/300)*0.5*(1+math.cos(math.pi*st/STEPS))
    for g in opt.param_groups: g["lr"]=lr
    X,Y,M=batch()
    with torch.autocast("cuda",dtype=torch.float16):
        P=net(X)
    if not torch.isfinite(P).all(): log(NAME,'nonfinite pred at step',st); continue
    loss=(F.huber_loss(P.float(),Y,reduction="none").mean(-1)*M).sum()/M.sum()
    opt.zero_grad(); sc.scale(loss).backward(); sc.unscale_(opt); nn.utils.clip_grad_norm_(net.parameters(),1.0); sc.step(opt); sc.update()
    if st%500==0: log(NAME,f"step {st} loss {loss.item():.4f} {time.time()-t0:.0f}s")
torch.save(net.state_dict(),f"{OUT}/{NAME}.pt")
# ---------- evaluation ----------
rows=pd.read_parquet("/content/rows.parquet")  # TimesFM study rows: same dates/targets
spy=rows[rows.tk=="SPY"].set_index("date").fwd20
test=rows[~rows.tk.isin(["SPY","QQQ","IWM","SMH"])&~rows.tk.str.startswith("XL")&(rows.date>=pd.Timestamp("2023-01-01"))].copy()
test["xfwd20"]=test.fwd20-test.date.map(spy)
net.eval(); preds=[]
with torch.no_grad():
    for dt,g in test.groupby("date"):
        X,keep=[],[]
        for tk in g.tk:
            s=series.get(tk)
            if s is None: continue
            i=np.searchsorted(s["dates"],np.datetime64(dt),side="right")-1
            if i<L or s["dates"][i]!=np.datetime64(dt) or not s["ok"][i-L+1:i+1].all() or not (s["v60"][i]>0): continue
            X.append(np.nan_to_num(s["f"][i-L+1:i+1])); keep.append((tk,np.log(s["v60"][i]),s["v60"][i]))
        if not X: continue
        P=net(torch.tensor(np.stack(X),device=dev))[:,-1].float().cpu().numpy()
        for (tk,lv,v),p in zip(keep,P): preds.append((dt,tk,p[0]*v*math.sqrt(H),p[1]+lv,lv))
pr=pd.DataFrame(preds,columns=["date","tk","own_ret","own_logvol","logvol60"]); te=test.merge(pr,on=["date","tk"])
def ic(d,a,b): return pd.Series({k:spearmanr(g[a],g[b],nan_policy="omit").statistic for k,g in d.groupby("date") if g[b].notna().sum()>=30})
res={"name":NAME,"params":npar,"layer_apps":len(net.sch),"train_secs":round(time.time()-t0)}
te["combo"]=te.groupby("date").own_logvol.rank()+te.groupby("date").logvol60.rank()
for per,lo,hi in [("val2023","2023-01-01","2023-12-01"),("test2024_26","2024-01-01","2027-01-01")]:
    d=te[(te.date>=lo)&(te.date<hi)]
    a=ic(d,"own_logvol","fvol20"); b=ic(d,"logvol60","fvol20"); c=ic(d,"combo","fvol20"); r=ic(d,"own_ret","xfwd20"); dd=(a-b).iloc[::4]
    res[per]=dict(vol_IC_own=round(a.mean(),4),vol_IC_vol60=round(b.mean(),4),vol_IC_own_plus_vol60=round(c.mean(),4),own_minus_vol60_t=round(dd.mean()/dd.std()*np.sqrt(len(dd)),2) if len(dd)>2 else None,share_weeks_own_wins=round(((a-b)>0).mean(),3),ret_IC_own=round(r.mean(),4),n_dates=int(len(a)))
te.to_parquet(f"{OUT}/preds_{NAME}.parquet"); json.dump(res,open(f"{OUT}/res_{NAME}.json","w"),indent=1); log("RESULT",json.dumps(res))
