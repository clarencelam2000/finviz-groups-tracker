import subprocess, sys, time
t0=time.time()
r=subprocess.run([sys.executable,"-m","pip","install","-q","timesfm[torch]"],capture_output=True,text=True)
print("pip rc",r.returncode,"elapsed",round(time.time()-t0,1),flush=True)
print(r.stdout[-1500:],r.stderr[-3000:],flush=True)
try:
    import timesfm3, inspect
    print("timesfm3 module",timesfm3.__file__,flush=True)
    from timesfm3 import TimesFM3Evaluator, ModelConfig
    print("ModelConfig sig",inspect.signature(ModelConfig),flush=True)
    print("predict_batch sig",inspect.signature(TimesFM3Evaluator.predict_batch),flush=True)
except Exception as e:
    print("IMPORT FAIL",repr(e),flush=True)
    r=subprocess.run("pip show timesfm | head -20; pip index versions timesfm 2>/dev/null | head -5",shell=True,capture_output=True,text=True)
    print(r.stdout,r.stderr,flush=True)
