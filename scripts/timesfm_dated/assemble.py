"""assemble.py — joins the TimesFM chunk outputs to the events (TFM-DATED). Ours.
Per job kind K the reads are: K_fc5, K_fc10, K_fc20 (median at step), K_q10, K_q90 (step 20), K_width (q90-q10 at 20),
K_skew ((q90-q50)-(q50-q10) at 20), K_emin50, K_emin10, K_emax50 (first 5 steps); h=60 jobs add K_fc60, K_width60.
All relative to the last context value. -> $OUT/ev_tf.parquet
"""
import os, glob
from pathlib import Path
import numpy as np, pandas as pd
OUT = Path(os.environ.get("OUT", "/tmp/tfmdated/out")); RAW = Path(os.environ.get("RAWDIR", "/tmp/tfmdated/vm_out"))
X = pd.read_parquet(OUT / "events.parquet"); J = pd.read_parquet(OUT / "jobs.parquet").set_index("jid")
parts = []
for f in sorted(glob.glob(str(RAW / "*.npz"))):
    z = np.load(f); parts.append(pd.DataFrame(z["R"], index=z["jid"]))
R = pd.concat(parts); R = R[~R.index.duplicated()]
print("forecasts", len(R), "of", len(J))
J = J.join(R, how="inner")
q = lambda s, d: J[s * 9 + d]
F = pd.DataFrame({"eid": J.eid, "kind": J.kind,
                  "fc5": q(0, 4), "fc10": q(1, 4), "fc20": q(2, 4), "q10": q(2, 0), "q90": q(2, 8),
                  "width": q(2, 8) - q(2, 0), "skew": (q(2, 8) - q(2, 4)) - (q(2, 4) - q(2, 0)),
                  "fc60": q(3, 4), "width60": q(3, 8) - q(3, 0), "q10_60": q(3, 0),
                  "emin50": J[36], "emin10": J[37], "emax50": J[38]})
W = F.pivot_table(index="eid", columns="kind", values=[c for c in F.columns if c not in ("eid", "kind")], aggfunc="first")
W.columns = [f"{k}_{v}" for v, k in W.columns]
W = W.dropna(axis=1, how="all")
E = X.set_index("eid").join(W)
# day-3 price progress in R (plain control for the day-3 read)
C = pd.DataFrame(np.load(Path(os.environ.get("PANEL", "/mnt/project-files/early-leaders/panel")) / "wide_C.npz")["a"]).ffill(limit=5).to_numpy(); T = C.shape[0]
t, j = E.t.to_numpy(), E.j.to_numpy(); ok = t + 3 < T; risk = (E.risk_atr_a * E.atrpct * C[t, j]).to_numpy()
p3 = np.full(len(E), np.nan); p3[ok] = (C[t[ok] + 3, j[ok]] - E.fill.to_numpy()[ok]) / risk[ok]; E["prog3"] = p3
E.to_parquet(OUT / "ev_tf.parquet")
print(E.shape, sorted(W.columns)[:10])
