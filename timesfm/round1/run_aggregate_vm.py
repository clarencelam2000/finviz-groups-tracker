"""Second job same session: aggregate series (breadth, QQQ) + multivariate ablation.
Breadth computed on-VM from bars10y universe. Output /content/aggregate.csv + prints."""
import os, glob, json, time, math
import numpy as np, pandas as pd
files = sorted(glob.glob("/content/bars/bars10y/*.json"))
def load(f):
    d = json.load(open(f))["chart"]["result"][0]
    q = d["indicators"]["quote"][0]
    adj = np.array(d["indicators"]["adjclose"][0]["adjclose"], float) if "adjclose" in d["indicators"] else np.array(q["close"], float)
    return np.array(d["timestamp"], np.int64), adj
spy_ts, spy = load("/content/bars/bars10y/SPY.json")
_, qqq = load("/content/bars/bars10y/QQQ.json")
dates = pd.to_datetime(spy_ts, unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
pos = {int(t): i for i, t in enumerate(spy_ts)}
rows = []
for f in files:
    tk = os.path.basename(f)[:-5]
    if tk in ("SPY", "QQQ"): continue
    try: ts, adj = load(f)
    except Exception: continue
    idx = np.array([pos.get(int(t), -1) for t in ts]); m = idx >= 0
    if m.sum() < 600: continue
    c = np.full(len(spy_ts), np.nan); c[idx[m]] = adj[m]; rows.append(c)
C = np.array(rows, np.float32)
print("breadth universe", C.shape, flush=True)
def breadth(k):
    ma = pd.DataFrame(C.T).rolling(k).mean().values.T
    return np.nanmean(C > ma, axis=0) * 100
b200, b50 = breadth(200), breadth(50)
series_map = dict(breadth200=b200, breadth50=b50, logQQQ=np.log(qqq), logSPY=np.log(spy))
origins = []
last = None
for i in range(560, len(dates) - 20):
    if dates[i] < pd.Timestamp("2020-01-01"): continue
    if last is None or i - last >= 21: origins.append(i); last = i
from timesfm3 import TimesFM3Evaluator, ModelConfig
fc = TimesFM3Evaluator(ModelConfig(checkpoint_path="google/timesfm-3.0-pytorch",
                                   per_core_batch_size=32, device="cuda"))
ctxs, keys = [], []
for name, s in series_map.items():
    for oi in origins:
        ctxs.append(s[oi-255:oi+1].astype(np.float32)); keys.append((name, oi))
outs = list(fc.predict_batch(ctxs, horizon=20, return_quantiles=True, make_positive=False))
recs = []
for (name, oi), o in zip(keys, outs):
    s = series_map[name]; q = np.asarray(o.quantiles, float)
    recs.append(dict(series=name, origin=str(dates[oi].date()), level=float(s[oi]),
                     tf_q10_20=float(q[19, 0]), tf_q50_20=float(q[19, 4]), tf_q90_20=float(q[19, 8]),
                     tf_q50_5=float(q[4, 4]), realized_20=float(s[oi+20]), realized_5=float(s[oi+5]),
                     trail_chg20=float(s[oi] - s[oi-20])))
pd.DataFrame(recs).to_csv("/content/aggregate.csv", index=False)
print("aggregate rows", len(recs), flush=True)
# multivariate ablation: [logRS, logSPY] for a few liquid names at recent origins
logRS_names = {}
for tk in ["AAPL", "MSFT", "NVDA", "AMZN", "META"]:
    ts, adj = load(f"/content/bars/bars10y/{tk}.json")
    c = np.full(len(spy_ts), np.nan)
    idx = np.array([pos.get(int(t), -1) for t in ts]); m = idx >= 0; c[idx[m]] = adj[m]
    logRS_names[tk] = np.log(c) - np.log(spy)
try:
    mv_ctx, mv_keys = [], []
    for tk, s in logRS_names.items():
        for oi in origins[::6]:
            mv_ctx.append(np.stack([s[oi-255:oi+1], np.log(spy)[oi-255:oi+1]]).astype(np.float32))
            mv_keys.append((tk, oi))
    mv_out = list(fc.predict_batch(mv_ctx, horizon=20, return_quantiles=True, make_positive=False))
    print("multivariate OK", len(mv_out), np.asarray(mv_out[0].forecast).shape,
          np.asarray(mv_out[0].quantiles).shape, flush=True)
    recs2 = [dict(ticker=tk, origin=str(dates[oi].date()),
                  mv_rs_fc20=float(np.asarray(o.quantiles, float)[0, 19, 4] - logRS_names[tk][oi]),
                  realized_rs20=float(logRS_names[tk][oi+20] - logRS_names[tk][oi]))
             for (tk, oi), o in zip(mv_keys, mv_out)]
    pd.DataFrame(recs2).to_csv("/content/multivariate.csv", index=False)
except Exception as e:
    print("multivariate FAIL", repr(e), flush=True)
print("AGG DONE", flush=True)
# canary redo with symmetric averaging OFF (default ON makes sign-flip an exact mirror)
try:
    names = ["AAPL","MSFT","NVDA","AMZN","META","GOOGL","AVGO","TSLA","JPM","XOM","UNH","V","MA","HD","PG","COST","MRK","PEP","KO","WMT","BAC","CRM","NFLX","AMD","ADBE","CSCO","ACN","MCD","ABT","DHR"]
    ctxs2, keys2 = [], []
    for tk in names:
        ts, adj = load(f"/content/bars/bars10y/{tk}.json")
        c = np.full(len(spy_ts), np.nan); idx = np.array([pos.get(int(t), -1) for t in ts]); m = idx >= 0; c[idx[m]] = adj[m]
        s = np.log(c) - np.log(spy)
        for oi in origins:
            if not np.all(np.isfinite(s[oi-255:oi+21])): continue
            ctxs2.append(s[oi-255:oi+1].astype(np.float32)); keys2.append((tk, oi, 1, float(s[oi+20]-s[oi])))
            ctxs2.append((-s[oi-255:oi+1]).astype(np.float32)); keys2.append((tk, oi, -1, float(s[oi+20]-s[oi])))
    outs2 = list(fc.predict_batch(ctxs2, horizon=20, return_quantiles=True, make_positive=False, use_symmetric_averaging=False))
    recs3 = [dict(ticker=tk, origin=str(dates[oi].date()), sign=sg,
                  fc20=float(np.asarray(o.quantiles, float)[19, 4]) * sg - 0,  # level; level offset handled in analysis via sign
                  level_sign=sg, realized_rs20=real)
             for (tk, oi, sg, real), o in zip(keys2, outs2)]
    # store forecast change properly: need level; recompute quickly
    lvl = {}
    for tk in names:
        ts, adj = load(f"/content/bars/bars10y/{tk}.json")
        c = np.full(len(spy_ts), np.nan); idx = np.array([pos.get(int(t), -1) for t in ts]); m = idx >= 0; c[idx[m]] = adj[m]
        lvl[tk] = np.log(c) - np.log(spy)
    for r, (tk, oi, sg, real) in zip(recs3, keys2):
        r["fc_change20"] = (r["fc20"] - sg * float(lvl[tk][oi])) if sg == 1 else (-(r["fc20"] / sg) - float(lvl[tk][oi])) * -1
        # simpler: for sign=-1, forecast level of -s is fc20 (already *sg = -level); change in s = -(fc_level_neg - (-level))
        if sg == -1:
            fc_level_neg = -r["fc20"]
            r["fc_change20"] = -(fc_level_neg + float(lvl[tk][oi]))
    pd.DataFrame(recs3).to_csv("/content/canary.csv", index=False)
    print("canary rows", len(recs3), flush=True)
except Exception as e:
    print("canary FAIL", repr(e), flush=True)
