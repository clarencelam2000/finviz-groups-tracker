"""Local CPU nightly-batch timing: TimesFM3 CPU, synthetic-but-shaped series + tonight-like batch."""
import time, json, numpy as np, os
rng=np.random.default_rng(3)
def series(n,ctx):
    x=np.cumsum(rng.normal(0,0.02,(n,ctx)),axis=1).astype(np.float32)
    return [x[i] for i in range(n)]
from timesfm3 import TimesFM3Evaluator, ModelConfig
t0=time.time()
fc=TimesFM3Evaluator(ModelConfig(checkpoint_path="google/timesfm-3.0-pytorch",per_core_batch_size=32,device="cpu"))
load_s=time.time()-t0
out={"load_s":round(load_s,1),"threads":__import__("torch").get_num_threads()}
for n,ctx in [(1,256),(10,256),(50,256),(150,256),(275,256),(275,128)]:
    s=series(n,ctx); tt=time.time()
    _=list(fc.predict_batch(s,horizon=20,return_quantiles=True,make_positive=False))
    out[f"n{n}_ctx{ctx}_s"]=round(time.time()-tt,2)
# nightly proxy: 275 candidates x 3 series (256+128+128 approx as 825x256 upper bound + mixed)
s=series(275,256)+series(550,128); tt=time.time()
_=list(fc.predict_batch(s[:275],horizon=20,return_quantiles=True,make_positive=False))
_=list(fc.predict_batch(s[275:],horizon=20,return_quantiles=True,make_positive=False))
out["nightly_275x3_mixed_s"]=round(time.time()-tt,2)
# multivariate 275 x 4ch ctx128
mv=[np.stack([series(1,128)[0] for _ in range(4)]) for _ in range(64)]
tt=time.time(); _=list(fc.predict_batch(mv,horizon=20,return_quantiles=True,make_positive=False))
out["mv64_4ch128_s"]=round(time.time()-tt,2)
print(json.dumps(out,indent=1))
json.dump(out,open("cpu_timing.json","w"),indent=1)
