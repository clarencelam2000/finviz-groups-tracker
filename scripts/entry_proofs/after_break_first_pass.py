"""after_break_first_pass.py: the first pass's entries again (first trigger per break, bought at the close), by window, with every exit.
"""
from core import *
X=pd.read_pickle(W/"trig15.pkl")
win=[("1-20",1,20),("21-120",21,120),("21-60",21,60),("61-120",61,120)]
rows=[]
for lab,a,b in win:
    Z=X[(X.d>=a)&(X.d<=b)]
    for nm in ["ur","pdh","hlpdh","half","s50","e21","x921","any"]:
        z=Z[Z.nm==nm]; 
        if nm!="any": z=z.drop_duplicates("e")   # first trigger per break in the window
        r=dict(wd=lab,entry=nm); r.update(st(z.R_s50,z.k)); r["s50a"]=z.R_s50a.mean(); r["t60"]=z.R_t60.mean(); r["t60s50"]=z.R_t60s50.mean(); r["ch3"]=z.R_ch3.mean(); r["w"]=z.w.median()
        r["ab50"]=z[z.ab50].R_s50.mean(); r["un50"]=z[~z.ab50].R_s50.mean(); r["ab_a"]=z[z.ab50].R_s50a.mean(); r["un_a"]=z[~z.ab50].R_s50a.mean(); r["ab_t"]=z[z.ab50].R_t60.mean(); r["un_t"]=z[~z.ab50].R_t60.mean()
        rows.append(r)
tab(rows)
