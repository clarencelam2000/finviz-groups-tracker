import json, os, glob, sys
import pandas as pd
src='/home/user/data/bars10y'; rows={}
for p in glob.glob(src+'/*.json'):
    t=os.path.basename(p)[:-5]
    try:
        r=json.load(open(p))['chart']['result'][0]
        ts=r['timestamp']; q=r['indicators']['quote'][0]
        adj=r['indicators'].get('adjclose',[{}])[0].get('adjclose')
        df=pd.DataFrame({'o':q['open'],'h':q['high'],'l':q['low'],'c':q['close'],'v':q['volume']},
            index=pd.to_datetime(ts,unit='s').normalize())
        if adj is not None:
            df['ac']=adj
        rows[t]=df
    except Exception as e:
        print('bad',t,e,file=sys.stderr)
ser={}
for k in ['o','h','l','c','v','ac']:
    ser[k]=pd.DataFrame({t:d[k] for t,d in rows.items() if k in d})
    ser[k]=ser[k][~ser[k].index.duplicated()].sort_index()
os.makedirs('/home/user/panel',exist_ok=True)
for k,v in ser.items(): v.to_parquet(f'/home/user/panel/{k}.parquet')
print(ser['c'].shape, ser['c'].index.min(), ser['c'].index.max())
