"""Pull every Finviz screener Theme and Sub-theme member list (research helper, 2026-12-10).

Plain HTTP, no Playwright. Page size is 20 rows; paginates with &r=1,21,41... Tickers are read
from the page's embedded "ticker":"XYZ" JSON. ~310 lists, ~20 minutes at 1 request/second.
Writes finviz_themes.json: {"theme"|"subtheme": {value: {label, total, tickers}}}.
"""
import json, re, sys, time, urllib.request, html
UA={"User-Agent":"Mozilla/5.0"}
def get(u):
    for a in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30).read().decode("utf-8","ignore")
        except Exception as e: time.sleep(5*(a+1)); err=e
    raise err
s=get("https://finviz.com/screener/stocks?v=111")  # filter definitions are embedded in the page
def opts(key):
    i=s.find('{"key":"%s"'%key); d=0
    for j in range(i,len(s)):
        d+= s[j]=="{"; d-= s[j]=="}"
        if d==0: break
    return [(o["value"],o["label"]) for o in json.loads(s[i:j+1])["options"] if o["value"] not in ("","modal")]
out={"fetched":time.strftime("%Y-%m-%d"),"source":"https://finviz.com/screener/stocks?v=111&f=<theme|subtheme>_<value>","theme":{},"subtheme":{}}
for key in ["theme","subtheme"]:
    for val,label in opts(key):
        tick=[]; r=1
        while True:
            p=get(f"https://finviz.com/screener/stocks?v=111&f={key}_{val}&r={r}")
            m=re.search(r"#1 / (\d+)",p) or re.search(r"#\d+ / (\d+)",p); total=int(m.group(1)) if m else 0
            t=list(dict.fromkeys(re.findall(r'"ticker":"([A-Z0-9.\-]+)"',p)))
            new=[x for x in t if x not in tick]; tick+=new
            time.sleep(1)
            if len(tick)>=total or not new or r>2000: break
            r+=20
        out[key][val]={"label":html.unescape(label),"total":total,"tickers":tick}
        print(key,val,total,len(tick),flush=True)
        json.dump(out,open("finviz_themes.json","w"),indent=0)
