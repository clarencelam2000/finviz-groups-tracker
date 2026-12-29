import subprocess
print(subprocess.run("tail -n 6 /content/progress.txt; tail -n 3 /content/run.log; ls /content/out | wc -l; nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader", shell=True, capture_output=True, text=True).stdout)
