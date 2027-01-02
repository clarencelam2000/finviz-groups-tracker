# ruff: noqa  (research script copied as run; see knowledge/vol-forecast-2027-01.md / knowledge/investigations/rules-audit-2027-01-02.md)
import subprocess, json
runs=[dict(name=f"plain6_s{k}",layers=6,seed=k) for k in (1,2,3)]+[dict(name=f"looped6x_s{k}",layers=6,loop=[2,4,3],seed=k) for k in (1,2)]
cmd=" ; ".join(f"python /content/train.py '{json.dumps(r)}'" for r in runs)
# wait for the running chain (plain10) to finish first
full=f"while pgrep -f 'train.py .*plain10' >/dev/null; do sleep 20; done; cp /content/train2.py /content/train.py; {cmd}"
subprocess.Popen(f"nohup bash -c \"{full.replace(chr(34),chr(92)+chr(34))}\" > /content/mi/seeds_stdout.txt 2>&1 &",shell=True); print("queued")
