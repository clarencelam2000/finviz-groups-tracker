# ruff: noqa  (research script copied as run; see knowledge/vol-forecast-2027-01.md / knowledge/investigations/rules-audit-2027-01-02.md)
import subprocess, json
runs=[dict(name="plain6",layers=6),dict(name="looped6x",layers=6,loop=[2,4,3]),dict(name="plain10",layers=10)]
cmd=" && ".join(f"python /content/train.py '{json.dumps(r)}'" for r in runs)
subprocess.Popen(f"nohup bash -c \"{cmd.replace(chr(34),chr(92)+chr(34))}\" > /content/mi/train_stdout.txt 2>&1 &",shell=True); print("launched")
