import sys,json,urllib.request,random,time,os,subprocess,datetime as D
from concurrent.futures import ThreadPoolExecutor as T
j=json.loads(subprocess.check_output(['git','show','origin/claude/elegant-babbage-hlxnfy:data/themes/radar_recent.json']))
names=j['names'];ks=sorted(names if isinstance(names,dict) else [n[0] for n in names]);random.seed(3);os.chdir(sys.argv[1])
pick=sorted(set(random.sample(ks,150)+['IONQ','MRNA','NVDA','AVGO','PLTR','HOOD','AMD','TSLA','SPY','QQQ']))
def g(s):
    f=s+'.json'
    if os.path.exists(f):return 1
    for _ in range(2):
        try:
            x=json.load(urllib.request.urlopen(urllib.request.Request(f'https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=5y&interval=1d&events=split',headers={'User-Agent':'Mozilla/5.0'}),timeout=15))['chart']['result'][0];q=x['indicators']['quote'][0]
            r=[(D.datetime.fromtimestamp(t-18000,D.UTC).date().isoformat(),*z) for t,*z in zip(x['timestamp'],*(q[k] for k in('open','high','low','close','volume'))) if None not in z]
            json.dump(dict(zip('dohlcv',map(list,zip(*r)))),open(f,'w'));return 1
        except Exception:time.sleep(1)
    return 0
with T(4) as e:print(sum(e.map(g,pick)),'of',len(pick))
