"""run_vm.py — TimesFM dated retest, runs on a Colab GPU VM only (TFM-DATED). Ours.
Input /content/vm_data.npz (series for 2,853 names + the job table). Output /content/out/{m3,m25}_*.npz chunks
(job id + quantile reads), /content/vix.csv, /content/meta.json, progress in /content/progress.txt. Resumable: done chunks are skipped.
Reads saved per job (relative to the last context value): all 9 deciles at steps 5, 10, 20 (and 60 for h=60), and over
steps 1-5 the lowest median, the lowest q10 and the highest median.
"""
import os, sys, json, time, subprocess
import numpy as np
t0 = time.time(); os.makedirs("/content/out", exist_ok=True)
def log(*a):
    with open("/content/progress.txt", "a") as f: f.write(f"{time.time()-t0:8.1f} " + " ".join(map(str, a)) + "\n")
meta = {}
r = subprocess.run("pip install -q 'timesfm[torch]' yfinance 2>&1 | tail -2; pip list 2>/dev/null | grep -i -E '^(timesfm|torch |yfinance|numpy )'", shell=True, capture_output=True, text=True)
meta["pip"] = r.stdout[-1500:]; log("pip", r.stdout[-400:].replace("\n", " | "))
try:
    import yfinance as yf, pandas as pd
    df = yf.download(["^VIX", "^VIX3M"], start="2001-01-01", end="2026-12-31", auto_adjust=False, progress=False)["Close"]
    df.to_csv("/content/vix.csv"); log("vix rows", len(df))
except Exception as e:
    log("vix fail", repr(e)[:300])
D = np.load("/content/vm_data.npz"); SER = [D["logrs"], D["logatr"], D["relvol"], D["ext50"]]; J = D["jobs"]
log("jobs", len(J))
STEPS = (5, 10, 20)

def contexts(sub):
    ser, jj, t, ctx = sub[:, 1], sub[:, 2], sub[:, 3], sub[0, 4]
    idx = t[:, None] - ctx + 1 + np.arange(ctx)[None, :]
    M = np.full((len(sub), ctx), np.nan, np.float32)
    for s in np.unique(ser):
        m = ser == s; A = SER[s]; ii = np.clip(idx[m], 0, A.shape[0] - 1)
        M[m] = np.where(idx[m] >= 0, A[ii, jj[m][:, None]], np.nan)
    ok = np.isfinite(M)
    good = ok.mean(1) >= 0.6
    # forward fill, then back fill the leading gap
    pos = np.where(ok, np.arange(ctx)[None, :], -1); np.maximum.accumulate(pos, axis=1, out=pos)
    M = np.where(pos >= 0, M[np.arange(len(M))[:, None], np.maximum(pos, 0)], np.nan)
    first = np.argmax(np.isfinite(M), axis=1); fv = M[np.arange(len(M)), first]
    M = np.where(np.isfinite(M), M, fv[:, None])
    return M, good & np.isfinite(M).all(1)

def reads(q, base, h):
    # q: (n, h, 9) deciles
    out = [q[:, s - 1, :] - base[:, None] for s in STEPS]
    if h >= 60: out.append(q[:, 59, :] - base[:, None])
    else: out.append(np.full((len(q), 9), np.nan, np.float32))
    e = np.stack([q[:, :5, 4].min(1), q[:, :5, 0].min(1), q[:, :5, 4].max(1)], 1) - base[:, None]
    return np.concatenate(out + [e], 1).astype(np.float32)          # 4*9 + 3 = 39 columns

def run_model(model, predict, CH):
    sub_all = J[J[:, 6] == model]
    REV = os.environ.get("REV") == "1"
    for (ctx, h) in sorted({(int(a), int(b)) for a, b in sub_all[:, 4:6]}, reverse=REV):
        S_ = sub_all[(sub_all[:, 4] == ctx) & (sub_all[:, 5] == h)]
        c0s = list(range(0, len(S_), CH))
        for c0 in (c0s[::-1] if REV else c0s):
            fn = f"/content/out/m{model}_c{ctx}_h{h}_{c0:07d}.npz"
            if os.path.exists(fn): continue
            sub = S_[c0:c0 + CH]; M, good = contexts(sub); tt = time.time()
            q = np.full((len(sub), h, 9), np.nan, np.float32)
            gi = np.where(good)[0]
            if len(gi): q[gi] = predict(M[gi], h)
            R = reads(q, M[:, -1], h)
            np.savez(fn, jid=sub[:, 0], R=R)
            log(f"m{model}", "ctx", ctx, "h", h, "chunk", c0, "n", len(sub), "good", len(gi), "s", round(time.time() - tt, 1), "rate", round(len(gi) / max(time.time() - tt, 1e-3), 1))

mode = sys.argv[1] if len(sys.argv) > 1 else "all"
BS = int(os.environ.get("BS", "64"))
def do_m25():
    pass
if mode in ("all", "m3"):
    from timesfm3 import TimesFM3Evaluator, ModelConfig
    fc = TimesFM3Evaluator(ModelConfig(checkpoint_path="google/timesfm-3.0-pytorch", per_core_batch_size=BS, device="cuda"))
    log("m3 loaded")
    def p3(M, h):
        outs = list(fc.predict_batch([m for m in M], horizon=h, return_quantiles=True, make_positive=False))
        Q = []
        for o in outs:
            q = np.asarray(o.quantiles, np.float32)
            if q.ndim == 3: q = q[0]
            Q.append(q[:h, :9])
        return np.stack(Q)
    run_model(3, p3, 8192)
    del fc
    import torch; torch.cuda.empty_cache()
if mode in ("all", "m25"):
    try:
        import timesfm, torch
        m25 = timesfm.TimesFM_2p5_200M_torch.from_pretrained("google/timesfm-2.5-200m-pytorch")
        # per_core_batch_size: left out in the first run, it defaulted to 1 and ran at 9 forecasts a second (TFM-RUN-SPEED)
        m25.compile(timesfm.ForecastConfig(max_context=512, max_horizon=64, per_core_batch_size=BS, normalize_inputs=True, use_continuous_quantile_head=True,
                                           force_flip_invariance=True, infer_is_positive=False, fix_quantile_crossing=True))
        log("m25 loaded")
        def p25(M, h):
            outs = []
            for i in range(0, len(M), 512):
                _, qs = m25.forecast(horizon=h, inputs=[m for m in M[i:i + 512]])
                outs.append(np.asarray(qs, np.float32)[:, :h, 1:10])     # column 0 is the mean, 1..9 the deciles
            return np.concatenate(outs)
        run_model(25, p25, 8192)
    except Exception as e:
        log("m25 fail", repr(e)[:800])
meta["elapsed"] = time.time() - t0
json.dump(meta, open("/content/meta.json", "w")); log("ALL DONE")
