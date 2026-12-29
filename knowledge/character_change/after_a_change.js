// CHARACTER-CHANGE: how often each stage happens and the next 20 sessions' move in ATR, with the app's own charRead.
//   mkdir -p /tmp/ccbars && python3 knowledge/character_change/get_bars.py /tmp/ccbars && node knowledge/character_change/after_a_change.js /tmp/ccbars
// Check figure (2026-12-28, 156 stocks, 5 years): 21EMA changed up 1.17 a year, +0.48 ATR; any day +0.29.
const fs=require('fs');const h=fs.readFileSync(__dirname+'/../../docs/index.html','utf8');
const a=h.indexOf('    const PC_CC_CROSS'),z=h.indexOf('    const _pcCcMemo');
eval(h.slice(a,z).replace(/(^|\n)\s*const /g,'$1 var '));   // the app's own charRead
function atrS(b,n=14){const o=[];let a=null;b.c.forEach((c,i)=>{const p=i?b.c[i-1]:c,t=Math.max(b.h[i],p)-Math.min(b.l[i],p);a=a===null?t:i<n?(a*i+t)/(i+1):(a*(n-1)+t)/n;o.push(i<n?null:a)});return o}
const ema=(c,n)=>{const o=[];let e=c[0];c.forEach((x,i)=>{e+=i?2/(n+1)*(x-e):0;o.push(i<63?null:e)});return o};
const sma=(c,n)=>{let s=0;return c.map((x,i)=>{s+=x;if(i>=n)s-=c[i-n];return i<n-1?null:s/n})};
const F=fs.readdirSync(process.argv[2]).filter(f=>f.endsWith('.json')).map(f=>JSON.parse(fs.readFileSync(process.argv[2]+'/'+f))).filter(b=>b.c.length>=300);
for(const [nm,f] of [['9EMA',c=>ema(c,9)],['21EMA',c=>ema(c,21)],['50MA',c=>sma(c,50)]]){let y=0;const N={},G={},st={},B=[];for(const b of F){const A=atrS(b),L=f(b.c),r=charRead(b,L,A);y+=b.c.length/252;for(let i=63;i+20<b.c.length;i+=5)B.push((b.c[i+20]-b.c[i])/A[i]);
 r.events.forEach(e=>{const k=e.k+(e.dir>0?'▲':'▼');N[k]=(N[k]||0)+1;if(e.at+20<b.c.length)(G[k]=G[k]||[]).push((b.c[e.at+20]-b.c[e.at])/A[e.at])});st[r.stage]=(st[r.stage]||0)+1}
 const m=x=>(x.reduce((p,q)=>p+q,0)/x.length).toFixed(2);console.log(nm,F.length,'any day',m(B),Object.keys(N).sort().map(k=>`${k} ${(N[k]/y).toFixed(2)}/yr n${N[k]} ${m(G[k])}`).join(' | '),JSON.stringify(st))}
