"""Fan skew and q10/median read at the prior close (context ends the day before a prior-day-high or early-leader fill), 68,697 TimesFM 3.0 forecasts on a Colab T4 (TFM-DATED timing check, 2026-12-29). Ours. Inputs: the job file built by review/prior_close_jobs.py (study, Replicate: timing check rerun) (PRIORJOBS) and its chunks (PRIORRAW). Writes $REVIEW_OUT/prior_close_skew.json.
Run from the repo root: OUT=/tmp/tfmdated/out PANEL=/mnt/project-files/early-leaders/panel REVIEW_OUT=knowledge/timesfm_dated/review python3 -I scripts/timesfm_dated/review/prior_close_skew.py
"""
import os, glob, json, numpy as np, pandas as pd
OUTD=os.environ.get("OUT","/tmp/tfmdated/out"); RES=os.environ.get("REVIEW_OUT","knowledge/timesfm_dated/review"); RAW=os.environ.get("PRIORRAW","/tmp/tfmdated/prior/vm_out")
J=pd.read_parquet(os.environ.get("PRIORJOBS","/tmp/tfmdated/prior/jobs_prior.parquet"))
rows=[]
for f in sorted(glob.glob(RAW+"/m3_*.npz")):
    z=np.load(f); R=z["R"]; rows.append(pd.DataFrame(dict(jid2=z["jid"],p_q10=R[:,18],p_fc20=R[:,22],p_q90=R[:,26])))
Rd=pd.concat(rows); Rd["p_skew"]=(Rd.p_q90-Rd.p_fc20)-(Rd.p_fc20-Rd.p_q10); Rd["p_width"]=Rd.p_q90-Rd.p_q10
X=J.merge(Rd,on="jid2")
E=pd.read_parquet(OUTD+'/ev_tf.parquet').merge(X[['eid','p_skew','p_q10','p_fc20','p_width']],on='eid'); E['month']=E.date.dt.to_period('M')
def st(x): return dict(n=int(len(x)),R=round(float(x.mean()),2),s5=round(float((x>=5).mean()*100),1))
out={'scored':int(len(E)),'rank_corr_with_entry_close_read':{}}
for r in ['skew','q10','fc20','width']:
    out['rank_corr_with_entry_close_read'][r]=round(float(E[[f'e_logrs256_{r}',f'p_{r}']].corr('spearman').iloc[0,1]),3)
for g,m in {'PDH 15%':E.setup=='lb15_pdh','all PDH':E.setup.str.contains('pdh'),'early':E.setup=='early'}.items():
    for r in ['p_skew','e_logrs256_skew','p_q10','p_fc20']:
        d=E[m & E[r].notna()].copy(); f=np.ceil(d.groupby('month')[r].rank(pct=True)*5).clip(1,5)
        yy=[]
        for y,gy in d.groupby('year'):
            ff=f.loc[gy.index]
            if (ff==5).sum()>=15 and (ff==1).sum()>=15: yy.append(gy[ff==5].r_a_chand3.mean()-gy[ff==1].r_a_chand3.mean())
        out[f'{g} | {r}']=dict(fifths={int(k):st(x.r_a_chand3) for k,x in d.groupby(f)},years_top_ahead=f"{sum(np.array(yy)>0)} of {len(yy)}",
                               recent_2016_26={int(k):round(float(x.r_a_chand3.mean()),2) for k,x in d[d.year>=2016].groupby(f.loc[d[d.year>=2016].index])})
json.dump(out,open(RES+'/prior_close_skew.json','w'),indent=0); print(json.dumps(out,indent=0))
