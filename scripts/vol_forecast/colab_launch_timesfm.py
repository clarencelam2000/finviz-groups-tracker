# ruff: noqa  (research script copied as run; see knowledge/vol-forecast-2027-01.md / knowledge/investigations/rules-audit-2027-01-02.md)
import subprocess, os
os.makedirs("/content/tfm",exist_ok=True)
subprocess.Popen("nohup python /content/study.py > /content/tfm/stdout.txt 2>&1 &",shell=True)
print("launched")
