"""TimesFM 3.0 pilot — runs ON Colab VM. Data already fetched on-VM to /content/bars.
Rerun: upload, colab exec -f run_pilot_vm.py --timeout 900. Output /content/results.csv.gz + /content/run_meta.json
Check figure: printed n_rows / n_origins; analysis README records them."""
import os, glob, json, time, math
import numpy as np, pandas as pd
t_start = time.time()
LOG = []
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)

# ---- load bars ----
files = sorted(glob.glob("/content/bars/bars10y/*.json"))
log("files", len(files))
def load(f):
    d = json.load(open(f))["chart"]["result"][0]
    ts = np.array(d["timestamp"], dtype=np.int64)
    q = d["indicators"]["quote"][0]
    adj = None
    if "adjclose" in d["indicators"]:
        adj = np.array(d["indicators"]["adjclose"][0]["adjclose"], dtype=float)
    close = np.array(q["close"], dtype=float)
    if adj is None or np.all(~np.isfinite(adj)): adj = close.copy()
    ratio = np.where(np.isfinite(close) & (close != 0), adj / close, np.nan)
    return ts, adj, np.array(q["high"], float) * ratio, np.array(q["low"], float) * ratio, \
           close, np.array(q["volume"], float)
spy_ts, spy_c, *_ = load("/content/bars/bars10y/SPY.json")
dates = pd.to_datetime(spy_ts, unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
log("SPY bars", len(spy_ts), dates[0].date(), dates[-1].date())
pos = {int(t): i for i, t in enumerate(spy_ts)}
tickers, C, H, L, DV = [], [], [], [], []
n_adj = 0
for f in files:
    tk = os.path.basename(f)[:-5]
    if tk in ("SPY", "QQQ"): continue
    try: ts, adj, hi, lo, raw, vol = load(f)
    except Exception: continue
    idx = np.array([pos.get(int(t), -1) for t in ts])
    m = idx >= 0
    if m.sum() < 400: continue
    c = np.full(len(spy_ts), np.nan); h = c.copy(); l = c.copy(); dv = c.copy()
    c[idx[m]] = adj[m]; h[idx[m]] = hi[m]; l[idx[m]] = lo[m]; dv[idx[m]] = raw[m] * vol[m]
    tickers.append(tk); C.append(c); H.append(h); L.append(l); DV.append(dv)
C = np.array(C, np.float32); H = np.array(H, np.float32); L = np.array(L, np.float32); DV = np.array(DV, np.float32)
log("universe arrays", C.shape)
logC = np.log(C); logSPY = np.log(spy_c.astype(np.float32))
logRS = logC - logSPY[None, :]
rets = np.diff(logC, axis=1, prepend=np.nan)
spy_ret = np.diff(logSPY, prepend=np.nan)

# ---- origins ----
dts = dates.values
monthly, last = [], None
for i in range(300, len(dts) - 20):
    if dts[i] < np.datetime64("2020-01-01"): continue
    if last is None or i - last >= 21: monthly.append(i); last = i
weekly = [i for i in range(300, len(dts) - 20, 5)
          if dts[i] >= np.datetime64("2026-09-01") and i not in monthly]
origins = [(i, "monthly") for i in monthly] + [(i, "weekly_post") for i in weekly]
log("origins monthly", len(monthly), "weekly_post", len(weekly),
    str(dates[monthly[0]].date()), str(dates[monthly[-1]].date()))

CTX, HOR, TOPN = 256, 20, 200
rows_meta, series, series_key = [], [], []  # key=(row_idx, kind)
for oi, kind in origins:
    dv20 = np.nanmean(DV[:, oi-19:oi+1], axis=1)
    ok = np.isfinite(dv20) & np.all(np.isfinite(logC[:, oi-CTX+1:oi+1]), axis=1) \
         & np.all(np.isfinite(logC[:, oi+1:oi+21]), axis=1) & np.isfinite(C[:, oi])
    cand = np.where(ok)[0]
    sel = cand[np.argsort(-dv20[cand])[:TOPN]]
    # features
    def mom(a, k, oi=oi): return a[:, oi] - a[:, oi-k]
    rs21, rs63, rs126 = mom(logRS, 21), mom(logRS, 63), mom(logRS, 126)
    # corr60 with SPY
    x = rets[:, oi-59:oi+1]; y = spy_ret[oi-59:oi+1]
    xm = x - np.nanmean(x, axis=1, keepdims=True); ym = y - np.nanmean(y)
    corr60 = np.nansum(xm * ym, axis=1) / np.sqrt(np.nansum(xm**2, axis=1) * np.nansum(ym**2) + 1e-12)
    tr = np.maximum(H[:, oi-13:oi+1] - L[:, oi-13:oi+1],
                    np.abs(H[:, oi-13:oi+1] - C[:, oi-14:oi]))
    atr14pct = np.nanmean(tr, axis=1) / C[:, oi]
    def rv(k, oi=oi): return np.nanstd(rets[:, oi-k+1:oi+1], axis=1) * math.sqrt(252)
    RV5, RV20, RV60 = rv(5), rv(20), rv(60)
    ew = np.full(C.shape[0], np.nan)
    w = 0.94 ** np.arange(59, -1, -1); w = w / w.sum()
    ew = np.sqrt(np.nansum((rets[:, oi-59:oi+1] ** 2) * w, axis=1) * 252)
    for rank, j in enumerate(sel):
        r = dict(origin=str(dates[oi].date()), origin_kind=kind, ticker=tickers[j],
                 dvol_rank=rank, rs21=float(rs21[j]), rs63=float(rs63[j]), rs126=float(rs126[j]),
                 corr60=float(corr60[j]), atr14pct=float(atr14pct[j]),
                 rv5=float(RV5[j]), rv20=float(RV20[j]), rv60=float(RV60[j]),
                 ewma_vol=float(ew[j]), close=float(C[j, oi]))
        for h in (5, 10, 20):
            r[f"fwd_ret{h}"] = float(logC[j, oi+h] - logC[j, oi])
            r[f"fwd_excess{h}"] = float((logC[j, oi+h] - logC[j, oi]) - (logSPY[oi+h] - logSPY[oi]))
            r[f"mae{h}"] = float(np.nanmin(L[j, oi+1:oi+h+1]) / C[j, oi] - 1)
            r[f"mfe{h}"] = float(np.nanmax(H[j, oi+1:oi+h+1]) / C[j, oi] - 1)
            r[f"fwd_rv{h}"] = float(np.nanstd(rets[j, oi+1:oi+h+1]) * math.sqrt(252))
        ri = len(rows_meta); rows_meta.append(r)
        series.append(logC[j, oi-CTX+1:oi+1].astype(np.float32)); series_key.append((ri, "logp"))
        series.append(logRS[j, oi-CTX+1:oi+1].astype(np.float32)); series_key.append((ri, "logrs"))
        if rank < 50:
            series.append((-logRS[j, oi-CTX+1:oi+1]).astype(np.float32)); series_key.append((ri, "neglogrs"))
log("rows", len(rows_meta), "series", len(series), "prep_s", round(time.time()-t_start, 1))

# ---- model ----
from timesfm3 import TimesFM3Evaluator, ModelConfig
cfg = ModelConfig(checkpoint_path="google/timesfm-3.0-pytorch", per_core_batch_size=64, device="cuda")
fc = TimesFM3Evaluator(cfg)
log("model loaded s", round(time.time()-t_start, 1))
# smoke
sm = list(fc.predict_batch([np.linspace(0, 1, 100, dtype=np.float32),
                            np.sin(np.linspace(0, 24, 72)).astype(np.float32)],
                           horizon=12, return_quantiles=True, make_positive=False))
log("smoke shapes", sm[0].forecast.shape, sm[0].quantiles.shape)
t_inf = time.time()
outs = list(fc.predict_batch(series, horizon=HOR, return_quantiles=True, make_positive=False))
log("inference series", len(outs), "s", round(time.time()-t_inf, 1),
    "series_per_s", round(len(outs) / max(time.time()-t_inf, .01), 1))
for (ri, kind), o in zip(series_key, outs):
    q = np.asarray(o.quantiles, float)  # (20,9) q10..q90
    f = np.asarray(o.forecast, float)
    r = rows_meta[ri]
    if kind == "logp":
        base = math.log(r["close"])
        for h in (5, 10, 20):
            r[f"tf_q10_ret{h}"] = float(q[h-1, 0] - base)
            r[f"tf_q50_ret{h}"] = float(q[h-1, 4] - base)
            r[f"tf_q90_ret{h}"] = float(q[h-1, 8] - base)
        r["tf_fc_ret20"] = float(f[19] - base)
    elif kind == "logrs":
        base = r["rs126"]  # placeholder overwritten below via stored level
        r["tf_rs_q10_20"] = float(q[19, 0]); r["tf_rs_q50_20"] = float(q[19, 4]); r["tf_rs_q90_20"] = float(q[19, 8])
        r["tf_rs_q50_10"] = float(q[9, 4]); r["tf_rs_q50_5"] = float(q[4, 4])
    else:
        r["tf_negrs_q50_20"] = float(q[19, 4])
# logRS level at origin needed to turn levels into forecast changes: recompute from rs features is impossible;
# store it directly:
# (patched: derive from series) -- series order per row: logp, logrs[, neg]
# rebuild mapping
lvl = {}
for (ri, kind), s in zip(series_key, series):
    if kind == "logrs": lvl[ri] = float(s[-1])
    if kind == "logp": pass
for ri, r in enumerate(rows_meta):
    r["logrs_level"] = lvl[ri]
    r["tf_rs_fc20"] = r["tf_rs_q50_20"] - lvl[ri]
    r["tf_rs_fc10"] = r["tf_rs_q50_10"] - lvl[ri]
    r["tf_rs_fc5"] = r["tf_rs_q50_5"] - lvl[ri]
    if "tf_negrs_q50_20" in r: r["tf_negrs_fc20"] = r["tf_negrs_q50_20"] + lvl[ri]

df = pd.DataFrame(rows_meta)
df.to_csv("/content/results.csv.gz", index=False, compression="gzip")
meta = dict(n_rows=int(len(df)), n_origins=len(origins), n_monthly=len(monthly),
            n_weekly_post=len(weekly), n_series=len(series),
            universe=int(C.shape[0]), elapsed_s=round(time.time()-t_start, 1),
            inference_s=round(time.time()-t_inf, 1), log=LOG,
            first_origin=str(dates[monthly[0]].date()), last_monthly=str(dates[monthly[-1]].date()),
            data_end=str(dates[-1].date()))
json.dump(meta, open("/content/run_meta.json", "w"), indent=1)
log("DONE", meta["n_rows"], "rows elapsed", meta["elapsed_s"])
print(df.head(3).to_string(), flush=True)
