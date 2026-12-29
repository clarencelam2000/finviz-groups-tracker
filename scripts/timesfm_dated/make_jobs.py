"""make_jobs.py — the TimesFM job list for the dated retest (TFM-DATED). Ours.
Every job = (series, name column, last context row t, context length, horizon, model). The context is rows t-ctx+1..t, so
nothing after the entry close (or the day-2/3 close, or the touch-day close) is seen.
Writes $OUT/vm_data.npz (series for the names used) and $OUT/jobs.parquet (job id -> event and kind).
Speed options (TFM-RUN-SPEED, 2026-12-29):
  KINDS=e_logrs256,d3_logrs256,m5_logrs256   keep only these job kinds (default: all). These three are the reads that held.
  SHUFFLE=1 (default)                        jobs are written in random order, so the first chunks the VM finishes are a
                                             random sample: analyze a first look from them while the rest runs.
"""
import os
from pathlib import Path
import numpy as np, pandas as pd
OUT = Path(os.environ.get("OUT", "/tmp/tfmdated/out"))
X = pd.read_parquet(OUT / "events.parquet"); S = np.load(OUT / "series_keys.npz")
FOCUS = ["lb15_ur", "lb15_pdh", "lb10_pdh", "early"]
SER = {"logrs": 0, "logatr": 1, "relvol": 2, "ext50": 3}
jobs = []
def add(df, kind, ser, ctx, h, tcol=None, off=0, model=3):
    t = (df.t if tcol is None else df.t + df[tcol]).to_numpy().astype(int) + off
    jobs.append(pd.DataFrame(dict(eid=df.eid.to_numpy(), kind=kind, ser=SER[ser], j=df.j.to_numpy(), t=t, ctx=ctx, h=h, model=model)))
add(X, "e_logrs256", "logrs", 256, 20)
add(X, "e_logatr128", "logatr", 128, 20)
F = X[X.setup.isin(FOCUS)]
add(F, "e_logrs128", "logrs", 128, 20)
add(F, "e_logrs512h60", "logrs", 512, 60)
add(F, "e_relvol128", "relvol", 128, 20)
add(F, "e_ext128", "ext50", 128, 20)
for k in (2, 3):
    add(F[F.days_a_d120 >= k], f"d{k}_logrs256", "logrs", 256, 20, off=k)
for lv in (2, 5):
    m = X[f"touch{lv}"].notna()
    add(X[m], f"m{lv}_logrs256", "logrs", 256, 20, tcol=f"touch{lv}")
    lbe = m & (X.setup.str.startswith("lb") | (X.setup == "early"))
    add(X[lbe], f"m{lv}_logatr128", "logatr", 128, 20, tcol=f"touch{lv}")
add(X[X.setup.isin(["lb15_ur", "lb15_pdh", "early"])], "e_logrs256_v25", "logrs", 256, 20, model=25)
J = pd.concat(jobs, ignore_index=True)
if os.environ.get("KINDS"):
    J = J[J.kind.isin(os.environ["KINDS"].split(","))]
if os.environ.get("SHUFFLE", "1") == "1":
    J = J.sample(frac=1.0, random_state=7)
J = J.reset_index(drop=True); J["jid"] = np.arange(len(J))
J = J[J.t < S["logrs"].shape[0]]
used = np.unique(J.j); remap = {j: i for i, j in enumerate(used)}; J["jj"] = J.j.map(remap)
print(len(J), J.kind.value_counts().to_dict(), "names", len(used))
np.savez_compressed(OUT / "vm_data.npz", **{k: S[k][:, used].astype(np.float32) for k in SER},
                    jobs=J[["jid", "ser", "jj", "t", "ctx", "h", "model"]].to_numpy(np.int32))
J.to_parquet(OUT / "jobs.parquet")
print("size MB", round((OUT / "vm_data.npz").stat().st_size / 1e6, 1))
