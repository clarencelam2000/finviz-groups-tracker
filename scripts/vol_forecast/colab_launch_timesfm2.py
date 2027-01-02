# ruff: noqa  (research script copied as run; see knowledge/vol-forecast-2027-01.md / knowledge/investigations/rules-audit-2027-01-02.md)
import subprocess; subprocess.Popen("nohup python /content/vol_direct.py > /content/tfm/vol_direct.txt 2>&1 &",shell=True); print("launched")
