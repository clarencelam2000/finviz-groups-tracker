import subprocess, sys, os, json, glob, hashlib, time
t0=time.time()
def run(c):
    print("+", c, flush=True)
    r=subprocess.run(c, shell=True, text=True, capture_output=True)
    print(r.stdout[-3000:], r.stderr[-2000:], "rc", r.returncode, flush=True)
    return r
print("python", sys.version, flush=True)
run("nvidia-smi --query-gpu=name,memory.total --format=csv")
try:
    import torch; print("torch", torch.__version__, "cuda", torch.cuda.is_available(), flush=True)
except Exception as e: print("torch import err", e, flush=True)

BASE="https://raw.githubusercontent.com/clarencelam2000/finviz-groups-tracker/research-data/bars10y"
os.makedirs("/content/bars10y", exist_ok=True)
run(f"cd /content/bars10y && curl -sL -O {BASE}/SHA256SUMS && cat SHA256SUMS")
for p in ["part-00","part-01","part-02"]:
    run(f"cd /content/bars10y && curl -sL -o bars10y.tar.gz.{p} {BASE}/bars10y.tar.gz.{p} && ls -l bars10y.tar.gz.{p}")
run("cd /content/bars10y && sha256sum bars10y.tar.gz.part-* && cat bars10y.tar.gz.part-* > bars10y.tar.gz && ls -l bars10y.tar.gz && sha256sum bars10y.tar.gz")
run("mkdir -p /content/bars && tar xzf /content/bars10y/bars10y.tar.gz -C /content/bars && ls /content/bars | head && ls /content/bars | wc -l && du -sh /content/bars")
files=glob.glob("/content/bars/**/*.json", recursive=True)
print("json files", len(files), files[:5], flush=True)
for f in files:
    if "SPY" in os.path.basename(f).upper():
        print("SPY file", f, flush=True)
        d=json.load(open(f))
        print(type(d), flush=True)
        if isinstance(d, dict): print("keys", list(d.keys())[:20], {k:(str(v)[:300]) for k,v in list(d.items())[:5]}, flush=True)
        elif isinstance(d, list): print("len", len(d), "first", d[:2], "last", d[-2:], flush=True)
        break
print("elapsed", time.time()-t0, flush=True)
