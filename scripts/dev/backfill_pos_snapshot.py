"""POS-SNAPSHOT backfill (2026-12-19, owner ask): build meta.snapshot for positions logged before
the PWA started saving one, from the repo's data files for the entry session.

Only valid while the files still hold the entry date's EOD data (they are overwritten nightly):
it was run on Sat 2026-12-19 for APG and LFST (entered 2026-12-18; files dated 2026-12-18).
Output marks `backfilled: true`. Same shape as docs/index.html posEntrySnapshot (v1).

Rerun (prints snapshots; writing to D1 is a separate, owner-approved step):
    python3 scripts/dev/backfill_pos_snapshot.py APG LFST > /tmp/snaps.json
Then per trade (Cloudflare D1 HTTP API, only where no snapshot exists):
    UPDATE positions SET meta = json_set(meta,'$.snapshot',json(?1))
    WHERE trade_id=?2 AND ticker=?3 AND json_extract(meta,'$.snapshot') IS NULL
Check figure (2026-12-18 files): LFST radar rs = 97, APG radar rs = 76.
"""
import sys
import json,csv
FIELDS=['list_category','selector_version','Sector','Industry','Market Cap','Price','Change','Gap','Volume','Avg Volume','Rel Volume','ATR','SMA20','SMA50','SMA200','RSI','52W High','52W Low','Perf Week','Perf Month','Perf Quart','Perf Half','Perf YTD','Perf Year','Earnings','EPS Q/Q','Sales Q/Q','Short Float','Inst Own','Beta','grp_category_rank','grp_rank_month','grp_rank_quarter','grp_momentum_score','grp_rs_score','atr_ext_50','stage2','tight_range_7']
picks=list(csv.DictReader(open('data/picks/picks_latest.csv')))
radar=json.load(open('data/themes/radar_recent.json'))
themes=json.load(open('data/themes/theme_members.json'))['themes']
ms=json.load(open('data/picks/market_state.json'))
rm=json.load(open('data/picks/rmvp_latest.json'))
mo=list(csv.DictReader(open('data/picks/sessions/morning_latest.csv')))
pc=list(csv.DictReader(open('data/picks/sessions/pre_close_latest.csv')))
def snap(T):
    s={'v':1,'taken_at':'2026-12-19T00:00:00Z','backfilled':True,'backfill_note':'Rebuilt 2026-12-19 from the Dec 18 EOD files (same session as the entry; facts are end-of-day, not the 11:05 fill time).','missing':[]}
    rows=[r for r in picks if r['Ticker']==T]
    if rows:
        r=rows[0]; o={k:r[k] for k in FIELDS if r.get(k) not in (None,'')}; o['date']=r['date']; o['categories']=sorted({x['list_category'] for x in rows}); s['picks']=o
    else: s['missing'].append('picks')
    n=radar['names'].get(T.replace('.','-'))
    if n: s['radar']={'as_of':radar['dates'][-1],'schema':radar.get('schema'),**dict(zip(radar['name_fields'],n))}
    else: s['missing'].append('radar')
    th=[t for t,m in themes.items() if T in m]
    if th: s['themes']=th
    else: s['missing'].append('themes')
    s['market']={'date':ms['date'],'indices':{k:{x:v.get(x) for x in ['close','uptrend','state','above_ema21','above_sma50','drawdown_pct','ftd_date']} for k,v in ms['indices'].items()}}
    if T in rm['tickers']: s['rmvp']={'date':rm['date'],'levels':rm['tickers'][T]}
    sess={}
    for name,rows2 in (('morning',mo),('pre_close',pc)):
        x=[r for r in rows2 if r['ticker']==T and r['date']=='2026-12-18']
        if x: r=x[0]; sess[name]={k:r[k] for k in ['status','price','low','high','date']}
    if sess: s['session']=sess
    return s
out={T:snap(T) for T in sys.argv[1:]}
print(json.dumps(out))
