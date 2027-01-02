# ruff: noqa  (research script copied as run; see knowledge/vol-forecast-2027-01.md / knowledge/investigations/rules-audit-2027-01-02.md)
import subprocess, json
subprocess.run("pkill -f 'while pgrep'",shell=True)
subprocess.run("cp /content/train2.py /content/train.py",shell=True)
runs=[dict(name=f"plain6_s{k}",layers=6,seed=k) for k in (1,2,3)]+[dict(name=f"looped6x_s{k}",layers=6,loop=[2,4,3],seed=k) for k in (1,2)]
with open("/content/seeds.sh","w") as f:
    for r in runs: f.write(f"python /content/train.py '{json.dumps(r)}'\n")
subprocess.Popen("nohup bash /content/seeds.sh > /content/mi/seeds_stdout.txt 2>&1 &",shell=True); print("launched")
