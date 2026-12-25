"""path_under_50day.py: do 60-session holds win because the path climbs while dipping under the 50-day? (owner's doc comment, 2026-12-25; ours)
After-break entries of after_break_one_at_a_time.py held to 60 sessions: how many closed under the 50-day on the way (after a close over it), and
where they stood then and at the end. Needs W/pdh1atr.pkl (after_break_daily.py), W/RK.npy.
"""
from after_break_one_at_a_time import *
rows=[]
for g in ("half+, RS 70+","under half","Top 30 by RS"):
    z=G[g]; u=one(z,"t60"); k,j=u.k.to_numpy(np.int64),u.j.to_numpy(np.int64); a=A[j,k-1]; en=np.maximum(O[j,k],H[j,k-1]); hold=u.hold.to_numpy()
    full=hold>=60                          # reached the 60th session without stopping out
    dip=np.zeros(len(u),bool); fd=np.full(len(u),np.nan); r50=np.full(len(u),np.nan); arm=np.zeros(len(u),bool)
    for q in range(len(u)):
        s=slice(k[q],min(k[q]+hold[q]+1,N)); under=C[j[q],s]<S50[j[q],s]; ab=np.maximum.accumulate(C[j[q],s]>S50[j[q],s]); x=np.flatnonzero(under&ab)
        arm[q]=ab.any(); dip[q]=len(x)>0
        if len(x): fd[q]=(C[j[q],k[q]+x[0]]/en[q]-1)*100
    end=(C[j,np.minimum(k+hold,N-1)]/en-1)*100; d=pd.DataFrame(dict(R=u.R,full=full,dip=dip,fd=fd,end=end)); f=d[d.full]; fdip=f[f.dip]
    rows.append(dict(group=g,n=len(d),stopped=(~d.full).mean()*100,held60=len(f),R_held=f.R.mean(),share_dip=f.dip.mean()*100,winners_that_dipped=f[f.R>0].dip.mean()*100,big10_dipped=f[f.R>=5].dip.mean()*100,at_first_dip=fdip.fd.median(),end_med=fdip.end.median(),fd_mean=fdip.fd.mean(),end_mean=fdip.end.mean(),better_held=(fdip.end>fdip.fd).mean()*100,nodip_end=f[~f.dip].end.median()))
tab(rows)
