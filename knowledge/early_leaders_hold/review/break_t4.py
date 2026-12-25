import sys; sys.path.insert(0,'/tmp/rev2/code')
from t1 import *
from episodes import episodes
eps=episodes(wash,T0)
E=pd.read_parquet('/tmp/el/entries_wide.parquet'); E['on']=wash[E.t]; E['flag']=E.pts>=5; E=E[E.pdh_bar>=0].copy(); E=E.drop_duplicates(['j','pdh_bar','flag'])
E['grs']=grs[E.t,E.j]; E['ep']=''
for a,b in eps: E.loc[(E.t>=a)&(E.t<=b),'ep']=str(dates[a].date())
c=['pdh_st_01atr_daylow_x_s50','pdh_st_prior_low_x_s50','pdh_st_1atr_x_s50']
g=E[E.on].groupby(['ep','flag'])[c].mean().unstack().round(2); g['n']=E[E.on&E.flag].groupby('ep').size(); print(g.to_string())
F=E[E.on&E.flag]; y=dates[F.pdh_bar].year; print(F.groupby(y)[c].agg(['mean','size']).round(2).to_string())
x=F[c[1]].dropna(); print('prior-low mean',x.mean(),'without top 1%',x[x<x.quantile(.99)].mean(),'share R from 2020+2025', x[F.loc[x.index,'yr'].isin([2020,2025])].sum()/x.sum())
print('top names',F.assign(n=[names[j] for j in F.j]).groupby('n')[c[1]].agg(['sum','size']).sort_values('sum').tail(8).round(1).T.to_string())
u=F.drop_duplicates(['j','pdh_bar']); print('distinct names',F.j.nunique(),'entries',len(F),'distinct bars',F.pdh_bar.nunique())
F2=F[F.grs>=.6]; print('flag on & group>=.6',F2[c].mean().round(2).to_dict(),len(F2))
o=E[E.on&(E.flag)&(~E.yr.isin([2020,2025]))]; oo=E[E.on&(~E.flag)&(~E.yr.isin([2020,2025]))]; print('ex 2020/2025 flag',o[c].mean().round(2).to_dict(),len(o),'rest',oo[c].mean().round(2).to_dict())
o=E[(~E.on)&E.flag]; print('off by year',o.groupby('yr')[c[1]].agg(['mean','size']).round(2).T.to_string())
# non-overlapping: one open trade a name: only first entry a name an episode
z=F.sort_values('pdh_bar').drop_duplicates(['j','ep']); print('first entry a name an episode',z[c].mean().round(2).to_dict(),len(z)); print(z.groupby('ep')[c[1]].mean().round(2).to_dict())
ep=F.groupby('ep')[c[1]].mean(); print('avg of episodes prior-low',ep.mean().round(2),'positive',(ep>0).sum(),len(ep), 'rest',E[E.on&~E.flag].groupby('ep')[c[1]].mean().mean().round(2))
